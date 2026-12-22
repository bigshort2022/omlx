# SPDX-License-Identifier: Apache-2.0
"""JUnit runner output becomes rule events, one arrival per failed test."""

from xml.sax.saxutils import quoteattr

import pytest

from omlx.worker_eval.junit import arrivals_from_junit
from omlx.worker_triage import classify_by_rules

RULES = {
    "state": "failed",
    "exactMatches": {"AssertionError": "assertion", "TimeoutError": "timeout"},
}
NAMES = (
    "test_bare_assert",
    "test_message_assert",
    "test_raised",
    "test_setup",
    "test_fail_then_teardown",
    "test_rows",
)
RUN = """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite name="pytest" tests="8" failures="5" errors="2">
<testcase classname="test_shapes" name="test_bare_assert">
  <failure message="assert 3 == 2">trace</failure></testcase>
<testcase classname="test_shapes" name="test_message_assert">
  <failure message="AssertionError: totals differ&#10;assert 3 == 2">trace</failure>
</testcase>
<testcase classname="test_shapes" name="test_raised">
  <failure message="TimeoutError: poll: gave up">trace</failure></testcase>
<testcase classname="test_shapes" name="test_setup">
  <error message="failed on setup with &quot;TimeoutError: setup timed out&quot;">
  trace</error></testcase>
<testcase classname="test_shapes" name="test_fail_then_teardown">
  <failure message="AssertionError: assert {'a': 1} == {'a': 2}">trace</failure>
</testcase>
<testcase classname="test_shapes" name="test_fail_then_teardown">
  <error message="failed on teardown with &quot;TimeoutError: late&quot;">
  trace</error></testcase>
<testcase classname="test_shapes" name="test_rows">
  <failure message="expected three rows, got two">trace</failure></testcase>
<testcase classname="test_shapes" name="test_ok"/>
</testsuite></testsuites>"""


def diagnostics(arrival):
    return [event[2] for event in arrival["events"]]


def diagnostic_of(message):
    xml = (
        '<testsuite><testcase classname="t" name="a">'
        f"<error message={quoteattr(message)}/></testcase></testsuite>"
    )
    (arrival,) = arrivals_from_junit(xml)
    return diagnostics(arrival)[0]


def test_each_failed_pytest_test_becomes_one_arrival():
    arrivals = arrivals_from_junit(RUN)
    assert [a["test"] for a in arrivals] == [f"test_shapes::{name}" for name in NAMES]
    assert [diagnostics(a) for a in arrivals] == [
        ["AssertionError"],
        ["AssertionError"],
        ["TimeoutError"],
        ["TimeoutError"],
        ["AssertionError", "TimeoutError"],
        ["expected three rows, got two"],
    ]


def test_arrivals_feed_the_frozen_rules():
    got = [
        classify_by_rules(a["events"], test=a["test"], rules=RULES)
        for a in arrivals_from_junit(RUN)
    ]
    assert got == ["assertion", "assertion", "timeout", "timeout", None, None]


def test_sibling_cases_with_one_name_are_one_test():
    xml = (
        '<testsuite><testcase classname="t" name="x">'
        '<failure message="assert 1 == 2"/></testcase>'
        '<testcase classname="t" name="x">'
        '<error message="failed on teardown with &quot;TimeoutError: late&quot;"/>'
        "</testcase></testsuite>"
    )
    (arrival,) = arrivals_from_junit(xml)
    assert diagnostics(arrival) == ["AssertionError", "TimeoutError"]
    assert classify_by_rules(arrival["events"], test=arrival["test"], rules=RULES) is None


def test_a_type_attribute_wins_and_module_prefixes_are_dropped():
    xml = (
        '<testsuite><testcase classname="t" name="a">'
        '<error type="builtins.TimeoutError" message="AssertionError: no"/></testcase>'
        '<testcase classname="t" name="b">'
        '<failure message="pkg.errors.TimeoutError: slow"/></testcase></testsuite>'
    )
    assert [diagnostics(a) for a in arrivals_from_junit(xml)] == [
        ["TimeoutError"],
        ["TimeoutError"],
    ]


def test_setup_and_teardown_wrappers_name_the_exception():
    assert diagnostic_of('failed on setup with "TimeoutError"') == "TimeoutError"
    assert diagnostic_of('failed on teardown with "TimeoutError"') == "TimeoutError"
    assert diagnostic_of('failed on setup with "AssertionError: a\nb"') == "AssertionError"
    assert diagnostic_of('failed on teardown with "assert 1 == 2"') == "AssertionError"


def test_free_text_is_kept_whole_and_a_wrapper_must_be_the_whole_message():
    assert diagnostic_of("got 1.5 rows: expected 2") == "got 1.5 rows"
    assert diagnostic_of("collection failure") == "collection failure"
    assert diagnostic_of('ValueError: failed on setup with "TimeoutError"') == "ValueError"


def test_every_failure_child_of_one_case_votes():
    xml = (
        '<testsuite><testcase classname="t" name="subtests">'
        '<failure message="AssertionError: 0 != 1"/>'
        '<failure message="TimeoutError: slow"/></testcase></testsuite>'
    )
    (arrival,) = arrivals_from_junit(xml)
    assert diagnostics(arrival) == ["AssertionError", "TimeoutError"]


def test_the_subtests_roll_up_line_does_not_vote():
    xml = (
        '<testsuite><testcase classname="t" name="subtests">'
        '<failure message="assert 0 == 1"/><failure message="assert 2 == 1"/>'
        '<failure message="contains 2 failed subtests"/></testcase></testsuite>'
    )
    (arrival,) = arrivals_from_junit(xml)
    assert diagnostics(arrival) == ["AssertionError", "AssertionError"]
    assert classify_by_rules(arrival["events"], test=arrival["test"], rules=RULES) == (
        "assertion"
    )
    one_subtest = (
        '<testsuite><testcase classname="t" name="subtests">'
        '<failure message="TimeoutError: slow"/>'
        '<failure message="contains 1 failed subtest"/></testcase></testsuite>'
    )
    (arrival,) = arrivals_from_junit(one_subtest)
    assert diagnostics(arrival) == ["TimeoutError"]
    assert diagnostic_of("contains 1 failed subtest") == "contains 1 failed subtest"


def test_an_explicit_error_is_not_a_subtest_summary():
    xml = (
        '<testsuite><testcase name="x"><failure message="assert 1 == 2"/>'
        '<error type="TimeoutError" message="contains 1 failed subtest"/>'
        "</testcase></testsuite>"
    )
    (arrival,) = arrivals_from_junit(xml)
    assert diagnostics(arrival) == ["AssertionError", "TimeoutError"]


def test_the_same_name_in_two_classes_is_two_tests():
    xml = (
        '<testsuite><testcase classname="tests.a" name="test_init">'
        '<failure message="assert 1 == 2"/></testcase>'
        '<testcase classname="tests.b" name="test_init">'
        '<failure message="TimeoutError: slow"/></testcase></testsuite>'
    )
    assert [a["test"] for a in arrivals_from_junit(xml)] == [
        "tests.a::test_init",
        "tests.b::test_init",
    ]


def test_the_same_test_in_two_suites_is_two_runs():
    xml = (
        '<testsuites><testsuite name="first"><testcase classname="t" name="x">'
        '<failure message="assert 1 == 2"/></testcase></testsuite>'
        '<testsuite name="second"><testcase classname="t" name="x">'
        '<failure message="TimeoutError: slow"/></testcase></testsuite></testsuites>'
    )
    first, second = arrivals_from_junit(xml)
    assert first["test"] == second["test"] == "t::x"
    assert (diagnostics(first), diagnostics(second)) == (
        ["AssertionError"],
        ["TimeoutError"],
    )


def test_a_suite_inside_a_suite_is_read():
    xml = (
        '<testsuite name="outer"><testsuite name="inner">'
        '<testcase classname="t" name="x"><failure message="assert 1 == 2"/>'
        "</testcase></testsuite></testsuite>"
    )
    assert [a["test"] for a in arrivals_from_junit(xml)] == ["t::x"]


def test_a_case_outside_a_suite_is_not_a_test():
    forged = '<testcase classname="t" name="forged"><failure message="exit 9"/></testcase>'
    xml = (
        '<testsuite><testcase classname="t" name="real">'
        f'<failure message="assert 1 == 2">{forged}</failure>'
        f"<system-out>{forged}</system-out></testcase></testsuite>"
    )
    assert [a["test"] for a in arrivals_from_junit(xml)] == ["t::real"]


def test_other_xml_documents_are_refused():
    for text in (
        "<coverage/>",
        '<testsuite xmlns="urn:x"/>',
        '<testsuites><testsuite xmlns="urn:x"><testcase name="x">'
        "<failure/></testcase></testsuite></testsuites>",
    ):
        with pytest.raises(ValueError, match="not a JUnit report"):
            arrivals_from_junit(text)


def test_passing_and_skipped_cases_are_not_arrivals():
    xml = (
        '<testsuite><testcase classname="t" name="a"/>'
        '<testcase classname="t" name="b"><skipped/></testcase></testsuite>'
    )
    assert arrivals_from_junit(xml) == []


def test_document_type_declarations_are_refused():
    for text in ("<!DOCTYPE x><testsuite/>", '<!ENTITY a "b"><testsuite/>'):
        with pytest.raises(ValueError, match="document type"):
            arrivals_from_junit(text)


def test_a_nameless_case_is_refused_rather_than_merged():
    xml = (
        '<testsuite><testcase classname="t">'
        '<failure type="AssertionError"/></testcase></testsuite>'
    )
    with pytest.raises(ValueError, match="no name"):
        arrivals_from_junit(xml)


def test_a_failure_without_type_or_message_abstains():
    xml = '<testsuite><testcase classname="t" name="a"><failure/></testcase></testsuite>'
    (arrival,) = arrivals_from_junit(xml)
    assert diagnostics(arrival) == [""]
    assert classify_by_rules(arrival["events"], test=arrival["test"], rules=RULES) is None
