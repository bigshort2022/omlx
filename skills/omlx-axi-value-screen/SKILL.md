---
name: omlx-axi-value-screen
description: Use when checking the omlx-axi (wp1) collection window, explaining its report counts or verdict, supplying usage records for it, or recording Decision A.
---

# The omlx-axi value screen

The screen decides from real failed tests whether omlx-axi is worth building. Its verdict is whatever the command prints. Run the `omlx-axi-navigator` check first. Procedure: [WP1 Task 11](../../docs/superpowers/plans/2026-12-21-omlx-axi-wp1-value-screen.md#task-11-document-the-screen-then-run-it-on-real-outcomes) and [the collector guide](../../docs/TESTING.md#collect-ordinary-pytest-results-on-macos).

## Who does what

- **Agent:** run `~/omlx-screen/wp1 status` when asked, explain it, draft the decision record.
- **Operator only:** `open`, `shorten`, `purge`, `schedule` and `usage`. Offer the command and its effect; let them run it.

Leave everything under `~/omlx-screen` unopened and unchanged; `status` prints what you need.

## Reading `status`

| It shows | It means |
| --- | --- |
| Active, no reports, none pending | No eligible run was captured. This is not "no failures": a passing run also leaves a report. Check that sessions start through `wp1 run`. The window covers the approved repository and its linked worktrees, not clones |
| Pending after the runs ended | A capture is incomplete. It blocks the verdict |
| Closed, with a screen result | Report the verdict and reasons as printed |

Count only ordinary runs. Never cause, repeat or keep a failure to fill the window.

## After the verdict

| Verdict | What follows |
| --- | --- |
| `stop` | The class ends. Improve the rules or keep the parent |
| `candidate` | A review of the next package. Nothing more |
| `inconclusive`: `no_failed_arrivals`, `too_few_failed_arrivals` | The sample is too small and no window is left. The operator stops or approves a new plan |
| `inconclusive`: `no_measured_population`, `unavailable:` | The operator supplies usage from their own records. Unknown fields stay `null`; never estimate them |
| `invalid` | Nothing was decided. Report the reason |

Inconclusive is a complete answer. Do not say which way it leans. If the user needs a decision today, give them the printed verdict and what would settle it.

## No more windows

The rule allows two windows and the current one is the second; the first was replaced early and the user counted it. The collector cannot extend a window either. When this one closes, the operator chooses to stop or approves a new plan. Opening another would also mean purging this one, which deletes its sample for good.

## Recording

Draft the decision record as Task 11 Step 8 shows, plus the matching stage record. Include the window, verdict and reasons and nothing else. The user approves before you commit.

## Rules for all omlx-axi work

- No skill, verdict or passed gate authorizes inference. Only the operator does.
- Agents prepare, check and propose. They do not start services, load models, change settings or widen use.
- A failed or missing gate means stop, never a switch to ordinary chat, another model or another host.
