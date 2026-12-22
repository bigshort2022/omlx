# SPDX-License-Identifier: Apache-2.0
"""Turn trusted JUnit output into rule events, one arrival per failed test."""

from __future__ import annotations

import re
from xml.etree import ElementTree

_PHASE = re.compile(r'failed on (?:setup|teardown) with "(.*)"', re.DOTALL)
_DOTTED = re.compile(r"[A-Za-z_][\w.]*")
_ROLLUP = re.compile(r"contains \d+ failed subtests?")


def arrivals_from_junit(xml_text: str) -> list[dict]:
    """Return one arrival per failed test, with that test's events.

    Cases that share a class name and a name are one test: pytest writes a
    failure and a teardown error as two sibling cases. The diagnostic is
    the exception type the runner reports. pytest's roll-up child for
    failed subtests repeats the others, so it does not vote beside them.
    Nothing is read from the failure body.
    """
    if "<!DOCTYPE" in xml_text or "<!ENTITY" in xml_text:
        raise ValueError("document type declarations are not accepted")
    root = ElementTree.fromstring(xml_text)
    if root.tag not in ("testsuite", "testsuites"):
        raise ValueError("not a JUnit report")
    by_test: dict[str, list] = {}
    for case in root.iter("testcase"):
        name = case.get("name")
        if not name:
            raise ValueError("a test case has no name")
        test = f"{case.get('classname', '')}::{name}"
        found = [node for node in case if node.tag in ("failure", "error")]
        voting = [
            node for node in found if not _ROLLUP.fullmatch(node.get("message") or "")
        ]
        for node in voting or found:
            event = (test, "failed", _diagnostic(node))
            by_test.setdefault(test, []).append(event)
    return [{"test": test, "events": events} for test, events in by_test.items()]


def _diagnostic(node) -> str:
    """The exception type named by ``type`` or, failing that, by ``message``.

    pytest writes no ``type``. Its message is ``Type: text``, a bare
    ``assert ...`` for a rewritten assertion, or either of those wrapped
    in ``failed on setup with "..."`` or ``failed on teardown with "..."``.
    """
    kind = node.get("type")
    if kind:
        return kind.rsplit(".", 1)[-1]
    message = node.get("message") or ""
    phase = _PHASE.fullmatch(message)
    if phase:
        message = phase.group(1)
    if message.startswith("assert "):
        return "AssertionError"
    head = message.split(":", 1)[0].strip()
    return head.rsplit(".", 1)[-1] if _DOTTED.fullmatch(head) else head
