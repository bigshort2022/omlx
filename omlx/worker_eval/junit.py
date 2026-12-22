# SPDX-License-Identifier: Apache-2.0
"""Turn trusted JUnit output into rule events, one arrival per failed test."""

from __future__ import annotations

import re
from xml.etree import ElementTree

_PHASE = re.compile(r'failed on (?:setup|teardown) with "(.*)"', re.DOTALL)
_DOTTED = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*")
_ROLLUP = re.compile(r"contains \d+ failed subtests?")


def failure_key(arrival: dict) -> tuple[str, tuple[str, ...]]:
    """Identify a failure independently of the order of its diagnostic children."""
    return arrival["test"], tuple(sorted(event[2] for event in arrival["events"]))


def arrivals_from_junit(xml_text: str) -> list[dict]:
    """Return one arrival per failed test of each suite, with its events.

    Within a suite, cases that share a class name and a name are one test:
    pytest writes a failure and a teardown error as two sibling cases. The
    same test in another suite is another run, so another arrival. Only a
    case directly inside a suite is a test. The diagnostic is the exception
    type the runner reports. pytest's roll-up child for failed subtests
    repeats the others, so it does not vote beside them. Nothing is read
    from the failure body.
    """
    if "<!DOCTYPE" in xml_text or "<!ENTITY" in xml_text:
        raise ValueError("document type declarations are not accepted")
    root = ElementTree.fromstring(xml_text)
    if root.tag not in ("testsuite", "testsuites") or any(
        node.tag.startswith("{") for node in root.iter()
    ):
        raise ValueError("not a JUnit report")
    arrivals = []
    for suite in _suites(root):
        by_test: dict[str, list] = {}
        for case in suite.iterfind("testcase"):
            name = case.get("name")
            if not name:
                raise ValueError("a test case has no name")
            test = f"{case.get('classname', '')}::{name}"
            found = [node for node in case if node.tag in ("failure", "error")]
            voting = [
                node
                for node in found
                if node.tag != "failure"
                or node.get("type")
                or not _ROLLUP.fullmatch(node.get("message") or "")
            ]
            for node in voting or found:
                event = (test, "failed", _diagnostic(node))
                by_test.setdefault(test, []).append(event)
        arrivals += [{"test": test, "events": events} for test, events in by_test.items()]
    return arrivals


def _suites(node):
    """Every suite of the report, however deeply one sits inside another."""
    if node.tag == "testsuite":
        yield node
    for child in node.iterfind("testsuite"):
        yield from _suites(child)


def _diagnostic(node) -> str:
    """The exception type named by ``type`` or, failing that, by ``message``.

    pytest writes no ``type``. Its message is ``Type: text``, a bare
    ``assert ...`` for a rewritten assertion, or either of those wrapped
    in ``failed on setup with "..."`` or ``failed on teardown with "..."``.
    """
    kind = node.get("type")
    if kind:
        return kind.rsplit(".", 1)[-1] if _DOTTED.fullmatch(kind) else kind
    message = node.get("message") or ""
    phase = _PHASE.fullmatch(message)
    if phase:
        message = phase.group(1)
    if message.startswith("assert "):
        return "AssertionError"
    head = message.split(":", 1)[0].strip()
    return head.rsplit(".", 1)[-1] if _DOTTED.fullmatch(head) else head
