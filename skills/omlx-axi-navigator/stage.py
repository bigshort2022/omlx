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

# When this branch merges, change this in the same merge and delete the old branch;
# otherwise the old stage is still reported.
BRANCH = "design/omlx-axi-skills"
RECORD = "docs/superpowers/omlx-axi-stage.json"
WP1_PLAN = "docs/superpowers/plans/2026-12-21-omlx-axi-wp1-value-screen.md"
ADR = re.compile(r"docs/adr/([0-9]{4})-[a-z0-9-]+\.md")
WINDOW = "(?:omlx|pmqtu)-[0-9a-f]{16}"
# What omlx/worker_eval/screen.py and collect.py can print beside each verdict.
REASONS = {
    "stop": "rules_leave_too_little|miss:[A-Za-z]+",
    "inconclusive": "no_observed_population|no_failed_arrivals|too_few_failed_arrivals"
    "|no_measured_population|unapproved_source|(?:unavailable|impossible):[A-Za-z_]+",
    "invalid": "incomplete_capture|unreadable_input(?::[A-Za-z]+)?|fixtures_changed"
    "|rules_wrong_on_controls|control_replay_changed|floors_changed"
    "|control_set_changed|control_mismatch:[a-z0-9-]+",
}
FORBIDDEN = (
    "model loads, services, settings, runtime code, collection-window changes "
    "and any later package"
)
STAGES = {
    "wp1": (
        "operator",
        "Collect ordinary test runs and keep usage records until the window closes, "
        "then read the verdict (omlx-axi-value-screen)",
    ),
    "decision-a-stop": ("nobody", "None: omlx-axi runtime work ends here"),
    "decision-a-inconclusive": (
        "operator",
        "Choose stop or approve a new plan: both windows are used",
    ),
    "decision-a-invalid": (
        "operator",
        "Choose stop or approve a new plan: the last window could not be scored",
    ),
    "decision-a-candidate": (
        "user",
        "Decide the open design proposals, then settle every finding the WP1 exit "
        "gate lists before a WP2 plan is written",
    ),
}


class RecordError(Exception):
    """The record cannot support a stage."""


def git(root: Path, path: str, *args: str) -> str:
    """Return git's output about path, ignoring any inherited GIT_* redirection."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    if result.returncode:
        raise RecordError(f"cannot read {path!a} on branch {BRANCH}")
    try:
        return result.stdout.decode("utf-8")
    except UnicodeDecodeError:
        raise RecordError(f"{path!a} is not valid UTF-8") from None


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
    if not isinstance(stage, str):
        raise RecordError("stage is not a string")
    if stage not in STAGES:
        raise RecordError(f"no rule covers stage {stage!a}")
    if type(windows) is not int:
        raise RecordError("windowsClosed is not an integer")
    if windows != (1 if stage == "wp1" else 2):
        raise RecordError(f"windowsClosed {windows} does not fit {stage}")
    return record


def check_evidence(root: Path, record: dict) -> None:
    stage, evidence = record["stage"], record["evidence"]
    cited = ADR.fullmatch(evidence) if isinstance(evidence, str) else None
    if stage == "wp1":
        if evidence != WP1_PLAN:
            raise RecordError(f"evidence for wp1 must be {WP1_PLAN}")
    elif not cited:
        raise RecordError(f"evidence for {stage} must be a record in docs/adr")
    read(root, evidence)
    tree = ("ls-tree", "-rz", "--full-tree", "--name-only", f"refs/heads/{BRANCH}")
    names = git(root, "docs/adr", *tree, "docs/adr").split("\0")
    adrs = {name: read(root, name) for name in names if name}
    verdicts = [
        (name, line)
        for name, text in adrs.items()
        for line in text.split("\n")
        if "verdict on" in line.lower()
    ]
    if stage == "wp1":
        if verdicts:
            raise RecordError(f"{verdicts[0][0]!a} already records a verdict")
        return
    number = re.compile(rf"(?<!\d){cited[1]}(?!\d)")
    for name, text in adrs.items():
        if re.search("supersede|replace", text, re.IGNORECASE) and (
            name == evidence or number.search(text)
        ):
            raise RecordError(f"{evidence} is superseded")
    verdict = stage[len("decision-a-") :]
    reasons = "" if verdict == "candidate" else f"(?:, (?:{REASONS[verdict]}))+"
    whole = re.compile(rf"Verdict on {WINDOW}: {verdict}{reasons}\.")
    if [name for name, _ in verdicts] != [evidence] or not whole.fullmatch(
        verdicts[0][1]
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
