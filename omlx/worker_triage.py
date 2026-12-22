# SPDX-License-Identifier: Apache-2.0
"""Deterministic CI failure rules: arm D and the pre-dispatch route.

Pure and offline. A rule result is never a model completion.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence


def classify_by_rules(
    events: Iterable[Sequence[str]], *, test: str, rules: Mapping
) -> str | None:
    """Return the one recognized category for ``test``, else ``None``.

    Only events for ``test`` in the rules' failing state vote. An
    unrecognized diagnostic votes ``None``, so it blocks a resolution
    instead of being ignored. No vote or a split vote abstains.
    """
    votes = {
        rules["exactMatches"].get(diagnostic)
        for name, state, diagnostic in events
        if name == test and state == rules["state"]
    }
    return votes.pop() if len(votes) == 1 else None
