# SPDX-License-Identifier: Apache-2.0
"""Replaying rules over the development controls and scoring the replay."""

import json
from fractions import Fraction
from pathlib import Path

import pytest

from omlx.worker_eval.replay import expand_case, replay_manifest, summarize

FIXTURES = Path(__file__).parent / "fixtures" / "worker"


def load(name):
    return json.loads((FIXTURES / name).read_text())


def test_development_controls_replay_matches_scorer_only_labels():
    summary = summarize(
        replay_manifest(load("manifest.json")),
        load("oracles.json")["classification"],
    )
    assert summary == {
        "arrivals": 15,
        "resolved": 9,
        "wrong": 0,
        "abstained": 6,
        "localWorkCeiling": Fraction(2, 5),
    }


def test_padding_is_inserted_at_the_declared_position_and_never_votes():
    manifest = load("manifest.json")
    cases = {case["group"]: case for case in manifest["classification"]}
    padding = manifest["padding"]
    unit, copies = padding["unit"], padding["copiesPerLongCase"]

    late = expand_case(cases["late-error"], padding)
    assert late[:copies] == [unit] * copies
    assert late[copies:] == cases["late-error"]["events"]

    early = expand_case(cases["early-error"], padding)
    assert early[:1] == cases["early-error"]["events"]
    assert early[1:] == [unit] * copies

    assert expand_case(cases["equality"], padding) == cases["equality"]["events"]
    results = replay_manifest(manifest)
    assert (results["late-error"], results["early-error"]) == ("assertion", "dependency")


def test_a_wrong_rule_is_counted_not_hidden():
    results = {"a": "timeout", "b": None, "c": "assertion"}
    truth = {"a": "assertion", "b": "other", "c": "assertion"}
    assert summarize(results, truth) == {
        "arrivals": 3,
        "resolved": 1,
        "wrong": 1,
        "abstained": 1,
        "localWorkCeiling": Fraction(1, 3),
    }


def test_label_coverage_mismatch_and_duplicate_groups_are_errors():
    with pytest.raises(ValueError, match="different groups"):
        summarize({"a": None}, {"b": "other"})
    manifest = load("manifest.json")
    manifest["classification"].append(manifest["classification"][0])
    with pytest.raises(ValueError, match="duplicate group"):
        replay_manifest(manifest)


def test_no_arrivals_has_no_ceiling():
    assert summarize({}, {})["localWorkCeiling"] is None
