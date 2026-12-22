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
import json
import sys
from pathlib import Path

from omlx.worker_eval.junit import arrivals_from_junit
from omlx.worker_eval.recovery import POPULATION_FIELDS, ratio, screen_control
from omlx.worker_eval.replay import replay_manifest, summarize
from omlx.worker_eval.splits import live_trial_blockers
from omlx.worker_triage import classify_by_rules


def _load(path: Path):
    return json.loads(path.read_text())


def _percent(share):
    return None if share is None else round(float(share * 100), 2)


def _observe(junit_paths, rules) -> dict:
    """Count unique failed tests and how many the rules leave unresolved."""
    unique: dict = {}
    seen = 0
    for path in junit_paths:
        for arrival in arrivals_from_junit(path.read_text()):
            seen += 1
            key = (arrival["test"], tuple(event[2] for event in arrival["events"]))
            unique.setdefault(key, arrival)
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


def _decide_population(population, floors, observed) -> tuple[str, list[str]]:
    if population.get("source") in (None, "synthetic"):
        return "inconclusive", ["synthetic_population"]
    missing = [name for name in POPULATION_FIELDS if population.get(name) is None]
    if missing:
        return "inconclusive", [f"unavailable:{name}" for name in missing]
    outcome = screen_control(population, floors)
    wrong = outcome["impossible"]
    if observed and (
        population["maxCredited"] * observed["arrivals"]
        > observed["abstained"] * population["answerRequired"]
    ):
        wrong = [*wrong, "maxCredited_above_ceiling"]
    if wrong:
        return "inconclusive", [f"impossible:{name}" for name in wrong]
    if outcome["unavailable"]:
        return "inconclusive", [f"unavailable:{name}" for name in outcome["unavailable"]]
    if outcome["misses"]:
        return "stop", [f"miss:{name}" for name in outcome["misses"]]
    return "candidate", []


def run_screen(fixtures: Path, junit_paths=(), population_path=None) -> dict:
    manifest = _load(fixtures / "manifest.json")
    truth = _load(fixtures / manifest["oracle"])["classification"]
    economics = _load(fixtures / "economics" / "screen.json")
    floors = economics["thresholdsPercent"]

    controls = summarize(replay_manifest(manifest), truth)
    invalid = ["rules_wrong_on_controls"] if controls["wrong"] else []
    for control in economics["controls"]:
        expected = {
            "optimisticB": control["expectedOptimisticB"],
            "impossible": [],
            "misses": control["misses"],
            "unavailable": [],
        }
        if screen_control(control, floors) != expected:
            invalid.append(f"control_mismatch:{control['id']}")
    controls["localWorkCeilingPercent"] = _percent(controls.pop("localWorkCeiling"))

    observed = _observe(junit_paths, manifest["rules"]) if junit_paths else None
    too_little = bool(observed and observed["arrivals"]) and (
        observed["abstained"] * 100 < floors["verifiedWork"] * observed["arrivals"]
    )
    if invalid:
        verdict, reasons = "invalid", invalid
    elif too_little:
        verdict, reasons = "stop", ["rules_leave_too_little"]
    elif population_path is not None:
        verdict, reasons = _decide_population(_load(population_path), floors, observed)
    elif observed is None:
        verdict, reasons = "inconclusive", ["no_observed_population"]
    elif not observed["arrivals"]:
        verdict, reasons = "inconclusive", ["no_failed_arrivals"]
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
