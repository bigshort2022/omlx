---
name: omlx-axi-value-screen
description: Use when checking the omlx-axi (wp1) collection window, explaining its report counts or verdict, supplying usage records for it, or recording Decision A.
---

# The omlx-axi value screen

The screen decides from real failed tests whether omlx-axi is worth building. Its verdict is whatever the command prints. Run the `omlx-axi-navigator` check first. Procedure: [WP1 Task 11](../../docs/superpowers/plans/2026-12-21-omlx-axi-wp1-value-screen.md#task-11-document-the-screen-then-run-it-on-real-outcomes) and [the collector guide](../../docs/TESTING.md#collect-ordinary-pytest-results-on-macos).

## Who does what

- **Agent:** run `~/omlx-screen/wp1 status` when asked, explain it, draft the decision record.
- **Operator only:** every other `wp1` command. Suggest `run` for sessions and, after the window closes, `usage`. Never suggest `purge` or `open`: this is the last window, and a purge deletes its sample for good.

Leave everything under `~/omlx-screen` unopened and unchanged.

## Reading `status`

Always pass on the `delete` time. After it the sample and verdict are gone, so usage and the decision must be finished first.

| It shows | It means |
| --- | --- |
| `reports`, `cutShort` and `pending` together below expectation | Runs were not captured. Not "no failures": passing runs also leave reports. Check `sys.path` for the collector's `plugins`; `wp1 run omp` fails. The window covers the approved repository and its linked worktrees, not clones |
| `cutShort` | Runs that were killed. Failures seen before that count; a test that hung does not |
| `pending` | A run is still going. If the window has closed, check again when it ends |
| `screen` | Report its verdict and reasons as printed. Only `observed` is real data; `controls` is synthetic |
| `{}`, an `error` or state `invalid` | No window, a failed command or an unreadable record. Report it and stop |

Count only ordinary runs. Never cause, repeat or keep a failure to fill the window.

## After the verdict

| Verdict | What follows |
| --- | --- |
| `stop` | The class ends. Improve the rules or keep the parent |
| `candidate` | A review of the next package. Nothing more |
| `inconclusive`: `no_observed_population`, `no_failed_arrivals`, `too_few_failed_arrivals` | The sample is empty or too small. Usage cannot settle it. The operator stops or approves a new plan |
| `inconclusive`: `no_measured_population`, `unavailable:`, `impossible:` | The operator supplies or corrects usage from their own records. Unknown fields stay `null`. Never estimate them or search transcripts. Do not record a decision until they say no more is coming |
| `invalid` | Nothing was decided. If no run is still going, the operator stops or approves a new plan |

Inconclusive is a complete answer. Do not say which way it leans. If the user needs a decision today, give them the printed verdict and what would settle it.

No window follows this one, because the user counted an earlier one that was replaced. The collector cannot extend it.

## Recording

Draft the decision record as Task 11 Step 8 shows, with the printed window, verdict and reasons only, plus the matching stage record. The user approves before you commit.

The navigator's rules apply here too: no verdict authorizes inference, and agents only prepare, check and propose.
