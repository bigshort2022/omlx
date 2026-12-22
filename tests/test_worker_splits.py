# SPDX-License-Identifier: Apache-2.0
"""Independence units, split leakage and the live-trial allowance."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from omlx.worker_eval.splits import (
    LIVE_LIMITS,
    independent_groups,
    live_trial_blockers,
)

SCREEN = json.loads(
    (Path(__file__).parent / "fixtures/worker/economics/screen.json").read_text()
)
SPLITS = SCREEN["trialPolicy"]["splits"]
NOW = datetime(2026, 12, 21, tzinfo=UTC)
FUNDED = {
    "liveAuthorized": True,
    "expiresAt": "2027-01-31T00:00:00Z",
    "limits": dict.fromkeys(LIVE_LIMITS, 0),
}


def test_ten_rewrites_of_one_incident_are_one_group():
    items = [
        {"group": "incident-1", "split": "confirmation", "variant": i}
        for i in range(10)
    ]
    assert independent_groups(items, SPLITS)["confirmation"] == 1


def test_groups_are_counted_per_split_in_declared_order():
    items = [
        {"group": "a", "split": "development"},
        {"group": "b", "split": "development"},
        {"group": "c", "split": "shadow"},
    ]
    assert independent_groups(items, SPLITS) == {
        "shadow": 1,
        "workflow-screen": 0,
        "development": 2,
        "held-out-pilot": 0,
        "confirmation": 0,
    }
    assert list(independent_groups(items, SPLITS)) == SPLITS


def test_a_group_in_two_splits_is_leakage():
    items = [
        {"group": "a", "split": "development"},
        {"group": "a", "split": "confirmation"},
    ]
    with pytest.raises(ValueError, match="spans development and confirmation"):
        independent_groups(items, SPLITS)


def test_an_undeclared_split_is_rejected():
    with pytest.raises(ValueError, match="undeclared split") as error:
        independent_groups([{"group": "a", "split": "tuning"}], SPLITS)
    assert "tuning" not in str(error.value)


def test_the_synthetic_policy_cannot_fund_live_work():
    blockers = live_trial_blockers(SCREEN["trialPolicy"], now=NOW)
    assert blockers == ["not_authorized", "no_expiry"]


def test_a_complete_unexpired_policy_has_no_blockers():
    assert live_trial_blockers(FUNDED, now=NOW) == []


def test_only_the_literal_true_authorizes():
    for value in ("true", 1, None):
        policy = FUNDED | {"liveAuthorized": value}
        assert live_trial_blockers(policy, now=NOW) == ["not_authorized"], value
    missing = {key: value for key, value in FUNDED.items() if key != "liveAuthorized"}
    assert live_trial_blockers(missing, now=NOW) == ["not_authorized"]


def test_an_expiry_must_be_a_future_instant_with_a_zone():
    for value in ("", "never", False, 0, "2027-01-31T00:00:00"):
        policy = FUNDED | {"expiresAt": value}
        assert live_trial_blockers(policy, now=NOW) == ["no_expiry"], value
    past = FUNDED | {"expiresAt": "2001-01-01T00:00:00Z"}
    assert live_trial_blockers(past, now=NOW) == ["expired"]
    at_now = FUNDED | {"expiresAt": "2026-12-21T00:00:00Z"}
    assert live_trial_blockers(at_now, now=NOW) == ["expired"]


def test_without_a_given_time_the_current_time_decides():
    assert live_trial_blockers(FUNDED | {"expiresAt": "2001-01-01T00:00:00Z"}) == [
        "expired"
    ]
    assert live_trial_blockers(FUNDED | {"expiresAt": "9999-01-01T00:00:00Z"}) == []


def test_a_limit_must_be_a_finite_non_negative_number():
    for value in (None, -1, float("inf"), float("nan"), "unlimited", True, []):
        policy = FUNDED | {"limits": FUNDED["limits"] | {"energyWh": value}}
        assert live_trial_blockers(policy, now=NOW) == ["unset_limit:energyWh"], value
    no_limits = live_trial_blockers(FUNDED | {"limits": None}, now=NOW)
    assert no_limits == [f"unset_limit:{name}" for name in LIVE_LIMITS]


def test_an_unset_limit_blocks_even_when_authorized():
    policy = {
        "liveAuthorized": True,
        "expiresAt": "2027-01-31T00:00:00Z",
        "limits": {"frontierTokens": 1000, "billedSpend": 0, "energyWh": None},
    }
    assert live_trial_blockers(policy, now=NOW) == [
        "unset_limit:generatedTokens",
        "unset_limit:occupiedSlotSeconds",
        "unset_limit:energyWh",
        "unset_limit:reviewHours",
        "unset_limit:failedTrials",
    ]
