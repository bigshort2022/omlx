# SPDX-License-Identifier: Apache-2.0
"""Keep related work in one group and one split; vet a trial policy."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from math import isfinite

LIVE_LIMITS = (
    "frontierTokens",
    "billedSpend",
    "generatedTokens",
    "occupiedSlotSeconds",
    "energyWh",
    "reviewHours",
    "failedTrials",
)


def independent_groups(items: Iterable[Mapping], splits: Sequence[str]) -> dict[str, int]:
    """Count independent groups per split, in declared split order.

    Every variant, rewrite and repeat of one root incident shares its
    group, and a group belongs to exactly one split.
    """
    home: dict[str, str] = {}
    for item in items:
        group, split = item["group"], item["split"]
        if split not in splits:
            raise ValueError("an item names an undeclared split")
        if home.setdefault(group, split) != split:
            raise ValueError(f"a group spans {home[group]} and {split}")
    counts = dict.fromkeys(splits, 0)
    for split in home.values():
        counts[split] += 1
    return counts


def _expiry(value) -> datetime | None:
    """An expiry instant with a time zone, or ``None`` if the value is not one."""
    if not isinstance(value, str):
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else None


def _is_cap(value) -> bool:
    """A finite, non-negative number. A boolean is not a number here."""
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        and isfinite(value)
        and value >= 0
    )


def live_trial_blockers(policy: Mapping, *, now: datetime | None = None) -> list[str]:
    """Reasons a trial policy cannot fund live work.

    An empty list means no blocker was found; it authorizes nothing by
    itself. Only the literal ``True`` authorizes. The expiry must be a future
    instant with a time zone. A zero limit is a real cap; anything that is
    not a finite, non-negative number is unknown, and unknown is never
    treated as unlimited.
    """
    blockers = []
    if policy.get("liveAuthorized") is not True:
        blockers.append("not_authorized")
    expiry = _expiry(policy.get("expiresAt"))
    if expiry is None:
        blockers.append("no_expiry")
    elif expiry <= (now or datetime.now(UTC)):
        blockers.append("expired")
    limits = policy.get("limits")
    if not isinstance(limits, Mapping):
        limits = {}
    blockers += [
        f"unset_limit:{name}" for name in LIVE_LIMITS if not _is_cap(limits.get(name))
    ]
    return blockers
