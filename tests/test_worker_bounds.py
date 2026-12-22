# SPDX-License-Identifier: Apache-2.0
"""Confidence bounds behind the confirmation gates, and what they cost."""

import pytest

from omlx.worker_eval.bounds import (
    confirmation_load,
    exact_lower,
    exact_upper,
    min_n,
    min_successes,
    required_run_success,
    wilson_lower,
)

SIZES = {"groups": 149, "repeats": 3, "arms": 5, "local_arms": 2}


def test_zero_event_minimums_match_the_design():
    assert min_n(0.02) == 149
    assert min_n(0.01) == 299
    assert exact_upper(0, 148) >= 0.02 > exact_upper(0, 149)
    assert exact_upper(0, 298) >= 0.01 > exact_upper(0, 299)


def test_exact_upper_matches_the_closed_form_and_its_edges():
    assert exact_upper(0, 149) == pytest.approx(1 - 0.05 ** (1 / 149), abs=1e-12)
    assert exact_upper(148, 149) == pytest.approx(0.95 ** (1 / 149), abs=1e-9)
    assert exact_upper(149, 149) == 1.0
    assert exact_upper(0, 0) is None


def test_many_events_in_a_large_sample_do_not_underflow_to_a_pass():
    assert exact_upper(2000, 4000) > 0.5
    assert exact_lower(1, 299) < 0.001


def test_each_observed_harm_raises_the_required_sample():
    assert exact_upper(1, 149) > 0.02
    assert min_n(0.02, events=1) == 236
    assert min_n(0.02, events=2) == 313


def test_wilson_lower_matches_the_design_example():
    assert wilson_lower(10, 10) == pytest.approx(0.7225, abs=1e-4)
    assert wilson_lower(0, 0) is None
    assert wilson_lower(0, 21) == 0.0


def test_confirmation_tolerates_two_failed_tasks_in_149():
    assert min_successes(149, 0.95) == 147
    assert min_successes(10, 0.95) is None
    assert min_successes(0, 0.95) is None
    assert wilson_lower(146, 149) < 0.95 <= wilson_lower(147, 149)
    assert required_run_success(149, 0.95, repeats=3) == pytest.approx(0.9955, abs=1e-4)


def test_correct_acceptance_needs_59_proposals_all_accepted():
    assert exact_lower(59, 59) >= 0.95 > exact_lower(58, 58)


def test_out_of_range_inputs_are_errors_not_bounds():
    for call in (
        lambda: wilson_lower(11, 10),
        lambda: wilson_lower(-1, 10),
        lambda: exact_upper(-1, 10),
        lambda: exact_lower(11, 10),
        lambda: exact_upper(5, 10, alpha=0),
        lambda: exact_upper(5, 10, alpha=1),
        lambda: min_n(0),
        lambda: min_n(1.0),
        lambda: min_n(0.02, events=-1),
        lambda: min_n(0.02, alpha=1),
        lambda: required_run_success(149, 0.95, repeats=0),
        lambda: confirmation_load(**SIZES, per_hour=0, per_day=60),
        lambda: confirmation_load(**SIZES, per_hour=12, per_day=0),
        lambda: confirmation_load(**(SIZES | {"groups": -1}), per_hour=12, per_day=60),
    ):
        with pytest.raises(ValueError):
            call()


def test_confirmation_load_under_the_personal_caps():
    assert confirmation_load(**SIZES, per_hour=12, per_day=60) == {
        "armObservations": 2235,
        "maxLocalInvocations": 894,
        "minOperatorHours": 75,
        "minDays": 15,
    }


def test_confirmation_load_rounds_up_and_honors_the_tighter_cap():
    assert confirmation_load(**SIZES, per_hour=6, per_day=60)["minOperatorHours"] == 149
    assert confirmation_load(**SIZES, per_hour=1, per_day=60)["minDays"] == 38
    assert confirmation_load(**SIZES, per_hour=12, per_day=24)["minDays"] == 38
    assert confirmation_load(**SIZES, per_hour=12, per_day=6)["minDays"] == 149
