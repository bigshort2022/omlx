# SPDX-License-Identifier: Apache-2.0
"""Replay arm D over labeled arrivals and bound what inference can add."""

from __future__ import annotations

from collections.abc import Mapping
from fractions import Fraction

from omlx.worker_triage import classify_by_rules


def expand_case(case: Mapping, padding: Mapping) -> list:
    """Return a case's events with its unrelated padding inserted."""
    events = list(case["events"])
    if "padAt" in case:
        at = case["padAt"]
        events[at:at] = [padding["unit"]] * padding["copiesPerLongCase"]
    return events


def replay_manifest(manifest: Mapping) -> dict[str, str | None]:
    """Classify every manifest case with the frozen rules only."""
    results: dict[str, str | None] = {}
    for case in manifest["classification"]:
        if case["group"] in results:
            raise ValueError(f"duplicate group: {case['group']}")
        events = expand_case(case, manifest.get("padding", {}))
        results[case["group"]] = classify_by_rules(
            events, test=case["test"], rules=manifest["rules"]
        )
    return results


def summarize(results: Mapping[str, str | None], truth: Mapping[str, str]) -> dict:
    """Score a rules replay against scorer-only labels.

    ``resolved`` counts only resolutions that match their label; ``wrong``
    counts the rest. ``localWorkCeiling`` is the largest share of
    answer-required arrivals that local inference could ever be credited
    with. Rule resolutions earn no model credit, so only abstentions
    remain.
    """
    if results.keys() != truth.keys():
        raise ValueError("replay and labels cover different groups")
    arrivals = len(results)
    abstained = sum(value is None for value in results.values())
    wrong = sum(
        value is not None and value != truth[group]
        for group, value in results.items()
    )
    return {
        "arrivals": arrivals,
        "resolved": arrivals - abstained - wrong,
        "wrong": wrong,
        "abstained": abstained,
        "localWorkCeiling": Fraction(abstained, arrivals) if arrivals else None,
    }
