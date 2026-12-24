"""Report the omlx-axi stage from its committed record.

The record is read from one branch, so every worktree reports the same stage.
A missing, malformed or contradicted record is reported as unknown, exit 1.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

BRANCH = "design/omlx-axi-skills"
RECORD = "docs/superpowers/omlx-axi-stage.json"
WP1_PLAN = "docs/superpowers/plans/2026-12-21-omlx-axi-wp1-value-screen.md"
ADR = re.compile(r"docs/adr/(\d{4})-[a-z0-9-]+\.md")
# The screen's reasons all hold "_" or ":", so a plain word is never one.
REASON = "[a-z]+[_:][A-Za-z_]+"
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
        "Choose stop or approve a new plan: both windows are used",
    ),
    "decision-a-candidate": (
        "user",
        "Decide the open design proposals, then have the WP1 findings assigned "
        "to WP2 reviewed before a WP2 plan is written",
    ),
}


class RecordError(Exception):
    """The record cannot support a stage."""


def git(root: Path, path: str, *args: str) -> str:
    """Return git's output about path, ignoring any inherited GIT_* redirection."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            encoding="utf-8",
        )
    except UnicodeDecodeError:
        raise RecordError(f"{path} is not valid UTF-8") from None
    if result.returncode:
        raise RecordError(f"cannot read {path} on branch {BRANCH}")
    return result.stdout


def read(root: Path, path: str) -> str:
    return git(root, path, "show", f"refs/heads/{BRANCH}:{path}")


def unique(pairs: list) -> dict:
    record = dict(pairs)
    if len(record) != len(pairs):
        raise RecordError(f"{RECORD} repeats a key")
    return record


def load(root: Path) -> dict:
    try:
        record = json.loads(read(root, RECORD), object_pairs_hook=unique)
    except (ValueError, RecursionError):
        raise RecordError(f"{RECORD} is not valid JSON") from None
    if not isinstance(record, dict) or set(record) != {
        "stage",
        "windowsClosed",
        "evidence",
    }:
        raise RecordError(f"{RECORD} must hold stage, windowsClosed and evidence only")
    stage, windows = record["stage"], record["windowsClosed"]
    if not isinstance(stage, str) or stage not in STAGES:
        raise RecordError(f"no rule covers stage {stage!a}")
    if type(windows) is not int or windows != (1 if stage == "wp1" else 2):
        raise RecordError(f"windowsClosed {windows!a} does not fit {stage}")
    return record


def check_evidence(root: Path, record: dict) -> None:
    stage, evidence = record["stage"], record["evidence"]
    cited = ADR.fullmatch(evidence) if isinstance(evidence, str) else None
    if stage == "wp1":
        if evidence != WP1_PLAN:
            raise RecordError(f"evidence for wp1 must be {WP1_PLAN}")
    elif not cited:
        raise RecordError(f"evidence for {stage} must be a record in docs/adr")
    text = read(root, evidence)
    tree = ("ls-tree", "-rz", "--full-tree", "--name-only", f"refs/heads/{BRANCH}")
    lines = [
        (name, line)
        for name in git(root, "docs/adr", *tree, "docs/adr").split("\0")
        if name
        for line in read(root, name).split("\n")
    ]
    verdicts = [(name, line) for name, line in lines if "verdict on" in line.lower()]
    if stage == "wp1":
        if verdicts:
            raise RecordError(f"{verdicts[0][0]} already records a verdict")
        return
    number = re.compile(rf"(?<!\d){cited[1]}(?!\d)")
    if re.search("superseded|replaced by", text, re.IGNORECASE) or any(
        name != evidence
        and re.search("supersede|replace", line, re.IGNORECASE)
        and number.search(line)
        for name, line in lines
    ):
        raise RecordError(f"{evidence} is superseded")
    verdict = stage[len("decision-a-") :]
    if (
        len(verdicts) != 1
        or verdicts[0][0] != evidence
        or not re.fullmatch(
            rf"Verdict on \S+: {verdict}(?:, {REASON})*\.", verdicts[0][1]
        )
    ):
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
    owner, action = STAGES[record["stage"]]
    print(f"stage: {record['stage']}")
    print(f"next: {action}")
    print(f"owner: {owner}")
    print(f"forbidden: {FORBIDDEN}")
    print(f"windowsClosed: {record['windowsClosed']}")
    print(f"evidence: {record['evidence']}")
    print(f"root: {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
