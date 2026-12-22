# SPDX-License-Identifier: Apache-2.0
"""The WP1 screen command: verdicts, reasons and what it never prints."""

import json
import shutil
from pathlib import Path

from omlx.worker_eval.screen import main

FIXTURES = Path(__file__).parent / "fixtures" / "worker"
KNOWN = 'type="AssertionError"'
ODD = 'message="exit 9"'
POPULATION = {
    "source": "approved-aggregate",
    "window": "2026-12",
    "A": 90_000,
    "E": 80_000,
    "maxAvoidable": 10_000,
    "minOverhead": 2_000,
    "answerRequired": 20,
    "maxCredited": 5,
}
OVER_BUDGET = ("stop", ["miss:total", "miss:incremental"])


def run(capsys, *argv):
    code = main([str(arg) for arg in argv])
    return code, json.loads(capsys.readouterr().out)


def decided(capsys, *argv):
    out = run(capsys, *argv)[1]
    return out["verdict"], out["reasons"]


def junit(tmp_path, resolved, unresolved, name="run.xml"):
    cases = [(f"known{i}", KNOWN) for i in range(resolved)]
    cases += [(f"odd{i}", ODD) for i in range(unresolved)]
    body = "".join(
        f'<testcase classname="t" name="{case}"><failure {attr}/></testcase>'
        for case, attr in cases
    )
    path = tmp_path / name
    path.write_text(f"<testsuite>{body}</testsuite>")
    return path


def population(tmp_path, **changes):
    path = tmp_path / "population.json"
    path.write_text(json.dumps(POPULATION | changes))
    return path


def edited_fixtures(tmp_path, name, change):
    fixtures = tmp_path / f"worker-{len(list(tmp_path.iterdir()))}"
    shutil.copytree(FIXTURES, fixtures)
    target = fixtures / name
    data = json.loads(target.read_text())
    change(data)
    target.write_text(json.dumps(data))
    return fixtures


def test_synthetic_controls_alone_are_inconclusive(capsys):
    code, out = run(capsys, FIXTURES)
    assert code == 0
    assert out == {
        "controls": {
            "arrivals": 15,
            "resolved": 9,
            "wrong": 0,
            "abstained": 6,
            "localWorkCeilingPercent": 40.0,
        },
        "observed": None,
        "liveTrial": ["not_authorized", "no_expiry"],
        "verdict": "inconclusive",
        "reasons": ["no_observed_population"],
    }


def test_rules_that_resolve_almost_everything_stop_the_class(capsys, tmp_path):
    code, out = run(capsys, FIXTURES, "--junit", junit(tmp_path, 17, 1))
    assert code == 0
    assert out["observed"] == {
        "arrivals": 18,
        "repeatsDropped": 0,
        "rulesResolvedUnverified": 17,
        "abstained": 1,
        "localWorkCeilingPercent": 5.56,
    }
    assert (out["verdict"], out["reasons"]) == ("stop", ["rules_leave_too_little"])


def test_too_few_failures_cannot_stop_the_class(capsys, tmp_path):
    too_few = ("inconclusive", ["too_few_failed_arrivals"])
    for resolved, unresolved in ((1, 0), (10, 0), (16, 1)):
        argv = ("--junit", junit(tmp_path, resolved, unresolved))
        assert decided(capsys, FIXTURES, *argv) == too_few, (resolved, unresolved)
        favorable = (*argv, "--population", population(tmp_path))
        assert decided(capsys, FIXTURES, *favorable) == too_few, (resolved, unresolved)
    enough = ("--junit", junit(tmp_path, 11, 0))
    assert decided(capsys, FIXTURES, *enough) == ("stop", ["rules_leave_too_little"])


def test_a_stop_from_real_outcomes_overrides_a_favorable_population(capsys, tmp_path):
    argv = ("--junit", junit(tmp_path, 17, 1), "--population", population(tmp_path))
    assert decided(capsys, FIXTURES, *argv) == ("stop", ["rules_leave_too_little"])


def test_a_ceiling_exactly_at_the_floor_does_not_stop(capsys, tmp_path):
    _, out = run(capsys, FIXTURES, "--junit", junit(tmp_path, 3, 1))
    assert out["observed"]["localWorkCeilingPercent"] == 25.0
    assert (out["verdict"], out["reasons"]) == ("inconclusive", ["no_measured_population"])


def test_the_same_failure_in_two_runs_is_one_arrival(capsys, tmp_path):
    first = junit(tmp_path, 1, 1, "first.xml")
    second = junit(tmp_path, 1, 1, "second.xml")
    _, out = run(capsys, FIXTURES, "--junit", first, "--junit", second)
    assert (out["observed"]["arrivals"], out["observed"]["repeatsDropped"]) == (2, 2)


def test_reordered_failure_children_are_the_same_failure(capsys, tmp_path):
    def report(name, first, second):
        path = tmp_path / name
        path.write_text(
            '<testsuite><testcase classname="t" name="x">'
            f'<failure message="{first}"/><failure message="{second}"/>'
            "</testcase></testsuite>"
        )
        return path

    one = report("one.xml", "AssertionError: a", "TimeoutError: b")
    two = report("two.xml", "TimeoutError: b", "AssertionError: a")
    _, out = run(capsys, FIXTURES, "--junit", one, "--junit", two)
    assert (out["observed"]["arrivals"], out["observed"]["repeatsDropped"]) == (1, 1)


def test_two_suites_in_one_report_count_like_two_reports(capsys, tmp_path):
    def report(name, *kinds):
        suites = "".join(
            f'<testsuite><testcase classname="t" name="x"><failure type="{kind}"/>'
            "</testcase></testsuite>"
            for kind in kinds
        )
        path = tmp_path / name
        path.write_text(f"<testsuites>{suites}</testsuites>")
        return path

    merged = report("merged.xml", "AssertionError", "TimeoutError")
    parts = (report("a.xml", "AssertionError"), report("b.xml", "TimeoutError"))
    _, one = run(capsys, FIXTURES, "--junit", merged)
    _, two = run(capsys, FIXTURES, "--junit", parts[0], "--junit", parts[1])
    assert one["observed"] == two["observed"]
    assert (one["observed"]["arrivals"], one["observed"]["abstained"]) == (2, 0)
    assert (one["verdict"], one["reasons"]) == (two["verdict"], two["reasons"])


def test_a_run_without_failures_is_inconclusive_even_with_a_population(capsys, tmp_path):
    green = tmp_path / "green.xml"
    green.write_text('<testsuite><testcase classname="t" name="ok"/></testsuite>')
    expected = ("inconclusive", ["no_failed_arrivals"])
    assert decided(capsys, FIXTURES, "--junit", green) == expected
    argv = ("--junit", green, "--population", population(tmp_path))
    assert decided(capsys, FIXTURES, *argv) == expected


def test_a_candidate_needs_observed_outcomes_and_a_measured_population(capsys, tmp_path):
    argv = (FIXTURES, "--junit", junit(tmp_path, 5, 5), "--population")
    assert decided(capsys, *argv, population(tmp_path)) == ("candidate", [])
    assert decided(capsys, *argv, population(tmp_path, minOverhead=2_001)) == OVER_BUDGET


def test_a_population_alone_can_stop_but_cannot_pass(capsys, tmp_path):
    alone = (FIXTURES, "--population")
    unobserved = ("inconclusive", ["no_observed_population"])
    assert decided(capsys, *alone, population(tmp_path)) == unobserved
    assert decided(capsys, *alone, population(tmp_path, minOverhead=2_001)) == OVER_BUDGET


def test_missing_or_zero_population_numbers_are_inconclusive(capsys, tmp_path):
    alone = (FIXTURES, "--population")
    missing = decided(capsys, *alone, population(tmp_path, E=None))
    assert missing == ("inconclusive", ["unavailable:E"])
    empty = population(tmp_path, answerRequired=0, maxCredited=0)
    assert decided(capsys, *alone, empty) == ("inconclusive", ["unavailable:verifiedWork"])


def test_a_proven_floor_miss_stops_even_when_other_numbers_are_unset(capsys, tmp_path):
    alone = (FIXTURES, "--population")
    few = population(tmp_path, maxCredited=4, maxAvoidable=None)
    assert decided(capsys, *alone, few) == ("stop", ["miss:verifiedWork"])
    costly = population(tmp_path, minOverhead=2_001, A=None)
    assert decided(capsys, *alone, costly) == ("stop", ["miss:incremental"])
    untrue = population(tmp_path, maxCredited=4, A=-1)
    assert decided(capsys, *alone, untrue) == ("inconclusive", ["impossible:A"])
    observed = (FIXTURES, "--junit", junit(tmp_path, 5, 5), "--population")
    uncounted = population(tmp_path, maxCredited=None)
    got = decided(capsys, *observed, uncounted)
    assert got == ("inconclusive", ["unavailable:maxCredited"])


def test_numbers_that_cannot_be_true_cannot_decide(capsys, tmp_path):
    for changes, reason in (
        ({"maxAvoidable": 100_000}, "impossible:maxAvoidable"),
        ({"answerRequired": 1, "maxCredited": 0.25}, "impossible:maxCredited"),
        ({"A": True}, "impossible:A"),
        ({"E": "80000"}, "impossible:E"),
    ):
        got = decided(capsys, FIXTURES, "--population", population(tmp_path, **changes))
        assert got == ("inconclusive", [reason]), changes


def test_population_decimals_are_read_exactly(capsys, tmp_path):
    text = json.dumps(POPULATION).replace(
        '"maxAvoidable": 10000', '"maxAvoidable": 80000.000000000001'
    )
    assert "80000.000000000001" in text
    path = tmp_path / "population.json"
    path.write_text(text)
    got = decided(capsys, FIXTURES, "--population", path)
    assert got == ("inconclusive", ["impossible:maxAvoidable"])


def test_a_population_with_a_repeated_field_is_unreadable(capsys, tmp_path):
    path = tmp_path / "population.json"
    path.write_text(json.dumps(POPULATION)[:-1] + ', "minOverhead": 2001}')
    argv = ("--junit", junit(tmp_path, 5, 5), "--population", path)
    code, out = run(capsys, FIXTURES, *argv)
    assert code == 1
    assert out == {"verdict": "invalid", "reasons": ["unreadable_input:ValueError"]}


def test_only_the_approved_measured_source_can_decide(capsys, tmp_path):
    for source in ("synthetic", None, "", False, " approved-aggregate "):
        path = population(tmp_path, source=source)
        got = decided(capsys, FIXTURES, "--population", path)
        assert got == ("inconclusive", ["unapproved_source"]), source


def test_observed_outcomes_cannot_rescue_an_unidentified_window(capsys, tmp_path):
    argv = (FIXTURES, "--junit", junit(tmp_path, 5, 5), "--population")
    assert decided(capsys, *argv, population(tmp_path, window=" ")) == (
        "inconclusive",
        ["unavailable:window"],
    )


def test_credited_work_cannot_exceed_the_observed_abstentions(capsys, tmp_path):
    argv = (FIXTURES, "--junit", junit(tmp_path, 1, 3), "--population")
    got = decided(capsys, *argv, population(tmp_path))
    assert got == ("inconclusive", ["impossible:maxCredited_above_abstentions"])


def test_credited_share_cannot_exceed_the_observed_ceiling(capsys, tmp_path):
    argv = (FIXTURES, "--junit", junit(tmp_path, 30, 10), "--population")
    got = decided(capsys, *argv, population(tmp_path, maxCredited=6))
    assert got == ("inconclusive", ["impossible:maxCredited_above_ceiling"])
    assert decided(capsys, *argv, population(tmp_path)) == ("candidate", [])


def test_unreadable_input_is_invalid_without_a_traceback(capsys, tmp_path):
    code, out = run(capsys, FIXTURES, "--junit", tmp_path / "missing.xml")
    assert code == 1
    assert out == {"verdict": "invalid", "reasons": ["unreadable_input:FileNotFoundError"]}
    broken = tmp_path / "broken.xml"
    broken.write_text("<testsuite>")
    code, out = run(capsys, FIXTURES, "--junit", broken)
    assert (code, out["reasons"]) == (1, ["unreadable_input:ParseError"])
    endless = population(tmp_path, A=float("inf"))
    assert run(capsys, FIXTURES, "--population", endless)[1]["verdict"] == "invalid"


def test_an_unreadable_population_is_invalid_even_when_rules_would_stop(capsys, tmp_path):
    bad = tmp_path / "population.json"
    bad.write_text("{")
    argv = ("--junit", junit(tmp_path, 17, 1), "--population", bad)
    code, out = run(capsys, FIXTURES, *argv)
    assert (code, out["verdict"]) == (1, "invalid")


def test_output_never_contains_runner_payload(capsys, tmp_path):
    path = tmp_path / "run.xml"
    path.write_text(
        '<testsuite><testcase classname="t" name="secret_case">'
        '<failure message="token=hunter2: boom"/></testcase></testsuite>'
    )
    assert main([str(FIXTURES), "--junit", str(path)]) == 0
    nameless = tmp_path / "nameless.xml"
    nameless.write_text(
        '<testsuite><testcase classname="secret_case">'
        '<failure message="token=hunter2: boom"/></testcase></testsuite>'
    )
    assert main([str(FIXTURES), "--junit", str(nameless)]) == 1
    captured = capsys.readouterr()
    for printed in (captured.out, captured.err):
        assert "secret_case" not in printed
        assert "hunter2" not in printed


def test_each_fixture_is_read_once_so_hashed_and_parsed_bytes_match(capsys, monkeypatch):
    reads = []
    for method in ("read_bytes", "read_text"):
        original = getattr(Path, method)

        def counted(self, *args, _original=original, **kwargs):
            reads.append(self.name)
            return _original(self, *args, **kwargs)

        monkeypatch.setattr(Path, method, counted)
    assert run(capsys, FIXTURES)[0] == 0
    assert sorted(reads) == ["manifest.json", "oracles.json", "screen.json"]


def test_altered_controls_or_floors_invalidate_the_screen(capsys, tmp_path):
    def wrong_expectation(data):
        data["controls"][0]["expectedOptimisticB"] = 1

    def wrong_rule(data):
        data["rules"]["exactMatches"]["AssertionError"] = "timeout"

    def no_rules(data):
        data["rules"]["exactMatches"] = {}

    def no_controls(data):
        data["controls"] = []

    def lower_floor(data):
        data["thresholdsPercent"]["incremental"] = 2

    def renamed_control(data):
        data["controls"][0]["id"] = "secret_text"

    def other_rules_with_the_same_totals(data):
        matches = data["rules"]["exactMatches"]
        del matches["TimeoutError"]
        matches["expected three rows, got two"] = "assertion"
        matches["wait exceeded five seconds"] = "timeout"

    def reformatted(data):
        pass

    economics, manifest = "economics/screen.json", "manifest.json"
    for name, change, further in (
        (economics, wrong_expectation, ["control_mismatch:rules-dominate"]),
        (manifest, wrong_rule, ["rules_wrong_on_controls", "control_replay_changed"]),
        (manifest, no_rules, ["control_replay_changed"]),
        (economics, no_controls, ["control_set_changed"]),
        (economics, lower_floor, ["floors_changed"]),
        (economics, renamed_control, ["control_set_changed"]),
        (manifest, other_rules_with_the_same_totals, []),
        ("oracles.json", reformatted, []),
    ):
        code, out = run(capsys, edited_fixtures(tmp_path, name, change))
        expected = (1, "invalid", ["fixtures_changed", *further])
        assert (code, out["verdict"], out["reasons"]) == expected, change.__name__
