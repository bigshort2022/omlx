# SPDX-License-Identifier: Apache-2.0
"""The approved task contract, its rejected overrides and the negative record."""

import copy
import json
from pathlib import Path

from omlx.worker_contract import (
    contract_violations,
    inference_cutoff_ms,
    qualification_gaps,
)

FIXTURES = Path(__file__).parent / "fixtures"
TRIAGE = json.loads((FIXTURES / "worker/contracts/triage.json").read_text())
RECORD = json.loads((FIXTURES / "worker/contracts/qualification.json").read_text())
WIRE = json.loads((FIXTURES / "worker_v1.json").read_text())
APPROVED, BINDINGS = TRIAGE["contract"], TRIAGE["bindings"]
REFUSALS = [
    ["unknown_field:extra"],
    ["unbound_policy:inputPolicy", "changed:inputPolicy"],
    ["changed:taskVersion"],
    ["unbound_policy:verificationPolicy", "changed:verificationPolicy"],
    ["unbound_policy:executionProfile", "changed:executionProfile"],
    ["relaxed:maxAttempts"],
    ["relaxed:allowTools"],
    ["relaxed:allowPersistence"],
    ["relaxed:allowRemoteExecution"],
]


def violations(candidate):
    return contract_violations(candidate, approved=APPROVED, bindings=BINDINGS)


def test_the_approved_contract_has_no_violations():
    assert violations(APPROVED) == []


def test_every_recorded_override_is_refused_for_its_own_reason():
    overrides = TRIAGE["rejectedOverrides"]
    assert len(overrides) == len(REFUSALS)
    for override, expected in zip(overrides, REFUSALS, strict=True):
        assert violations(APPROVED | override) == expected, override


def test_a_boolean_is_not_an_attempt_count():
    assert violations(APPROVED | {"maxAttempts": True}) == ["relaxed:maxAttempts"]


def test_a_policy_must_be_the_name_of_an_installed_binding():
    candidate = APPROVED | {"inputPolicy": [APPROVED["inputPolicy"]]}
    assert violations(candidate) == ["unbound_policy:inputPolicy", "changed:inputPolicy"]


def test_a_missing_field_is_refused():
    candidate = {k: v for k, v in APPROVED.items() if k != "deadlineMs"}
    assert violations(candidate) == ["missing_field:deadlineMs"]


def test_the_inference_cutoff_leaves_room_to_check_and_deliver():
    cutoff = inference_cutoff_ms(APPROVED, BINDINGS)
    assert cutoff == 27_000 == WIRE["scenario"]["dispatchScope"]["startBefore"]
    assert inference_cutoff_ms(APPROVED | {"deadlineMs": 3_000}, BINDINGS) is None


def test_the_negative_record_cannot_qualify():
    gaps = qualification_gaps(RECORD)
    assert gaps[:2] == ["synthetic", "not_qualified"]
    assert len(gaps) == 18
    assert {"unidentified:client", "no_evidence:R6", "unset:expiresAt"} <= set(gaps)
    assert len(qualification_gaps({"serviceIdentities": None})) == 18


def test_a_filled_record_has_no_gaps():
    record = copy.deepcopy(RECORD)
    record.update(synthetic=False, qualified=True, reviewedAt="r", expiresAt="e")
    record["serviceIdentities"] = dict.fromkeys(record["serviceIdentities"], "id")
    for entry in record["compatibility"].values():
        entry["evidence"] = ["run-1"]
    record["revisions"]["reconciled"] = "sha"
    record["runtime"]["memoryLimitBytes"] = 1
    assert qualification_gaps(record) == []
