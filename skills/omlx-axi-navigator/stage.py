"""Report the omlx-axi stage from its committed record.

The record is read from one branch, so every worktree reports the same stage.
A missing, malformed or contradicted record is reported as unknown, exit 1.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

BRANCH = "design/omlx-axi-skills"
RECORD = "docs/superpowers/omlx-axi-stage.json"
WP1_PLAN = "docs/superpowers/plans/2026-12-21-omlx-axi-wp1-value-screen.md"
ADR = re.compile(r"docs/adr/\d{4}-[a-z0-9-]+\.md")
VERDICT = re.compile(r"^Verdict on .+?: (candidate|inconclusive|stop)\b", re.MULTILINE)
FORBIDDEN = (
    "model loads, services, settings, runtime code, collection-window changes "
    "and any later package"
)
STAGES = {
    "wp1": (
        "operator",
        "Collect ordinary test runs and usage records until the window closes, "
        "then read the verdict (omlx-axi-value-screen)",
    ),
    "decision-a-stop": ("nobody", "None: omlx-axi runtime work ends here"),
    "decision-a-inconclusive": (
        "operator",
        "Choose one more collection window or stop (omlx-axi-value-screen)",
    ),
    "decision-a-candidate": (
        "user",
        "Decide the open design proposals, then have the WP1 findings assigned "
        "to WP2 reviewed before a WP2 plan is written",
    ),
}
LAST_WINDOW = "Choose stop or approve a new plan: the one extra window is used"


class RecordError(Exception):
    """The record cannot support a stage."""


def read(root: Path, path: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), "show", f"refs/heads/{BRANCH}:{path}"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if result.returncode:
        raise RecordError(f"cannot read {path} on branch {BRANCH}")
    return result.stdout


def load(root: Path) -> dict:
    try:
        record = json.loads(read(root, RECORD))
    except ValueError:
        raise RecordError(f"{RECORD} is not valid JSON") from None
    if not isinstance(record, dict) or set(record) != {
        "stage",
        "windowsClosed",
        "evidence",
    }:
        raise RecordError(f"{RECORD} must hold stage, windowsClosed and evidence only")
    if record["stage"] not in STAGES:
        raise RecordError(f"no rule covers stage {record['stage']!r}")
    allowed = (0, 1) if record["stage"] == "wp1" else (1, 2)
    windows = record["windowsClosed"]
    if type(windows) is not int or windows not in allowed:
        raise RecordError(f"windowsClosed {windows!r} does not fit {record['stage']}")
    return record


def check_evidence(root: Path, record: dict) -> None:
    stage, evidence = record["stage"], record["evidence"]
    if stage == "wp1":
        if evidence != WP1_PLAN:
            raise RecordError(f"evidence for wp1 must be {WP1_PLAN}")
        read(root, evidence)
        return
    if not isinstance(evidence, str) or not ADR.fullmatch(evidence):
        raise RecordError(f"evidence for {stage} must be a record in docs/adr")
    text = read(root, evidence)
    if re.search(r"\bsuperseded\b", text, re.IGNORECASE):
        raise RecordError(f"{evidence} is superseded")
    if VERDICT.findall(text) != [stage.removeprefix("decision-a-")]:
        raise RecordError(f"{evidence} does not record exactly one verdict for {stage}")


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    try:
        record = load(root)
        check_evidence(root, record)
    except RecordError as error:
        print("stage: unknown")
        print(f"reason: {error}")
        print("next: Stop and ask the user to correct the record")
        print("owner: user")
        return 1
    stage, windows = record["stage"], record["windowsClosed"]
    owner, action = STAGES[stage]
    if stage == "decision-a-inconclusive" and windows == 2:
        action = LAST_WINDOW
    print(f"stage: {stage}")
    print(f"next: {action}")
    print(f"owner: {owner}")
    print(f"forbidden: {FORBIDDEN}")
    print(f"windowsClosed: {windows}")
    print(f"evidence: {record['evidence']}")
    print(f"root: {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
