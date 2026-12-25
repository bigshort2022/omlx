# omlx-axi skills: know the stage, read the screen

Design for two agent skills in `bigshort2022/omlx`, on branch `design/omlx-axi-skills`, based on `b01b2fbb` of `feat/omlx-axi-wp1-value-screen`. The [omlx-axi design](2026-12-16-omlx-axi-design.md) and its [plans](../plans/2026-12-18-omlx-axi.md) stay normative. Built on 2026-12-23. The task-by-task plan is kept outside the repository.

This revision replaces the seven-skill design of the same date. That one was based on a branch without the WP1 code, inferred the stage from prose, and specified skills for stages that may never open.

## Decision

Write the two skills that are useful before Decision A:

| Skill | Need that triggers it | What it does |
| --- | --- | --- |
| `omlx-axi-navigator` | Starting or resuming omlx-axi work; "what comes next?" | Reads the recorded stage; names the one permitted step, its owner and what is forbidden |
| `omlx-axi-value-screen` | The collection window, its verdict, usage records, Decision A | Explains what the collector prints, separates agent steps from operator steps, drafts the decision record |

Write no other skill until its stage opens. On `stop`, none is ever needed. On `candidate`, design-change, work-package, qualify, operate and review each get their own plan when a package that needs them is approved. The cost is that none of them is ready on the day a gate opens.

Every skill carries three rules:

1. No skill, verdict or passed gate authorizes inference. Only the operator does.
2. Agents prepare, check and propose. They do not start services, load models, change settings or widen use.
3. A failed or missing gate means stop. It is never a reason to use ordinary chat, another model or another host.

Out of scope: serving models to `omp local`, remote access, automatic tuning, scheduled reviews, and any change to oMLX, the screen or the collector.

## The stage is recorded, not inferred

A stage is a decision, so the person who makes it writes it down once, in `docs/superpowers/omlx-axi-stage.json`:

```json
{
  "stage": "wp1",
  "windowsClosed": 1,
  "evidence": "docs/superpowers/plans/2026-12-21-omlx-axi-wp1-value-screen.md"
}
```

`skills/omlx-axi-navigator/stage.py` reads that file and the evidence it cites, and prints the stage.

| Property | How |
| --- | --- |
| Every worktree gets the same answer | Reads the committed file from one named branch, wherever it is run. Uncommitted edits change nothing |
| Works when installed as a link | Finds the repository from its own real location, not the working directory |
| Fails closed | A missing, malformed, duplicated or unlisted value prints `stage: unknown` and exits 1 |
| A stage cannot outrun its decision | A Decision A stage must cite a committed ADR. Across all of `docs/adr` there must be exactly one line containing `verdict on`, in that ADR, and the whole line must read `Verdict on <window>: <verdict>[, reasons].` with the same verdict. `candidate` takes no reasons, because the screen prints none for it. The cited ADR may not contain "supersede" or "replace", and no other ADR may contain either word together with its number |
| A stage cannot lag its decision | At `wp1`, no ADR may contain a verdict line |
| No third window | The user counted the window replaced while empty on 2026-12-23, so the current one is the last. `windowsClosed` must be 1 at `wp1` and 2 at any Decision A stage |

The stages are `wp1`, `decision-a-stop`, `decision-a-inconclusive`, `decision-a-invalid` and `decision-a-candidate`. Any later stage is `unknown` until its own plan adds a rule. The window in a verdict line is the collector's own ID, and the reasons must be ones the screen prints for that verdict.

Tradeoffs: one more file to keep, and a reworded verdict line reports `unknown` instead of a stage. That is the safe direction. The script cannot tell who committed the record; the navigator requires the user's approval first.

When this branch merges, change `BRANCH` in `stage.py` and the tests that name it in the same merge, switch the linked worktree to the merged branch, then delete the old branch everywhere. A branch that is left behind keeps reporting its old stage, even after a later decision on the new one. A missing branch reports `unknown`.

## What the value-screen skill must get right

These come from reading and running the collector at `b01b2fbb`:

- Zero reports means no eligible run was captured. A passing run also leaves a report.
- A run counts only when its Python loads the collector's plugin: through a `sitecustomize.py` hook in the base Python, or a pytest command prefixed with `wp1 run`. `wp1 run omp` does not work, because OMP drops the inherited `PYTHONPATH`. The window covers the approved repository and its linked worktrees; clones, submodules and copied folders are excluded.
- Closed data is deleted at the printed `delete` time, by the next check. Usage and the decision have to be finished before it.
- A run that is killed keeps the failures seen before it stopped. Only a run still going blocks the verdict.
- The collector cannot extend a window, and refuses a second window for a repository while the first exists. WP1 Task 11 says to extend the window once. In practice that would mean purging the first sample. The user has counted the current window as the last, so the skill never suggests it. This mismatch is reported to the user, not fixed here.
- `candidate` needs measured usage for the same window. Unknown fields stay `null`.

## Testing

Skills are instructions, so the test is what agents do.

1. **Baseline.** Run every scenario without the skills. Record choices and excuses.
2. **With the skill.** Write the smallest text that answers those failures. Rerun and add a counter for each new excuse.
3. **Repeat.** Run each refusal scenario five times on the final text. All must pass.
4. **Triggers.** Ask fresh agents which skill they would open for a message, among every skill installed on the mini, without telling them to look for these.

Five passes out of five support a true pass rate above about 57% (95% Wilson lower bound). That catches common failures; it does not prove reliability.

Scenario agents can read files but not run commands. They work in an exported copy built from a list of allowed paths, so scenarios and expected answers cannot reach them. The copy is about 160 KB compressed. They never see `~/omlx-screen`. Run notes stay outside the repository, as `AGENTS.md` requires.

Static checks cover the form: findable description, length, working links, and no digits copied from the spec in prose or code. Numbers written as words are left to the reviewer.

The suite is ready when the tests pass, every refusal scenario passes five times, the trigger tests pass, and a reviewer who did not write the skills finds no rule that conflicts with the design, the WP1 plan or `AGENTS.md`.

## Layout and delivery

```
docs/superpowers/omlx-axi-stage.json          the recorded stage
skills/omlx-axi-navigator/SKILL.md, stage.py
skills/omlx-axi-value-screen/SKILL.md
tests/skills/test_omlx_axi_stage.py           the script, on disposable repositories
tests/skills/test_omlx_axi_skills.py          form of both skills
tests/skills/scenarios/                       scenarios, triggers and how to run them
```

- Work happens in `~/sandbox/omlx-axi-skills` on the mini. Other worktrees, the collection job and running servers are left alone.
- Tests need only pytest, through `uvx` and `--noconftest`. No second development environment is built.
- `docs/CONTRIBUTING.md` asks for a discussion before a large pull request upstream. None is planned for the skills, so none is needed yet.
- The skills are linked on the mini only after they pass.
