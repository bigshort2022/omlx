# SPDX-License-Identifier: Apache-2.0
"""Validate a versioned task contract and a qualification record.

Pure checks. Passing either one authorizes nothing.
"""

from __future__ import annotations

from collections.abc import Mapping

FIELDS = (
    "schemaVersion",
    "taskClass",
    "taskVersion",
    "inputPolicy",
    "outputSchema",
    "verificationPolicy",
    "executionProfile",
    "maxGeneratedTokens",
    "deadlineMs",
    "maxAttempts",
    "allowTools",
    "allowPersistence",
    "allowRemoteExecution",
)
POLICY_FIELDS = ("inputPolicy", "outputSchema", "verificationPolicy", "executionProfile")
FIXED = {
    "maxAttempts": 1,
    "allowTools": False,
    "allowPersistence": False,
    "allowRemoteExecution": False,
}
ROLES = ("operator", "parent", "client", "supervisor", "server", "serviceAccount")
GROUPS = ("R1", "R2", "R3", "R4", "R5", "R6")


def _same(left, right) -> bool:
    """Equal in value and type, so ``True`` is never accepted for ``1``."""
    return type(left) is type(right) and left == right


def contract_violations(
    candidate: Mapping, *, approved: Mapping, bindings: Mapping
) -> list[str]:
    """Reasons to refuse ``candidate``. Empty means it is the approved contract.

    A candidate may not add or drop a field, name a policy that is not
    installed, relax a fixed restriction or change any approved value.
    """
    problems = [f"unknown_field:{key}" for key in candidate if key not in FIELDS]
    problems += [f"missing_field:{key}" for key in FIELDS if key not in candidate]
    problems += [
        f"unbound_policy:{key}"
        for key in POLICY_FIELDS
        if key in candidate
        and (not isinstance(candidate[key], str) or candidate[key] not in bindings)
    ]
    problems += [
        f"relaxed:{key}"
        for key, value in FIXED.items()
        if key in candidate and not _same(candidate[key], value)
    ]
    problems += [
        f"changed:{key}"
        for key in FIELDS
        if key not in FIXED
        and key in candidate
        and key in approved
        and not _same(candidate[key], approved[key])
    ]
    return problems


def inference_cutoff_ms(contract: Mapping, bindings: Mapping) -> int | None:
    """Latest start offset that still leaves the check and delivery reserves."""
    profile = bindings[contract["executionProfile"]]
    cutoff = (
        contract["deadlineMs"]
        - profile["verificationReserveMs"]
        - profile["deliveryReserveMs"]
    )
    return cutoff if cutoff > 0 else None


def qualification_gaps(record: Mapping) -> list[str]:
    """Why ``record`` is not evidence of a qualified configuration.

    An empty list is necessary, never sufficient: a complete record
    still grants no permission to run work.
    """
    gaps = []
    if record.get("synthetic") is not False:
        gaps.append("synthetic")
    if record.get("qualified") is not True:
        gaps.append("not_qualified")
    identities = record.get("serviceIdentities") or {}
    gaps += [f"unidentified:{role}" for role in ROLES if not identities.get(role)]
    evidence = record.get("compatibility") or {}
    gaps += [
        f"no_evidence:{group}"
        for group in GROUPS
        if not (evidence.get(group) or {}).get("evidence")
    ]
    gaps += [f"unset:{key}" for key in ("reviewedAt", "expiresAt") if not record.get(key)]
    if (record.get("revisions") or {}).get("reconciled") is None:
        gaps.append("unset:revisions.reconciled")
    if (record.get("runtime") or {}).get("memoryLimitBytes") is None:
        gaps.append("unset:runtime.memoryLimitBytes")
    return gaps
