# SPDX-License-Identifier: Apache-2.0
"""Verified local work per parent arrival, and checker rates."""

from fractions import Fraction

import pytest

from omlx.worker_eval.credit import credited_arrivals, verifier_rates


def arrival(**flags):
    base = {
        "answerRequired": True,
        "eligible": True,
        "rulesResolved": False,
        "resolution": False,
        "contribution": False,
    }
    return base | flags


def test_one_credit_per_arrival_over_all_answer_required_arrivals():
    arrivals = (
        [arrival(eligible=False)] * 8
        + [arrival(resolution=True, contribution=True)]
        + [arrival(resolution=True)] * 2
        + [arrival(contribution=True)] * 2
        + [arrival(rulesResolved=True)] * 2
        + [arrival()] * 5
    )
    assert len(arrivals) == 20
    assert credited_arrivals(arrivals) == {
        "answerRequired": 20,
        "resolutions": 3,
        "contributions": 2,
        "credited": 5,
        "verifiedWork": Fraction(1, 4),
    }


def test_expected_refusals_are_outside_the_denominator():
    arrivals = [arrival(resolution=True), arrival(answerRequired=False)]
    assert credited_arrivals(arrivals)["verifiedWork"] == 1


def test_rules_ineligible_or_refusal_arrivals_cannot_earn_model_credit():
    for flags in (
        {"eligible": False, "resolution": True},
        {"rulesResolved": True, "contribution": True},
        {"answerRequired": False, "resolution": True},
    ):
        with pytest.raises(ValueError, match="cannot earn model credit"):
            credited_arrivals([arrival(**flags)])


def test_no_answer_required_arrivals_is_unavailable():
    assert credited_arrivals([])["verifiedWork"] is None


def test_verifier_rates_use_their_own_denominators():
    rates = verifier_rates(ta=99, fa=1, tr=199, fr=11)
    assert rates == {
        "precision": Fraction(99, 100),
        "escape": Fraction(1, 200),
        "correctAcceptance": Fraction(9, 10),
    }
    assert rates["correctAcceptance"] < Fraction(95, 100)


def test_empty_verifier_denominators_are_unavailable_not_perfect():
    assert verifier_rates(ta=0, fa=0, tr=0, fr=0) == {
        "precision": None,
        "escape": None,
        "correctAcceptance": None,
    }
    assert verifier_rates(ta=5, fa=0, tr=0, fr=0)["escape"] is None


def test_negative_verifier_counts_are_errors():
    with pytest.raises(ValueError, match="negative"):
        verifier_rates(ta=5, fa=-1, tr=0, fr=0)
