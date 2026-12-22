# SPDX-License-Identifier: Apache-2.0
"""Rules-only triage (arm D): resolve only on one recognized failure cause."""

from omlx.worker_triage import classify_by_rules

RULES = {
    "state": "failed",
    "exactMatches": {
        "AssertionError": "assertion",
        "TimeoutError": "timeout",
        "ModuleNotFoundError": "dependency",
    },
}


def classify(events, test):
    return classify_by_rules(events, test=test, rules=RULES)


def test_single_recognized_failure_resolves():
    assert classify([("sum", "failed", "AssertionError")], "sum") == "assertion"


def test_repeated_same_cause_resolves():
    events = [("sort", "failed", "AssertionError")] * 2
    assert classify(events, "sort") == "assertion"


def test_conflicting_causes_abstain():
    events = [
        ("fetch", "failed", "AssertionError"),
        ("fetch", "failed", "TimeoutError"),
    ]
    assert classify(events, "fetch") is None


def test_unrecognized_diagnostic_abstains_even_beside_a_known_one():
    events = [
        ("rows", "failed", "expected three rows"),
        ("rows", "failed", "AssertionError"),
    ]
    assert classify(events, "rows") is None
    assert classify(events[:1], "rows") is None


def test_other_tests_and_non_failed_states_do_not_vote():
    events = [
        ("slow", "passed", "TimeoutError"),
        ("parser", "stdout", "Report TimeoutError"),
        ("auth", "failed", "AssertionError"),
        ("count", "failed", "ModuleNotFoundError"),
    ]
    assert classify(events, "count") == "dependency"


def test_no_failed_event_for_the_test_abstains():
    assert classify([("other", "failed", "AssertionError")], "missing") is None
