# SPDX-License-Identifier: Apache-2.0
"""Keep related work in one independent group and one split."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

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
            raise ValueError(f"undeclared split: {split}")
        if home.setdefault(group, split) != split:
            raise ValueError(f"a group spans {home[group]} and {split}")
    counts = dict.fromkeys(splits, 0)
    for split in home.values():
        counts[split] += 1
    return counts


def live_trial_blockers(policy: Mapping) -> list[str]:
    """Reasons a trial policy cannot fund live work. Empty means it can.

    A zero limit is a real cap. A missing or null limit is unknown, and
    unknown is never treated as unlimited.
    """
    blockers = []
    if policy.get("liveAuthorized") is not True:
        blockers.append("not_authorized")
    if policy.get("expiresAt") is None:
        blockers.append("no_expiry")
    limits = policy.get("limits", {})
    blockers += [f"unset_limit:{name}" for name in LIVE_LIMITS if limits.get(name) is None]
    return blockers
