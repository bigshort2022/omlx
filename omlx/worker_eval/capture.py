# SPDX-License-Identifier: Apache-2.0
"""Opt-in pytest plugin for the installed WP1 collection window."""

import hmac
import json
import os
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path
from tempfile import mkdtemp
from xml.etree import ElementTree as ET

import pytest
from _pytest.junitxml import LogXML

from .junit import arrivals_from_junit, failure_key
from .window import (
    NAMES,
    PARTIAL,
    claim,
    locked,
    phase,
    policy,
    publish,
    repository,
    windows,
)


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
    source = ET.Element("testsuite")
    source.extend(cases)
    suite = ET.Element("testsuite")
    for arrival in arrivals_from_junit(ET.tostring(source, encoding="unicode")):
        test, diagnostics = failure_key(arrival)
        identity = json.dumps([test, diagnostics]).encode()
        token = hmac.digest(data["key"].encode(), identity, "sha256").hex()
        case = ET.SubElement(suite, "testcase", name=token)
        for kind in diagnostics:
            ET.SubElement(case, "failure", type=kind if kind in data["types"] else "")
    return suite


class _Capture:
    def __init__(self, run, repo, data, partial):
        self.run = run
        self.repo = repo
        self.data = data
        self.partial = partial
        self.eligible = True
        self.ran = False
        self.unfinished = {}
        self.cases = []

    def _discard(self):
        self.eligible = False
        try:
            with locked():
                if self.run.exists():
                    shutil.rmtree(self.run)
            self.partial.close()
        except OSError:
            print("WP1: excluded run not removed; check status", file=sys.stderr)

    def _save(self, reports):
        # Registering LogXML itself changes record_property warnings and writes raw XML.
        writer = LogXML(os.devnull, None, family="xunit2")
        for report in reports:
            if report.when == "collect":
                writer.pytest_collectreport(report)
            else:
                writer.pytest_runtest_logreport(report)
        cases = [node.to_xml() for node in writer.node_reporters_ordered]
        self.cases.extend(cases)
        try:
            for case in _reduce(cases, self.data):
                self.partial.write(ET.tostring(case) + b"\n")
            self.partial.flush()
        except (OSError, ValueError, ET.ParseError):
            print("WP1: a killed run would lose this failure", file=sys.stderr)

    def pytest_collection_finish(self, session):
        paths = {item.path for item in session.items}
        if not all(_inside(path, self.repo) for path in paths):
            self._discard()

    @pytest.hookimpl(optionalhook=True)
    def pytest_xdist_node_collection_finished(self, ids):
        paths = {node.split("::", 1)[0] for node in ids}
        if not all(_inside(self.repo / path, self.repo) for path in paths):
            self._discard()

    def pytest_runtest_logreport(self, report):
        self.ran = True
        if report.failed and self.eligible:
            self.unfinished.setdefault(report.nodeid, []).append(report)
            # xdist reports a crashed worker's test without a logfinish.
            if report.when == "???":
                self.pytest_runtest_logfinish(report.nodeid)

    def pytest_runtest_logfinish(self, nodeid):
        if nodeid in self.unfinished:
            self._save(self.unfinished.pop(nodeid))

    def pytest_collectreport(self, report):
        if report.failed:
            if not _inside(self.repo / report.nodeid.split("::", 1)[0], self.repo):
                self._discard()
            elif self.eligible:
                self._save([report])

    def pytest_sessionfinish(self, exitstatus):
        if not self.eligible or (
            exitstatus == pytest.ExitCode.USAGE_ERROR and not self.ran
        ):
            self._discard()
            return
        for nodeid in list(self.unfinished):
            self.pytest_runtest_logfinish(nodeid)
        try:
            with self.partial, locked():
                if not self.run.exists():
                    return
                if exitstatus in (
                    pytest.ExitCode.INTERNAL_ERROR,
                    pytest.ExitCode.USAGE_ERROR,
                ):
                    return
                if phase(self.data, datetime.now(UTC)) != "expired":
                    suite = _reduce(self.cases, self.data)
                    publish(self.run / "report.xml", ET.tostring(suite))
                    (self.run / PARTIAL).unlink()
        except (OSError, ValueError, ET.ParseError):
            print("WP1: incomplete capture; run counts as cut short", file=sys.stderr)


def pytest_configure(config):
    """Register a single observer for an approved controller, never xdist workers."""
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
    try:
        with locked():
            base = windows()
            for name in NAMES:
                folder = base / name
                if not folder.exists():
                    continue
                data = policy(folder)
                if data["repo"] != str(shared):
                    continue
                if phase(data, datetime.now(UTC)) == "active":
                    run = Path(mkdtemp(dir=folder, prefix="run-"))
                    partial = claim(run)
                    # A child forked by a test must not hold the lock after pytest dies.
                    os.register_at_fork(after_in_child=partial.close)
                    config.pluginmanager.register(_Capture(run, repo, data, partial))
                return
    except (OSError, ValueError, KeyError, TypeError):
        print("WP1: capture unavailable; check window status", file=sys.stderr)
