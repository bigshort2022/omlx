# SPDX-License-Identifier: Apache-2.0
"""The synthetic delegation fixtures agree with each other and with the design."""

import copy
import json
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"
WIRE = json.loads((FIXTURES / "worker_v1.json").read_text())
MANIFEST = json.loads((FIXTURES / "worker/manifest.json").read_text())
ORACLES = json.loads((FIXTURES / "worker/oracles.json").read_text())
TRIAGE = json.loads((FIXTURES / "worker/contracts/triage.json").read_text())
RECORD = json.loads((FIXTURES / "worker/contracts/qualification.json").read_text())
SCREEN = json.loads((FIXTURES / "worker/economics/screen.json").read_text())
CASE_KEYS = {"group", "stratum", "test", "events", "padAt"}


def wire_violations(corpus):
    problems = []
    scenario = corpus["scenario"]
    scope = scenario["dispatchScope"]
    cutoff = (
        scenario["finalDeadline"]
        - scenario["verificationReserve"]
        - scenario["deliveryReserve"]
    )
    if scope["startBefore"] != cutoff:
        problems.append("start_cutoff")
    ids = [case["id"] for case in corpus["cases"]]
    if len(ids) != len(set(ids)):
        problems.append("duplicate_id")
    for case in corpus["cases"]:
        axi, starts = case["axi"], case["effects"]["inferenceStarts"]
        execution, error, data = axi["context"]["execution"], axi["error"], axi["data"]
        ok = axi["status"] == "ok"
        usage = data["usage"] if data else None
        checks = {
            "success_shape": ok == (case["exit"] == 0) == (data is not None) == (error is None),
            "success_started": not ok or (execution == "started" and starts == 1),
            "refusal_never_started": execution != "not_started" or starts == 0,
            "known_start_counted": execution != "started" or starts == 1,
            "retry_only_before_start": not (error and error["retryable"])
            or (execution == "not_started" and error["code"] == "RATE_LIMITED"),
            "unknown_is_closed": execution != "unknown"
            or (error["code"] == "OUTCOME_UNKNOWN" and not error["retryable"]),
            "one_post_one_start": case["effects"]["upstreamPosts"] <= 1 and starts in (0, 1),
            "no_next_steps": axi["nextSteps"] == [] and bool(axi["noNextStepsReason"]),
            "usage_adds_up": usage is None
            or (
                usage["promptTokens"] == scenario["promptTokens"]
                and usage["completionTokens"] <= scope["maxTokens"]
                and usage["totalTokens"]
                == usage["promptTokens"] + usage["completionTokens"]
            ),
        }
        problems += [f"{case['id']}:{name}" for name, holds in checks.items() if not holds]
    hidden = {
        case["effects"]["inferenceStarts"]
        for case in corpus["cases"]
        if case["axi"]["context"]["execution"] == "unknown"
    }
    if hidden != {0, 1}:
        problems.append("unknown_must_hide_both_start_counts")
    return problems


def test_the_wire_corpus_is_internally_consistent():
    assert wire_violations(WIRE) == []


def test_the_check_detects_a_retryable_unknown_and_a_started_refusal():
    broken = copy.deepcopy(WIRE)
    by_id = {case["id"]: case for case in broken["cases"]}
    by_id["bare-503-after-dispatch"]["axi"]["error"]["retryable"] = True
    by_id["provider-before-start"]["effects"]["inferenceStarts"] = 1
    assert wire_violations(broken) == [
        "bare-503-after-dispatch:retry_only_before_start",
        "bare-503-after-dispatch:unknown_is_closed",
        "provider-before-start:refusal_never_started",
    ]


def test_the_check_detects_a_moved_start_cutoff():
    broken = copy.deepcopy(WIRE)
    broken["scenario"]["dispatchScope"]["startBefore"] += 1
    assert wire_violations(broken) == ["start_cutoff"]


def test_labels_cover_exactly_the_manifest_groups_and_stay_out_of_it():
    groups = [case["group"] for case in MANIFEST["classification"]]
    assert len(groups) == len(set(groups)) == 15
    assert set(groups) == set(ORACLES["classification"])
    assert {c["group"] for c in MANIFEST["challenges"]} == set(ORACLES["challenges"])
    assert all(set(case) <= CASE_KEYS for case in MANIFEST["classification"])
    assert MANIFEST["qualificationEvidence"] is False
    assert MANIFEST["permissions"] == "offline-only"


def test_the_rules_declare_what_the_classifier_assumes():
    rules = MANIFEST["rules"]
    assert rules["fieldOrder"] == ["test", "state", "diagnostic"]
    assert rules["requireSingleKnownCategory"] is True
    assert set(MANIFEST["padding"]) == {"unit", "copiesPerLongCase"}
    for case in MANIFEST["classification"]:
        assert 0 <= case.get("padAt", 0) <= len(case["events"]), case["group"]
        voters = [
            event
            for event in case["events"]
            if event[0] == case["test"] and event[1] == rules["state"]
        ]
        assert voters, case["group"]


def test_the_screen_pins_the_design_floors_and_sample_sizes():
    policy = SCREEN["trialPolicy"]
    assert SCREEN["thresholdsPercent"] == {
        "total": 20,
        "incremental": 10,
        "verifiedWork": 25,
    }
    assert policy["minZeroHarmGroupsPerComparison"] == 149
    assert policy["minZeroEscapeIncorrectProposals"] == 299
    assert policy["confirmationRepeats"] == 1
    assert (policy["developmentTasks"], policy["minHeldOutTasks"]) == (30, 10)


def test_contract_record_and_wire_scenario_describe_one_configuration():
    contract = TRIAGE["contract"]
    profile = TRIAGE["bindings"][contract["executionProfile"]]
    scope = WIRE["scenario"]["dispatchScope"]
    for key in ("taskClass", "taskVersion", "verificationPolicy"):
        assert RECORD[key] == contract[key]
    assert RECORD["profile"] == contract["executionProfile"]
    assert RECORD["limits"] == {
        "maxAttempts": contract["maxAttempts"],
        "maxGeneratedTokens": contract["maxGeneratedTokens"],
        "deadlineMs": contract["deadlineMs"],
        "automaticRetry": False,
    }
    assert scope["maxTokens"] == contract["maxGeneratedTokens"]
    assert WIRE["scenario"]["finalDeadline"] == contract["deadlineMs"]
    assert scope["variant"] == RECORD["runtime"]["variant"] == profile["variant"]
    assert RECORD["runtime"]["template"] == profile["template"]
    assert TRIAGE["rejectedEffects"] == {"dispatches": 0, "inferenceStarts": 0}


def test_the_fixtures_describe_the_three_process_path():
    assert "maxUses" not in WIRE["scenario"]["dispatchScope"]
    assert "grantScope" not in WIRE["scenario"]
    assert set(RECORD["serviceIdentities"]) == {
        "operator",
        "parent",
        "client",
        "supervisor",
        "server",
        "serviceAccount",
    }
    assert "signedIdentities" not in RECORD
    assert RECORD["runtime"]["engine"] == "VLMBatchedEngine"
    assert RECORD["compatibility"]["R5"]["interfaces"] == [
        "server",
        "worker_dispatch",
        "worker_supervisor",
    ]
