# SPDX-License-Identifier: Apache-2.0
"""Opt-in pytest plugin for the installed WP1 collection window."""

import hmac
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from tempfile import mkdtemp
from xml.etree import ElementTree as ET

import pytest
from _pytest.junitxml import LogXML

from .junit import arrivals_from_junit, failure_key
from .window import NAMES, locked, phase, policy, publish, repository, windows


def _inside(path, repo):
    path = path.resolve()
    if not path.is_relative_to(repo):
        return False
    while path != repo:
        if (path / ".git").exists():
            return False
        path = path.parent
    return True


def _reduce(writer, data):
    source = ET.Element("testsuite")
    source.extend(node.to_xml() for node in writer.node_reporters_ordered)
    suite = ET.Element("testsuite")
    for arrival in arrivals_from_junit(ET.tostring(source, encoding="unicode")):
        test, diagnostics = failure_key(arrival)
        identity = json.dumps([test, diagnostics]).encode()
        token = hmac.digest(data["key"].encode(), identity, "sha256").hex()
        case = ET.SubElement(suite, "testcase", name=token)
        for kind in diagnostics:
            ET.SubElement(case, "failure", type=kind if kind in data["types"] else "")
    return ET.tostring(suite, encoding="utf-8")


class _Capture:
    def __init__(self, run, repo, data):
        self.run = run
        self.repo = repo
        self.data = data
        self.eligible = True
        # Registering LogXML itself changes record_property warnings and writes raw XML.
        self.writer = LogXML(os.devnull, None, family="xunit2")

    def pytest_collection_finish(self, session):
        paths = {item.path for item in session.items}
        if not all(_inside(path, self.repo) for path in paths):
            self.eligible = False

    @pytest.hookimpl(optionalhook=True)
    def pytest_xdist_node_collection_finished(self, ids):
        paths = {node.split("::", 1)[0] for node in ids}
        if not all(_inside(self.repo / path, self.repo) for path in paths):
            self.eligible = False

    def pytest_runtest_logreport(self, report):
        if report.failed and self.eligible:
            self.writer.pytest_runtest_logreport(report)

    def pytest_collectreport(self, report):
        if report.failed:
            if not _inside(self.repo / report.nodeid.split("::", 1)[0], self.repo):
                self.eligible = False
            elif self.eligible:
                self.writer.pytest_collectreport(report)

    def pytest_sessionfinish(self, exitstatus):
        try:
            with locked():
                if not self.run.exists():
                    return
                if not self.eligible:
                    self.run.rmdir()
                    return
                if exitstatus in (
                    pytest.ExitCode.INTERNAL_ERROR,
                    pytest.ExitCode.USAGE_ERROR,
                ):
                    return
                if phase(self.data, datetime.now(UTC)) != "expired":
                    publish(self.run / "report.xml", _reduce(self.writer, self.data))
        except (OSError, ValueError, ET.ParseError):
            print("WP1: incomplete capture; window cannot be scored", file=sys.stderr)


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
                    config.pluginmanager.register(_Capture(run, repo, data))
                return
    except (OSError, ValueError, KeyError, TypeError):
        print("WP1: capture unavailable; check window status", file=sys.stderr)
