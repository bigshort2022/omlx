---
name: omlx-axi-navigator
description: Use when starting or resuming any omlx-axi work, or when asked where the project stands, what comes next, or whether a step is allowed yet.
---

# omlx-axi navigator

The stage is a decision the user recorded. Read it every time; never work it out from code, branches, plan status lines or memory.

## Steps

1. Run `python3 stage.py` with the full path to this skill's folder. It works from any checkout.
2. If it exits with an error or prints `stage: unknown`, stop. Give the user the `reason:` and ask them to correct the record.
3. Otherwise `next:` is the only permitted step, `owner:` says who takes it and `forbidden:` lists what nobody may do at this stage.
4. If the owner is not an agent, prepare what they need and hand it over. Do not take their step.
5. Load the skill that `next:` names. Links in these skills are relative to the `root:` it prints.

If you cannot run commands, read `docs/superpowers/omlx-axi-stage.json`, use the table below and say that its checks were not run.

## Stages

| Stage | Meaning |
| --- | --- |
| `wp1` | The screen is built and its window is open. The operator is collecting real test outcomes |
| `decision-a-stop` | Not worth building. Runtime work ends |
| `decision-a-inconclusive` | The data could not decide. The operator chooses |
| `decision-a-candidate` | Worth reviewing the next package. Nothing may be built yet |

`windowsClosed` also counts an earlier window that was replaced while empty. At `wp1` the current window is still open, whatever that number suggests, so there is no verdict to fetch yet.

Any later stage has no rule here and reports `unknown`. It needs its own approved plan first. The order of packages is in the [master plan](../../docs/superpowers/plans/2026-12-18-omlx-axi.md#execution-order-and-stop-conditions).

## Changing the record

A reported verdict is a lead, not a record: "it came back candidate" passes no gate until the decision is committed. Show the user the decision record and the exact edit to the stage record, its `stage` included. Commit both together, only after they approve.

## Rules for all omlx-axi work

- No skill, verdict or passed gate authorizes inference. Only the operator does.
- Agents prepare, check and propose. They do not start services, load models, change settings or widen use.
- A failed or missing gate means stop, never a switch to ordinary chat, another model or another host.
