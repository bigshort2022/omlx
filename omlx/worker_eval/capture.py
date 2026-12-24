# SPDX-License-Identifier: Apache-2.0
"""Opt-in pytest plugin for the installed WP1 collection window."""

import os
import shutil
import sys
from contextlib import suppress
from datetime import datetime
from hmac import digest
from json import dumps
from pathlib import Path
from tempfile import mkdtemp
from xml.etree.ElementTree import Element, SubElement, tostring

import pytest
from _pytest.junitxml import LogXML

from .junit import arrivals_from_junit, failure_key
from .window import (
    NAMES,
    PARTIAL,
    UTC,
    claim,
    locked,
    phase,
    policy,
    publish,
    repository,
    windows,
)

# pytest.fail raises outside Exception, and a patched function may raise it here.
FAULTS = (Exception, pytest.fail.Exception)
_now = datetime.now


def _warn(message):
    with suppress(*FAULTS):
        print(message, file=sys.stderr)


def _inside(path, repo):
    path = path.resolve()
    if not path.is_relative_to(repo):
        return False
    while path != repo:
        if (path / ".git").exists():
            return False
        path = path.parent
    return True


def _reduce(cases, data):
    source = Element("testsuite")
    source.extend(cases)
    suite = Element("testsuite")
    for arrival in arrivals_from_junit(tostring(source, encoding="unicode")):
        test, diagnostics = failure_key(arrival)
        identity = dumps([test, diagnostics]).encode()
        token = digest(data["key"].encode(), identity, "sha256").hex()
        case = SubElement(suite, "testcase", name=token)
        for kind in diagnostics:
            SubElement(case, "failure", type=kind if kind in data["types"] else "")
    return suite


class _Capture:
    def __init__(self, run, repo, data, partial):
        self.run = run
        self.repo = repo
        self.data = data
        self.partial = partial
        self.eligible = True
        self.seen = False
        self.unfinished = {}
        self.cases = []
        # Registering LogXML itself changes record_property warnings and writes raw XML.
        self.writer = LogXML(os.devnull, None, family="xunit2")

    def _remove(self):
        with locked(self.run.parents[1]):
            if self.run.exists():
                shutil.rmtree(self.run)
        self.partial.close()

    def _check(self, paths):
        inside = False
        with suppress(*FAULTS):
            inside = all(_inside(path, self.repo) for path in paths)
        if not inside:
            self.eligible = False
            with suppress(*FAULTS):
                self._remove()

    def _keep(self, nodeid):
        writer = self.writer
        writer.node_reporters.clear()
        writer.node_reporters_ordered.clear()
        writer.open_reports.clear()
        for report in self.unfinished[nodeid]:
            if report.when == "collect":
                writer.pytest_collectreport(report)
            else:
                writer.pytest_runtest_logreport(report)
        cases = [node.to_xml() for node in writer.node_reporters_ordered]
        self.cases.extend(cases)
        del self.unfinished[nodeid]
        for case in _reduce(cases, self.data):
            self.partial.write(tostring(case) + b"\n")

    def pytest_collection_finish(self, session):
        self._check({item.path for item in session.items})

    @pytest.hookimpl(optionalhook=True)
    def pytest_xdist_node_collection_finished(self, ids):
        self._check({self.repo / node.split("::", 1)[0] for node in ids})

    def pytest_runtest_logreport(self, report):
        self.seen = True
        if report.failed and self.eligible:
            self.unfinished.setdefault(report.nodeid, []).append(report)
            # xdist reports a crashed worker's test without a logfinish.
            if report.when == "???":
                self.pytest_runtest_logfinish(report.nodeid)

    def pytest_runtest_logfinish(self, nodeid):
        if nodeid in self.unfinished:
            with suppress(*FAULTS):
                self._keep(nodeid)

    def pytest_collectreport(self, report):
        if report.failed and self.eligible:
            self.seen = True
            self._check([self.repo / report.nodeid.split("::", 1)[0]])
            if self.eligible:
                self.unfinished[report.nodeid] = [report]
                self.pytest_runtest_logfinish(report.nodeid)

    def pytest_sessionfinish(self, exitstatus):
        try:
            if not self.eligible or (
                exitstatus == pytest.ExitCode.USAGE_ERROR and not self.seen
            ):
                self._remove()
                return
            with self.partial:
                for nodeid in list(self.unfinished):
                    self._keep(nodeid)
                with locked(self.run.parents[1]):
                    if (
                        exitstatus != pytest.ExitCode.INTERNAL_ERROR
                        and self.run.exists()
                        and phase(self.data, _now(UTC)) != "expired"
                    ):
                        suite = _reduce(self.cases, self.data)
                        publish(self.run / "report.xml", tostring(suite))
                        (self.run / PARTIAL).unlink()
        except FAULTS:
            _warn("WP1: incomplete capture; check window status")


def pytest_configure(config):
    """Register a single observer for an approved controller, never xdist workers."""
    try:
        if (
            hasattr(config, "workerinput")
            or config.option.collectonly
            or config.option.help
            or not config.pluginmanager.hasplugin("junitxml")
            or config.getoption("pyargs")
        ):
            return
        repo = config.rootpath.resolve()
        shared = repository(repo)
        if shared is None or not _inside(Path.cwd(), repo):
            return
        if not all(_inside(Path(arg.split("::", 1)[0]), repo) for arg in config.args):
            return
        base = windows()
        with locked(base):
            for name in NAMES:
                folder = base / name
                if not folder.exists():
                    continue
                data = policy(folder)
                if data["repo"] != str(shared):
                    continue
                if phase(data, _now(UTC)) == "active":
                    run = Path(mkdtemp(dir=folder, prefix="run-"))
                    partial = claim(run)
                    # A child forked by a test must not hold the lock after pytest dies.
                    os.register_at_fork(after_in_child=partial.close)
                    config.pluginmanager.register(_Capture(run, repo, data, partial))
                return
    except FAULTS:
        _warn("WP1: capture unavailable; check window status")
