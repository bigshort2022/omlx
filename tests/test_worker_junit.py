# SPDX-License-Identifier: Apache-2.0
"""JUnit runner output becomes rule events, one arrival per failed test."""

import pytest

from omlx.worker_eval.junit import arrivals_from_junit
from omlx.worker_triage import classify_by_rules

RULES = {
    "state": "failed",
    "exactMatches": {"AssertionError": "assertion", "TimeoutError": "timeout"},
}
RUN = """<testsuites><testsuite name="pytest" tests="4" failures="2" errors="1">
<testcase classname="tests.test_math" name="test_sum">
  <failure message="AssertionError: totals differ">trace</failure></testcase>
<testcase classname="tests.test_io" name="test_poll">
  <error type="builtins.TimeoutError" message="poll">trace</error></testcase>
<testcase classname="tests.test_rows" name="test_rows">
  <failure message="assert 3 == 2">trace</failure></testcase>
<testcase classname="tests.test_ok" name="test_ok"/>
</testsuite></testsuites>"""


def test_each_failed_case_becomes_one_arrival():
    arrivals = arrivals_from_junit(RUN)
    assert [a["test"] for a in arrivals] == [
        "tests.test_math::test_sum",
        "tests.test_io::test_poll",
        "tests.test_rows::test_rows",
    ]
    assert [a["events"][0][2] for a in arrivals] == [
        "AssertionError",
        "TimeoutError",
        "assert 3 == 2",
    ]


def test_arrivals_feed_the_frozen_rules():
    got = [
        classify_by_rules(a["events"], test=a["test"], rules=RULES)
        for a in arrivals_from_junit(RUN)
    ]
    assert got == ["assertion", "timeout", None]


def test_a_failure_and_a_teardown_error_on_one_test_stay_together():
    xml = (
        '<testsuite><testcase classname="t" name="x">'
        '<failure type="AssertionError"/><error type="TimeoutError"/>'
        "</testcase></testsuite>"
    )
    (arrival,) = arrivals_from_junit(xml)
    assert [event[2] for event in arrival["events"]] == ["AssertionError", "TimeoutError"]
    assert classify_by_rules(arrival["events"], test=arrival["test"], rules=RULES) is None


def test_passing_and_skipped_cases_are_not_arrivals():
    xml = (
        '<testsuite><testcase classname="t" name="a"/>'
        '<testcase classname="t" name="b"><skipped/></testcase></testsuite>'
    )
    assert arrivals_from_junit(xml) == []


def test_document_type_declarations_are_refused():
    with pytest.raises(ValueError, match="document type"):
        arrivals_from_junit('<!DOCTYPE x [<!ENTITY a "b">]><testsuite/>')


def test_a_nameless_case_is_refused_rather_than_merged():
    xml = (
        '<testsuite><testcase classname="t">'
        '<failure type="AssertionError"/></testcase></testsuite>'
    )
    with pytest.raises(ValueError, match="no name"):
        arrivals_from_junit(xml)
