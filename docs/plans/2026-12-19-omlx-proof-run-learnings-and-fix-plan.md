# oMLX proof-run learnings and the plan to fix the route-versus-enforcer gap

Status: plan, not built. This file changes no code and records no new measurement.

It collects what the oMLX proof runs and checks showed, then plans the next work in the order the owner chose: fix the route-versus-enforcer estimate gap first, then measure the queue change on Qwen4 again.

Task keys below (OMLX-2 and so on) name the records the facts came from. Times are local to the machine that ran the checks, on 2026-12-18 unless a date is given. Every number is copied from a kept result, log or report; where a number is a reading of a system-wide counter, the text says so.

## 1. Summary

| Question | Answer today |
| --- | --- |
| Does the queue change (OMLX-4) work? | On a small model (Qwen2.5-1.5B): yes. Base returned HTTP 400 to the second request in 5 of 5 runs; the branch served it in 5 of 5. |
| Is it proven on Qwen4? | No. No Qwen4 A/B or no-regression number exists. |
| Why not? | Two separate blockers: the Mini swaps when Qwen4 loads, and at the sizes that fit the Mini the memory enforcer aborts prompt A at ceilings where the route would still reject prompt B beside it. |
| What is the gap? | The route's estimate for a prefill is 1.0 to 1.7 GiB lower than the peak the process memory enforcer reads (OMLX-13). |
| What is next? | Fix or document the gap as its own change (OMLX-13), apply it to both A/B arms, then run a calibration with a stated pass rule, then the full A/B. |
| Is a burst or priority change worth applying? | Yes, and it is already applied to the live settings file (OMLX-12, OMLX-14, OMLX-15). |

## 2. Background

- OMLX-2 is the parent: review oMLX on the Mini, rank an optimization roadmap, build the first agreed feature on the fork. It stopped at its $100 cost limit; the owner chose Stop here, so the work is parked with everything kept.
- OMLX-3 produced the roadmap. Its first slice, built in OMLX-4, is the queue change: a request that fits once the running reply finishes waits in the queue instead of getting HTTP 400. The owner picked it because the live Qwen4 server turned such requests away: its log holds 17 "prefill memory guard rejected" 400s on 2026-12-08 to 12-10 (8, 6 and 3 per day) and none later. The log carries no request concurrency, so it cannot show that a second request was running at each rejection.
- OMLX-4's branch head is `cfe979cf`, on base `8afab1cf`. Nothing is pushed. The change is in `omlx/scheduler.py` (`_fits_once_admitted_finish`, the route preflight, and in-stream `_preflight_memory_check` with a `wait_for_admitted` rejection that `_schedule_waiting` re-queues).
- The live Qwen4 server is a launchd agent running an upstream checkout (0.8.6rc1, two commits before the base), not the branch. The owner had it stopped to relaunch it "the right way"; the relaunch is still pending. Its settings file already carries the OMLX-15 values (section 7).

## 3. What the queue change showed on the small model (OMLX-4)

Setup: isolated server, Qwen2.5-1.5B-Instruct-4bit, memory ceiling 2.383 GB, 16,000-token prompts, cache store on, A-B-B-A block order, 5 runs per arm.

| Check | Base | Branch |
| --- | --- | --- |
| B beside a running A | HTTP 400 in 5 of 5 (and in 1 verification run) | HTTP 200 in 5 of 5 |
| B's first token after A's last token | not applicable (rejected) | 23.4, 24.3, 23.6, 24.0, 24.4 s |
| Same 16K prompt alone, time to first token | 14.9, 22.4, 23.7 s | 15.7, 22.7, 23.7 s |
| 30,000-token prompt, too big for the ceiling but under the 32,768 context limit | 400 in 0.18 to 0.42 s | same |
| A's decode rate while B waited | about 8.8 chunks/s | about 8.8 chunks/s (same as base) |

Learnings:

1. The queue change does what it was built for on a small model.
2. The plan's "first token at most 2 s after A's last token" cannot be judged on this Mini. B needs a 16K prompt for the small ceiling to bind reliably, and that prompt alone takes 15 to 24 s to its first token, so the wait after A ends is about B's own prefill time. The queue's own delay is not separable below that run-to-run spread. The bound question was left unanswered (the owner chose Not now) and dropped; a later plan must measure the same prompt sent to base right after A ends and judge the difference.
3. The 4-client speed check compared unequal work. The test ceiling still rejected 4 of 32 requests on main while the branch served all 32. The medians (branch 95.6 percent of base for decode, 102.3 percent for p95 first token) are therefore invalid, not a regression. Base's own 4-client slot medians varied from 8.5 to 14.8 chunks/s. Any rerun must use a ceiling no request reaches and compare only when both arms show zero rejections.
4. At 1 client the branch measured 97.3 percent of base decode and 98.9 percent of base p95 first token (24 samples).
5. Earlier attempts failed on harness margins, not on the code: a ceiling 0.06 GB above the smallest one that serves B alone failed verification because the server keeps about 0.3 GB of freed memory resident after a reply; 8K-token prompts left a window of only about 0.27 GB; a 70K-token too-big prompt hit the 32,768 context limit instead of the memory guard. Moving to 16K prompts and a 0.37 GB margin worked.
6. Code-level proof: 5 new tests (4 scheduler, 1 route) fail on base and pass on the branch, 10 consecutive rounds with no retries. The default suite passed 18,769 with 3 failures that also fail on untouched main (two Codex tests in `tests/test_integrations.py`, one in `tests/test_prefill_helper.py`; tracked as OMLX-9).
7. Queue order (review finding F7): the owner chose strict order. A waiting request keeps the head of the queue, so later requests that would fit now also wait for the running reply. The merge story must say so.

## 4. Why no Qwen4 proof exists (OMLX-4, OMLX-8)

### 4.1 Timeline of the Qwen4 attempts

| When | Run | Result |
| --- | --- | --- |
| 2026-12-16, 5:47 PM | Isolated Qwen4 probe, ceiling 45 GB | Model loaded in about 22 s (actual 29.45 GB, estimate 30.57 GB). The swapouts counter rose about 282,000 pages (about 4.4 GiB) and swap used went from 8.8 to 12.0 GB; idle swapouts afterwards were 0. A one-request "Say hi." returned 200 with no content tokens, because the model streams a reasoning field first, so the harness must read that stream. |
| 12-18, 6:00 AM | Full A/B, attempt 1 | Stopped in calibration, no data: a harness defect (one scratch folder reused across ceilings, so a later try hit the prefix cache copy of B's prompt). Also showed that at a 33 GiB ceiling a 16K prompt reached the 32 GB process-memory abort. |
| 12-18, 6:03 AM | Full A/B, attempt 2 | Stopped by its own zero-swapout gate: loading Qwen4 and serving one 16K prompt raised swapouts by 62,952 pages (about 1 GiB) with about 33 GB free. |
| 12-18, 8:05 AM | Full A/B, attempt 3 | Stopped on the same gate: the system-wide swapout counter rose 6.61 GiB (433,060 pages) in the first high-ceiling load. The counter is system-wide, so how much was the Qwen4 server is unknown. |
| 12-18, 6:08 PM | Full A/B with 48K-token A and 24K-token B, CI VM already stopped | Stopped at 6:11 PM: the 48K prompt took the server to about 40.6 GB, 1.05 GiB swapped out, and the memory governor read RED. The model load and warm-up swapped nothing. |
| 12-18, 8:20 PM | Calibration-only, 24K A and 12K B (v10) | Ladder error, not a window answer: at 32.05 and 32.15 GiB, A completed and the route rejected B alone in-stream (B priced 30.64 GB against a 30.45 GB limit); at 32.10 GiB the enforcer aborted A (31.2 GB against its 31.1 GB hard line). The harness labelled the route's in-stream rejection as an enforcer abort. |
| 12-18, 8:29 PM (v11) | Calibration-only | Stopped: the too-big probe's estimate did not exceed the ceiling by 1 GiB. Fixed by sizing it to 1.25 GiB over. |
| 12-18, 8:40 PM (v12) and 8:57 PM (v13) | Calibration-only | See 4.2. |

Throughout the last three runs (v11 to v13) there was zero swapout, governor ORANGE (never RED), and 4 loads of the 12 allowed per run.

### 4.2 The OMLX-13 gap at 24K and 12K tokens

The final run (results `q4-ab-results.json`, log `q4-cal-only-v13.log`) used a 24K-token A and a 12K-token B on Qwen4 with isolated ceilings:

| Ceiling (GiB) | A alone | B alone |
| --- | --- | --- |
| 32.40 | aborted by the enforcer mid-prefill (usage 32.0 GB, hard watermark 31.4 GB) | completed |
| 32.45 | aborted (usage 32.0 GB, hard watermark 31.5 GB) | completed |
| 32.50 | aborted (usage 32.0 GB, hard watermark 31.5 GB) | completed |

Base stops rejecting B beside A only at about 32.66 GiB, so every ceiling in the range where the queue change could be told apart from base was a ceiling where the enforcer killed A on its own.

OMLX-8's review totals over the 8:20, 8:40 and 8:58 PM runs:

- A completed in 3 of 9 tries and was aborted in 6. At 32.50 GiB it completed once (8:40 PM) and was aborted once (8:58 PM), so one completion proves nothing.
- Every abort came in the single 704- or 1,024-token chunk run right after A's first 2,048 tokens.
- B never ran a chunk like that and completed all 6 tries.
- The gap between the route's estimate and what the enforcer reads is 1.0 to 1.7 GiB. The first card said "about 1 GB"; that was low.
- Admission prices a 32-token chunk; the scheduler then ran a much larger chunk. The server log shows the throttle choosing it, for example `Prefill throttled ... chunk 2048 -> 704 (usage 29.77GB vs sizing target 30.45GB, dynamic ceiling 32.05GB, per_token=535.0KB, floor=32)`.
- Both estimates (A's and B's) rise by about 0.4 to 0.47 GiB after the first prefill has run, because the server learns its chunk transient. A calibration that reads the estimate before any prefill starts the ladder too low.

The 8:40 PM line "base admitted B beside A" is void. The route had already rejected A's second run before B was sent, so B ran alone. The harness now checks that A is running when B is sent, but the kept results file still carries the old line and must be marked void.

Answer for 24K and 12K tokens: no valid proof window exists on this Mini. The question of other sizes is open (section 6, step 4).

### 4.3 What the proof needs that this Mini does not give

- Zero swapout is a hard rule the owner set. The Mini swapped on Qwen4 loads with 33 GB free, with the CI VM up or stopped. The memory look before the runs found nothing to stop except Firefox (about 8.8 GB) and Notion; the owner quit Firefox for the final runs.
- The governor reads RED when free memory falls below 15 percent. With about 25 GB held by other programs, Qwen4 alone leaves about 12 percent free.
- The other computers cannot take the proof: the owner's main computer has 32 GiB with 17.5 GiB of swap already in use, and the third computer has 15.5 GiB and a different processor type.
- The estimator's memory pool counts again above about 34 GiB of ceiling, which can close any window opened by raising the ceiling.
- Queue time: a Qwen4 run declares 34,000 MiB of 58,982 MiB, so it started only when the load line was nearly empty (waits of 3 to 56 minutes, and 46 minutes for the probe).

### 4.4 Decisions the owner made on the way

- Fork change picked from the roadmap: the queue change (OMLX-3).
- Strict queue order kept (F7).
- "No way would we ever accept unproven results": the owner refused to accept the Qwen4 gaps. An accepted gap is not offered again.
- Proof path for Qwen4: stop the CI VM for the window; later, wait for the CI queue to empty; later, quit Firefox and measure with smaller prompts; finally, after the no-window result, **"Fix the OMLX-13 gap first, then measure"**. This plan follows that last choice.

## 5. The review's findings that shape the next runs (OMLX-8)

OMLX-8 reviewed OMLX-4 in two sessions and raised more than fifty findings. Most were fixed in the harness, the plan or the card text. The ones that change what the next run must do:

| Finding | What it means |
| --- | --- |
| F11 | The plan's 2 s start bound cannot separate queue time from B's prefill. Measure base's wait for the same prompt sent when A ends and judge the difference. |
| F12 | The 4-client check must use a ceiling no request reaches and compare only when both arms show zero rejections, keeping every stream's status, body and stream error. |
| F13 | Both small-model live checks ran before their approval cards existed. A note only; later runs need their own scenario revision and check approval first. |
| F23, F29, F34 | Derive the ceiling from measured peaks, not a fixed ladder; stop as "not run" if the window is under 0.2 GiB; size the too-big prompt from the measured per-token slope. |
| F30 | Read memory with the kernel's footprint (the repo's `proc_memory` helper) and cross-check against the server's reported current; abort if they differ by over 0.3 GiB. |
| F37 | A branch run whose A did not complete counts as a failure of the change. A base run with an incomplete A is left out of the controls. |
| F48 to F50 | A base B counts as rejected on HTTP 400 or on a 200 with an in-stream prefill-memory rejection; start the ladder at the ceiling the highest earlier B estimate needs; size the too-big prompt 1.25 GiB over. |
| F51 | The card said the enforcer aborts A "at every ceiling". The measured facts are in 4.2: 3 of 9 completed. Correct the record. |
| F52 | The next calibration accepted a ceiling after one completion of A. It must set the ceiling from the highest reading of A and B with a stated margin, start from the estimate after one prefill, and say what counts as a pass. |

The reviewer's overall verdict: the no-window answer at 24K and 12K holds, but the card misstated how often A was aborted, and the next calibration needed the F52 pass rule.

## 6. Plan: fix OMLX-13 first, then measure

Rules for this plan: the project's AGENTS.md says to find the cause first, make the smallest fix at the place the behavior first goes wrong, add no switch or fallback, and keep one problem in one pull request. The queue change (OMLX-4) and the OMLX-13 fix are separate pull requests. Nothing here requires a paid service.

### Step 1: confirm the cause (OMLX-13, no code change yet)

Question: why does a prompt that passes the route preflight get aborted by the process memory enforcer for the same model and ceiling?

What the evidence already says, and what it does not:

- The route and in-stream admission (`_admission_estimate` in `omlx/scheduler.py`) price the prefill as `current + kv_exact + transient`, charging the floor chunk (32 tokens under context priority) because the throttle can shrink to it.
- The adaptive throttle then picks the real chunk from headroom (log: 2048 to 704, 1,024 or 1,760) against a sizing target that is a fraction of the ceiling, and the enforcer aborts at a hard watermark that is a different fraction (0.97 for the custom tier against a sizing fraction of 0.95; 0.95 for balanced). Every observed abort is in the first chunk the throttle sized after the first 2,048 tokens.
- Unconfirmed: whether the real transient of that chunk exceeds the throttle's own prediction for Qwen4 (so the throttle picks a chunk that does not fit), or whether the sizing target and the hard line are simply inconsistent, or whether memory the throttle does not count (cache store, a freed buffer pool) is resident at that moment.

Work: reproduce on the Mini with the kept server logs (`calv0-home.log` to `calv2-home.log` in OMLX-4's temp folder, if still present) and, if they are gone, one isolated Qwen4 load at a 24K-token prompt. Record, for the aborting chunk, the throttle's predicted peak, the chunk size, the sizing target, the hard watermark and the usage the enforcer read. Done when the first place the numbers diverge is named with evidence.

Memory and swap for step 1: at most one Qwen4 load at a time, zero swapout, stop at the first swapout or RED reading, an approved check request before it runs. If the logs answer the question, no load is needed.

### Step 2: fix or document it (OMLX-13 pull request)

The goal on OMLX-13 allows either outcome:

- If admission prices a smaller peak than the code later runs, make the throttle and admission agree: the smallest change at the place they first differ, using the existing code path. Not allowed: a new setting, a tuned constant, a retry, or turning the guard off (AGENTS.md).
- If the gap is by design (for example, the throttle is allowed to run closer to the hard line than admission assumes), say so where the settings are documented and add the missing "estimate may be low by N GiB for this model" caveat to the 400 text only if that text is wrong today.

Tests, in the existing files `tests/test_scheduler_prefill_memory_guard.py` and `tests/test_engine_preflight.py`: one regression test that fails on `main` and passes with the fix, asserting the observable result (a prompt admitted by the route is not aborted at the ceiling the route admitted it under, using real Qwen4 numbers from step 1 as the fixture). Run the default suite; record the 3 known failures as unrelated (OMLX-9).

Open question for the owner when step 1 ends: which of the two outcomes above step 1's evidence supports. This plan does not guess.

### Step 3: apply the fix to both A/B arms

A fair A/B needs the same OMLX-13 fix in base and branch. Build the arms as: base-plus-fix and branch-plus-fix, where branch-plus-fix is the OMLX-4 branch rebased on the OMLX-13 fix. State the new base commit in the plan revision, and re-run the 5 new queue tests and the default suite on the rebased branch.

### Step 4: calibration-only run with a stated pass rule (the F52 revision)

New scenario revision and check request first; each run needs its own approval. The revision must state:

1. Sizes. Start at 24K-token A and 12K-token B. If step 2 changed the gap, check at least one other size pair; larger prompts near 32K tokens need ceilings above 33 GiB and the memory pool counts again above about 34 GiB, so say which regime a result belongs to.
2. Ceiling. Set from the highest reading of A and B (footprint, cross-checked against the server's reported current) plus a stated margin, not from one completion. Start the ladder from the estimate after one prefill, which adds 0.4 to 0.47 GiB.
3. Pass. A ceiling passes only when A and B each complete alone in at least 3 consecutive loads (A completed 3 of 9 before, so one completion is not enough) and base returns the prefill-memory rejection to B while A is confirmed running. The harness records `A_running_when_sent` and voids any step where A was not running.
4. Stop. Zero swapout, no RED reading, at most 12 loads, a 2-hour deadline, a window under 0.2 GiB is "not run". A route rejection of A or B alone is reported as that, not as an enforcer abort.
5. Size and cost. Mini time about 30 to 40 minutes for up to 3 loads at 30 GiB each, one server at a time.

If no window exists even with the fix, report that plainly. Then the remaining paths are a larger prompt pair in the higher-ceiling regime, or a different machine with enough memory. Accepting an unproven result is not one of them.

### Step 5: full Qwen4 A/B and no-regression run

Only if step 4 finds a window. About 2 hours.

- Blocks in base, branch, branch, base order with a fresh server and cache folder per block; 5 A-then-B runs per arm; a same-prompt control sent to base the moment A ends; the too-big prompt on the branch.
- Judge the queue delay as branch minus base for the same prompt against the plan's 2 s bound, keeping both ranges (F11, F21).
- No-regression: 1 and 4 clients at a ceiling no request reaches, compared only when both arms show zero rejections (F12).
- Gate every phase: log idle, memory pressure normal, no swapout, collectors unchanged, governor not RED, a GPU lease (the lease is claimed in 600 s pieces and renewed every 480 s), outside the owner's excluded window (3:15 to 6:00 AM), and the CI VM left alone.
- Test code never runs on the live server; the live server stays as the owner left it until they relaunch it.

### Step 6: ship

- OMLX-13: its own pull request, reviewed.
- OMLX-4: pull request after step 5 passes. The project requires the pull request's TL;DR to be written by the owner; the story states the strict-queue-order tradeoff and that Qwen4 numbers come from step 5.
- Update the OMLX-4 results record: mark the 8:40 PM "base admitted B beside A" line void, and correct the A-completion counts (F51).

### Summary of steps

| Step | Output | Needs the owner |
| --- | --- | --- |
| 1 Confirm the cause | Named first divergence with numbers | Approval only if a Qwen4 load is needed |
| 2 Fix or document | OMLX-13 pull request | Pick fix or document; the TL;DR |
| 3 Rebase both arms | Plan revision with new base | Nothing |
| 4 Calibration only | Window, or a plain no-window answer | Approve the check |
| 5 Full A/B | Qwen4 queue and no-regression numbers | Approve the check |
| 6 Ship | OMLX-4 pull request | The TL;DR |

## 7. Burst and priority results (OMLX-12, OMLX-14, OMLX-15)

### 7.1 OMLX-12: streaming efficiency, on M5 with Qwen3-4B 4-bit

An isolated oMLX plus the Mini's live log. Other tasks loaded M5 during the runs, so settings were compared only inside interleaved passes. The 4B model stands in for Qwen4, which does not fit M5's 25 GB Metal limit.

- The server adds no slowdown: oMLX streamed 43 to 47 tok/s while raw mlx-lm ran 41 to 42 tok/s in the same minutes.
- On the Mini's live workload, the first-token wait was 37 percent of streamed reply time: 1,077 of 2,901 s over 105 replies, median 2.6 s, 90th percentile 23.6 s. One request was running 80 percent of the busy time.
- A cached prompt start gave a first token about 20 times sooner: 1.2 s against 22.4 s for an 18K-token prompt, and 2.4 s against 51.7 s for 36K tokens.
- Burst decode mode changes only the chunk size. Off, light, balanced and aggressive gave median chunk gaps of 26, 85, 142 and 238 ms at 38.4, 39.6, 36.7 and 38.2 tok/s. At 2, 4 and 8 streams, off and balanced gave equal totals (219.0 against 220.4 at 8) and equal server CPU.
- Prefill priority with a 27K-token prompt arriving mid-stream: prefill left the running stream at 0.5 tok/s with a 32 s silence (new prompt's first token at 32 s); balanced (the default) 10.5 tok/s, first token at 40 s; decode 16 tok/s, first token at 49 s. Chunked prefill changed nothing.
- Eight streams gave 219 tok/s in total, 5.7 times one stream, at 30.2 tok/s each. The chat, messages and completions endpoints performed the same. Client JSON parsing costs 2 to 14 microseconds per event.
- A graph job beside a stream (mlx-graph-axi) cut it from 51.4 to 47.5 tok/s (8 percent); mlx-data-axi beside a stream cost 0 to 5 percent and has a 0.88 s start per call, so it fits as a batch analyser beside the stream, not inside it.
- The default SSD cache cap is half the free disk. An isolated instance reached 72 GB in 20 minutes; every new instance should get an explicit cap.
- One 3.5 s stall happened in the same second the SSD cache was cleared; a single observation.

Ranked improvements from OMLX-12: (1) keep each agent's prompt start byte-identical (already in the OMLX-3 warm-agent spec); (2) decode priority for watched streams; (3) burst decode mode off for streams a person reads; (4) run AXI tool jobs outside streaming windows through the GPU lease; (5) give every new instance an explicit SSD cache cap. Rewriting how server-sent events are built is not worth it.

### 7.2 OMLX-14: the same settings on the Mini's Qwen4 (8:48 to 8:58 PM)

Isolated server on port 18180, Qwen4 resident, 42.2 GB guard ceiling, 50 gate readings with normal pressure and no swapouts.

| Check | Off or decode | Balanced | Rule |
| --- | --- | --- | --- |
| Burst off, 1 stream, total throughput | 77.2 tok/s | 76.4 | at most 3 percent slower; measured +1.0 percent |
| Burst off, 3 streams, total throughput | 146.8 tok/s | 144.6 | measured +1.5 percent |
| Median chunk gap, 1 stream | 12 ms | 118 ms | each chunk is 1 token instead of 9.3 |
| Median chunk gap, 3 streams | 19 ms | 57 ms | |
| Server CPU per token | +2.3 percent at 1 stream, 0.7 percent lower at 3 | | |
| Decode priority, running stream during a 27K prefill | 28.3 tok/s | 10.7 | at least +30 percent; measured +166 percent |
| Decode priority, new prompt's first token | 43.9 s | 42.6 | at most +30 percent; measured +3.2 percent |

Light burst was 1.3 and 3.5 percent slower than balanced, so it is not recommended. With decode priority the whole stream finished in about 31 s, before the new prompt's first token; on balanced it took about 50 s. One harness crash (a duplicate log field, 8:29 PM) was fixed and the same approved run restarted. Not measured: the slower SSD load mode the live server used on 2026-12-15.

### 7.3 OMLX-15: applied

`server.burst_decode_mode = "off"` and `scheduler.concurrent_priority = "decode"` are set in the live server's settings file. Nothing was restarted or committed. A backup was kept beside the file; to undo, set both back to "balanced" or copy the backup over the file. The values take effect when the owner relaunches the live server.

## 8. Cross-cutting lessons

1. A gate that stops a run is a valid result. Four full Qwen4 A/B runs stopped on the zero-swapout or governor gates before any A/B row. None was waved through.
2. Harness defects cost most of the Mini time: scratch folder reuse (prefix-cache hit), a mislabelled in-stream rejection, a verification step that accepted one completion, a lease request over its 600 s cap, a duplicate log field. Review caught most of them before a run; each costs a load-line wait of 3 to 56 minutes, so put the pass rule in the plan before the run.
3. Estimates move: both estimates rise 0.4 to 0.47 GiB after the first prefill, and the model's footprint is about 1.1 GiB lower than the estimate at load (29.45 GB against 30.57 GB). Read the estimate after a prefill, and cross-check with the footprint.
4. The system-wide swapout counter cannot attribute swap to one process. Per-process swap was not measurable without admin tools.
5. Memory pressure "normal" and "90 percent free" did not predict swapout on this Mini. Read the swapout counter, the governor band and free memory together.
6. A card that states a fact must carry the measured counts (3 of 9, not "at every ceiling"). OMLX-8 caught this; keep the habit of recording the raw tries beside the sentence.
7. Compare arms only when both show zero rejections; otherwise the arms did unequal work.
8. Three tests fail on main (OMLX-9), so the default-suite result is "same 3 failures on base", not green.

## 9. Open items and owners

| Item | Owner or key | State |
| --- | --- | --- |
| Confirm and fix or document the route-versus-enforcer gap | OMLX-13 | Open, waiting for the owner's Start |
| Qwen4 proof of the queue change; F51 and F52 corrections; new plan revision | OMLX-4 | Idle in the backlog; the owner picked "fix OMLX-13 first" |
| Review of OMLX-4 | OMLX-8 | Reported; F51 and F52 accepted by OMLX-4 |
| 3 unrelated failing tests on main | OMLX-9 | Tracked separately |
| Relaunch the live Qwen4 server with the OMLX-15 settings | Owner | Pending since the live server was stopped |
| Roadmap work beyond the queue change | OMLX-2, OMLX-3 | Parked at the owner's cost limit |

## 10. What this document does not claim

- No Qwen4 queue-change or no-regression number exists.
- The cause of the gap is a hypothesis built from logs until step 1 confirms it.
- The 24K and 12K no-window answer is about those sizes only; larger sizes are untested.
- The OMLX-12 and OMLX-14 results hold for the tested settings and models; the slower SSD load mode is unmeasured.
