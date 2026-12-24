import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "skills/omlx-axi-navigator/stage.py"
RECORD = "docs/superpowers/omlx-axi-stage.json"
PLAN = "docs/superpowers/plans/2026-12-21-omlx-axi-wp1-value-screen.md"
ADR = "docs/adr/0005-screen-value-before-runtime-work.md"
WP1 = {"stage": "wp1", "windowsClosed": 0, "evidence": PLAN}


def git(root, *args):
    identity = ("-c", "user.name=t", "-c", "user.email=t@example.com")
    subprocess.run(
        ["git", "-C", root, *identity, *args], check=True, capture_output=True
    )


def commit(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", "records")


def decision(verdict, windows=1):
    record = {
        "stage": f"decision-a-{verdict}",
        "windowsClosed": windows,
        "evidence": ADR,
    }
    return {
        RECORD: json.dumps(record),
        ADR: f"# Screen value\n\nVerdict on pmqtu-1a: {verdict}, some_reason.\n",
    }


@pytest.fixture
def repo(tmp_path):
    root = (tmp_path / "repo").resolve()
    root.mkdir()
    git(root, "init", "-q", "-b", "design/omlx-axi-skills")
    script = root / "skills/omlx-axi-navigator/stage.py"
    script.parent.mkdir(parents=True)
    shutil.copy(SCRIPT, script)
    commit(root, {PLAN: "# WP1\n", RECORD: json.dumps(WP1)})
    return root


def run(script, cwd):
    result = subprocess.run(
        [sys.executable, str(script)], cwd=cwd, capture_output=True, text=True
    )
    fields = dict(line.split(": ", 1) for line in result.stdout.splitlines())
    return result.returncode, fields


def stage(root):
    return run(root / "skills/omlx-axi-navigator/stage.py", root)


def test_wp1_names_the_operators_step(repo):
    assert stage(repo) == (
        0,
        {
            "stage": "wp1",
            "next": "Collect ordinary test runs and usage records until the window "
            "closes, then read the verdict (omlx-axi-value-screen)",
            "owner": "operator",
            "forbidden": "model loads, services, settings, runtime code, "
            "collection-window changes and any later package",
            "windowsClosed": "0",
            "evidence": PLAN,
            "root": str(repo),
        },
    )


def test_an_installed_link_reports_the_same_stage_from_another_worktree(repo, tmp_path):
    other = tmp_path / "other"
    git(repo, "worktree", "add", "-q", "-b", "feature", str(other))
    shutil.rmtree(other / "skills")
    (other / RECORD).unlink()
    link = tmp_path / "installed"
    link.symlink_to(repo / "skills/omlx-axi-navigator")
    assert run(link / "stage.py", other) == stage(repo)


@pytest.mark.parametrize(
    ("verdict", "windows", "owner", "action"),
    [
        ("stop", 1, "nobody", "None: omlx-axi runtime work ends here"),
        (
            "candidate",
            1,
            "user",
            "Decide the open design proposals, then have the WP1 findings assigned "
            "to WP2 reviewed before a WP2 plan is written",
        ),
        (
            "inconclusive",
            1,
            "operator",
            "Choose one more collection window or stop (omlx-axi-value-screen)",
        ),
        (
            "inconclusive",
            2,
            "operator",
            "Choose stop or approve a new plan: the one extra window is used",
        ),
    ],
)
def test_a_recorded_verdict_sets_the_next_step(repo, verdict, windows, owner, action):
    commit(repo, decision(verdict, windows))
    code, fields = stage(repo)
    assert (code, fields["stage"], fields["owner"], fields["next"]) == (
        0,
        f"decision-a-{verdict}",
        owner,
        action,
    )


def test_an_uncommitted_edit_changes_nothing(repo):
    before = stage(repo)
    for name, text in decision("candidate").items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    assert stage(repo) == before


CANDIDATE = decision("candidate")
UNKNOWN = {
    "malformed": ({RECORD: "{"}, f"{RECORD} is not valid JSON"),
    "extra field": (
        {RECORD: json.dumps({**WP1, "note": "ok"})},
        f"{RECORD} must hold stage, windowsClosed and evidence only",
    ),
    "later package": (
        {RECORD: json.dumps({**WP1, "stage": "wp2"})},
        "no rule covers stage 'wp2'",
    ),
    "third window": (
        decision("inconclusive", 3),
        "windowsClosed 3 does not fit decision-a-inconclusive",
    ),
    "verdict before a window closed": (
        decision("candidate", 0),
        "windowsClosed 0 does not fit decision-a-candidate",
    ),
    "verdict without a decision record": (
        {
            RECORD: json.dumps(
                {**WP1, "stage": "decision-a-candidate", "windowsClosed": 1}
            )
        },
        "evidence for decision-a-candidate must be a record in docs/adr",
    ),
    "decision record not committed": (
        {RECORD: CANDIDATE[RECORD]},
        f"cannot read {ADR} on branch design/omlx-axi-skills",
    ),
    "record and decision disagree": (
        {**CANDIDATE, ADR: decision("stop")[ADR]},
        f"{ADR} does not record exactly one verdict for decision-a-candidate",
    ),
    "two verdicts": (
        {**CANDIDATE, ADR: CANDIDATE[ADR] + decision("stop")[ADR]},
        f"{ADR} does not record exactly one verdict for decision-a-candidate",
    ),
    "superseded decision": (
        {**CANDIDATE, ADR: "Status: Superseded.\n" + CANDIDATE[ADR]},
        f"{ADR} is superseded",
    ),
}


@pytest.mark.parametrize("case", UNKNOWN)
def test_a_record_that_cannot_be_trusted_is_unknown(repo, case):
    files, reason = UNKNOWN[case]
    commit(repo, files)
    assert stage(repo) == (
        1,
        {
            "stage": "unknown",
            "reason": reason,
            "next": "Stop and ask the user to correct the record",
            "owner": "user",
        },
    )


def test_a_missing_branch_is_unknown(repo):
    git(repo, "branch", "-m", "renamed")
    code, fields = stage(repo)
    assert (code, fields["reason"]) == (
        1,
        f"cannot read {RECORD} on branch design/omlx-axi-skills",
    )
