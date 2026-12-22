# SPDX-License-Identifier: Apache-2.0
"""Recovery against the current parent (A) and rules plus parent (E)."""

import json
from fractions import Fraction
from pathlib import Path

from omlx.worker_eval.recovery import (
    NEVER,
    break_even_months,
    cost_per_success,
    misses,
    recovery,
    screen_control,
    unavailable,
)

SCREEN = json.loads(
    (Path(__file__).parent / "fixtures/worker/economics/screen.json").read_text()
)
FLOORS = SCREEN["thresholdsPercent"]
ENOUGH_WORK = {"verifiedWork": Fraction(1, 4)}
POPULATION = {
    "A": 90_000,
    "E": 80_000,
    "maxAvoidable": 10_000,
    "minOverhead": 2_000,
    "answerRequired": 20,
    "maxCredited": 5,
}
EVERY_FLOOR = ["total", "incremental", "verifiedWork"]


def test_rules_can_explain_most_of_a_large_total_reduction():
    shares = recovery(100_000, 70_000, 68_000)
    assert shares == {
        "total": Fraction(8, 25),
        "rules": Fraction(3, 10),
        "incremental": Fraction(1, 35),
    }
    assert round(float(shares["incremental"]) * 100, 2) == 2.86
    assert misses(shares | ENOUGH_WORK, FLOORS) == ["incremental"]


def test_every_synthetic_control_reproduces_its_recorded_decision():
    assert len(SCREEN["controls"]) == 4
    for control in SCREEN["controls"]:
        assert screen_control(control, FLOORS) == {
            "optimisticB": control["expectedOptimisticB"],
            "impossible": [],
            "misses": control["misses"],
            "unavailable": [],
        }, control["id"]


def test_the_exact_floor_passes_and_one_token_more_fails():
    exact = recovery(90_000, 80_000, 72_000) | ENOUGH_WORK
    assert misses(exact, FLOORS) == []
    short = recovery(90_000, 80_000, 72_001) | ENOUGH_WORK
    assert misses(short, FLOORS) == ["total", "incremental"]


def test_a_negative_gain_is_a_miss_not_an_error():
    shares = recovery(10_000, 9_500, 10_000)
    assert shares["total"] == 0
    assert shares["incremental"] < 0
    assert misses(shares | ENOUGH_WORK, FLOORS) == ["total", "incremental"]
    assert recovery(100, 70, -50)["total"] is None


def test_zero_or_missing_baselines_are_unavailable_not_savings():
    shares = recovery(100, 0, 0) | ENOUGH_WORK
    assert shares["incremental"] is None
    assert unavailable(shares, FLOORS) == ["incremental"]
    assert misses(shares, FLOORS) == []
    assert recovery(None, 70, 68)["total"] is None
    assert unavailable(recovery(100, 70, 60), FLOORS) == ["verifiedWork"]


def test_impossible_inputs_block_every_floor():
    for change in ({"maxAvoidable": 100_000}, {"minOverhead": -1}, {"maxCredited": 500}):
        assert screen_control(POPULATION | change, FLOORS) == {
            "optimisticB": None,
            "impossible": list(change),
            "misses": [],
            "unavailable": EVERY_FLOOR,
        }, change
    negative_whole = screen_control(POPULATION | {"E": -5, "maxAvoidable": 0}, FLOORS)
    assert negative_whole["impossible"] == ["E"]


def test_unknown_inputs_are_unavailable_not_errors():
    for name in ("E", "maxAvoidable", "minOverhead"):
        assert screen_control(POPULATION | {name: None}, FLOORS) == {
            "optimisticB": None,
            "impossible": [],
            "misses": [],
            "unavailable": ["total", "incremental"],
        }, name
    absent = {key: value for key, value in POPULATION.items() if key != "maxCredited"}
    assert screen_control(absent, FLOORS)["unavailable"] == ["verifiedWork"]


def test_payback_needs_prices_and_a_positive_net_benefit():
    assert break_even_months(1000, 300, 50) == 4
    assert break_even_months(1000, 12.5, 2.5) == 100
    assert break_even_months(1000, 150, 200) is NEVER
    assert break_even_months(1000, 50, 50) is NEVER
    assert break_even_months(1000, None, 50) is None
    assert break_even_months(-1, 300, 50) is None
    assert break_even_months(1000, 100, -400) is None
    assert break_even_months(1000, 299.99, 50) == Fraction(100_000, 24_999)


def test_a_cheaper_first_pass_loses_after_redo():
    baseline = cost_per_success(18, 9)
    delegated = cost_per_success(15 + 4, 9)
    assert (baseline, delegated) == (2, Fraction(19, 9))
    assert delegated > baseline
    assert cost_per_success(19, 0) is None
    assert cost_per_success(None, 9) is None
    assert cost_per_success(18.5, 9) == Fraction(37, 18)


def test_fractional_capacity_is_exact_before_subtraction():
    assert recovery(0.3, 0.2, 0.1)["total"] == Fraction(2, 3)
    outcome = screen_control(
        POPULATION | {"A": 0.9, "E": 0.8, "maxAvoidable": 0.1, "minOverhead": 0.02},
        FLOORS,
    )
    assert outcome["optimisticB"] == Fraction(18, 25)
    assert outcome["misses"] == []
