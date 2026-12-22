# SPDX-License-Identifier: Apache-2.0
"""Exact and Wilson bounds for the confirmation gates, and their sample cost.

Every count is of independent groups, never of repeats or variants.
"""

from __future__ import annotations

from math import ceil, exp, lgamma, log, log1p, sqrt

Z_TWO_SIDED_95 = 1.959963984540054


def _check(count: int, n: int) -> None:
    if not 0 <= count <= n:
        raise ValueError("count outside 0..n")


def wilson_lower(successes: int, n: int, z: float = Z_TWO_SIDED_95) -> float | None:
    """Lower end of the two-sided 95% Wilson interval."""
    if n <= 0:
        return None
    _check(successes, n)
    p = successes / n
    centre = p + z * z / (2 * n)
    spread = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (centre - spread) / (1 + z * z / n))


def _at_most(events: int, n: int, p: float) -> float:
    """P(X <= events) for X ~ Binomial(n, p), with 0 < p < 1.

    Terms are summed in log space. A running product starting from
    (1 - p) ** n underflows to zero for large n, which reads as a bound
    that is far too favorable.
    """
    log_p, log_q = log(p), log1p(-p)
    logs = [
        lgamma(n + 1) - lgamma(i + 1) - lgamma(n - i + 1) + i * log_p + (n - i) * log_q
        for i in range(events + 1)
    ]
    peak = max(logs)
    return min(1.0, exp(peak) * sum(exp(value - peak) for value in logs))


def exact_upper(events: int, n: int, alpha: float = 0.05) -> float | None:
    """One-sided exact (Clopper-Pearson) upper bound on an event rate."""
    if n <= 0:
        return None
    _check(events, n)
    if not 0 < alpha < 1:
        raise ValueError("alpha must be inside 0..1")
    if events == n:
        return 1.0
    low, high = 0.0, 1.0
    for _ in range(60):
        mid = (low + high) / 2
        if not 0.0 < mid < 1.0:
            break
        if _at_most(events, n, mid) > alpha:
            low = mid
        else:
            high = mid
    return high


def exact_lower(successes: int, n: int, alpha: float = 0.05) -> float | None:
    """One-sided exact lower bound on a success rate."""
    upper = exact_upper(n - successes, n, alpha)
    return None if upper is None else 1 - upper


def min_n(ceiling: float, events: int = 0, alpha: float = 0.05) -> int:
    """Fewest independent groups whose exact upper bound is below ``ceiling``."""
    if not (0 < ceiling < 1 and 0 < alpha < 1) or events < 0:
        raise ValueError("ceiling and alpha must be inside 0..1, events non-negative")
    n = max(events + 1, ceil(log(alpha) / log1p(-ceiling)) - 1)
    while exact_upper(events, n, alpha) >= ceiling:
        n += 1
    return n


def min_successes(n: int, floor: float) -> int | None:
    """Fewest successes of ``n`` whose Wilson lower bound reaches ``floor``."""
    if n <= 0:
        return None
    for successes in range(n + 1):
        if wilson_lower(successes, n) >= floor:
            return successes
    return None


def required_run_success(n: int, floor: float, *, repeats: int) -> float | None:
    """Per-run success an all-repeats-pass endpoint needs, for independent runs."""
    if repeats <= 0:
        raise ValueError("repeats must be positive")
    needed = min_successes(n, floor)
    return None if needed is None else (needed / n) ** (1 / repeats)


def confirmation_load(
    *, groups: int, repeats: int, arms: int, local_arms: int, per_hour: int, per_day: int
) -> dict:
    """Observations to collect and the calendar floor the invocation caps impose."""
    if min(groups, repeats, arms, local_arms) < 0 or min(per_hour, per_day) <= 0:
        raise ValueError("counts must be non-negative and caps positive")
    local = groups * repeats * local_arms
    daily = min(per_day, 24 * per_hour)
    return {
        "armObservations": groups * repeats * arms,
        "maxLocalInvocations": local,
        "minOperatorHours": -(-local // per_hour),
        "minDays": -(-local // daily),
    }
