# SPDX-License-Identifier: Apache-2.0
"""Turn trusted JUnit runner output into rule events, one arrival per failure."""

from __future__ import annotations

from xml.etree import ElementTree


def arrivals_from_junit(xml_text: str) -> list[dict]:
    """Return one arrival per failed test case, with that test's events.

    The diagnostic is the runner's ``type`` attribute when present,
    otherwise the text of ``message`` before its first colon. Nothing is
    read from the failure body.
    """
    if "<!DOCTYPE" in xml_text or "<!ENTITY" in xml_text:
        raise ValueError("document type declarations are not accepted")
    by_test: dict[str, list] = {}
    for case in ElementTree.fromstring(xml_text).iter("testcase"):
        name = case.get("name")
        if not name:
            raise ValueError("a test case has no name")
        test = f"{case.get('classname', '')}::{name}"
        for node in case:
            if node.tag in ("failure", "error"):
                event = (test, "failed", _diagnostic(node))
                by_test.setdefault(test, []).append(event)
    return [{"test": test, "events": events} for test, events in by_test.items()]


def _diagnostic(node) -> str:
    kind = node.get("type")
    if kind:
        return kind.rsplit(".", 1)[-1]
    return (node.get("message") or "").split(":", 1)[0].strip()
