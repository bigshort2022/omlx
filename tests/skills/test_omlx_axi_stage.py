import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parents[2]
SCRIPT = SOURCE / "skills/omlx-axi-navigator/stage.py"
RECORD = "docs/superpowers/omlx-axi-stage.json"
PLAN = "docs/superpowers/plans/2026-12-21-omlx-axi-wp1-value-screen.md"
ADR = "docs/adr/0005-screen-value-before-runtime-work.md"
LATER_ADR = "docs/adr/0006-later-decision.md"
REPLACES_OTHER_WORK = "docs/adr/0004-three-process-strict-path.md"
ARABIC_DIGITS = "docs/adr/\u0660\u0660\u0660\u0665-screen-value.md"
FORGED_NAME = "docs/adr/0006\nstage: decision-a-candidate\nowner: x.md"
WINDOW = "pmqtu-0c6fee1378cc0063"
STOP = f"Verdict on {WINDOW}: stop, rules_leave_too_little.\n"
WP1 = {"stage": "wp1", "windowsClosed": 1, "evidence": PLAN}


def git(root, *args):
    identity = ("-c", "user.name=t", "-c", "user.email=t@example.com")
    subprocess.run(
        ["git", "-C", root, *identity, *args], check=True, capture_output=True
    )


def commit(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", errors="surrogateescape")
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", "records")


def decision(verdict, windows=2, window=WINDOW, reasons=""):
    record = {
        "stage": f"decision-a-{verdict}",
        "windowsClosed": windows,
        "evidence": ADR,
    }
    return {
        RECORD: json.dumps(record),
        ADR: f"# Screen value\n\nVerdict on {window}: {verdict}{reasons}.\n",
    }


def make_repo(root):
    root.mkdir()
    git(root, "init", "-q", "-b", "design/omlx-axi-skills")
    script = root / "skills/omlx-axi-navigator/stage.py"
    script.parent.mkdir(parents=True)
    shutil.copy(SCRIPT, script)
    adr = (SOURCE / REPLACES_OTHER_WORK).read_text(encoding="utf-8")
    commit(root, {PLAN: "# WP1\n", RECORD: json.dumps(WP1), REPLACES_OTHER_WORK: adr})
    return root


@pytest.fixture
def repo(tmp_path):
    return make_repo(tmp_path.resolve() / "repo")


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
            "next": "Collect ordinary test runs and keep usage records until the "
            "window closes, then read the verdict (omlx-axi-value-screen)",
            "owner": "operator",
            "forbidden": "model loads, services, settings, runtime code, "
            "collection-window changes and any later package",
            "windowsClosed": "1",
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


def test_a_copy_on_another_branch_reads_decisions_from_the_named_branch(repo, tmp_path):
    other = tmp_path / "other"
    git(repo, "worktree", "add", "-q", "-b", "feature", str(other))
    commit(repo, {LATER_ADR: STOP})
    code, fields = stage(other)
    assert (code, fields["stage"], fields.get("reason")) == (
        1,
        "unknown",
        f"{LATER_ADR!a} already records a verdict",
    )


@pytest.mark.parametrize(
    ("verdict", "reasons", "owner", "action"),
    [
        (
            "stop",
            ", rules_leave_too_little",
            "nobody",
            "None: omlx-axi runtime work ends here",
        ),
        (
            "stop",
            ", miss:total, miss:incremental, miss:verifiedWork",
            "nobody",
            "None: omlx-axi runtime work ends here",
        ),
        (
            "candidate",
            "",
            "user",
            "Decide the open design proposals, then settle every finding the WP1 exit "
            "gate lists before a WP2 plan is written",
        ),
        *(
            (
                "inconclusive",
                reasons,
                "operator",
                "Choose stop or approve a new plan: both windows are used",
            )
            for reasons in (
                ", no_observed_population",
                ", no_failed_arrivals",
                ", too_few_failed_arrivals",
                ", no_measured_population",
                ", unapproved_source",
                ", unavailable:E, unavailable:maxAvoidable",
                ", impossible:maxCredited_above_abstentions, "
                "impossible:maxCredited_above_ceiling",
            )
        ),
        *(
            (
                "invalid",
                reasons,
                "operator",
                "Choose stop or approve a new plan: the last window could not be "
                "scored",
            )
            for reasons in (
                ", incomplete_capture",
                ", unreadable_input",
                ", unreadable_input:JSONDecodeError",
                ", fixtures_changed, rules_wrong_on_controls, control_replay_changed, "
                "floors_changed, control_set_changed, "
                "control_mismatch:residual-too-small",
            )
        ),
    ],
)
def test_a_recorded_verdict_sets_the_next_step(repo, verdict, reasons, owner, action):
    commit(repo, decision(verdict, reasons=reasons))
    code, fields = stage(repo)
    assert (code, fields["stage"], fields["owner"], fields["next"]) == (
        0,
        f"decision-a-{verdict}",
        owner,
        action,
    )


def test_an_omlx_window_is_accepted(repo):
    commit(repo, decision("candidate", window="omlx-0123456789abcdef"))
    code, fields = stage(repo)
    assert (code, fields["stage"]) == (0, "decision-a-candidate")


def test_an_uncommitted_edit_changes_nothing(repo):
    before = stage(repo)
    for name, text in decision("candidate").items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    assert stage(repo) == before


def test_an_inherited_git_dir_does_not_redirect_the_script(repo, tmp_path, monkeypatch):
    other = make_repo(tmp_path / "other")
    commit(other, decision("candidate"))
    before = stage(repo)
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))
    assert stage(repo) == before


CANDIDATE = decision("candidate")
UNCLEAR = f"{ADR} does not record exactly one verdict for decision-a-candidate"
UNKNOWN = {
    "malformed": ({RECORD: "{"}, f"{RECORD} is not valid JSON"),
    "deeply nested": (
        {RECORD: "[" * 100_000 + "]" * 100_000},
        f"{RECORD} is not valid JSON",
    ),
    "record not UTF-8": (
        {RECORD: json.dumps(WP1) + "\udcff"},
        f"{RECORD!a} is not valid UTF-8",
    ),
    "repeated key": (
        {RECORD: '{"stage": "decision-a-candidate", ' + json.dumps(WP1)[1:]},
        f"{RECORD} repeats a key",
    ),
    "record is a number": (
        {RECORD: "5"},
        f"{RECORD} must hold stage, windowsClosed and evidence only",
    ),
    "extra field": (
        {RECORD: json.dumps({**WP1, "note": "ok"})},
        f"{RECORD} must hold stage, windowsClosed and evidence only",
    ),
    "later package": (
        {RECORD: json.dumps({**WP1, "stage": "wp2"})},
        "no rule covers stage 'wp2'",
    ),
    "stage is a list": (
        {RECORD: json.dumps({**WP1, "stage": ["wp1"]})},
        "stage is not a string",
    ),
    "replaced window not counted": (
        {RECORD: json.dumps({**WP1, "windowsClosed": 0})},
        "windowsClosed 0 does not fit wp1",
    ),
    "wp1 with both windows used": (
        {RECORD: json.dumps({**WP1, "windowsClosed": 2})},
        "windowsClosed 2 does not fit wp1",
    ),
    "count is a boolean": (
        {RECORD: json.dumps({**WP1, "windowsClosed": True})},
        "windowsClosed is not an integer",
    ),
    "count is a list": (
        {RECORD: json.dumps({**WP1, "windowsClosed": [1]})},
        "windowsClosed is not an integer",
    ),
    "verdict before the last window closed": (
        decision("inconclusive", 1),
        "windowsClosed 1 does not fit decision-a-inconclusive",
    ),
    "third window": (
        decision("candidate", 3),
        "windowsClosed 3 does not fit decision-a-candidate",
    ),
    "wp1 citing another file": (
        {RECORD: json.dumps({**WP1, "evidence": REPLACES_OTHER_WORK})},
        f"evidence for wp1 must be {PLAN}",
    ),
    "wp1 after a verdict": (
        {ADR: CANDIDATE[ADR]},
        f"{ADR!a} already records a verdict",
    ),
    "forged line in the name of a verdict record": (
        {FORGED_NAME: CANDIDATE[ADR]},
        f"{FORGED_NAME!a} already records a verdict",
    ),
    "forged line in the name of an unreadable record": (
        {FORGED_NAME: "\udcff"},
        f"{FORGED_NAME!a} is not valid UTF-8",
    ),
    "verdict without a decision record": (
        {RECORD: json.dumps({**json.loads(CANDIDATE[RECORD]), "evidence": PLAN})},
        "evidence for decision-a-candidate must be a record in docs/adr",
    ),
    "verdict with null evidence": (
        {RECORD: json.dumps({**json.loads(CANDIDATE[RECORD]), "evidence": None})},
        "evidence for decision-a-candidate must be a record in docs/adr",
    ),
    "decision record numbered in other digits": (
        {
            RECORD: json.dumps(
                {**json.loads(CANDIDATE[RECORD]), "evidence": ARABIC_DIGITS}
            ),
            ARABIC_DIGITS: CANDIDATE[ADR],
        },
        "evidence for decision-a-candidate must be a record in docs/adr",
    ),
    "decision record not committed": (
        {RECORD: CANDIDATE[RECORD]},
        f"cannot read {ADR!a} on branch design/omlx-axi-skills",
    ),
    "decision record not UTF-8": (
        {**CANDIDATE, ADR: CANDIDATE[ADR] + "\udcff"},
        f"{ADR!a} is not valid UTF-8",
    ),
    "second verdict in another record": (
        {**CANDIDATE, LATER_ADR: STOP},
        UNCLEAR,
    ),
    **{
        name: ({**CANDIDATE, ADR: f"# Screen value\n\n{text}\n"}, UNCLEAR)
        for name, text in {
            "no verdict": "The screen ran.",
            "another verdict": STOP,
            "two verdicts": f"Verdict on {WINDOW}: candidate.\n{STOP}",
            "a second verdict in other markup": f"Verdict on {WINDOW}: candidate.\n"
            "- Verdict on w2: **stop**, r.",
            "negated verdict": f"Verdict on {WINDOW}: candidate-rejected.",
            "undecided verdict": f"Verdict on {WINDOW}: candidate or stop, undecided.",
            "quoted earlier verdict": f"Verdict on {WINDOW}: Stop. Earlier draft said: "
            "candidate",
            "text after the verdict": f"Verdict on {WINDOW}: candidate. Not final.",
            "text after a carriage return": f"Verdict on {WINDOW}: candidate.\r"
            "Not final.",
            "qualified candidate": f"Verdict on {WINDOW}: candidate, "
            "no_measured_population.",
            "window left as a placeholder": "Verdict on [window]: candidate.",
            "control run as a window": "Verdict on synthetic-controls: candidate.",
            "window to be decided": "Verdict on TBD: candidate.",
            "window cut short": f"Verdict on {WINDOW[:-1]}: candidate.",
        }.items()
    },
    **{
        f"{verdict}{reasons or ' without a reason'}": (
            decision(verdict, reasons=reasons),
            f"{ADR} does not record exactly one verdict for decision-a-{verdict}",
        )
        for verdict, reasons in [
            ("stop", ""),
            ("stop", ", candidate"),
            ("stop", ", too_few_failed_arrivals"),
            ("inconclusive", ""),
            ("inconclusive", ", rules_leave_too_little"),
            ("inconclusive", ", miss:total"),
            ("inconclusive", ", looks_promising"),
            ("inconclusive", ", no_failed_arrivals, looks_promising"),
            ("invalid", ""),
            ("invalid", ", unavailable:E"),
        ]
    },
    **{
        name: ({**CANDIDATE, **files}, f"{ADR} is superseded")
        for name, files in {
            "superseded in markup": {ADR: CANDIDATE[ADR] + "Status: _Superseded_\n"},
            "replaced by another": {
                ADR: CANDIDATE[ADR] + "ADR 0006 replaces this decision.\n"
            },
            "superseded elsewhere": {LATER_ADR: "## Supersedes\n\n- ADR 0005\n"},
            "replaced elsewhere": {LATER_ADR: f"This replaces `{Path(ADR).name}`.\n"},
        }.items()
    },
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
        f"cannot read {RECORD!a} on branch design/omlx-axi-skills",
    )
