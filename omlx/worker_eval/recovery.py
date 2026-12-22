# SPDX-License-Identifier: Apache-2.0
"""Capacity recovery against the current parent (A) and rules plus parent (E).

``None`` always means unavailable. It is never zero and never a pass.
"""

from __future__ import annotations

from collections.abc import Mapping
from fractions import Fraction

NEVER = "never"
POPULATION_FIELDS = (
    "A",
    "E",
    "maxAvoidable",
    "minOverhead",
    "answerRequired",
    "maxCredited",
)


def _exact(value) -> Fraction:
    """The number as written, so the float 0.1 is one tenth."""
    return Fraction(str(value)) if isinstance(value, float) else Fraction(value)


def ratio(numerator, denominator) -> Fraction | None:
    """Exact ratio, or ``None`` when the denominator cannot support one."""
    if numerator is None or denominator is None or denominator <= 0:
        return None
    return _exact(numerator) / _exact(denominator)


def recovery(a, e, b) -> dict[str, Fraction | None]:
    """Total (1 - B/A), rules (1 - E/A) and incremental (1 - B/E) recovery."""

    def saved(base, used):
        if used is None or used < 0:
            return None
        share = ratio(used, base)
        return None if share is None else 1 - share

    return {"total": saved(a, b), "rules": saved(a, e), "incremental": saved(e, b)}


def optimistic_b(e, max_avoidable, min_overhead):
    """Best case for B: E less all avoidable work plus the least new overhead."""
    if None in (e, max_avoidable, min_overhead):
        return None
    if any(isinstance(x, float) for x in (e, max_avoidable, min_overhead)):
        return _exact(e) - _exact(max_avoidable) + _exact(min_overhead)
    return e - max_avoidable + min_overhead


def impossible(population: Mapping) -> list[str]:
    """Known inputs that cannot be true, in field order.

    No quantity is negative. Avoidable work cannot exceed E, and credited
    arrivals cannot exceed answer-required arrivals.
    """
    known = {name: population.get(name) for name in POPULATION_FIELDS}
    limits = {"maxAvoidable": known["E"], "maxCredited": known["answerRequired"]}

    def above_limit(name, value):
        limit = limits.get(name)
        return limit is not None and limit >= 0 and value > limit

    return [
        name
        for name, value in known.items()
        if value is not None and (value < 0 or above_limit(name, value))
    ]


def misses(shares: Mapping, floors_percent: Mapping[str, int]) -> list[str]:
    """Evaluated shares below their floor, in floor order."""
    return [
        name
        for name, floor in floors_percent.items()
        if shares.get(name) is not None and shares[name] * 100 < floor
    ]


def unavailable(shares: Mapping, floors_percent: Mapping[str, int]) -> list[str]:
    """Floors that cannot be evaluated. Each one blocks a pass."""
    return [name for name in floors_percent if shares.get(name) is None]


def screen_control(control: Mapping, floors_percent: Mapping[str, int]) -> dict:
    """Apply the floors to the most favorable outcome a population allows.

    Impossible inputs are not scored: every floor becomes unavailable.
    """
    wrong = impossible(control)
    b = None
    shares: dict = {}
    if not wrong:
        b = optimistic_b(
            control.get("E"), control.get("maxAvoidable"), control.get("minOverhead")
        )
        shares = recovery(control.get("A"), control.get("E"), b)
        shares["verifiedWork"] = ratio(
            control.get("maxCredited"), control.get("answerRequired")
        )
    return {
        "optimisticB": b,
        "impossible": wrong,
        "misses": misses(shares, floors_percent),
        "unavailable": unavailable(shares, floors_percent),
    }


def break_even_months(
    build_cost, monthly_benefit, monthly_ongoing
) -> Fraction | str | None:
    """Months to repay the build cost, as an exact fraction.

    ``None`` when a price is unknown or negative, so no monetary claim is
    made. ``NEVER`` when the monthly net benefit is not positive.
    """
    prices = (build_cost, monthly_benefit, monthly_ongoing)
    if None in prices or min(prices) < 0:
        return None
    net = _exact(monthly_benefit) - _exact(monthly_ongoing)
    return _exact(build_cost) / net if net > 0 else NEVER


def cost_per_success(spend, successes) -> Fraction | None:
    """All workflow spend, failures and redo included, per correct on-time result."""
    return ratio(spend, successes)
