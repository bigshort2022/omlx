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


def run(capsys, *argv):
    code = main([str(arg) for arg in argv])
    return code, json.loads(capsys.readouterr().out)


def junit(tmp_path, cases, name="run.xml"):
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
    cases = [(f"n{i}", KNOWN) for i in range(9)] + [("odd", ODD)]
    code, out = run(capsys, FIXTURES, "--junit", junit(tmp_path, cases))
    assert code == 0
    assert out["observed"] == {
        "arrivals": 10,
        "repeatsDropped": 0,
        "rulesResolvedUnverified": 9,
        "abstained": 1,
        "localWorkCeilingPercent": 10.0,
    }
    assert (out["verdict"], out["reasons"]) == ("stop", ["rules_leave_too_little"])


def test_a_stop_from_real_outcomes_overrides_a_favorable_population(capsys, tmp_path):
    cases = [(f"n{i}", KNOWN) for i in range(9)] + [("odd", ODD)]
    argv = ("--junit", junit(tmp_path, cases), "--population", population(tmp_path))
    assert run(capsys, FIXTURES, *argv)[1]["verdict"] == "stop"


def test_enough_residual_still_needs_a_measured_population(capsys, tmp_path):
    cases = [("known", KNOWN), ("a", ODD), ("b", ODD), ("c", ODD)]
    _, out = run(capsys, FIXTURES, "--junit", junit(tmp_path, cases))
    assert out["observed"]["localWorkCeilingPercent"] == 75.0
    assert (out["verdict"], out["reasons"]) == ("inconclusive", ["no_measured_population"])


def test_the_same_failure_in_two_runs_is_one_arrival(capsys, tmp_path):
    cases = [("known", KNOWN), ("a", ODD)]
    first = junit(tmp_path, cases, "first.xml")
    second = junit(tmp_path, cases, "second.xml")
    _, out = run(capsys, FIXTURES, "--junit", first, "--junit", second)
    assert (out["observed"]["arrivals"], out["observed"]["repeatsDropped"]) == (2, 2)


def test_a_run_without_failures_is_inconclusive(capsys, tmp_path):
    path = tmp_path / "green.xml"
    path.write_text('<testsuite><testcase classname="t" name="ok"/></testsuite>')
    _, out = run(capsys, FIXTURES, "--junit", path)
    assert (out["verdict"], out["reasons"]) == ("inconclusive", ["no_failed_arrivals"])


def test_a_measured_population_at_the_floors_is_a_candidate(capsys, tmp_path):
    _, out = run(capsys, FIXTURES, "--population", population(tmp_path))
    assert (out["verdict"], out["reasons"]) == ("candidate", [])
    _, out = run(capsys, FIXTURES, "--population", population(tmp_path, minOverhead=2_001))
    assert (out["verdict"], out["reasons"]) == ("stop", ["miss:total", "miss:incremental"])


def test_missing_or_zero_population_numbers_are_inconclusive(capsys, tmp_path):
    _, out = run(capsys, FIXTURES, "--population", population(tmp_path, E=None))
    assert (out["verdict"], out["reasons"]) == ("inconclusive", ["unavailable:E"])
    empty = population(tmp_path, answerRequired=0, maxCredited=0)
    _, out = run(capsys, FIXTURES, "--population", empty)
    assert (out["verdict"], out["reasons"]) == ("inconclusive", ["unavailable:verifiedWork"])


def test_a_synthetic_population_cannot_decide(capsys, tmp_path):
    _, out = run(capsys, FIXTURES, "--population", population(tmp_path, source="synthetic"))
    assert (out["verdict"], out["reasons"]) == ("inconclusive", ["synthetic_population"])


def test_impossible_population_numbers_cannot_decide(capsys, tmp_path):
    _, out = run(capsys, FIXTURES, "--population", population(tmp_path, maxAvoidable=100_000))
    assert (out["verdict"], out["reasons"]) == ("inconclusive", ["impossible:maxAvoidable"])


def test_credited_work_cannot_exceed_what_rules_leave(capsys, tmp_path):
    cases = [("known", KNOWN), ("a", ODD), ("b", ODD), ("c", ODD)]
    argv = (FIXTURES, "--junit", junit(tmp_path, cases), "--population")
    _, out = run(capsys, *argv, population(tmp_path, maxCredited=16))
    assert out["reasons"] == ["impossible:maxCredited_above_ceiling"]
    assert out["verdict"] == "inconclusive"
    _, out = run(capsys, *argv, population(tmp_path, maxCredited=15))
    assert (out["verdict"], out["reasons"]) == ("candidate", [])


def test_unreadable_input_is_invalid_without_a_traceback(capsys, tmp_path):
    code, out = run(capsys, FIXTURES, "--junit", tmp_path / "missing.xml")
    assert code == 1
    assert out == {"verdict": "invalid", "reasons": ["unreadable_input:FileNotFoundError"]}
    broken = tmp_path / "broken.xml"
    broken.write_text("<testsuite>")
    code, out = run(capsys, FIXTURES, "--junit", broken)
    assert (code, out["reasons"]) == (1, ["unreadable_input:ParseError"])
    endless = population(tmp_path, A=float("inf"))
    code, out = run(capsys, FIXTURES, "--population", endless)
    assert (code, out["verdict"]) == (1, "invalid")


def test_output_never_contains_runner_payload(capsys, tmp_path):
    cases = [("secret_case", 'message="token=hunter2: boom"')]
    assert main([str(FIXTURES), "--junit", str(junit(tmp_path, cases))]) == 0
    printed = capsys.readouterr().out
    assert "secret_case" not in printed
    assert "hunter2" not in printed


def test_a_broken_control_invalidates_the_screen(capsys, tmp_path):
    fixtures = tmp_path / "worker"
    shutil.copytree(FIXTURES, fixtures)
    screen = fixtures / "economics" / "screen.json"
    data = json.loads(screen.read_text())
    data["controls"][0]["expectedOptimisticB"] = 1
    screen.write_text(json.dumps(data))
    code, out = run(capsys, fixtures)
    assert code == 1
    assert (out["verdict"], out["reasons"]) == ("invalid", ["control_mismatch:rules-dominate"])


def test_a_wrong_rule_on_the_controls_invalidates_the_screen(capsys, tmp_path):
    fixtures = tmp_path / "worker"
    shutil.copytree(FIXTURES, fixtures)
    manifest = fixtures / "manifest.json"
    data = json.loads(manifest.read_text())
    data["rules"]["exactMatches"]["AssertionError"] = "timeout"
    manifest.write_text(json.dumps(data))
    code, out = run(capsys, fixtures)
    assert code == 1
    assert (out["verdict"], out["reasons"]) == ("invalid", ["rules_wrong_on_controls"])


def test_a_ceiling_exactly_at_the_floor_does_not_stop(capsys, tmp_path):
    cases = [("a", KNOWN), ("b", KNOWN), ("c", KNOWN), ("odd", ODD)]
    _, out = run(capsys, FIXTURES, "--junit", junit(tmp_path, cases))
    assert out["observed"]["localWorkCeilingPercent"] == 25.0
    assert (out["verdict"], out["reasons"]) == ("inconclusive", ["no_measured_population"])
