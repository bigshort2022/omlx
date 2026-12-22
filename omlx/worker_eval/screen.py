# SPDX-License-Identifier: Apache-2.0
"""Offline value screen: can local inference add enough after rules?

Usage: python -m omlx.worker_eval.screen FIXTURES [--junit RUN.xml ...]
       [--population FILE]

Prints one JSON object of counts and decisions. It never prints test
names, diagnostics or file contents, never contacts a model and never
authorizes work.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

from omlx.worker_eval.bounds import exact_upper
from omlx.worker_eval.junit import arrivals_from_junit, failure_key
from omlx.worker_eval.recovery import POPULATION_FIELDS, ratio, screen_control
from omlx.worker_eval.replay import replay_manifest, summarize
from omlx.worker_eval.splits import live_trial_blockers
from omlx.worker_triage import classify_by_rules

# Frozen here so that editing a fixture cannot move a rule, a floor or a control.
FROZEN_SHA256 = {
    "manifest.json": "973ec90c502019e89ff185b13260bc31f61ec691c42329828aba0067b3e78c69",
    "oracles.json": "39ccb62002a746ae023eaf0a800f76cacc1bd64ac9f75abf6c1fc5660cc9bc4e",
    "economics/screen.json": (
        "203f475a99151516e5fd04d025473d347d27505d1b0e10f53597c2cf58e263ab"
    ),
}
FLOORS = {"total": 20, "incremental": 10, "verifiedWork": 25}
CONTROL_REPLAY = {"arrivals": 15, "resolved": 9, "wrong": 0, "abstained": 6}
CONTROL_MISSES = {
    "rules-dominate": ["incremental"],
    "residual-too-small": ["verifiedWork"],
    "exact-floors": [],
    "expensive-review": ["total", "incremental"],
}
MEASURED_SOURCE = "approved-aggregate"
COUNT_FIELDS = ("answerRequired", "maxCredited")


def _load_fixtures(fixtures: Path) -> tuple[dict, bool]:
    """Read each frozen fixture once; hash and parse the same bytes."""
    loaded, changed = {}, False
    for name, digest in FROZEN_SHA256.items():
        raw = (fixtures / name).read_bytes()
        changed = changed or hashlib.sha256(raw).hexdigest() != digest
        loaded[name] = json.loads(raw)
    return loaded, changed


def _refuse_constant(name: str):
    raise ValueError(f"{name} is not a number")


def _unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("a field is repeated")
    return fields


def parse_population(raw: bytes) -> dict:
    """Read decimals exactly; refuse NaN, Infinity and repeated fields."""
    row = json.loads(
        raw,
        parse_float=Fraction,
        parse_constant=_refuse_constant,
        object_pairs_hook=_unique_fields,
    )
    if not isinstance(row, dict):
        raise ValueError("expected a population object")
    return row


def _percent(share):
    return None if share is None else round(float(share * 100), 2)


def _replay_controls(manifest, truth, economics) -> tuple[dict, list[str]]:
    """Replay the frozen controls; name every way they fail to reproduce."""
    controls = summarize(replay_manifest(manifest), truth)
    problems = []
    if controls["wrong"]:
        problems.append("rules_wrong_on_controls")
    if {key: controls[key] for key in CONTROL_REPLAY} != CONTROL_REPLAY:
        problems.append("control_replay_changed")
    if economics["thresholdsPercent"] != FLOORS:
        problems.append("floors_changed")
    recorded = {control.get("id"): control for control in economics["controls"]}
    if len(economics["controls"]) != len(CONTROL_MISSES) or set(recorded) != set(
        CONTROL_MISSES
    ):
        problems.append("control_set_changed")
    for name, missed in CONTROL_MISSES.items():
        control = recorded.get(name)
        if control is None:
            continue
        expected = {
            "optimisticB": control["expectedOptimisticB"],
            "impossible": [],
            "misses": missed,
            "unavailable": [],
        }
        if screen_control(control, FLOORS) != expected:
            problems.append(f"control_mismatch:{name}")
    return controls, problems


def _observe(junit_paths, rules) -> dict:
    """Count unique failed tests and how many the rules leave unresolved."""
    unique: dict = {}
    seen = 0
    for path in junit_paths:
        for arrival in arrivals_from_junit(path.read_text()):
            seen += 1
            unique.setdefault(failure_key(arrival), arrival)
    abstained = sum(
        classify_by_rules(item["events"], test=item["test"], rules=rules) is None
        for item in unique.values()
    )
    return {
        "arrivals": len(unique),
        "repeatsDropped": seen - len(unique),
        "rulesResolvedUnverified": len(unique) - abstained,
        "abstained": abstained,
        "localWorkCeilingPercent": _percent(ratio(abstained, len(unique))),
    }


def _field_problems(population) -> tuple[list[str], list[str]]:
    """Fields that are not plain numbers of the right kind, and unset fields."""
    wrong, unset = [], []
    for name in POPULATION_FIELDS:
        value = population.get(name)
        kind = int if name in COUNT_FIELDS else int | Fraction
        if value is None:
            unset.append(name)
        elif isinstance(value, bool) or not isinstance(value, kind):
            wrong.append(name)
    return wrong, unset


def _decide_population(population, observed) -> tuple[str, list[str]]:
    """Score a measured population; it passes only beside observed outcomes.

    A floor that the known numbers already miss stops the class even when
    other numbers are unset: no value of an unset number can rescue it.
    """
    if population.get("source") != MEASURED_SOURCE:
        return "inconclusive", ["unapproved_source"]
    window = population.get("window")
    if not isinstance(window, str) or not window.strip():
        return "inconclusive", ["unavailable:window"]
    wrong, unset = _field_problems(population)
    if wrong:
        return "inconclusive", [f"impossible:{name}" for name in wrong]
    outcome = screen_control(population, FLOORS)
    wrong = list(outcome["impossible"])
    credited, required = population.get("maxCredited"), population.get("answerRequired")
    if observed is not None and credited is not None:
        if credited > observed["abstained"]:
            wrong.append("maxCredited_above_abstentions")
        if required is not None and (
            credited * observed["arrivals"] > observed["abstained"] * required
        ):
            wrong.append("maxCredited_above_ceiling")
    if wrong:
        return "inconclusive", [f"impossible:{name}" for name in wrong]
    if outcome["misses"]:
        return "stop", [f"miss:{name}" for name in outcome["misses"]]
    unavailable = unset or outcome["unavailable"]
    if unavailable:
        return "inconclusive", [f"unavailable:{name}" for name in unavailable]
    if observed is None:
        return "inconclusive", ["no_observed_population"]
    return "candidate", []


def run_screen(fixtures: Path, junit_paths=(), population_path=None) -> dict:
    loaded, changed = _load_fixtures(fixtures)
    manifest = loaded["manifest.json"]
    truth = loaded["oracles.json"]["classification"]
    economics = loaded["economics/screen.json"]
    population = (
        None if population_path is None else parse_population(population_path.read_bytes())
    )

    controls, problems = _replay_controls(manifest, truth, economics)
    invalid = ["fixtures_changed"] * changed + problems
    controls["localWorkCeilingPercent"] = _percent(controls.pop("localWorkCeiling"))
    observed = _observe(junit_paths, manifest["rules"]) if junit_paths else None

    if invalid:
        verdict, reasons = "invalid", invalid
    elif observed is not None and not observed["arrivals"]:
        verdict, reasons = "inconclusive", ["no_failed_arrivals"]
    elif observed is not None and (
        observed["abstained"] * 100 < FLOORS["verifiedWork"] * observed["arrivals"]
    ):
        ceiling = exact_upper(observed["abstained"], observed["arrivals"])
        if ceiling * 100 < FLOORS["verifiedWork"]:
            verdict, reasons = "stop", ["rules_leave_too_little"]
        else:
            verdict, reasons = "inconclusive", ["too_few_failed_arrivals"]
    elif population is not None:
        verdict, reasons = _decide_population(population, observed)
    elif observed is None:
        verdict, reasons = "inconclusive", ["no_observed_population"]
    else:
        verdict, reasons = "inconclusive", ["no_measured_population"]
    return {
        "controls": controls,
        "observed": observed,
        "liveTrial": live_trial_blockers(economics["trialPolicy"]),
        "verdict": verdict,
        "reasons": reasons,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m omlx.worker_eval.screen",
        description="Offline value screen for local delegation. Prints counts only.",
    )
    parser.add_argument("fixtures", type=Path, help="tests/fixtures/worker")
    parser.add_argument("--junit", type=Path, action="append", default=[])
    parser.add_argument("--population", type=Path)
    args = parser.parse_args(argv)
    try:
        report = run_screen(args.fixtures, args.junit, args.population)
    except Exception as error:
        # A traceback could print payload carried in an exception message.
        reason = f"unreadable_input:{type(error).__name__}"
        report = {"verdict": "invalid", "reasons": [reason]}
    print(json.dumps(report, indent=2))
    return 1 if report["verdict"] == "invalid" else 0


if __name__ == "__main__":
    sys.exit(main())
