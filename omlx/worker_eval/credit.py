# SPDX-License-Identifier: Apache-2.0
"""Credit each parent arrival once and audit the checker against withheld truth."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from omlx.worker_eval.recovery import ratio


def credited_arrivals(arrivals: Iterable[Mapping]) -> dict:
    """Verified local work over all answer-required arrivals.

    One credit per arrival; a resolution takes precedence over a
    contribution. Ineligible arrivals stay in the denominator. Expected
    refusals are outside it. Work that never reached the model, and an
    expected refusal, cannot carry model credit. The caller lists each
    arrival once.
    """
    required = resolutions = contributions = 0
    for item in arrivals:
        claimed = item["resolution"] or item["contribution"]
        reached_model = item["eligible"] and not item["rulesResolved"]
        if claimed and not (reached_model and item["answerRequired"]):
            raise ValueError("this arrival cannot earn model credit")
        if not item["answerRequired"]:
            continue
        required += 1
        if item["resolution"]:
            resolutions += 1
        elif item["contribution"]:
            contributions += 1
    credited = resolutions + contributions
    return {
        "answerRequired": required,
        "resolutions": resolutions,
        "contributions": contributions,
        "credited": credited,
        "verifiedWork": ratio(credited, required),
    }


def verifier_rates(*, ta: int, fa: int, tr: int, fr: int) -> dict:
    """Checker quality from acceptance crossed with withheld correctness.

    ``ta`` correct and accepted, ``fa`` incorrect and accepted,
    ``tr`` incorrect and rejected, ``fr`` correct and rejected.
    """
    if min(ta, fa, tr, fr) < 0:
        raise ValueError("counts cannot be negative")
    return {
        "precision": ratio(ta, ta + fa),
        "escape": ratio(fa, fa + tr),
        "correctAcceptance": ratio(ta, ta + fr),
    }
