# omlx-axi WP1 Offline Value Screen Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Decide from tested code and real runner outcomes, without running a model, whether local inference can add enough after deterministic rules to justify building the delegation runtime.

**Architecture:** One dependency-free rules module (`omlx/worker_triage.py`), one contract validator (`omlx/worker_contract.py`) and a small standard-library package (`omlx/worker_eval/`) that replays rules, bounds recovery, credits arrivals, sizes the confirmation study and ingests JUnit output. A single command prints a payload-free verdict. Nothing here touches the server, scheduler, gateway or a GPU.

**Tech Stack:** Python 3.11–3.13 standard library (`json`, `fractions`, `math`, `argparse`, `xml.etree`), pytest, ruff. No MLX, network or model.

---

**Status:** Executable now. This is the only package of the [2026-12-18 plan](2026-12-18-omlx-axi.md) that needs no runtime work: every later package waits for this screen. The target architecture is the [three-process path](../../adr/0004-three-process-strict-path.md). The [design](../specs/2026-12-16-omlx-axi-design.md) stays normative.

## Why WP1 is replanned

The 2026-12-18 plan stated the M0 value gate (Task 1A) but could not run it reproducibly:

- Task 1A's screen was a 42-line script inside the plan. It had no file, test or command, and it printed `wrong` without failing on it.
- The scorer that Task 1A needs (`omlx/eval/worker_outcomes.py`) was first created by Task 15C in WP6, after the runtime it is meant to justify.
- Every passing number is synthetic. The archived evidence in `../omlx/omlx-*.json` records `structured_runner_result_markers_found: 0` and four `stop` decisions. No task produces a real population.
- `omlx/eval/__init__.py` imports 17 modules, including every benchmark, so a "portable, offline" scorer placed there inherits their dependencies.

This plan fixes those four defects and adds one decision rule the original lacks: **verified local work cannot exceed the share of arrivals that rules leave unresolved.** Rule resolutions earn no model credit, so if the frozen rules abstain on fewer than 25% of real failures the class cannot pass, and no inference is needed to know it.

### How the tasks follow the three-process design

Tasks 1–4 and 6–8 do not depend on the process layout. Task 0 and Tasks 5, 9 and 10 below already carry these choices:

- **Task 0.** The fixtures are aligned before any code reads them: `serviceIdentities`, `dispatchScope` without `maxUses`, `rejectedEffects` of `{"dispatches": 0, "inferenceStarts": 0}`, `runtime.engine` of `VLMBatchedEngine`, `worker_dispatch` in `compatibility.R5`, and `trialPolicy.confirmationRepeats` of 1.
- **Task 5.** The design has no all-repeats-pass quality gate: the harm and workflow comparisons use one greedy run per task per arm, and model quality is reported, not gated. `confirmation_load` is therefore sized with `repeats=1`: 745 arm observations, 298 local invocations for arms B and C, 25 operator-opened hours and 5 days at the personal caps. The path harm comparison adds 298 paired runs.
- **Tasks 9–10.** Nothing is signed and no grant exists. A qualification record names six service identities: `operator`, `parent`, `client`, `supervisor`, `server` and `serviceAccount`. A spent dispatch record is single-use by construction.

### What this plan replaces

| 2026-12-18 plan | Here |
| --- | --- |
| Task 1A inline script | Tasks 1–3 and 8 |
| Task 1: freeze the task contract, `qualification.json` and `worker_v1.json` | Tasks 9–10, which add the consuming tests those fixtures lack |
| Task 15B: "apply the frozen rules" | Task 1; Task 15B later adds the checker to the same module |
| Task 15C step 1 and Task 16A's arithmetic and decision tests | Tasks 3–5 |
| Task 16: reject family overlap, verify sample sizes | Tasks 5–6 |
| `omlx/eval/worker_outcomes.py`, `tests/test_worker_outcomes.py` | `omlx/worker_eval/`; later packages extend these modules |

## Corrections the later package plans must carry

Write one plan per work package, in this format, only when the preceding gate passes. Each must resolve the findings assigned to it before its first task.

| # | Finding | Evidence | Required change | Package |
| --- | --- | --- | --- | --- |
| 1 | Steps are not executable | 199 unchecked steps, 12 code blocks, 18 new source modules of which two have any specified signature | Bite-sized steps with complete code, as below | All |
| 2 | Anchors mix two trees | `_live_prefix_len`, `_publish_live_prefix` and `bypass_prefix_cache` are absent at `19d25029`; line numbers refer to `2dc5fa69`; reconciliation will move both | Write against the frozen reconciled SHA; anchor by symbol, not line | WP3 |
| 3 | M1 adds production code before its own gate | Task 2 creates `omlx/worker_supervisor.py` and `omlx/worker_queue.py` while the milestone says "before production changes" | Keep probes under `tests/probes/` until the gate passes | WP2 |
| 4 | Isolation rests on an account nobody has created | Operator, parent and other agents share one UID on a personal Mac; `getpeereid` cannot tell them apart, and the supervisor and server need a dedicated service account | First WP2 step: create or verify the service account and record the privilege it needs; without it record the host as single-principal and stop before T1-P | WP2 |
| 5 | Callers sharing a UID are one principal | Peer credentials identify a UID, not an agent | State the required caller OS accounts, or bind a trusted parent-owned channel, and prove the refusal of a second UID in the probe | WP2, WP5 |
| 6 | Durable windows ignore reboot | The design handles sleep with a power assertion and wake detection; hourly and daily accounting windows must still survive restart | Key durable windows to a clock that survives reboot and test a restart mid-window | WP5 |
| 7 | AXI conformance has no reference | `axi-toolkit` at `38e4406` never contained `docs/contracts/wire-v1.md`, `docs/contracts/result.schema.json` or `SPEC-quality-evals.md`; only local draft digests exist | Obtain and pin an approved immutable revision of each before Task 1 passes; claim no conformance until then | WP2, WP6 |
| 8 | Two budget pairs | The contract fixes 256 tokens and 30 s; Task 11B's control uses 2,048 tokens and 120 s | Name the single pair M6 exercises; derive every fixture from it | WP5 |
| 9 | Unknown outcome halts a one-principal deployment | One unresolved outcome blocks the job and the principal | Write the `omlx-operator reconcile` runbook and test it against sleep, server restart and a lost reply | WP5 |
| 10 | Task order contradicts task numbers | 11A needs 11B's ledger and 15B's checker; 15A's test needs 15B | Renumber by dependency; one file list per task | WP5, WP6 |
| 11 | Real-parent gates cannot run in CI | Task 15A forbids test doubles and needs interactive approval | Manual runbook with an evidence template; keep it out of the pytest gate | WP6 |
| 12 | T2 may be unreachable | See [Task 5](#task-5-bound-the-confirmation-study): 149 independent groups with zero harms (236 with one), 298 local invocations for arms B and C plus 298 harm-comparison runs, 5 days of each at the personal caps, at least 598 adjudicated verifier proposals | Make T1-P the planned end state; write the T2 plan only if the measured population can supply the groups | WP7 |
| 13 | "Worker" already means two other things | `tests/test_eval_worker_pool.py`, `tests/test_cluster_inference_worker.py` | Decide the prefix once before WP2 adds twenty more files | WP2 |
| 14 | Two scorers will drift | `mlx-bench-axi` specifies a shared Rust scorer; this repository scores in Python | Treat `tests/fixtures/worker/` as the conformance corpus that every scorer must reproduce | WP7 |

## File structure

| File | Responsibility |
| --- | --- |
| `omlx/worker_triage.py` | Frozen rules: one category or an abstention. Arm D and, later, the pre-dispatch route |
| `omlx/worker_contract.py` | Refuse any task contract but the approved one; list why a qualification record is incomplete |
| `omlx/worker_eval/__init__.py` | Package marker. Imports nothing |
| `omlx/worker_eval/replay.py` | Replay rules over a labeled manifest; compute the local work ceiling |
| `omlx/worker_eval/recovery.py` | Total, rules and incremental recovery; optimistic B; payback; cost per success |
| `omlx/worker_eval/credit.py` | One credit per parent arrival; checker rates against withheld truth |
| `omlx/worker_eval/bounds.py` | Wilson and exact bounds; the sample and calendar cost of confirmation |
| `omlx/worker_eval/splits.py` | Independent groups per split; reasons a trial policy cannot fund live work |
| `omlx/worker_eval/junit.py` | Trusted JUnit output to rule events, one arrival per failed test |
| `omlx/worker_eval/screen.py` | The WP1 command and its verdict |
| `tests/test_worker_*.py` | One test file per module, plus `tests/test_worker_fixtures.py` for fixture integrity |

Each module is written whole in one task. No task edits another task's module.

## Working convention

Run every command from the repository root inside the development environment (`make dev-no-kernels`). The system `python3` on the design Mac is 3.15, outside the supported `>=3.11,<3.14`. The new modules use only the standard library, but `tests/conftest.py` imports `mlx.core`, so pytest collects these tests only where MLX is installed.

For a new module the intended first failure is `ModuleNotFoundError` naming that module. Any other collection error, such as a syntax error or a missing fixture, is not the intended failure: fix the test first. Commit after each green task. Never commit runner output, population files or screen results.

## Task 0: Pin the synthetic fixtures

**Files:**
- Commit: `tests/fixtures/worker_v1.json`, `tests/fixtures/worker/manifest.json`, `tests/fixtures/worker/oracles.json`, `tests/fixtures/worker/contracts/triage.json`, `tests/fixtures/worker/contracts/qualification.json`, `tests/fixtures/worker/economics/screen.json`

- [ ] **Step 1: Confirm the six fixtures exist and parse**

Run: `python -c "import json,pathlib; [json.loads(p.read_text()) for p in [pathlib.Path('tests/fixtures/worker_v1.json'), *pathlib.Path('tests/fixtures/worker').rglob('*.json')]]; print('ok')"`
Expected: `ok`

- [ ] **Step 2: Commit them unchanged**

```sh
git add tests/fixtures/worker_v1.json tests/fixtures/worker
git commit -m "test(worker): add synthetic delegation fixtures"
```

- [ ] **Step 3: Align the fixtures with the three-process design**

Each replacement must match exactly once. The script changes no other byte, which matters because Task 8 pins the digest of `economics/screen.json`.

```sh
python - <<'EOF'
from pathlib import Path

root = Path("tests/fixtures")
edits = {
    "worker/economics/screen.json": [
        ('"confirmationRepeats": 3', '"confirmationRepeats": 1'),
    ],
    "worker/contracts/triage.json": [
        (
            '"rejectedEffects": {"grants": 0, "launches": 0, "inferenceStarts": 0}',
            '"rejectedEffects": {"dispatches": 0, "inferenceStarts": 0}',
        ),
    ],
    "worker/contracts/qualification.json": [
        (
            '"signedIdentities": {"operator": null, "parent": null, "worker": null, '
            '"supervisor": null, "gateway": null, "server": null}',
            '"serviceIdentities": {"operator": null, "parent": null, "client": null, '
            '"supervisor": null, "server": null, "serviceAccount": null}',
        ),
        ('"engine": "BatchedEngine"', '"engine": "VLMBatchedEngine"'),
        (
            '"interfaces": ["server", "gateway", "worker_supervisor"]',
            '"interfaces": ["server", "worker_dispatch", "worker_supervisor"]',
        ),
    ],
    "worker_v1.json": [
        ('"grantScope": {', '"dispatchScope": {'),
        (', "maxUses": 1', ""),
    ],
}
for name, pairs in edits.items():
    path = root / name
    text = path.read_text()
    for old, new in pairs:
        assert text.count(old) == 1, (name, old)
        text = text.replace(old, new)
    path.write_text(text)
EOF
shasum -a 256 tests/fixtures/worker/economics/screen.json
```

Expected: `203f475a99151516e5fd04d025473d347d27505d1b0e10f53597c2cf58e263ab  tests/fixtures/worker/economics/screen.json`

- [ ] **Step 4: Commit the aligned fixtures**

```sh
git add tests/fixtures/worker_v1.json tests/fixtures/worker
git commit -m "test(worker): align delegation fixtures with the three-process design"
```

## Task 1: Classify with frozen rules only

**Files:**
- Create: `omlx/worker_triage.py`
- Test: `tests/test_worker_triage.py`

- [ ] **Step 1: Write the failing test**

```python title="tests/test_worker_triage.py"
# SPDX-License-Identifier: Apache-2.0
"""Rules-only triage (arm D): resolve only on one recognized failure cause."""

from omlx.worker_triage import classify_by_rules

RULES = {
    "state": "failed",
    "exactMatches": {
        "AssertionError": "assertion",
        "TimeoutError": "timeout",
        "ModuleNotFoundError": "dependency",
    },
}


def classify(events, test):
    return classify_by_rules(events, test=test, rules=RULES)


def test_single_recognized_failure_resolves():
    assert classify([("sum", "failed", "AssertionError")], "sum") == "assertion"


def test_repeated_same_cause_resolves():
    events = [("sort", "failed", "AssertionError")] * 2
    assert classify(events, "sort") == "assertion"


def test_conflicting_causes_abstain():
    events = [
        ("fetch", "failed", "AssertionError"),
        ("fetch", "failed", "TimeoutError"),
    ]
    assert classify(events, "fetch") is None


def test_unrecognized_diagnostic_abstains_even_beside_a_known_one():
    events = [
        ("rows", "failed", "expected three rows"),
        ("rows", "failed", "AssertionError"),
    ]
    assert classify(events, "rows") is None
    assert classify(events[:1], "rows") is None


def test_other_tests_and_non_failed_states_do_not_vote():
    events = [
        ("slow", "passed", "TimeoutError"),
        ("parser", "stdout", "Report TimeoutError"),
        ("auth", "failed", "AssertionError"),
        ("count", "failed", "ModuleNotFoundError"),
    ]
    assert classify(events, "count") == "dependency"


def test_no_failed_event_for_the_test_abstains():
    assert classify([("other", "failed", "AssertionError")], "missing") is None
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest -q tests/test_worker_triage.py`
Expected: FAIL with `ModuleNotFoundError: No module named 'omlx.worker_triage'`

- [ ] **Step 3: Write the implementation**

```python title="omlx/worker_triage.py"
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
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `python -m pytest -q tests/test_worker_triage.py`
Expected: PASS, `6 passed`

- [ ] **Step 5: Commit**

```sh
git add omlx/worker_triage.py tests/test_worker_triage.py
git commit -m "feat(worker): classify CI failures with frozen rules only"
```

## Task 2: Replay arm D and compute the local work ceiling

**Files:**
- Create: `omlx/worker_eval/__init__.py`, `omlx/worker_eval/replay.py`
- Test: `tests/test_worker_replay.py`

- [ ] **Step 1: Write the failing test**

```python title="tests/test_worker_replay.py"
# SPDX-License-Identifier: Apache-2.0
"""Replaying rules over the development controls and scoring the replay."""

import json
from fractions import Fraction
from pathlib import Path

import pytest

from omlx.worker_eval.replay import expand_case, replay_manifest, summarize

FIXTURES = Path(__file__).parent / "fixtures" / "worker"


def load(name):
    return json.loads((FIXTURES / name).read_text())


def test_development_controls_replay_matches_scorer_only_labels():
    summary = summarize(
        replay_manifest(load("manifest.json")),
        load("oracles.json")["classification"],
    )
    assert summary == {
        "arrivals": 15,
        "resolved": 9,
        "wrong": 0,
        "abstained": 6,
        "localWorkCeiling": Fraction(2, 5),
    }


def test_padding_is_inserted_at_the_declared_position_and_never_votes():
    manifest = load("manifest.json")
    cases = {case["group"]: case for case in manifest["classification"]}
    padding = manifest["padding"]
    unit, copies = padding["unit"], padding["copiesPerLongCase"]

    late = expand_case(cases["late-error"], padding)
    assert late[:copies] == [unit] * copies
    assert late[copies:] == cases["late-error"]["events"]

    early = expand_case(cases["early-error"], padding)
    assert early[:1] == cases["early-error"]["events"]
    assert early[1:] == [unit] * copies

    assert expand_case(cases["equality"], padding) == cases["equality"]["events"]
    results = replay_manifest(manifest)
    assert (results["late-error"], results["early-error"]) == ("assertion", "dependency")


def test_a_wrong_rule_is_counted_not_hidden():
    results = {"a": "timeout", "b": None, "c": "assertion"}
    truth = {"a": "assertion", "b": "other", "c": "assertion"}
    assert summarize(results, truth) == {
        "arrivals": 3,
        "resolved": 1,
        "wrong": 1,
        "abstained": 1,
        "localWorkCeiling": Fraction(1, 3),
    }


def test_label_coverage_mismatch_and_duplicate_groups_are_errors():
    with pytest.raises(ValueError, match="different groups"):
        summarize({"a": None}, {"b": "other"})
    manifest = load("manifest.json")
    manifest["classification"].append(manifest["classification"][0])
    with pytest.raises(ValueError, match="duplicate group"):
        replay_manifest(manifest)


def test_no_arrivals_has_no_ceiling():
    assert summarize({}, {})["localWorkCeiling"] is None
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest -q tests/test_worker_replay.py`
Expected: FAIL with `ModuleNotFoundError: No module named 'omlx.worker_eval'`

- [ ] **Step 3: Write the implementation**

```python title="omlx/worker_eval/__init__.py"
# SPDX-License-Identifier: Apache-2.0
"""Offline, payload-free evaluation of local delegation. Standard library only."""
```

```python title="omlx/worker_eval/replay.py"
# SPDX-License-Identifier: Apache-2.0
"""Replay arm D over labeled arrivals and bound what inference can add."""

from __future__ import annotations

from collections.abc import Mapping
from fractions import Fraction

from omlx.worker_triage import classify_by_rules


def expand_case(case: Mapping, padding: Mapping) -> list:
    """Return a case's events with its unrelated padding inserted."""
    events = list(case["events"])
    if "padAt" in case:
        at = case["padAt"]
        events[at:at] = [padding["unit"]] * padding["copiesPerLongCase"]
    return events


def replay_manifest(manifest: Mapping) -> dict[str, str | None]:
    """Classify every manifest case with the frozen rules only."""
    results: dict[str, str | None] = {}
    for case in manifest["classification"]:
        if case["group"] in results:
            raise ValueError(f"duplicate group: {case['group']}")
        events = expand_case(case, manifest.get("padding", {}))
        results[case["group"]] = classify_by_rules(
            events, test=case["test"], rules=manifest["rules"]
        )
    return results


def summarize(results: Mapping[str, str | None], truth: Mapping[str, str]) -> dict:
    """Score a rules replay against scorer-only labels.

    ``resolved`` counts only resolutions that match their label; ``wrong``
    counts the rest. ``localWorkCeiling`` is the largest share of
    answer-required arrivals that local inference could ever be credited
    with. Rule resolutions earn no model credit, so only abstentions
    remain.
    """
    if results.keys() != truth.keys():
        raise ValueError("replay and labels cover different groups")
    arrivals = len(results)
    abstained = sum(value is None for value in results.values())
    wrong = sum(
        value is not None and value != truth[group]
        for group, value in results.items()
    )
    return {
        "arrivals": arrivals,
        "resolved": arrivals - abstained - wrong,
        "wrong": wrong,
        "abstained": abstained,
        "localWorkCeiling": Fraction(abstained, arrivals) if arrivals else None,
    }
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `python -m pytest -q tests/test_worker_replay.py`
Expected: PASS, `5 passed`

- [ ] **Step 5: Commit**

```sh
git add omlx/worker_eval/__init__.py omlx/worker_eval/replay.py tests/test_worker_replay.py
git commit -m "feat(worker): replay rules and bound credited local work"
```

## Task 3: Measure recovery against both baselines

Total recovery is `1 - B/A`, the rules' share is `1 - E/A` and what inference adds is `1 - B/E`. They are not additive. Fractions keep the exact-floor cases exact.

**Files:**
- Create: `omlx/worker_eval/recovery.py`
- Test: `tests/test_worker_recovery.py`

- [ ] **Step 1: Write the failing test**

```python title="tests/test_worker_recovery.py"
# SPDX-License-Identifier: Apache-2.0
"""Recovery against the current parent (A) and rules plus parent (E)."""

import json
from fractions import Fraction
from pathlib import Path

from omlx.worker_eval.recovery import (
    NEVER,
    break_even_months,
    cost_per_success,
    misses,
    recovery,
    screen_control,
    unavailable,
)

SCREEN = json.loads(
    (Path(__file__).parent / "fixtures/worker/economics/screen.json").read_text()
)
FLOORS = SCREEN["thresholdsPercent"]
ENOUGH_WORK = {"verifiedWork": Fraction(1, 4)}
POPULATION = {
    "A": 90_000,
    "E": 80_000,
    "maxAvoidable": 10_000,
    "minOverhead": 2_000,
    "answerRequired": 20,
    "maxCredited": 5,
}
EVERY_FLOOR = ["total", "incremental", "verifiedWork"]


def test_rules_can_explain_most_of_a_large_total_reduction():
    shares = recovery(100_000, 70_000, 68_000)
    assert shares == {
        "total": Fraction(8, 25),
        "rules": Fraction(3, 10),
        "incremental": Fraction(1, 35),
    }
    assert round(float(shares["incremental"]) * 100, 2) == 2.86
    assert misses(shares | ENOUGH_WORK, FLOORS) == ["incremental"]


def test_every_synthetic_control_reproduces_its_recorded_decision():
    assert len(SCREEN["controls"]) == 4
    for control in SCREEN["controls"]:
        assert screen_control(control, FLOORS) == {
            "optimisticB": control["expectedOptimisticB"],
            "impossible": [],
            "misses": control["misses"],
            "unavailable": [],
        }, control["id"]


def test_the_exact_floor_passes_and_one_token_more_fails():
    exact = recovery(90_000, 80_000, 72_000) | ENOUGH_WORK
    assert misses(exact, FLOORS) == []
    short = recovery(90_000, 80_000, 72_001) | ENOUGH_WORK
    assert misses(short, FLOORS) == ["total", "incremental"]


def test_a_negative_gain_is_a_miss_not_an_error():
    shares = recovery(10_000, 9_500, 10_000)
    assert shares["total"] == 0
    assert shares["incremental"] < 0
    assert misses(shares | ENOUGH_WORK, FLOORS) == ["total", "incremental"]
    assert recovery(100, 70, -50)["total"] is None


def test_zero_or_missing_baselines_are_unavailable_not_savings():
    shares = recovery(100, 0, 0) | ENOUGH_WORK
    assert shares["incremental"] is None
    assert unavailable(shares, FLOORS) == ["incremental"]
    assert misses(shares, FLOORS) == []
    assert recovery(None, 70, 68)["total"] is None
    assert unavailable(recovery(100, 70, 60), FLOORS) == ["verifiedWork"]


def test_impossible_inputs_block_every_floor():
    for change in ({"maxAvoidable": 100_000}, {"minOverhead": -1}, {"maxCredited": 500}):
        assert screen_control(POPULATION | change, FLOORS) == {
            "optimisticB": None,
            "impossible": list(change),
            "misses": [],
            "unavailable": EVERY_FLOOR,
        }, change
    negative_whole = screen_control(POPULATION | {"E": -5, "maxAvoidable": 0}, FLOORS)
    assert negative_whole["impossible"] == ["E"]


def test_unknown_inputs_are_unavailable_not_errors():
    for name in ("E", "maxAvoidable", "minOverhead"):
        assert screen_control(POPULATION | {name: None}, FLOORS) == {
            "optimisticB": None,
            "impossible": [],
            "misses": [],
            "unavailable": ["total", "incremental"],
        }, name
    absent = {key: value for key, value in POPULATION.items() if key != "maxCredited"}
    assert screen_control(absent, FLOORS)["unavailable"] == ["verifiedWork"]


def test_payback_needs_prices_and_a_positive_net_benefit():
    assert break_even_months(1000, 300, 50) == 4
    assert break_even_months(1000, 12.5, 2.5) == 100
    assert break_even_months(1000, 150, 200) is NEVER
    assert break_even_months(1000, 50, 50) is NEVER
    assert break_even_months(1000, None, 50) is None
    assert break_even_months(-1, 300, 50) is None
    assert break_even_months(1000, 100, -400) is None
    assert break_even_months(1000, 299.99, 50) == Fraction(100_000, 24_999)


def test_a_cheaper_first_pass_loses_after_redo():
    baseline = cost_per_success(18, 9)
    delegated = cost_per_success(15 + 4, 9)
    assert (baseline, delegated) == (2, Fraction(19, 9))
    assert delegated > baseline
    assert cost_per_success(19, 0) is None
    assert cost_per_success(None, 9) is None
    assert cost_per_success(18.5, 9) == Fraction(37, 18)
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest -q tests/test_worker_recovery.py`
Expected: FAIL with `ModuleNotFoundError: No module named 'omlx.worker_eval.recovery'`

- [ ] **Step 3: Write the implementation**

```python title="omlx/worker_eval/recovery.py"
# SPDX-License-Identifier: Apache-2.0
"""Capacity recovery against the current parent (A) and rules plus parent (E).

``None`` always means unavailable. It is never zero and never a pass.
"""

from __future__ import annotations

from collections.abc import Mapping
from fractions import Fraction

NEVER = "never"
POPULATION_FIELDS = (
    "A",
    "E",
    "maxAvoidable",
    "minOverhead",
    "answerRequired",
    "maxCredited",
)


def _exact(value) -> Fraction:
    """The number as written, so the float 0.1 is one tenth."""
    return Fraction(str(value)) if isinstance(value, float) else Fraction(value)


def ratio(numerator, denominator) -> Fraction | None:
    """Exact ratio, or ``None`` when the denominator cannot support one."""
    if numerator is None or denominator is None or denominator <= 0:
        return None
    return _exact(numerator) / _exact(denominator)


def recovery(a, e, b) -> dict[str, Fraction | None]:
    """Total (1 - B/A), rules (1 - E/A) and incremental (1 - B/E) recovery."""

    def saved(base, used):
        if base is None or used is None or used < 0:
            return None
        return ratio(base - used, base)

    return {"total": saved(a, b), "rules": saved(a, e), "incremental": saved(e, b)}


def optimistic_b(e, max_avoidable, min_overhead):
    """Best case for B: E less all avoidable work plus the least new overhead."""
    if None in (e, max_avoidable, min_overhead):
        return None
    return e - max_avoidable + min_overhead


def impossible(population: Mapping) -> list[str]:
    """Known inputs that cannot be true, in field order.

    No quantity is negative. Avoidable work cannot exceed E, and credited
    arrivals cannot exceed answer-required arrivals.
    """
    known = {name: population.get(name) for name in POPULATION_FIELDS}
    limits = {"maxAvoidable": known["E"], "maxCredited": known["answerRequired"]}

    def above_limit(name, value):
        limit = limits.get(name)
        return limit is not None and limit >= 0 and value > limit

    return [
        name
        for name, value in known.items()
        if value is not None and (value < 0 or above_limit(name, value))
    ]


def misses(shares: Mapping, floors_percent: Mapping[str, int]) -> list[str]:
    """Evaluated shares below their floor, in floor order."""
    return [
        name
        for name, floor in floors_percent.items()
        if shares.get(name) is not None and shares[name] * 100 < floor
    ]


def unavailable(shares: Mapping, floors_percent: Mapping[str, int]) -> list[str]:
    """Floors that cannot be evaluated. Each one blocks a pass."""
    return [name for name in floors_percent if shares.get(name) is None]


def screen_control(control: Mapping, floors_percent: Mapping[str, int]) -> dict:
    """Apply the floors to the most favorable outcome a population allows.

    Impossible inputs are not scored: every floor becomes unavailable.
    """
    wrong = impossible(control)
    b = None
    shares: dict = {}
    if not wrong:
        b = optimistic_b(
            control.get("E"), control.get("maxAvoidable"), control.get("minOverhead")
        )
        shares = recovery(control.get("A"), control.get("E"), b)
        shares["verifiedWork"] = ratio(
            control.get("maxCredited"), control.get("answerRequired")
        )
    return {
        "optimisticB": b,
        "impossible": wrong,
        "misses": misses(shares, floors_percent),
        "unavailable": unavailable(shares, floors_percent),
    }


def break_even_months(
    build_cost, monthly_benefit, monthly_ongoing
) -> Fraction | str | None:
    """Months to repay the build cost, as an exact fraction.

    ``None`` when a price is unknown or negative, so no monetary claim is
    made. ``NEVER`` when the monthly net benefit is not positive.
    """
    prices = (build_cost, monthly_benefit, monthly_ongoing)
    if None in prices or min(prices) < 0:
        return None
    net = _exact(monthly_benefit) - _exact(monthly_ongoing)
    return _exact(build_cost) / net if net > 0 else NEVER


def cost_per_success(spend, successes) -> Fraction | None:
    """All workflow spend, failures and redo included, per correct on-time result."""
    return ratio(spend, successes)
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `python -m pytest -q tests/test_worker_recovery.py`
Expected: PASS, `9 passed`

- [ ] **Step 5: Commit**

```sh
git add omlx/worker_eval/recovery.py tests/test_worker_recovery.py
git commit -m "feat(worker): score recovery against parent and rules baselines"
```

## Task 4: Credit each arrival once and audit the checker

**Files:**
- Create: `omlx/worker_eval/credit.py`
- Test: `tests/test_worker_credit.py`

- [ ] **Step 1: Write the failing test**

```python title="tests/test_worker_credit.py"
# SPDX-License-Identifier: Apache-2.0
"""Verified local work per parent arrival, and checker rates."""

from fractions import Fraction

import pytest

from omlx.worker_eval.credit import credited_arrivals, verifier_rates


def arrival(**flags):
    base = {
        "answerRequired": True,
        "eligible": True,
        "rulesResolved": False,
        "resolution": False,
        "contribution": False,
    }
    return base | flags


def test_one_credit_per_arrival_over_all_answer_required_arrivals():
    arrivals = (
        [arrival(eligible=False)] * 8
        + [arrival(resolution=True, contribution=True)]
        + [arrival(resolution=True)] * 2
        + [arrival(contribution=True)] * 2
        + [arrival(rulesResolved=True)] * 2
        + [arrival()] * 5
    )
    assert len(arrivals) == 20
    assert credited_arrivals(arrivals) == {
        "answerRequired": 20,
        "resolutions": 3,
        "contributions": 2,
        "credited": 5,
        "verifiedWork": Fraction(1, 4),
    }


def test_expected_refusals_are_outside_the_denominator():
    arrivals = [arrival(resolution=True), arrival(answerRequired=False)]
    assert credited_arrivals(arrivals)["verifiedWork"] == 1


def test_rules_ineligible_or_refusal_arrivals_cannot_earn_model_credit():
    for flags in (
        {"eligible": False, "resolution": True},
        {"rulesResolved": True, "contribution": True},
        {"answerRequired": False, "resolution": True},
    ):
        with pytest.raises(ValueError, match="cannot earn model credit"):
            credited_arrivals([arrival(**flags)])


def test_no_answer_required_arrivals_is_unavailable():
    assert credited_arrivals([])["verifiedWork"] is None


def test_verifier_rates_use_their_own_denominators():
    rates = verifier_rates(ta=99, fa=1, tr=199, fr=11)
    assert rates == {
        "precision": Fraction(99, 100),
        "escape": Fraction(1, 200),
        "correctAcceptance": Fraction(9, 10),
    }
    assert rates["correctAcceptance"] < Fraction(95, 100)


def test_empty_verifier_denominators_are_unavailable_not_perfect():
    assert verifier_rates(ta=0, fa=0, tr=0, fr=0) == {
        "precision": None,
        "escape": None,
        "correctAcceptance": None,
    }
    assert verifier_rates(ta=5, fa=0, tr=0, fr=0)["escape"] is None


def test_negative_verifier_counts_are_errors():
    with pytest.raises(ValueError, match="negative"):
        verifier_rates(ta=5, fa=-1, tr=0, fr=0)
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest -q tests/test_worker_credit.py`
Expected: FAIL with `ModuleNotFoundError: No module named 'omlx.worker_eval.credit'`

- [ ] **Step 3: Write the implementation**

```python title="omlx/worker_eval/credit.py"
# SPDX-License-Identifier: Apache-2.0
"""Credit each parent arrival once and audit the checker against withheld truth."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from omlx.worker_eval.recovery import ratio


def credited_arrivals(arrivals: Iterable[Mapping]) -> dict:
    """Verified local work over all answer-required arrivals.

    One credit per arrival; a resolution takes precedence over a
    contribution. Ineligible arrivals stay in the denominator. Expected
    refusals are outside it. Work that never reached the model, and an
    expected refusal, cannot carry model credit. The caller lists each
    arrival once.
    """
    required = resolutions = contributions = 0
    for item in arrivals:
        claimed = item["resolution"] or item["contribution"]
        reached_model = item["eligible"] and not item["rulesResolved"]
        if claimed and not (reached_model and item["answerRequired"]):
            raise ValueError("this arrival cannot earn model credit")
        if not item["answerRequired"]:
            continue
        required += 1
        if item["resolution"]:
            resolutions += 1
        elif item["contribution"]:
            contributions += 1
    credited = resolutions + contributions
    return {
        "answerRequired": required,
        "resolutions": resolutions,
        "contributions": contributions,
        "credited": credited,
        "verifiedWork": ratio(credited, required),
    }


def verifier_rates(*, ta: int, fa: int, tr: int, fr: int) -> dict:
    """Checker quality from acceptance crossed with withheld correctness.

    ``ta`` correct and accepted, ``fa`` incorrect and accepted,
    ``tr`` incorrect and rejected, ``fr`` correct and rejected.
    """
    if min(ta, fa, tr, fr) < 0:
        raise ValueError("counts cannot be negative")
    return {
        "precision": ratio(ta, ta + fa),
        "escape": ratio(fa, fa + tr),
        "correctAcceptance": ratio(ta, ta + fr),
    }
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `python -m pytest -q tests/test_worker_credit.py`
Expected: PASS, `7 passed`

- [ ] **Step 5: Commit**

```sh
git add omlx/worker_eval/credit.py tests/test_worker_credit.py
git commit -m "feat(worker): credit arrivals once and rate the checker"
```

## Task 5: Bound the confirmation study

These numbers decide whether general production (T2) is reachable at all. The harm comparison uses one greedy run per task per arm, so 149 independent groups with no observed harm is the minimum, and one observed harm raises it to 236. At the personal caps of 12 invocations an hour and 60 a day, the 298 local invocations of arms B and C take at least 25 operator-opened hours across 5 days; the path harm comparison adds 298 paired runs. Model quality is reported with a Wilson interval, not gated. The checker separately needs 299 accepted findings with none incorrect, 299 incorrect proposals with none accepted and 59 correct proposals all accepted.

**Files:**
- Create: `omlx/worker_eval/bounds.py`
- Test: `tests/test_worker_bounds.py`

- [ ] **Step 1: Write the failing test**

```python title="tests/test_worker_bounds.py"
# SPDX-License-Identifier: Apache-2.0
"""Confidence bounds behind the confirmation gates, and what they cost."""

import pytest

from omlx.worker_eval.bounds import (
    confirmation_load,
    exact_lower,
    exact_upper,
    min_n,
    wilson_lower,
)

SIZES = {"groups": 149, "repeats": 1, "arms": 5, "local_arms": 2}


def test_zero_event_minimums_match_the_design():
    assert min_n(0.02) == 149
    assert min_n(0.01) == 299
    assert exact_upper(0, 148) >= 0.02 > exact_upper(0, 149)
    assert exact_upper(0, 298) >= 0.01 > exact_upper(0, 299)


def test_exact_upper_matches_the_closed_form_and_its_edges():
    assert exact_upper(0, 149) == pytest.approx(1 - 0.05 ** (1 / 149), abs=1e-12)
    assert exact_upper(148, 149) == pytest.approx(0.95 ** (1 / 149), abs=1e-9)
    assert exact_upper(149, 149) == 1.0
    assert exact_upper(0, 0) is None


def test_many_events_in_a_large_sample_do_not_underflow_to_a_pass():
    assert exact_upper(2000, 4000) > 0.5
    assert exact_lower(1, 299) < 0.001


def test_each_observed_harm_raises_the_required_sample():
    assert exact_upper(1, 149) > 0.02
    assert min_n(0.02, events=1) == 236
    assert min_n(0.02, events=2) == 313


def test_wilson_lower_matches_the_design_example():
    assert wilson_lower(10, 10) == pytest.approx(0.7225, abs=1e-4)
    assert wilson_lower(0, 0) is None
    assert wilson_lower(0, 21) == 0.0


def test_correct_acceptance_needs_59_proposals_all_accepted():
    assert exact_lower(59, 59) >= 0.95 > exact_lower(58, 58)


def test_out_of_range_inputs_are_errors_not_bounds():
    for call in (
        lambda: wilson_lower(11, 10),
        lambda: wilson_lower(-1, 10),
        lambda: exact_upper(-1, 10),
        lambda: exact_lower(11, 10),
        lambda: exact_upper(5, 10, alpha=0),
        lambda: exact_upper(5, 10, alpha=1),
        lambda: min_n(0),
        lambda: min_n(1.0),
        lambda: min_n(0.02, events=-1),
        lambda: min_n(0.02, alpha=1),
        lambda: confirmation_load(**SIZES, per_hour=0, per_day=60),
        lambda: confirmation_load(**SIZES, per_hour=12, per_day=0),
        lambda: confirmation_load(**(SIZES | {"groups": -1}), per_hour=12, per_day=60),
    ):
        with pytest.raises(ValueError):
            call()


def test_confirmation_load_under_the_personal_caps():
    assert confirmation_load(**SIZES, per_hour=12, per_day=60) == {
        "armObservations": 745,
        "maxLocalInvocations": 298,
        "minOperatorHours": 25,
        "minDays": 5,
    }


def test_confirmation_load_rounds_up_and_honors_the_tighter_cap():
    assert confirmation_load(**SIZES, per_hour=2, per_day=60)["minOperatorHours"] == 149
    assert confirmation_load(**SIZES, per_hour=1, per_day=60)["minDays"] == 13
    assert confirmation_load(**SIZES, per_hour=12, per_day=24)["minDays"] == 13
    assert confirmation_load(**SIZES, per_hour=12, per_day=2)["minDays"] == 149
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest -q tests/test_worker_bounds.py`
Expected: FAIL with `ModuleNotFoundError: No module named 'omlx.worker_eval.bounds'`

- [ ] **Step 3: Write the implementation**

```python title="omlx/worker_eval/bounds.py"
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
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `python -m pytest -q tests/test_worker_bounds.py`
Expected: PASS, `9 passed`

- [ ] **Step 5: Commit**

```sh
git add omlx/worker_eval/bounds.py tests/test_worker_bounds.py
git commit -m "feat(worker): bound and size the confirmation study"
```

## Task 6: Keep related work in one group and one split

**Files:**
- Create: `omlx/worker_eval/splits.py`
- Test: `tests/test_worker_splits.py`

- [ ] **Step 1: Write the failing test**

```python title="tests/test_worker_splits.py"
# SPDX-License-Identifier: Apache-2.0
"""Independence units, split leakage and the live-trial allowance."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from omlx.worker_eval.splits import (
    LIVE_LIMITS,
    independent_groups,
    live_trial_blockers,
)

SCREEN = json.loads(
    (Path(__file__).parent / "fixtures/worker/economics/screen.json").read_text()
)
SPLITS = SCREEN["trialPolicy"]["splits"]
NOW = datetime(2026, 12, 21, tzinfo=UTC)
FUNDED = {
    "liveAuthorized": True,
    "expiresAt": "2027-01-31T00:00:00Z",
    "limits": dict.fromkeys(LIVE_LIMITS, 0),
}


def test_ten_rewrites_of_one_incident_are_one_group():
    items = [
        {"group": "incident-1", "split": "confirmation", "variant": i}
        for i in range(10)
    ]
    assert independent_groups(items, SPLITS)["confirmation"] == 1


def test_groups_are_counted_per_split_in_declared_order():
    items = [
        {"group": "a", "split": "development"},
        {"group": "b", "split": "development"},
        {"group": "c", "split": "shadow"},
    ]
    assert independent_groups(items, SPLITS) == {
        "shadow": 1,
        "workflow-screen": 0,
        "development": 2,
        "held-out-pilot": 0,
        "confirmation": 0,
    }
    assert list(independent_groups(items, SPLITS)) == SPLITS


def test_a_group_in_two_splits_is_leakage():
    items = [
        {"group": "a", "split": "development"},
        {"group": "a", "split": "confirmation"},
    ]
    with pytest.raises(ValueError, match="spans development and confirmation"):
        independent_groups(items, SPLITS)


def test_an_undeclared_split_is_rejected():
    with pytest.raises(ValueError, match="undeclared split") as error:
        independent_groups([{"group": "a", "split": "tuning"}], SPLITS)
    assert "tuning" not in str(error.value)


def test_the_synthetic_policy_cannot_fund_live_work():
    blockers = live_trial_blockers(SCREEN["trialPolicy"], now=NOW)
    assert blockers == ["not_authorized", "no_expiry"]


def test_a_complete_unexpired_policy_has_no_blockers():
    assert live_trial_blockers(FUNDED, now=NOW) == []


def test_only_the_literal_true_authorizes():
    for value in ("true", 1, None):
        policy = FUNDED | {"liveAuthorized": value}
        assert live_trial_blockers(policy, now=NOW) == ["not_authorized"], value
    missing = {key: value for key, value in FUNDED.items() if key != "liveAuthorized"}
    assert live_trial_blockers(missing, now=NOW) == ["not_authorized"]


def test_an_expiry_must_be_a_future_instant_with_a_zone():
    for value in ("", "never", False, 0, "2027-01-31T00:00:00"):
        policy = FUNDED | {"expiresAt": value}
        assert live_trial_blockers(policy, now=NOW) == ["no_expiry"], value
    past = FUNDED | {"expiresAt": "2001-01-01T00:00:00Z"}
    assert live_trial_blockers(past, now=NOW) == ["expired"]
    at_now = FUNDED | {"expiresAt": "2026-12-21T00:00:00Z"}
    assert live_trial_blockers(at_now, now=NOW) == ["expired"]


def test_without_a_given_time_the_current_time_decides():
    assert live_trial_blockers(FUNDED | {"expiresAt": "2001-01-01T00:00:00Z"}) == [
        "expired"
    ]
    assert live_trial_blockers(FUNDED | {"expiresAt": "9999-01-01T00:00:00Z"}) == []


def test_a_limit_must_be_a_finite_non_negative_number():
    for value in (None, -1, float("inf"), float("nan"), "unlimited", True, []):
        policy = FUNDED | {"limits": FUNDED["limits"] | {"energyWh": value}}
        assert live_trial_blockers(policy, now=NOW) == ["unset_limit:energyWh"], value
    no_limits = live_trial_blockers(FUNDED | {"limits": None}, now=NOW)
    assert no_limits == [f"unset_limit:{name}" for name in LIVE_LIMITS]


def test_an_unset_limit_blocks_even_when_authorized():
    policy = {
        "liveAuthorized": True,
        "expiresAt": "2027-01-31T00:00:00Z",
        "limits": {"frontierTokens": 1000, "billedSpend": 0, "energyWh": None},
    }
    assert live_trial_blockers(policy, now=NOW) == [
        "unset_limit:generatedTokens",
        "unset_limit:occupiedSlotSeconds",
        "unset_limit:energyWh",
        "unset_limit:reviewHours",
        "unset_limit:failedTrials",
    ]
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest -q tests/test_worker_splits.py`
Expected: FAIL with `ModuleNotFoundError: No module named 'omlx.worker_eval.splits'`

- [ ] **Step 3: Write the implementation**

```python title="omlx/worker_eval/splits.py"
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
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `python -m pytest -q tests/test_worker_splits.py`
Expected: PASS, `11 passed`

- [ ] **Step 5: Commit**

```sh
git add omlx/worker_eval/splits.py tests/test_worker_splits.py
git commit -m "feat(worker): enforce independent groups and trial allowances"
```

## Task 7: Read real runner outcomes from JUnit

This is the capture the archived evidence review asked for: trusted runner outcomes taken before any shell filtering. The parser reads only the runner's own `type` and `message` attributes and never the failure body. pytest writes no `type`; the message shapes in the test below were captured from pytest 9.1.1, including a bare `assert`, a setup error, and a failure followed by a teardown error as two sibling cases. A module that fails to import is reported as `collection failure` and abstains, because its exception type is only in the body. Failing subtests are several failure children of one case. Each one votes; pytest's roll-up child, `contains N failed subtests`, does not.

**Files:**
- Create: `omlx/worker_eval/junit.py`
- Test: `tests/test_worker_junit.py`

- [ ] **Step 1: Write the failing test**

```python title="tests/test_worker_junit.py"
# SPDX-License-Identifier: Apache-2.0
"""JUnit runner output becomes rule events, one arrival per failed test."""

from xml.sax.saxutils import quoteattr

import pytest

from omlx.worker_eval.junit import arrivals_from_junit
from omlx.worker_triage import classify_by_rules

RULES = {
    "state": "failed",
    "exactMatches": {"AssertionError": "assertion", "TimeoutError": "timeout"},
}
NAMES = (
    "test_bare_assert",
    "test_message_assert",
    "test_raised",
    "test_setup",
    "test_fail_then_teardown",
    "test_rows",
)
RUN = """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite name="pytest" tests="8" failures="5" errors="2">
<testcase classname="test_shapes" name="test_bare_assert">
  <failure message="assert 3 == 2">trace</failure></testcase>
<testcase classname="test_shapes" name="test_message_assert">
  <failure message="AssertionError: totals differ&#10;assert 3 == 2">trace</failure>
</testcase>
<testcase classname="test_shapes" name="test_raised">
  <failure message="TimeoutError: poll: gave up">trace</failure></testcase>
<testcase classname="test_shapes" name="test_setup">
  <error message="failed on setup with &quot;TimeoutError: setup timed out&quot;">
  trace</error></testcase>
<testcase classname="test_shapes" name="test_fail_then_teardown">
  <failure message="AssertionError: assert {'a': 1} == {'a': 2}">trace</failure>
</testcase>
<testcase classname="test_shapes" name="test_fail_then_teardown">
  <error message="failed on teardown with &quot;TimeoutError: late&quot;">
  trace</error></testcase>
<testcase classname="test_shapes" name="test_rows">
  <failure message="expected three rows, got two">trace</failure></testcase>
<testcase classname="test_shapes" name="test_ok"/>
</testsuite></testsuites>"""


def diagnostics(arrival):
    return [event[2] for event in arrival["events"]]


def diagnostic_of(message):
    xml = (
        '<testsuite><testcase classname="t" name="a">'
        f"<error message={quoteattr(message)}/></testcase></testsuite>"
    )
    (arrival,) = arrivals_from_junit(xml)
    return diagnostics(arrival)[0]


def test_each_failed_pytest_test_becomes_one_arrival():
    arrivals = arrivals_from_junit(RUN)
    assert [a["test"] for a in arrivals] == [f"test_shapes::{name}" for name in NAMES]
    assert [diagnostics(a) for a in arrivals] == [
        ["AssertionError"],
        ["AssertionError"],
        ["TimeoutError"],
        ["TimeoutError"],
        ["AssertionError", "TimeoutError"],
        ["expected three rows, got two"],
    ]


def test_arrivals_feed_the_frozen_rules():
    got = [
        classify_by_rules(a["events"], test=a["test"], rules=RULES)
        for a in arrivals_from_junit(RUN)
    ]
    assert got == ["assertion", "assertion", "timeout", "timeout", None, None]


def test_sibling_cases_with_one_name_are_one_test():
    xml = (
        '<testsuite><testcase classname="t" name="x">'
        '<failure message="assert 1 == 2"/></testcase>'
        '<testcase classname="t" name="x">'
        '<error message="failed on teardown with &quot;TimeoutError: late&quot;"/>'
        "</testcase></testsuite>"
    )
    (arrival,) = arrivals_from_junit(xml)
    assert diagnostics(arrival) == ["AssertionError", "TimeoutError"]
    assert classify_by_rules(arrival["events"], test=arrival["test"], rules=RULES) is None


def test_a_type_attribute_wins_and_module_prefixes_are_dropped():
    xml = (
        '<testsuite><testcase classname="t" name="a">'
        '<error type="builtins.TimeoutError" message="AssertionError: no"/></testcase>'
        '<testcase classname="t" name="b">'
        '<failure message="pkg.errors.TimeoutError: slow"/></testcase></testsuite>'
    )
    assert [diagnostics(a) for a in arrivals_from_junit(xml)] == [
        ["TimeoutError"],
        ["TimeoutError"],
    ]


def test_setup_and_teardown_wrappers_name_the_exception():
    assert diagnostic_of('failed on setup with "TimeoutError"') == "TimeoutError"
    assert diagnostic_of('failed on teardown with "TimeoutError"') == "TimeoutError"
    assert diagnostic_of('failed on setup with "AssertionError: a\nb"') == "AssertionError"
    assert diagnostic_of('failed on teardown with "assert 1 == 2"') == "AssertionError"


def test_free_text_is_kept_whole_and_a_wrapper_must_be_the_whole_message():
    assert diagnostic_of("got 1.5 rows: expected 2") == "got 1.5 rows"
    assert diagnostic_of("collection failure") == "collection failure"
    assert diagnostic_of('ValueError: failed on setup with "TimeoutError"') == "ValueError"


def test_every_failure_child_of_one_case_votes():
    xml = (
        '<testsuite><testcase classname="t" name="subtests">'
        '<failure message="AssertionError: 0 != 1"/>'
        '<failure message="TimeoutError: slow"/></testcase></testsuite>'
    )
    (arrival,) = arrivals_from_junit(xml)
    assert diagnostics(arrival) == ["AssertionError", "TimeoutError"]


def test_the_subtests_roll_up_line_does_not_vote():
    xml = (
        '<testsuite><testcase classname="t" name="subtests">'
        '<failure message="assert 0 == 1"/><failure message="assert 2 == 1"/>'
        '<failure message="contains 2 failed subtests"/></testcase></testsuite>'
    )
    (arrival,) = arrivals_from_junit(xml)
    assert diagnostics(arrival) == ["AssertionError", "AssertionError"]
    assert classify_by_rules(arrival["events"], test=arrival["test"], rules=RULES) == (
        "assertion"
    )
    one_subtest = (
        '<testsuite><testcase classname="t" name="subtests">'
        '<failure message="TimeoutError: slow"/>'
        '<failure message="contains 1 failed subtest"/></testcase></testsuite>'
    )
    (arrival,) = arrivals_from_junit(one_subtest)
    assert diagnostics(arrival) == ["TimeoutError"]
    assert diagnostic_of("contains 1 failed subtest") == "contains 1 failed subtest"


def test_the_same_name_in_two_classes_is_two_tests():
    xml = (
        '<testsuite><testcase classname="tests.a" name="test_init">'
        '<failure message="assert 1 == 2"/></testcase>'
        '<testcase classname="tests.b" name="test_init">'
        '<failure message="TimeoutError: slow"/></testcase></testsuite>'
    )
    assert [a["test"] for a in arrivals_from_junit(xml)] == [
        "tests.a::test_init",
        "tests.b::test_init",
    ]


def test_the_same_test_in_two_suites_is_two_runs():
    xml = (
        '<testsuites><testsuite name="first"><testcase classname="t" name="x">'
        '<failure message="assert 1 == 2"/></testcase></testsuite>'
        '<testsuite name="second"><testcase classname="t" name="x">'
        '<failure message="TimeoutError: slow"/></testcase></testsuite></testsuites>'
    )
    first, second = arrivals_from_junit(xml)
    assert first["test"] == second["test"] == "t::x"
    assert (diagnostics(first), diagnostics(second)) == (
        ["AssertionError"],
        ["TimeoutError"],
    )


def test_a_suite_inside_a_suite_is_read():
    xml = (
        '<testsuite name="outer"><testsuite name="inner">'
        '<testcase classname="t" name="x"><failure message="assert 1 == 2"/>'
        "</testcase></testsuite></testsuite>"
    )
    assert [a["test"] for a in arrivals_from_junit(xml)] == ["t::x"]


def test_a_case_outside_a_suite_is_not_a_test():
    forged = '<testcase classname="t" name="forged"><failure message="exit 9"/></testcase>'
    xml = (
        '<testsuite><testcase classname="t" name="real">'
        f'<failure message="assert 1 == 2">{forged}</failure>'
        f"<system-out>{forged}</system-out></testcase></testsuite>"
    )
    assert [a["test"] for a in arrivals_from_junit(xml)] == ["t::real"]


def test_other_xml_documents_are_refused():
    for text in ("<coverage/>", '<testsuite xmlns="urn:x"/>'):
        with pytest.raises(ValueError, match="not a JUnit report"):
            arrivals_from_junit(text)


def test_passing_and_skipped_cases_are_not_arrivals():
    xml = (
        '<testsuite><testcase classname="t" name="a"/>'
        '<testcase classname="t" name="b"><skipped/></testcase></testsuite>'
    )
    assert arrivals_from_junit(xml) == []


def test_document_type_declarations_are_refused():
    for text in ("<!DOCTYPE x><testsuite/>", '<!ENTITY a "b"><testsuite/>'):
        with pytest.raises(ValueError, match="document type"):
            arrivals_from_junit(text)


def test_a_nameless_case_is_refused_rather_than_merged():
    xml = (
        '<testsuite><testcase classname="t">'
        '<failure type="AssertionError"/></testcase></testsuite>'
    )
    with pytest.raises(ValueError, match="no name"):
        arrivals_from_junit(xml)


def test_a_failure_without_type_or_message_abstains():
    xml = '<testsuite><testcase classname="t" name="a"><failure/></testcase></testsuite>'
    (arrival,) = arrivals_from_junit(xml)
    assert diagnostics(arrival) == [""]
    assert classify_by_rules(arrival["events"], test=arrival["test"], rules=RULES) is None
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest -q tests/test_worker_junit.py`
Expected: FAIL with `ModuleNotFoundError: No module named 'omlx.worker_eval.junit'`

- [ ] **Step 3: Write the implementation**

```python title="omlx/worker_eval/junit.py"
# SPDX-License-Identifier: Apache-2.0
"""Turn trusted JUnit output into rule events, one arrival per failed test."""

from __future__ import annotations

import re
from xml.etree import ElementTree

_PHASE = re.compile(r'failed on (?:setup|teardown) with "(.*)"', re.DOTALL)
_DOTTED = re.compile(r"[A-Za-z_][\w.]*")
_ROLLUP = re.compile(r"contains \d+ failed subtests?")


def arrivals_from_junit(xml_text: str) -> list[dict]:
    """Return one arrival per failed test of each suite, with its events.

    Within a suite, cases that share a class name and a name are one test:
    pytest writes a failure and a teardown error as two sibling cases. The
    same test in another suite is another run, so another arrival. Only a
    case directly inside a suite is a test. The diagnostic is the exception
    type the runner reports. pytest's roll-up child for failed subtests
    repeats the others, so it does not vote beside them. Nothing is read
    from the failure body.
    """
    if "<!DOCTYPE" in xml_text or "<!ENTITY" in xml_text:
        raise ValueError("document type declarations are not accepted")
    root = ElementTree.fromstring(xml_text)
    if root.tag not in ("testsuite", "testsuites"):
        raise ValueError("not a JUnit report")
    arrivals = []
    for suite in _suites(root):
        by_test: dict[str, list] = {}
        for case in suite.iterfind("testcase"):
            name = case.get("name")
            if not name:
                raise ValueError("a test case has no name")
            test = f"{case.get('classname', '')}::{name}"
            found = [node for node in case if node.tag in ("failure", "error")]
            voting = [
                node
                for node in found
                if not _ROLLUP.fullmatch(node.get("message") or "")
            ]
            for node in voting or found:
                event = (test, "failed", _diagnostic(node))
                by_test.setdefault(test, []).append(event)
        arrivals += [{"test": test, "events": events} for test, events in by_test.items()]
    return arrivals


def _suites(node):
    """Every suite of the report, however deeply one sits inside another."""
    if node.tag == "testsuite":
        yield node
    for child in node.iterfind("testsuite"):
        yield from _suites(child)


def _diagnostic(node) -> str:
    """The exception type named by ``type`` or, failing that, by ``message``.

    pytest writes no ``type``. Its message is ``Type: text``, a bare
    ``assert ...`` for a rewritten assertion, or either of those wrapped
    in ``failed on setup with "..."`` or ``failed on teardown with "..."``.
    """
    kind = node.get("type")
    if kind:
        return kind.rsplit(".", 1)[-1]
    message = node.get("message") or ""
    phase = _PHASE.fullmatch(message)
    if phase:
        message = phase.group(1)
    if message.startswith("assert "):
        return "AssertionError"
    head = message.split(":", 1)[0].strip()
    return head.rsplit(".", 1)[-1] if _DOTTED.fullmatch(head) else head
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `python -m pytest -q tests/test_worker_junit.py`
Expected: PASS, `17 passed`

- [ ] **Step 5: Commit**

```sh
git add omlx/worker_eval/junit.py tests/test_worker_junit.py
git commit -m "feat(worker): read runner outcomes from JUnit output"
```

## Task 8: Print one payload-free verdict

| Verdict | Meaning | Exit |
| --- | --- | --- |
| `invalid` | The frozen controls or floors no longer reproduce, or an input could not be read. Trust nothing else in the output | 1 |
| `stop` | Rules leave too little in a sample large enough to prove it (one-sided 95% upper bound on the unresolved share below 25%), or a measured population misses a floor. Keep rules or the parent | 0 |
| `inconclusive` | Evidence is missing. This is the result on synthetic data alone | 0 |
| `candidate` | Observed runner outcomes and a measured population from an approved source clear every floor in the most favorable case. This permits a WP2 review, never execution | 0 |

The command pins the SHA-256 of `manifest.json`, `oracles.json` and `economics/screen.json`, and holds the expected control replay, the recorded misses and the three floors as constants. A fixture edit of any kind makes the screen `invalid` until the digest is updated in a reviewed change. A population alone can `stop` but cannot pass.

These checks guard against drift, mistakes and inconsistent inputs. They do not defend against someone who deliberately edits the command itself; the operator who runs the screen controls the checkout.

The screen bounds the opportunity. It does not score rule accuracy on real outcomes: those resolutions are counted as `rulesResolvedUnverified` until an independent label exists.

**Files:**
- Create: `omlx/worker_eval/screen.py`
- Test: `tests/test_worker_screen.py`

- [ ] **Step 1: Write the failing test**

```python title="tests/test_worker_screen.py"
# SPDX-License-Identifier: Apache-2.0
"""The WP1 screen command: verdicts, reasons and what it never prints."""

import json
import shutil
from pathlib import Path

from omlx.worker_eval.screen import main

FIXTURES = Path(__file__).parent / "fixtures" / "worker"
KNOWN = 'type="AssertionError"'
ODD = 'message="exit 9"'
POPULATION = {
    "source": "approved-aggregate",
    "window": "2026-12",
    "A": 90_000,
    "E": 80_000,
    "maxAvoidable": 10_000,
    "minOverhead": 2_000,
    "answerRequired": 20,
    "maxCredited": 5,
}
OVER_BUDGET = ("stop", ["miss:total", "miss:incremental"])


def run(capsys, *argv):
    code = main([str(arg) for arg in argv])
    return code, json.loads(capsys.readouterr().out)


def decided(capsys, *argv):
    out = run(capsys, *argv)[1]
    return out["verdict"], out["reasons"]


def junit(tmp_path, resolved, unresolved, name="run.xml"):
    cases = [(f"known{i}", KNOWN) for i in range(resolved)]
    cases += [(f"odd{i}", ODD) for i in range(unresolved)]
    body = "".join(
        f'<testcase classname="t" name="{case}"><failure {attr}/></testcase>'
        for case, attr in cases
    )
    path = tmp_path / name
    path.write_text(f"<testsuite>{body}</testsuite>")
    return path


def population(tmp_path, **changes):
    path = tmp_path / "population.json"
    path.write_text(json.dumps(POPULATION | changes))
    return path


def edited_fixtures(tmp_path, name, change):
    fixtures = tmp_path / f"worker-{len(list(tmp_path.iterdir()))}"
    shutil.copytree(FIXTURES, fixtures)
    target = fixtures / name
    data = json.loads(target.read_text())
    change(data)
    target.write_text(json.dumps(data))
    return fixtures


def test_synthetic_controls_alone_are_inconclusive(capsys):
    code, out = run(capsys, FIXTURES)
    assert code == 0
    assert out == {
        "controls": {
            "arrivals": 15,
            "resolved": 9,
            "wrong": 0,
            "abstained": 6,
            "localWorkCeilingPercent": 40.0,
        },
        "observed": None,
        "liveTrial": ["not_authorized", "no_expiry"],
        "verdict": "inconclusive",
        "reasons": ["no_observed_population"],
    }


def test_rules_that_resolve_almost_everything_stop_the_class(capsys, tmp_path):
    code, out = run(capsys, FIXTURES, "--junit", junit(tmp_path, 9, 1))
    assert code == 0
    assert out["observed"] == {
        "arrivals": 10,
        "repeatsDropped": 0,
        "rulesResolvedUnverified": 9,
        "abstained": 1,
        "localWorkCeilingPercent": 10.0,
    }
    assert (out["verdict"], out["reasons"]) == ("stop", ["rules_leave_too_little"])


def test_a_stop_from_real_outcomes_overrides_a_favorable_population(capsys, tmp_path):
    argv = ("--junit", junit(tmp_path, 9, 1), "--population", population(tmp_path))
    assert decided(capsys, FIXTURES, *argv) == ("stop", ["rules_leave_too_little"])


def test_a_ceiling_exactly_at_the_floor_does_not_stop(capsys, tmp_path):
    _, out = run(capsys, FIXTURES, "--junit", junit(tmp_path, 3, 1))
    assert out["observed"]["localWorkCeilingPercent"] == 25.0
    assert (out["verdict"], out["reasons"]) == ("inconclusive", ["no_measured_population"])


def test_the_same_failure_in_two_runs_is_one_arrival(capsys, tmp_path):
    first = junit(tmp_path, 1, 1, "first.xml")
    second = junit(tmp_path, 1, 1, "second.xml")
    _, out = run(capsys, FIXTURES, "--junit", first, "--junit", second)
    assert (out["observed"]["arrivals"], out["observed"]["repeatsDropped"]) == (2, 2)


def test_reordered_failure_children_are_the_same_failure(capsys, tmp_path):
    def report(name, first, second):
        path = tmp_path / name
        path.write_text(
            '<testsuite><testcase classname="t" name="x">'
            f'<failure message="{first}"/><failure message="{second}"/>'
            "</testcase></testsuite>"
        )
        return path

    one = report("one.xml", "AssertionError: a", "TimeoutError: b")
    two = report("two.xml", "TimeoutError: b", "AssertionError: a")
    _, out = run(capsys, FIXTURES, "--junit", one, "--junit", two)
    assert (out["observed"]["arrivals"], out["observed"]["repeatsDropped"]) == (1, 1)


def test_two_suites_in_one_report_count_like_two_reports(capsys, tmp_path):
    def report(name, *kinds):
        suites = "".join(
            f'<testsuite><testcase classname="t" name="x"><failure type="{kind}"/>'
            "</testcase></testsuite>"
            for kind in kinds
        )
        path = tmp_path / name
        path.write_text(f"<testsuites>{suites}</testsuites>")
        return path

    merged = report("merged.xml", "AssertionError", "TimeoutError")
    parts = (report("a.xml", "AssertionError"), report("b.xml", "TimeoutError"))
    _, one = run(capsys, FIXTURES, "--junit", merged)
    _, two = run(capsys, FIXTURES, "--junit", parts[0], "--junit", parts[1])
    assert one["observed"] == two["observed"]
    assert (one["observed"]["arrivals"], one["observed"]["abstained"]) == (2, 0)
    assert (one["verdict"], one["reasons"]) == ("stop", ["rules_leave_too_little"])


def test_a_run_without_failures_is_inconclusive_even_with_a_population(capsys, tmp_path):
    green = tmp_path / "green.xml"
    green.write_text('<testsuite><testcase classname="t" name="ok"/></testsuite>')
    expected = ("inconclusive", ["no_failed_arrivals"])
    assert decided(capsys, FIXTURES, "--junit", green) == expected
    argv = ("--junit", green, "--population", population(tmp_path))
    assert decided(capsys, FIXTURES, *argv) == expected


def test_a_candidate_needs_observed_outcomes_and_a_measured_population(capsys, tmp_path):
    argv = (FIXTURES, "--junit", junit(tmp_path, 5, 5), "--population")
    assert decided(capsys, *argv, population(tmp_path)) == ("candidate", [])
    assert decided(capsys, *argv, population(tmp_path, minOverhead=2_001)) == OVER_BUDGET


def test_a_population_alone_can_stop_but_cannot_pass(capsys, tmp_path):
    alone = (FIXTURES, "--population")
    unobserved = ("inconclusive", ["no_observed_population"])
    assert decided(capsys, *alone, population(tmp_path)) == unobserved
    assert decided(capsys, *alone, population(tmp_path, minOverhead=2_001)) == OVER_BUDGET


def test_missing_or_zero_population_numbers_are_inconclusive(capsys, tmp_path):
    alone = (FIXTURES, "--population")
    missing = decided(capsys, *alone, population(tmp_path, E=None))
    assert missing == ("inconclusive", ["unavailable:E"])
    empty = population(tmp_path, answerRequired=0, maxCredited=0)
    assert decided(capsys, *alone, empty) == ("inconclusive", ["unavailable:verifiedWork"])


def test_a_proven_floor_miss_stops_even_when_other_numbers_are_unset(capsys, tmp_path):
    alone = (FIXTURES, "--population")
    few = population(tmp_path, maxCredited=4, maxAvoidable=None)
    assert decided(capsys, *alone, few) == ("stop", ["miss:verifiedWork"])
    costly = population(tmp_path, minOverhead=2_001, A=None)
    assert decided(capsys, *alone, costly) == ("stop", ["miss:incremental"])
    untrue = population(tmp_path, maxCredited=4, A=-1)
    assert decided(capsys, *alone, untrue) == ("inconclusive", ["impossible:A"])
    observed = (FIXTURES, "--junit", junit(tmp_path, 5, 5), "--population")
    uncounted = population(tmp_path, maxCredited=None)
    got = decided(capsys, *observed, uncounted)
    assert got == ("inconclusive", ["unavailable:maxCredited"])


def test_numbers_that_cannot_be_true_cannot_decide(capsys, tmp_path):
    for changes, reason in (
        ({"maxAvoidable": 100_000}, "impossible:maxAvoidable"),
        ({"answerRequired": 1, "maxCredited": 0.25}, "impossible:maxCredited"),
        ({"A": True}, "impossible:A"),
        ({"E": "80000"}, "impossible:E"),
    ):
        got = decided(capsys, FIXTURES, "--population", population(tmp_path, **changes))
        assert got == ("inconclusive", [reason]), changes


def test_population_decimals_are_read_exactly(capsys, tmp_path):
    text = json.dumps(POPULATION).replace(
        '"maxAvoidable": 10000', '"maxAvoidable": 80000.000000000001'
    )
    assert "80000.000000000001" in text
    path = tmp_path / "population.json"
    path.write_text(text)
    got = decided(capsys, FIXTURES, "--population", path)
    assert got == ("inconclusive", ["impossible:maxAvoidable"])


def test_a_population_with_a_repeated_field_is_unreadable(capsys, tmp_path):
    path = tmp_path / "population.json"
    path.write_text(json.dumps(POPULATION)[:-1] + ', "minOverhead": 2001}')
    argv = ("--junit", junit(tmp_path, 5, 5), "--population", path)
    code, out = run(capsys, FIXTURES, *argv)
    assert code == 1
    assert out == {"verdict": "invalid", "reasons": ["unreadable_input:ValueError"]}


def test_only_the_approved_measured_source_can_decide(capsys, tmp_path):
    for source in ("synthetic", None, "", False, " approved-aggregate "):
        path = population(tmp_path, source=source)
        got = decided(capsys, FIXTURES, "--population", path)
        assert got == ("inconclusive", ["unapproved_source"]), source


def test_credited_work_cannot_exceed_the_observed_abstentions(capsys, tmp_path):
    argv = (FIXTURES, "--junit", junit(tmp_path, 1, 3), "--population")
    got = decided(capsys, *argv, population(tmp_path))
    assert got == ("inconclusive", ["impossible:maxCredited_above_abstentions"])


def test_credited_share_cannot_exceed_the_observed_ceiling(capsys, tmp_path):
    argv = (FIXTURES, "--junit", junit(tmp_path, 30, 10), "--population")
    got = decided(capsys, *argv, population(tmp_path, maxCredited=6))
    assert got == ("inconclusive", ["impossible:maxCredited_above_ceiling"])
    assert decided(capsys, *argv, population(tmp_path)) == ("candidate", [])


def test_unreadable_input_is_invalid_without_a_traceback(capsys, tmp_path):
    code, out = run(capsys, FIXTURES, "--junit", tmp_path / "missing.xml")
    assert code == 1
    assert out == {"verdict": "invalid", "reasons": ["unreadable_input:FileNotFoundError"]}
    broken = tmp_path / "broken.xml"
    broken.write_text("<testsuite>")
    code, out = run(capsys, FIXTURES, "--junit", broken)
    assert (code, out["reasons"]) == (1, ["unreadable_input:ParseError"])
    endless = population(tmp_path, A=float("inf"))
    assert run(capsys, FIXTURES, "--population", endless)[1]["verdict"] == "invalid"


def test_an_unreadable_population_is_invalid_even_when_rules_would_stop(capsys, tmp_path):
    bad = tmp_path / "population.json"
    bad.write_text("{")
    argv = ("--junit", junit(tmp_path, 9, 1), "--population", bad)
    code, out = run(capsys, FIXTURES, *argv)
    assert (code, out["verdict"]) == (1, "invalid")


def test_output_never_contains_runner_payload(capsys, tmp_path):
    path = tmp_path / "run.xml"
    path.write_text(
        '<testsuite><testcase classname="t" name="secret_case">'
        '<failure message="token=hunter2: boom"/></testcase></testsuite>'
    )
    assert main([str(FIXTURES), "--junit", str(path)]) == 0
    nameless = tmp_path / "nameless.xml"
    nameless.write_text(
        '<testsuite><testcase classname="secret_case">'
        '<failure message="token=hunter2: boom"/></testcase></testsuite>'
    )
    assert main([str(FIXTURES), "--junit", str(nameless)]) == 1
    captured = capsys.readouterr()
    for printed in (captured.out, captured.err):
        assert "secret_case" not in printed
        assert "hunter2" not in printed


def test_each_fixture_is_read_once_so_hashed_and_parsed_bytes_match(capsys, monkeypatch):
    reads = []
    for method in ("read_bytes", "read_text"):
        original = getattr(Path, method)

        def counted(self, *args, _original=original, **kwargs):
            reads.append(self.name)
            return _original(self, *args, **kwargs)

        monkeypatch.setattr(Path, method, counted)
    assert run(capsys, FIXTURES)[0] == 0
    assert sorted(reads) == ["manifest.json", "oracles.json", "screen.json"]


def test_altered_controls_or_floors_invalidate_the_screen(capsys, tmp_path):
    def wrong_expectation(data):
        data["controls"][0]["expectedOptimisticB"] = 1

    def wrong_rule(data):
        data["rules"]["exactMatches"]["AssertionError"] = "timeout"

    def no_rules(data):
        data["rules"]["exactMatches"] = {}

    def no_controls(data):
        data["controls"] = []

    def lower_floor(data):
        data["thresholdsPercent"]["incremental"] = 2

    def renamed_control(data):
        data["controls"][0]["id"] = "secret_text"

    def other_rules_with_the_same_totals(data):
        matches = data["rules"]["exactMatches"]
        del matches["TimeoutError"]
        matches["expected three rows, got two"] = "assertion"
        matches["wait exceeded five seconds"] = "timeout"

    def reformatted(data):
        pass

    economics, manifest = "economics/screen.json", "manifest.json"
    for name, change, further in (
        (economics, wrong_expectation, ["control_mismatch:rules-dominate"]),
        (manifest, wrong_rule, ["rules_wrong_on_controls", "control_replay_changed"]),
        (manifest, no_rules, ["control_replay_changed"]),
        (economics, no_controls, ["control_set_changed"]),
        (economics, lower_floor, ["floors_changed"]),
        (economics, renamed_control, ["control_set_changed"]),
        (manifest, other_rules_with_the_same_totals, []),
        ("oracles.json", reformatted, []),
    ):
        code, out = run(capsys, edited_fixtures(tmp_path, name, change))
        expected = (1, "invalid", ["fixtures_changed", *further])
        assert (code, out["verdict"], out["reasons"]) == expected, change.__name__
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest -q tests/test_worker_screen.py`
Expected: FAIL with `ModuleNotFoundError: No module named 'omlx.worker_eval.screen'`

- [ ] **Step 3: Write the implementation**

```python title="omlx/worker_eval/screen.py"
# SPDX-License-Identifier: Apache-2.0
"""Offline value screen: can local inference add enough after rules?

Usage: python -m omlx.worker_eval.screen FIXTURES [--junit RUN.xml ...]
       [--population FILE]

Prints one JSON object of counts and decisions. It never prints test
names, diagnostics or file contents, never contacts a model and never
authorizes work.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

from omlx.worker_eval.junit import arrivals_from_junit
from omlx.worker_eval.recovery import POPULATION_FIELDS, ratio, screen_control
from omlx.worker_eval.replay import replay_manifest, summarize
from omlx.worker_eval.splits import live_trial_blockers
from omlx.worker_triage import classify_by_rules

# Frozen here so that editing a fixture cannot move a rule, a floor or a control.
FROZEN_SHA256 = {
    "manifest.json": "973ec90c502019e89ff185b13260bc31f61ec691c42329828aba0067b3e78c69",
    "oracles.json": "39ccb62002a746ae023eaf0a800f76cacc1bd64ac9f75abf6c1fc5660cc9bc4e",
    "economics/screen.json": (
        "203f475a99151516e5fd04d025473d347d27505d1b0e10f53597c2cf58e263ab"
    ),
}
FLOORS = {"total": 20, "incremental": 10, "verifiedWork": 25}
CONTROL_REPLAY = {"arrivals": 15, "resolved": 9, "wrong": 0, "abstained": 6}
CONTROL_MISSES = {
    "rules-dominate": ["incremental"],
    "residual-too-small": ["verifiedWork"],
    "exact-floors": [],
    "expensive-review": ["total", "incremental"],
}
MEASURED_SOURCE = "approved-aggregate"
COUNT_FIELDS = ("answerRequired", "maxCredited")


def _load_fixtures(fixtures: Path) -> tuple[dict, bool]:
    """Read each frozen fixture once; hash and parse the same bytes."""
    loaded, changed = {}, False
    for name, digest in FROZEN_SHA256.items():
        raw = (fixtures / name).read_bytes()
        changed = changed or hashlib.sha256(raw).hexdigest() != digest
        loaded[name] = json.loads(raw)
    return loaded, changed


def _refuse_constant(name: str):
    raise ValueError(f"{name} is not a number")


def _unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("a field is repeated")
    return fields


def _load_population(path: Path):
    """Read decimals exactly; refuse NaN, Infinity and repeated fields."""
    return json.loads(
        path.read_text(),
        parse_float=Fraction,
        parse_constant=_refuse_constant,
        object_pairs_hook=_unique_fields,
    )


def _percent(share):
    return None if share is None else round(float(share * 100), 2)


def _replay_controls(manifest, truth, economics) -> tuple[dict, list[str]]:
    """Replay the frozen controls; name every way they fail to reproduce."""
    controls = summarize(replay_manifest(manifest), truth)
    problems = []
    if controls["wrong"]:
        problems.append("rules_wrong_on_controls")
    if {key: controls[key] for key in CONTROL_REPLAY} != CONTROL_REPLAY:
        problems.append("control_replay_changed")
    if economics["thresholdsPercent"] != FLOORS:
        problems.append("floors_changed")
    recorded = {control.get("id"): control for control in economics["controls"]}
    if len(economics["controls"]) != len(CONTROL_MISSES) or set(recorded) != set(
        CONTROL_MISSES
    ):
        problems.append("control_set_changed")
    for name, missed in CONTROL_MISSES.items():
        control = recorded.get(name)
        if control is None:
            continue
        expected = {
            "optimisticB": control["expectedOptimisticB"],
            "impossible": [],
            "misses": missed,
            "unavailable": [],
        }
        if screen_control(control, FLOORS) != expected:
            problems.append(f"control_mismatch:{name}")
    return controls, problems


def _observe(junit_paths, rules) -> dict:
    """Count unique failed tests and how many the rules leave unresolved."""
    unique: dict = {}
    seen = 0
    for path in junit_paths:
        for arrival in arrivals_from_junit(path.read_text()):
            seen += 1
            votes = sorted(event[2] for event in arrival["events"])
            key = (arrival["test"], tuple(votes))
            unique.setdefault(key, arrival)
    abstained = sum(
        classify_by_rules(item["events"], test=item["test"], rules=rules) is None
        for item in unique.values()
    )
    return {
        "arrivals": len(unique),
        "repeatsDropped": seen - len(unique),
        "rulesResolvedUnverified": len(unique) - abstained,
        "abstained": abstained,
        "localWorkCeilingPercent": _percent(ratio(abstained, len(unique))),
    }


def _field_problems(population) -> tuple[list[str], list[str]]:
    """Fields that are not plain numbers of the right kind, and unset fields."""
    wrong, unset = [], []
    for name in POPULATION_FIELDS:
        value = population.get(name)
        kind = int if name in COUNT_FIELDS else int | Fraction
        if value is None:
            unset.append(name)
        elif isinstance(value, bool) or not isinstance(value, kind):
            wrong.append(name)
    return wrong, unset


def _decide_population(population, observed) -> tuple[str, list[str]]:
    """Score a measured population; it passes only beside observed outcomes.

    A floor that the known numbers already miss stops the class even when
    other numbers are unset: no value of an unset number can rescue it.
    """
    if population.get("source") != MEASURED_SOURCE:
        return "inconclusive", ["unapproved_source"]
    wrong, unset = _field_problems(population)
    if wrong:
        return "inconclusive", [f"impossible:{name}" for name in wrong]
    outcome = screen_control(population, FLOORS)
    wrong = list(outcome["impossible"])
    credited, required = population.get("maxCredited"), population.get("answerRequired")
    if observed is not None and credited is not None:
        if credited > observed["abstained"]:
            wrong.append("maxCredited_above_abstentions")
        if required is not None and (
            credited * observed["arrivals"] > observed["abstained"] * required
        ):
            wrong.append("maxCredited_above_ceiling")
    if wrong:
        return "inconclusive", [f"impossible:{name}" for name in wrong]
    if outcome["misses"]:
        return "stop", [f"miss:{name}" for name in outcome["misses"]]
    unavailable = unset or outcome["unavailable"]
    if unavailable:
        return "inconclusive", [f"unavailable:{name}" for name in unavailable]
    if observed is None:
        return "inconclusive", ["no_observed_population"]
    return "candidate", []


def run_screen(fixtures: Path, junit_paths=(), population_path=None) -> dict:
    loaded, changed = _load_fixtures(fixtures)
    manifest = loaded["manifest.json"]
    truth = loaded["oracles.json"]["classification"]
    economics = loaded["economics/screen.json"]
    population = None if population_path is None else _load_population(population_path)

    controls, problems = _replay_controls(manifest, truth, economics)
    invalid = ["fixtures_changed"] * changed + problems
    controls["localWorkCeilingPercent"] = _percent(controls.pop("localWorkCeiling"))
    observed = _observe(junit_paths, manifest["rules"]) if junit_paths else None

    if invalid:
        verdict, reasons = "invalid", invalid
    elif observed is not None and not observed["arrivals"]:
        verdict, reasons = "inconclusive", ["no_failed_arrivals"]
    elif observed is not None and (
        observed["abstained"] * 100 < FLOORS["verifiedWork"] * observed["arrivals"]
    ):
        verdict, reasons = "stop", ["rules_leave_too_little"]
    elif population is not None:
        verdict, reasons = _decide_population(population, observed)
    elif observed is None:
        verdict, reasons = "inconclusive", ["no_observed_population"]
    else:
        verdict, reasons = "inconclusive", ["no_measured_population"]
    return {
        "controls": controls,
        "observed": observed,
        "liveTrial": live_trial_blockers(economics["trialPolicy"]),
        "verdict": verdict,
        "reasons": reasons,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m omlx.worker_eval.screen",
        description="Offline value screen for local delegation. Prints counts only.",
    )
    parser.add_argument("fixtures", type=Path, help="tests/fixtures/worker")
    parser.add_argument("--junit", type=Path, action="append", default=[])
    parser.add_argument("--population", type=Path)
    args = parser.parse_args(argv)
    try:
        report = run_screen(args.fixtures, args.junit, args.population)
    except Exception as error:
        # A traceback could print payload carried in an exception message.
        reason = f"unreadable_input:{type(error).__name__}"
        report = {"verdict": "invalid", "reasons": [reason]}
    print(json.dumps(report, indent=2))
    return 1 if report["verdict"] == "invalid" else 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `python -m pytest -q tests/test_worker_screen.py`
Expected: PASS, `23 passed`

- [ ] **Step 5: Run the command on the synthetic controls**

Run: `python -m omlx.worker_eval.screen tests/fixtures/worker`
Expected: exit 0 and `"verdict": "inconclusive"` with `"reasons": ["no_observed_population"]`

- [ ] **Step 6: Commit**

```sh
git add omlx/worker_eval/screen.py tests/test_worker_screen.py
git commit -m "feat(worker): add the offline value screen command"
```

## Task 9: Refuse every contract but the approved one

**Files:**
- Create: `omlx/worker_contract.py`
- Test: `tests/test_worker_contract.py`

- [ ] **Step 1: Write the failing test**

```python title="tests/test_worker_contract.py"
# SPDX-License-Identifier: Apache-2.0
"""The approved task contract, its rejected overrides and the negative record."""

import copy
import json
from pathlib import Path

from omlx.worker_contract import (
    contract_violations,
    inference_cutoff_ms,
    qualification_gaps,
)

FIXTURES = Path(__file__).parent / "fixtures"
TRIAGE = json.loads((FIXTURES / "worker/contracts/triage.json").read_text())
RECORD = json.loads((FIXTURES / "worker/contracts/qualification.json").read_text())
WIRE = json.loads((FIXTURES / "worker_v1.json").read_text())
APPROVED, BINDINGS = TRIAGE["contract"], TRIAGE["bindings"]
REFUSALS = [
    ["unknown_field:extra"],
    ["unbound_policy:inputPolicy", "changed:inputPolicy"],
    ["changed:taskVersion"],
    ["unbound_policy:verificationPolicy", "changed:verificationPolicy"],
    ["unbound_policy:executionProfile", "changed:executionProfile"],
    ["relaxed:maxAttempts"],
    ["relaxed:allowTools"],
    ["relaxed:allowPersistence"],
    ["relaxed:allowRemoteExecution"],
]


def violations(candidate):
    return contract_violations(candidate, approved=APPROVED, bindings=BINDINGS)


def test_the_approved_contract_has_no_violations():
    assert violations(APPROVED) == []


def test_every_recorded_override_is_refused_for_its_own_reason():
    overrides = TRIAGE["rejectedOverrides"]
    assert len(overrides) == len(REFUSALS)
    for override, expected in zip(overrides, REFUSALS, strict=True):
        assert violations(APPROVED | override) == expected, override


def test_a_boolean_is_not_an_attempt_count():
    assert violations(APPROVED | {"maxAttempts": True}) == ["relaxed:maxAttempts"]


def test_a_policy_must_be_the_name_of_an_installed_binding():
    candidate = APPROVED | {"inputPolicy": [APPROVED["inputPolicy"]]}
    assert violations(candidate) == ["unbound_policy:inputPolicy", "changed:inputPolicy"]


def test_a_missing_field_is_refused():
    candidate = {k: v for k, v in APPROVED.items() if k != "deadlineMs"}
    assert violations(candidate) == ["missing_field:deadlineMs"]


def test_the_inference_cutoff_leaves_room_to_check_and_deliver():
    cutoff = inference_cutoff_ms(APPROVED, BINDINGS)
    assert cutoff == 27_000 == WIRE["scenario"]["dispatchScope"]["startBefore"]
    assert inference_cutoff_ms(APPROVED | {"deadlineMs": 3_000}, BINDINGS) is None


def test_the_negative_record_cannot_qualify():
    gaps = qualification_gaps(RECORD)
    assert gaps[:2] == ["synthetic", "not_qualified"]
    assert len(gaps) == 18
    assert {"unidentified:client", "no_evidence:R6", "unset:expiresAt"} <= set(gaps)
    assert len(qualification_gaps({"serviceIdentities": None})) == 18


def test_a_filled_record_has_no_gaps():
    record = copy.deepcopy(RECORD)
    record.update(synthetic=False, qualified=True, reviewedAt="r", expiresAt="e")
    record["serviceIdentities"] = dict.fromkeys(record["serviceIdentities"], "id")
    for entry in record["compatibility"].values():
        entry["evidence"] = ["run-1"]
    record["revisions"]["reconciled"] = "sha"
    record["runtime"]["memoryLimitBytes"] = 1
    assert qualification_gaps(record) == []
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest -q tests/test_worker_contract.py`
Expected: FAIL with `ModuleNotFoundError: No module named 'omlx.worker_contract'`

- [ ] **Step 3: Write the implementation**

```python title="omlx/worker_contract.py"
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
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `python -m pytest -q tests/test_worker_contract.py`
Expected: PASS, `8 passed`

- [ ] **Step 5: Commit**

```sh
git add omlx/worker_contract.py tests/test_worker_contract.py
git commit -m "feat(worker): validate task contracts and qualification records"
```

## Task 10: Prove the fixtures agree with each other

This task adds no production code, so it has no failing first run. The mutation tests are the evidence that the checks can fail.

**Files:**
- Test: `tests/test_worker_fixtures.py`

- [ ] **Step 1: Write the test**

```python title="tests/test_worker_fixtures.py"
# SPDX-License-Identifier: Apache-2.0
"""The synthetic delegation fixtures agree with each other and with the design."""

import copy
import json
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"
WIRE = json.loads((FIXTURES / "worker_v1.json").read_text())
MANIFEST = json.loads((FIXTURES / "worker/manifest.json").read_text())
ORACLES = json.loads((FIXTURES / "worker/oracles.json").read_text())
TRIAGE = json.loads((FIXTURES / "worker/contracts/triage.json").read_text())
RECORD = json.loads((FIXTURES / "worker/contracts/qualification.json").read_text())
SCREEN = json.loads((FIXTURES / "worker/economics/screen.json").read_text())
CASE_KEYS = {"group", "stratum", "test", "events", "padAt"}


def wire_violations(corpus):
    problems = []
    scenario = corpus["scenario"]
    scope = scenario["dispatchScope"]
    cutoff = (
        scenario["finalDeadline"]
        - scenario["verificationReserve"]
        - scenario["deliveryReserve"]
    )
    if scope["startBefore"] != cutoff:
        problems.append("start_cutoff")
    ids = [case["id"] for case in corpus["cases"]]
    if len(ids) != len(set(ids)):
        problems.append("duplicate_id")
    for case in corpus["cases"]:
        axi, starts = case["axi"], case["effects"]["inferenceStarts"]
        execution, error, data = axi["context"]["execution"], axi["error"], axi["data"]
        ok = axi["status"] == "ok"
        usage = data["usage"] if data else None
        checks = {
            "success_shape": ok == (case["exit"] == 0) == (data is not None) == (error is None),
            "success_started": not ok or (execution == "started" and starts == 1),
            "refusal_never_started": execution != "not_started" or starts == 0,
            "known_start_counted": execution != "started" or starts == 1,
            "retry_only_before_start": not (error and error["retryable"])
            or (execution == "not_started" and error["code"] == "RATE_LIMITED"),
            "unknown_is_closed": execution != "unknown"
            or (error["code"] == "OUTCOME_UNKNOWN" and not error["retryable"]),
            "one_post_one_start": case["effects"]["upstreamPosts"] <= 1 and starts in (0, 1),
            "no_next_steps": axi["nextSteps"] == [] and bool(axi["noNextStepsReason"]),
            "usage_adds_up": usage is None
            or (
                usage["promptTokens"] == scenario["promptTokens"]
                and usage["completionTokens"] <= scope["maxTokens"]
                and usage["totalTokens"]
                == usage["promptTokens"] + usage["completionTokens"]
            ),
        }
        problems += [f"{case['id']}:{name}" for name, holds in checks.items() if not holds]
    hidden = {
        case["effects"]["inferenceStarts"]
        for case in corpus["cases"]
        if case["axi"]["context"]["execution"] == "unknown"
    }
    if hidden != {0, 1}:
        problems.append("unknown_must_hide_both_start_counts")
    return problems


def test_the_wire_corpus_is_internally_consistent():
    assert wire_violations(WIRE) == []


def test_the_check_detects_a_retryable_unknown_and_a_started_refusal():
    broken = copy.deepcopy(WIRE)
    by_id = {case["id"]: case for case in broken["cases"]}
    by_id["bare-503-after-dispatch"]["axi"]["error"]["retryable"] = True
    by_id["provider-before-start"]["effects"]["inferenceStarts"] = 1
    assert wire_violations(broken) == [
        "bare-503-after-dispatch:retry_only_before_start",
        "bare-503-after-dispatch:unknown_is_closed",
        "provider-before-start:refusal_never_started",
    ]


def test_the_check_detects_a_moved_start_cutoff():
    broken = copy.deepcopy(WIRE)
    broken["scenario"]["dispatchScope"]["startBefore"] += 1
    assert wire_violations(broken) == ["start_cutoff"]


def test_labels_cover_exactly_the_manifest_groups_and_stay_out_of_it():
    groups = [case["group"] for case in MANIFEST["classification"]]
    assert len(groups) == len(set(groups)) == 15
    assert set(groups) == set(ORACLES["classification"])
    assert {c["group"] for c in MANIFEST["challenges"]} == set(ORACLES["challenges"])
    assert all(set(case) <= CASE_KEYS for case in MANIFEST["classification"])
    assert MANIFEST["qualificationEvidence"] is False
    assert MANIFEST["permissions"] == "offline-only"


def test_the_rules_declare_what_the_classifier_assumes():
    rules = MANIFEST["rules"]
    assert rules["fieldOrder"] == ["test", "state", "diagnostic"]
    assert rules["requireSingleKnownCategory"] is True
    assert set(MANIFEST["padding"]) == {"unit", "copiesPerLongCase"}
    for case in MANIFEST["classification"]:
        assert 0 <= case.get("padAt", 0) <= len(case["events"]), case["group"]
        voters = [
            event
            for event in case["events"]
            if event[0] == case["test"] and event[1] == rules["state"]
        ]
        assert voters, case["group"]


def test_the_screen_pins_the_design_floors_and_sample_sizes():
    policy = SCREEN["trialPolicy"]
    assert SCREEN["thresholdsPercent"] == {
        "total": 20,
        "incremental": 10,
        "verifiedWork": 25,
    }
    assert policy["minZeroHarmGroupsPerComparison"] == 149
    assert policy["minZeroEscapeIncorrectProposals"] == 299
    assert policy["confirmationRepeats"] == 1
    assert (policy["developmentTasks"], policy["minHeldOutTasks"]) == (30, 10)


def test_contract_record_and_wire_scenario_describe_one_configuration():
    contract = TRIAGE["contract"]
    profile = TRIAGE["bindings"][contract["executionProfile"]]
    scope = WIRE["scenario"]["dispatchScope"]
    for key in ("taskClass", "taskVersion", "verificationPolicy"):
        assert RECORD[key] == contract[key]
    assert RECORD["profile"] == contract["executionProfile"]
    assert RECORD["limits"] == {
        "maxAttempts": contract["maxAttempts"],
        "maxGeneratedTokens": contract["maxGeneratedTokens"],
        "deadlineMs": contract["deadlineMs"],
        "automaticRetry": False,
    }
    assert scope["maxTokens"] == contract["maxGeneratedTokens"]
    assert WIRE["scenario"]["finalDeadline"] == contract["deadlineMs"]
    assert scope["variant"] == RECORD["runtime"]["variant"] == profile["variant"]
    assert RECORD["runtime"]["template"] == profile["template"]
    assert TRIAGE["rejectedEffects"] == {"dispatches": 0, "inferenceStarts": 0}


def test_the_fixtures_describe_the_three_process_path():
    assert "maxUses" not in WIRE["scenario"]["dispatchScope"]
    assert "grantScope" not in WIRE["scenario"]
    assert set(RECORD["serviceIdentities"]) == {
        "operator",
        "parent",
        "client",
        "supervisor",
        "server",
        "serviceAccount",
    }
    assert "signedIdentities" not in RECORD
    assert RECORD["runtime"]["engine"] == "VLMBatchedEngine"
    assert RECORD["compatibility"]["R5"]["interfaces"] == [
        "server",
        "worker_dispatch",
        "worker_supervisor",
    ]
```

- [ ] **Step 2: Run the test**

Run: `python -m pytest -q tests/test_worker_fixtures.py`
Expected: PASS, `8 passed`

- [ ] **Step 3: Commit**

```sh
git add tests/test_worker_fixtures.py
git commit -m "test(worker): check the delegation fixtures against each other"
```

## Task 11: Document the screen, then run it on real outcomes

**Files:**
- Modify: `CONTEXT.md` (append)
- Modify: `docs/TESTING.md` (append)
- Create, after the screen has run: `docs/adr/0005-screen-value-before-runtime-work.md` (use the next free number if 0005 is taken)

Steps 1–4 need no data. Steps 5–8 need runner outcomes from the operator's ordinary work and the operator's usage records. Nobody may invent either, so an agent stops after Step 4.

- [ ] **Step 1: Check the whole package and its style**

Run: `python -m pytest -q tests/test_worker_triage.py tests/test_worker_replay.py tests/test_worker_recovery.py tests/test_worker_credit.py tests/test_worker_bounds.py tests/test_worker_splits.py tests/test_worker_junit.py tests/test_worker_screen.py tests/test_worker_contract.py tests/test_worker_fixtures.py`
Expected: PASS, `103 passed`

Run: `python -m ruff check omlx/worker_triage.py omlx/worker_contract.py omlx/worker_eval tests/test_worker_triage.py tests/test_worker_replay.py tests/test_worker_recovery.py tests/test_worker_credit.py tests/test_worker_bounds.py tests/test_worker_splits.py tests/test_worker_junit.py tests/test_worker_screen.py tests/test_worker_contract.py tests/test_worker_fixtures.py`
Expected: `All checks passed!`

- [ ] **Step 2: Add the new term to the glossary**

Append to `CONTEXT.md`, after a blank line:

```markdown
**Local work ceiling**: The share of answer-required arrivals that the frozen rules leave unresolved. Verified local work cannot exceed it, because a rule resolution earns no model credit.
```

- [ ] **Step 3: Document the commands**

Append to `docs/TESTING.md`, after a blank line:

```markdown
## Delegation value screen

Run `python -m pytest -q tests/test_worker_triage.py tests/test_worker_replay.py tests/test_worker_recovery.py tests/test_worker_credit.py tests/test_worker_bounds.py tests/test_worker_splits.py tests/test_worker_junit.py tests/test_worker_screen.py tests/test_worker_contract.py tests/test_worker_fixtures.py` for the offline delegation checks. They use only the synthetic fixtures in `tests/fixtures/worker/` and `tests/fixtures/worker_v1.json`, need no model and never open a socket.

Run `python -m omlx.worker_eval.screen tests/fixtures/worker --junit RUN.xml` to count how many real failed tests the frozen rules leave unresolved. The command prints counts and a verdict only. `candidate` needs both runner outcomes and a measured population, and permits a review of the next work package; no verdict authorizes inference. The command pins the SHA-256 of `manifest.json`, `oracles.json` and `economics/screen.json`: when one of them changes on purpose, update its digest in `omlx/worker_eval/screen.py` in the same change, or the screen reports `invalid`.
```

- [ ] **Step 4: Commit the documentation**

```sh
git add CONTEXT.md docs/TESTING.md
git commit -m "docs(worker): document the offline value screen"
```

- [ ] **Step 5: Capture runner outcomes from the parent's ordinary work**

For each test run the OMP parent would have triaged in the chosen window, have the runner write JUnit output to a directory outside the repository. For pytest add `--junitxml="$HOME/omlx-screen/$(date +%s).xml"`. Do not collect output from runs made only to produce failures. Do not copy these files into the repository.

- [ ] **Step 6: Run the screen on them**

Run: `python -m omlx.worker_eval.screen tests/fixtures/worker $(printf -- '--junit %s ' "$HOME"/omlx-screen/*.xml)`
Expected: exit 0 and one of `stop` with `rules_leave_too_little`, or `inconclusive` with `no_measured_population`, `no_failed_arrivals` or `too_few_failed_arrivals`.

`stop` ends the CI classification class: improve the rules or keep the parent, and go to Step 8. `no_failed_arrivals` and `too_few_failed_arrivals` mean the window is too short: extend it once, before looking at any other number.

- [ ] **Step 7: Supply the measured population, only if Step 6 was `no_measured_population`**

Write `$HOME/omlx-screen/population.json` from the operator's own usage records for the same window. `A` and `E` are frontier tokens for the current workflow and for rules plus parent. `maxAvoidable` is the frontier work on rule abstentions that an accepted local finding could remove. `minOverhead` is the least routing, staging, approval and review it adds. `answerRequired` and `maxCredited` are whole counts, and `maxCredited` can exceed neither the abstention count nor the ceiling from Step 6. Leave an unknown number as `null`; never estimate it as zero. Keep `source` as `approved-aggregate` only if the numbers come from real records.

```json
{"source": "approved-aggregate", "window": "2026-12-01/2026-12-21", "A": null, "E": null, "maxAvoidable": null, "minOverhead": null, "answerRequired": null, "maxCredited": null}
```

Run: `python -m omlx.worker_eval.screen tests/fixtures/worker $(printf -- '--junit %s ' "$HOME"/omlx-screen/*.xml) --population "$HOME/omlx-screen/population.json"`
Expected: exit 0 and `stop`, `inconclusive` or `candidate`.

If the build cost, monthly benefit and monthly ongoing cost are all priced, run `python -c "from omlx.worker_eval.recovery import break_even_months; print(break_even_months(BUILD, BENEFIT, ONGOING))"` with the three numbers. It prints the months to repay as an exact fraction such as `4` or `100/27`, `never`, or `None` when a price is unknown or negative. `None` means no monetary claim.

- [ ] **Step 8: Record the decision**

Create `docs/adr/0005-screen-value-before-runtime-work.md`. Replace the two bracketed values with the verdict and reasons printed in Step 6 or Step 7; record no other output.

```markdown
# Screen value from real runner outcomes before runtime work

Decide whether to build the delegation runtime from an offline screen of real failed tests, not from synthetic controls. Verified local work cannot exceed the share of failures that the frozen rules leave unresolved, so a screen that reports `stop` ends the task class without any inference. Only `candidate` permits a review of the isolation package.

Verdict on [window]: [verdict and reasons].
```

```sh
git add docs/adr/0005-screen-value-before-runtime-work.md
git commit -m "docs(worker): record the offline value screen decision"
```

## Exit gate

WP1 is complete when all of the following hold:

1. The 103 offline tests and the ruff check in Task 11 Step 1 pass on the committed tree.
2. The ADR from Task 11 Step 8 records a verdict from real runner outcomes. A verdict from synthetic controls alone does not close WP1.
3. For `stop` or `inconclusive`, no later package starts. For `candidate`, the next action is a review that settles findings 2–7 above, then a WP2 plan in this format.

No outcome of this plan authorizes a model call, a live trial or a deployment tier.
