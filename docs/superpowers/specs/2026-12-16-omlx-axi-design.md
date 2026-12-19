# omlx-axi: one complete answer from a resident local model

Design for `bigshort2022/omlx`, based on `2dc5fa69e833e30fa5b1dc8a49c5aa3d471f149f`. Reference contracts: `axi-toolkit` at `38e4406`, `docs/contracts/{wire-v1.md,result.schema.json}` and `SPEC-quality-evals.md`. These are design inputs, not proof of compatibility, isolation or performance.

## Decision

Give a sandboxed worker on the same Mac a standalone `omlx-axi ask` command. One authorization permits at most one inference attempt on a specific, already running local model. Return one complete visible answer or a machine-readable failure when delivery is possible. A worker cannot start, load, change or administer a model. An operator starts the services and preloads the model. Preserve ordinary oMLX clients' existing behavior.

**First prove the signed pipe boundary without a model.** Then qualify one exact local text-only Qwen4 instance with one strict row, no ordinary overlap and no speculative, helper or distributed paths. Move to two rows and mixed traffic only after independent safety and performance gates. A CLI that sends one request is not proof of one inference. A successful inference is not proof the caller received an answer. Support stays disabled until all three contracts qualify together on a named configuration.

## Reasoning from first principles

Start with the decision the caller must make: **Can I use this answer? If not, do I know that no inference ran?** Those are different questions. Imagine the connection drops immediately before the server starts work, or immediately after it finishes. The caller sees the same disconnect. Retrying is safe in the first history and can duplicate work in the second. A better timeout cannot tell them apart.

For each promise, identify the irreversible action, the last component that can prevent it, and what evidence remains if that component fails. Enforce the rule there; do not infer it from a convenient observation elsewhere.

| Promise | Insufficient observation | Decisive evidence and owner |
| --- | --- | --- |
| Only authorized work | A local address or a secret read once | Supervisor-controlled channel and atomic grant consumption at the gateway |
| No model change | Health says a model is loaded | Pool leases the exact resident instance and frozen variant without a load path |
| Work fits | Free memory observed twice | Runtime atomically charges a conservative allowance against all outstanding work |
| At most one attempt | One POST or one request ID | Scheduler records first execution and forbids restarting that row |
| No persistent prompt state | Normal cache store disabled | Every storage path excludes strict data, including recovery and deferred writes |
| Visible answer only | Nonempty chat content and `stop` | Model-aware parser proves a final answer before any compatibility recovery |
| Capacity is reusable | Socket closed or abort enqueued | Scheduler acknowledges retirement, including outstanding device work |
| Caller succeeded | HTTP 200 or a successful write | Caller parsed one valid result and observed exit 0 within its deadline |

A client-only check fails when A disappears while B remains: `omlx/gateway.py:142–160` checks for *some* resident model. A gateway-only decision still races selection: `omlx/server.py:1548–1602,5201–5210` can resolve aliases, fall back, load or switch variants. Choose a dedicated `POST /worker/v1/ask` at **both** hops, plus a request policy that reaches the scheduler. Old peers reject the unknown route. Never downgrade to general chat, messages or direct upstream access.

The cost is explicit: less recovery and sometimes fewer admissions in exchange for bounded work and honest failure. Optimize **correct, complete answers delivered per arrival within deadline**, subject to these safety rules. Neither tokens generated nor HTTP successes measure that outcome.

## Contract A: trusted execution environment

### Isolation and listener custody

Treat the requesting job, its input and its environment as untrusted. Trust the operator, supervisor, gateway, server and host OS. The operator launcher authenticates the calling OS principal and binds one job and a fixed `ask` command to a private channel. The supervisor launches the verified CLI directly and observes its own child and pipe. Treat all bytes from the child as untrusted. Neither the job nor CLI receives a bearer, listener, connected network socket, arbitrary relay or service-management capability. Do not claim protection against a compromised host, administrator or inference service.

The proposed macOS profile uses a signed App Sandbox worker executable with a packaged Node runtime, no network client/server or user-selected file entitlements, no shared app group, and a clean per-job execution identity and container. Run services under a separate identity. Expose only immutable runtime assets, the job's input/output pipes and the two descriptors below. Strip loader and Node injection settings. Deny sibling data, process inspection, settings, token maps, operator keys and alternate network or IPC relays. The worker must not inherit a general-purpose unsandboxed parent channel.

The supervisor binds and retains exclusive listening sockets for `127.0.0.1:18080` and the configured numeric loopback upstream before starting either service. No port sharing or check-then-reconnect discovery. Pass each service only its own listener using inherited descriptors and Uvicorn's pre-bound socket interface, rather than the independent bind in `omlx/gateway.py:324–328`. Verify child identity, socket endpoints and authenticated readiness over supervisor-controlled channels before granting access.

The launcher provisions a fresh restricted OS identity and empty container per job. A [signed app's ordinary container](https://developer.apple.com/documentation/security/accessing-files-from-the-macos-app-sandbox) can survive relaunch. Reap descendants, revoke channels and dispose of storage on exit and after crashes. Quarantine identities with uncertain cleanup. No new privileges to make a probe pass. Establish trusted readiness and cancellation through private supervisor-to-service descriptors inaccessible to jobs.

For `ask`, the child writes one request on anonymous pipe fd 3 and reads one response on anonymous pipe fd 4. Each direction is one four-byte unsigned big-endian length, exactly that many UTF-8 JSON bytes and EOF. Bound the announced payload before allocation, validate actual length and EOF, and reject empty, partial, extra or multiple frames. The four-byte prefix is outside the payload limit. The supervisor verifies the request against original authorization, owns both gateway credentials and connection, and returns only projected success or typed failure. This adds bounded IPC and validation work but removes network and credential handling from the sandbox. No pooling, pipelining, redirects, proxies, compression, transparent retries or reconnects on either HTTP hop. Help and version work offline. Direct unsupervised inference is unavailable.

Keep listener custody through child failure. On loss of custody, service death or control-channel loss, stop issuance, invalidate that service epoch, close outstanding worker channels, and cancel affected work. Stop workers before releasing listeners. Do not hand queued connections or grants to replacement children; drain or discard them and establish a fresh epoch. A gateway restart cannot clear server reservations or quarantine.

### One grant, not a reusable job key

After the supervisor validates the request, mint one random expiring bearer capability **per invocation**, not per job. Never put credentials in child descriptors, argv, environment, repository files or diagnostics. Bind the grant to its job, service epoch, operation, physical model, approved variant, token ceiling and deadline. Keep grant state only in the trusted control plane. Strict, legacy and upstream credentials must be distinct and checked for uniqueness. No strict access to raw health, status, ordinary inference or administration. Require dedicated authenticated upstream access even on loopback.

Authenticate before reading the body. After validation, bounded admission and readiness checks, atomically recheck scope, expiry, revocation, deadline and cancellation and change `unused` to `spent` immediately before committing to forward. Serialize that decision with revocation. If revocation wins, send no inference POST. If spending wins, never restore the grant, even on a failed send. A duplicate cannot authorize work or prove the first attempt did not run. Revoke unused grants on exit or teardown; never restore them on restart. Expiry bounds permission to start; cancellation or teardown after commitment requests abort, not retroactive proof of refusal.

The gateway replaces the bearer with its own protected credential. Forward an authenticated internal operation ID, approved variant and policy bounds generated by the trusted side, never worker-supplied metadata. Only the gateway performs fresh health/status checks under bounded admission. These are readiness hints, never a lease. Recheck the absolute authorization cutoff at the server before execution. Reject duplicate operation IDs within the service epoch without scheduling work; do not treat a duplicate rejection as evidence about the original. Retain spent IDs until their start cutoff passes and any associated work retires. A replacement server rejects the previous epoch.

## Contract B: strict resident inference service

### Selection and immutable input

Authenticate the dedicated route and independently validate the request and trusted policy. On the pool event loop, check eligibility and increment the lease without an intervening await. Reuse the atomic portion of `omlx/engine_pool.py:2841–2878`, **not** its ability to fill in a missing runtime signature or fall through to `get_engine`. Require an exact physical local LLM ID, known matching construction signature, healthy started instance and qualified scheduler, tokenizer and parser. Reject pending unload, failure, initialization, lazy start, distributed or external execution, and engines unable to enforce this policy. No aliases, defaults, profile switches, fallback, draft attachment, load, start or admission eviction.

Pin the instance and settings generation while preparing one plain user message with explicit `tool_choice: none`. Omitting tools alone permits exposed MCP tools (`omlx/server.py:5086–5111`). No tools, MCP, file preprocessing, custom stops or second lookup. Freeze template, tokenizer, parser, sampling and context settings. Count the exact rendered token IDs including special tokens and submit those same IDs. If the snapshot cannot be honored at execution, refuse before starting. An operator unload must drain or cancel protected work, never substitute another engine.

### Atomic admission

Bound concurrent body readers before buffering. At the gateway reserve a shared inference slot and, for more than 8,192 requested tokens, the single long-job allowance in one operation **before** readiness checks. Reject excess immediately; no unbounded queue. This limits contention, not fairness. Transport slots are not runtime reservations.

Run the two independent readiness checks concurrently only if both remain fresh and mandatory, errors cancel and drain sibling work within the same deadline, and measured p95 improves. No cached readiness, preflight round trip by the CLI or authorization based on a status snapshot.

The server independently accounts for strict running slots, long jobs and memory through retirement. Let `P` be the rendered prompt length, `N` the requested completion ceiling including reasoning, and `C` the effective context. Require `P + N <= C`. For the qualified variant derive a conservative incremental charge `R(P,N)` from:

- KV storage for `P + N` positions, rounded up to allocator blocks using the actual per-layer layout, precision, metadata and alignment; assume no reusable prefix;
- peak prefill and decode workspace for the permitted batch shape, plus request buffers and any per-row state not already charged.

At one serialized admission point check and charge both slot limits and `base + outstanding + R(P,N) + headroom <= operator memory limit`. `base` covers resident weights and other unreserved runtime use; `outstanding` covers committed work, including ordinary rows and quarantined requests, without double-counting their live allocations. Headroom covers allocator uncertainty and external demand. Freeze the estimator, headroom and supported shapes per qualified configuration. If legacy growth cannot be bounded without changing legacy policy, reserve its worst-case allowance or refuse strict overlap. A free-memory sample is not a reservation.

Reject unknown fit or insufficient capacity before inference. When known, report the largest `N` satisfying context, resource, job and route ceilings at that decision, not a promise of future availability. Never trim input or silently lower a default or explicit request. A reservation prevents competing admissions from spending the same allowance; it cannot guarantee physical memory against other processes. Keep runtime memory protections. On pressure fail affected strict work rather than spilling, retrying or evicting to admit it.

Reserve bounded preparation space before rendering and atomically replace it with the full charge, retaining still-live buffers. The service-wide envelope must cover **later** ordinary arrivals including preprocessing, model loads and decode until strict retirement. Reserve their unspent worst-case growth in `outstanding`. If this cannot be demonstrated, use an operator-separated service without ordinary arrivals; an idle snapshot is insufficient. Do not constrain ordinary requests to rescue strict work or require all system RAM to be free. Include Qwen4-specific index capacity, alignment and non-KV state where present; unknown layouts or underestimated peaks block that configuration.

### One attempt, including recovery

The server owns the task, lease and reservation before scheduler submission. Assign an immutable strict policy and stable operation ID before crossing into the executor. Track insertion even if the awaiting coroutine is cancelled. The scheduler is authoritative for these transitions:

| State | Permitted transition | Required effect |
| --- | --- | --- |
| Admitted, not started | Start or refuse | Atomically mark started before the first model forward, including prefill; refusal fences any pending insert from starting |
| Started | Continue, finish or abort | Only advance the same live row; never clear progress and restart it |
| Aborting | Retire or quarantine | Prevent further scheduling, drain outstanding work and acknowledge cleanup |
| Finished | Retire or quarantine | Seal the genuine terminal evidence; do not start another generation |
| Quarantined | Retire after proof or verified operator recovery | Keep every affected reservation and engine protection charged |
| Retired | None | No pending insert, executable row, outstanding device work or deferred writer for this operation; release once |

Pausing between chunks with intact in-memory state and resuming at the next token is the same attempt. Replaying a processed prefix, recreating a lost row, restarting decode, repeating a failed packed forward, or continuing with a second generation is not. Count work at the scheduler, not by HTTP calls or request IDs. No hidden retry below the scheduler either.

At the base revision packed and pressure failures can retry prefill (`omlx/scheduler.py:8313–8340,8509–8514`). Interrupted prefill, cache corruption and generation overflow can reschedule running requests (`omlx/scheduler.py:16584–16640`); `tests/test_scheduler.py:5960–5992` shows partial output being cleared. At **each** recovery decision, exclude started strict rows from replay. Preserve an unaffected row if its state is intact; if a shared reset destroys it, fail it explicitly. Never cancel unrelated work merely because a neighbor disconnected. Retain ordinary recovery for legacy rows. If the runtime cannot separate these policies, that batch configuration is ineligible.

### No persistent worker state

Make non-persistence a property of the row and every derived buffer, not a request header. Keep strict KV and partial output request-local and transient. Do not publish them into shared caches that can later flush. Exclude strict data from prompt, prefix, terminal and boundary snapshots, cancellation retention, pressure spill, recovery, deferred writes and shutdown drains. Check before enqueueing a writer, not just at final completion. Do not write prompts, answers, token IDs, KV, reasoning or tool payloads to logs, traces, transcripts, AXI evidence or diagnostics. Allow only sanitized counters and timings.

In particular, ordinary abort requests can ask to keep cache (`omlx/engine_core.py:948–949`), and memory requeue can store live rows on SSD (`omlx/scheduler.py:16117–16184,16226–16274`). A mixed batch must never send a strict row through that store. If selective handling is impossible, fail and retire strict rows safely before legacy recovery or reject the configuration. This is an application persistence guarantee, not a claim about OS paging, transient memory, cache pressure or host forensics.

Reconcile [prefix bypass](https://github.com/jundot/omlx/pull/6430), [boundary suppression](https://github.com/jundot/omlx/pull/6311) and [live prefix sharing](https://github.com/jundot/omlx/pull/6465) before relying on these paths. Force both bypass and skip-store inside the server. Test strict rows as both waiter and producer; a zero-byte spill must not permit cold replay. Accept the additional cold prefill cost rather than weaken isolation.

Exclude strict traffic before TRACE middleware reads a body, including failed authentication. Emit only allowlisted diagnostic fields from validation, exception, parser and engine paths, including deferred and mixed-batch failures. Disable persistent logging in the isolated profile as additional protection, not as a substitute for source exclusions. Keep ordinary logging policy intact.

### Visible answer and terminal evidence

Use non-streaming semantics. Classify channels **before** legacy recovery, using the frozen template's initial channel and model-specific parser. Ordinary chat calls `extract_thinking` (`omlx/server.py:5533–5543`); `omlx/api/thinking.py:292–319` can promote an unclosed reasoning block into content. That fallback is forbidden here. An unterminated reasoning channel, including one opened by the prompt, ambiguous boundary, reasoning-only result or withheld tool payload is `INCOMPLETE_ANSWER` even with `stop`. Do not reject literal tag examples already proven to be visible text. Reject unsupported parsers at selection. Validate nonblank content without trimming the returned text.

Require a genuine terminal event, not a defaulted reason. Upstream success is a complete HTTP 200 with one UTF-8 JSON object, actual leased model ID, exactly one index-zero assistant choice, explicit `stop`, nonblank visible string, no calls, reasoning or error fields, and nonnegative integer usage. Prompt count must match `P`, completion count include reasoning and stay within `N`, and total equal their sum. Reject duplicate keys, conflicting framing, trailing objects and late errors. General chat can emit whitespace then an error (`omlx/server.py:3333–3378`); do not reuse its keepalive response writer. `stop` proves protocol completion, not factual accuracy.

The gateway validates and projects only `model`, `answer`, `finishReason` and `usage` (`promptTokens`, `completionTokens`, `totalTokens`). Validate again at the adapter boundary. Generated text is data, never executable instructions. Never return a prefix, regenerate with `--full`, join generations or save a retrieval artifact.

### Failure evidence across both hops

Both strict hops use this closed failure shape, separate from AXI stdout. Example of a busy refusal:

```json
{"version":"1","execution":"not_started","code":"RATE_LIMITED","retryable":true}
```

Require exactly these fields, plus optional nonnegative integer `safeMaxTokens` only for `BUDGET_EXCEEDED`. Bind the upstream response to the current operation with one matching `X-Worker-Operation-Id` header set by the gateway and echoed by the server; strip it before returning to the worker. Use one dedicated connection per request. Never forward raw exceptions, prompts or provider bodies. The status is diagnostic; the validated envelope supplies the evidence.

| Execution | Who may assert it | Codes and retry rule |
| --- | --- | --- |
| `not_started` | Gateway before forward commitment, or server after it proves no forward ran and no pending insert can run | `INVALID_INPUT`, `AUTH_REQUIRED`, `FORBIDDEN`, `UNSUPPORTED_CAPABILITY`, `MODEL_NOT_RESIDENT`, `BUDGET_EXCEEDED`, `RATE_LIMITED`, `TIMEOUT`, `CANCELLED`, `PROVIDER_ERROR`; only a transient `RATE_LIMITED` may be retryable |
| `started` | Server with confirmed execution and a known failed or incomplete terminal outcome, or gateway with equivalent validated terminal evidence | `PROVIDER_ERROR`, `INCOMPLETE_ANSWER`, `OUTPUT_LIMIT`; never retryable |
| `unknown` | Either hop when execution or terminal evidence is missing after possible dispatch | `OUTCOME_UNKNOWN` only; never retryable |

Use 400 for invalid input, 401/403 for credentials, 404 for unsupported capability, 409 for nonresidency or cancellation, 422 for budget or incomplete answer, 429 for busy, 504 for proven timeout, 500 for provider or encoding failure and 502 for unknown. Accept only matching strict failures. An identified old peer rejecting an unsupported route before forwarding can be refused locally; a bare HTTP error after possible dispatch is not proof. A 503 before forwarding can be translated from local readiness evidence; a bare 503 afterwards is unknown.

Once a hop might have sent the POST, it cannot assert `not_started` on its own. Preserve trustworthy downstream evidence or weaken it to `unknown`, never strengthen it. A server that still controls the response can report a known serialization failure after execution; a truncated transmission cannot convey that proof. A complete, verified answer too large to encode is `OUTPUT_LIMIT`; exceeding a receive cap before terminal proof is unknown. No automatic retries, even on 429. `retryable` means a caller may seek **fresh** authorization, never replay a spent grant.

### Cancellation and retirement

Monitor downstream loss before headers and throughout execution. If cancellation wins before commitment, suppress dispatch. Otherwise request abort by operation ID. Fence pending executor insertion and wait for the scheduler's retirement acknowledgment, not just collector cleanup or the deferred abort return (`omlx/engine_core.py:895–949`). A late insertion must see the cancellation fence. Do not reuse an ID. The server cleanup owner outlives HTTP cancellation.

Bound transport cleanup and release each transport slot exactly once even if close fails. Independently retain engine protection, memory, strict slot and long allowance until retirement. On missing acknowledgment quarantine the affected capacity; refuse work against it until proof arrives or the operator verifies teardown of the old runtime and device work. A timeout, new gateway, empty collector or disconnected socket is not that proof. The caller need not wait for retirement.

## Contract C: worker command and delivery

### Invocation and budgets

Package a standalone Node 24 / strict TypeScript ESM client in `apps/omlx-axi/`. Separate argument parsing, the reusable single-request adapter and AXI emission. The server has no Node dependency. The in-process adapter avoids startup but cannot serve arbitrary shell callers; a Python entry point couples distribution to the service environment. Choose the CLI for interoperability, not assumed speed. Keep the toolkit offline and `mlx-lm-axi` responsible for model fitting and supervised MLX-C runtimes. No worker daemon, queue, bulk scheduler, remote access, streaming display, tools, transcript or service management.

`omlx-axi ask --model ID [--max-tokens N] [--timeout-ms N] [--format toon|json]` reads nonblank strict UTF-8 from stdin. Reject unknown or repeated flags, noninteger budgets, invalid UTF-8 and oversized input before sending. The JSON body contains only `model`, `text` and `max_tokens`; resolve the default explicitly. No arbitrary URL, headers, raw JSON mode or client preflight. `--help` and `--version` work offline.

| Strict operation | Initial policy | Hard ceiling |
| --- | ---: | ---: |
| Generated tokens including reasoning | 8,192 preferred candidate; 2,048 pilot control | 32,768 |
| Total deadline | 900,000 ms | 7,200,000 ms |
| Serialized request per hop | 1 MiB | 1,048,576 bytes |
| Response per hop | 4 MiB | 4,194,304 bytes |
| Final AXI result including framing | 4 MiB | 4,194,304 bytes |
| Strict share of the two gateway inference slots | 1 during initial qualification | 2 after mixed-load qualification |
| Requests budgeting more than 8,192 tokens | 1 | 1 within shared slots |

Token and millisecond budgets start at 1. Operators may tighten, never raise hard ceilings. Legacy defaults of 262,144 bytes and 2,048 tokens remain independent. Enforce limits on actual serialized bytes at each boundary, including chunked data, whitespace and escaping. Bound stdin before serialization too. Refuse over-budget requests rather than silently clamping.

**A ceiling is not a target.** At an illustrative 10 tokens/s, 8,192 generated tokens consume 819.2 of 900 seconds before startup, contention, prefill and delivery. At that rate 32,768 take about 55 minutes. Compare 2,048, 4,096 and 8,192 under the same deadline on development tasks. Among qualifying candidates maximize correct deadline-complete yield on answer-required arrivals. Prefer 8,192 on an exact tie; otherwise choose the smaller tied winner. Freeze before held-out evaluation and publish the measured default with the qualified profile and help. Larger requests require explicit budgets; a longer deadline is never inferred.

### Deadline and stdout

The supervisor timestamps caller arrival before process startup or stdin. Set the hard deadline to arrival plus the lesser of the requested timeout (or default) and the operator limit. Use the same timeout parser as the CLI. Bind this cutoff to the grant and pass it to the child as trusted launch metadata, not a credential. Use a common host monotonic clock for the cutoff, not process-relative clock origins. Each HTTP hop accepts one positive decimal `X-Worker-Timeout-Ms`, caps it by the remaining grant lifetime and local policy, starts a local absolute deadline and subtracts elapsed time before forwarding. Never reset on activity. The outer watchdog remains authoritative across transit, blocked event loops and shutdown.

Cover stdin, connect, admission, headers, body, validation, encoding, output and process exit. Buffer a bounded result and serialize once. Use a supervised pipe and respect backpressure. On a broken or stalled pipe stop writing, never append a second envelope, and exit nonzero if possible. At the deadline the independent supervisor closes the channel, terminates the worker and requests cancellation; cleanup is separately bounded. A caller accepts success only after parsing one entire valid result and observing exit 0 **by the deadline**. A complete but late result, fragment, absent output or kill is not success and never authorizes replay. Delivery failure does not undo inference.

### AXI worker profile

Reuse toolkit v1 result schema, not v0 execution authorization. Exceptions: this profile permits the single local operation and treats the answer as indivisible data, not detail subject to a 1,000-code-point preview. Default TOON and requested JSON must decode to the same result. Use string `schemaVersion: "1.0"`, `command: ask`, `context.scope` identifying the local worker operation and `context.source` of `local` before sending or `live` after dispatch. Include profile version, safe phase, monotonic elapsed milliseconds through validation and, when relevant, sanitized cause and safe budget. No raw paths, credentials or input. Empty `evidence` and `nextSteps` arrays require `noNextStepsReason` explaining why no automatic next step is appropriate.

| Outcome | AXI result and exit |
| --- | --- |
| Valid terminal answer | `ok`, projected answer data, null error, 0 |
| Invalid invocation, input or local budget | `error`, `USAGE` or `INVALID_INPUT`, 2 |
| Proven pre-dispatch timeout or cancellation | `error`, `TIMEOUT` or `CANCELLED`, 1 |
| Validated remote failure | `error`, mapped strict code, 1 |
| Known local encoding overflow after validated success | `error`, `OUTPUT_LIMIT`, 1 |
| Possible dispatch without trustworthy terminal evidence | `error`, `OUTCOME_UNKNOWN`, 1 |

Errors have null data and a closed error object containing `code`, safe local `message` and boolean `retryable`. Apply the evidence rules above. The CLI never retries. A missing envelope is a transport failure, not an invented server result.

Require `context.execution` on every `ask` result: `not_started`, `started` or `unknown`. This is independent of `source`, phase, status and exit. A rejected local request before handoff is `not_started`; after possible handoff require supervisor evidence or report `unknown`. Validated success and encoding overflow after proven success are `started`. Preserve the distinction between both authenticated `PROVIDER_ERROR` states. The supervisor validates the child's decoded data, execution class and retryability against its own transaction before accepting delivery. Reject contradictions without replay. A missing final envelope cannot establish a safe refusal.

## Qualification and release order

Follow the fork's new-subsystem discussion rule and the [M0–M8 implementation plan](../plans/2026-12-18-omlx-axi.md). Reconcile v0.8.6 with the fork's gateway first; preserve ordinary-client baselines on both revisions. Run the signed synthetic isolation probe before runtime work and repeat it with the actual services and packaged CLI. Then qualify the integrated contracts below. Each gate blocks independently. Static review is not runtime evidence. Live trials require separate permission.

### 1. Runtime safety

Start offline with synthetic fixtures and controlled interleavings, no real models, credentials or outside network. Observe actual forward progress, admission balances, terminal effects and storage writes, not just HTTP counts. Then demonstrate the same invariants together on one named resident model, variant, scheduler, parser, cache configuration and Mac before authorizing real worker workloads.

| Controlled case | Required observation |
| --- | --- |
| A evicted while B remains with fallback enabled; pending unload, failed, lazy or unsupported engine; missing or mismatched signature | Zero load, start, fallback, switch, draft attachment, generation or admission eviction |
| Change settings between readiness, lease and prompt preparation | Same pinned variant and token IDs throughout or refusal before first forward |
| Race two individually affordable requests whose sum exceeds the allowance | Only one charge succeeds; no double spending or unsafe eviction |
| Cancel ordinary A while strict B decodes; reverse the roles | No regeneration of B, no unrelated cancellation; intact rows continue, lost strict state fails explicitly |
| Inject packed prefill failure, pressure retry, cache corruption after partial decode and generation overflow | No second attempt or replayed prefix; ordinary recovery remains available |
| Trigger pressure requeue with mixed rows, normal completion, cancellation, snapshots, deferred flush and shutdown | Inspect writer inputs and disposable storage after drain: zero persistent strict data, including derived KV; legacy-only control still stores when enabled |
| Stop with unclosed model- or prompt-opened reasoning, closed reasoning only, literal tags in a proven answer, tool payload or length stop | Only the genuine visible answer succeeds, byte-for-byte; private data never crosses the boundary |
| Cancel immediately after lease and during executor insertion; delay abort acknowledgment | No late start after refusal, no phantom row, no premature release; quarantine remains charged until verified retirement |

### 2. Supervisor, gateway and transport

Use disposable supervised local services with synthetic inputs and test-only grants. Demonstrate actual macOS denials, not merely entitlement or configuration inspection.

- Verify a single framed pipe exchange with no credential or socket in the worker. Deny direct gateway and upstream access, fresh connections, alternate IPC, sibling jobs, settings and keys. Repeat after a crashed job with a container canary and confirm no surviving descendants or stale handles. Exercise wrong listener, child death, proxy and redirect attempts, cross-scope credentials, expiry and redaction on success, refusal and failure.
- Race two uses of a grant and revoke during body upload. At most one forward; revocation before commitment yields zero. Restart the gateway during active generation: no restored grant, second dispatch, lost quarantine or release based on connection loss.
- Exercise new/old pairs both ways, pre-forward readiness failure, post-forward bare 503, valid refusal, serialization failure, wrong operation ID, late 200 error, duplicate fields, wrong model, malformed usage, truncated framing and receive overflow. Assert the exact evidence class, retry flag and absence of fallback.
- Stall headers, drip whitespace, disconnect early, fail close and abandon long work. Exercise one long plus one short, two long, a third arrival and legacy overlap. Check bounded wait, exactly-once slot return and server limits through retirement.

### 3. CLI and caller

- Exercise token values 0, 1, 2,048, 4,096, 8,192, 8,193, 32,768 and 32,769; exact remaining context and one over; reduced policy and unknown fit. Test exact and one-over byte limits for every representation, invalid UTF-8, escaped Unicode, a 1,001-code-point answer, quotes, newlines, significant whitespace and `status: error` as inert text. Round-trip both formats against the pinned schema.
- Block stdout indefinitely after successful inference, break the pipe mid-write and delay exit after a complete write. Verify the external watchdog bounds caller wait, no second result or POST occurs, and late or partial output never counts as success.

### 4. Quality and performance evidence

Separate answer-required and expected-refusal strata before testing. Useful yield is correct, complete, on-time answers divided by all answer-required arrivals. A refusal in that population is a failure regardless of latency. Report refusal correctness separately. Require the pilot success and regression gates overall and on answer-required tasks separately. Apply the confirmatory reliability and harm gates independently to answer-required tasks; correct refusals cannot compensate for missed answers. Safety failures always block release.

Pre-register numerical p95 ceilings and maximum paired slowdowns for short calls with and without long traffic, plus ordinary clients versus main. On fresh confirmation data require the observed p95 within each ceiling and the one-sided 95% upper confidence bound for each p95 increase within its margin. Resample paired tasks or independent traffic blocks for shared batches. Missing thresholds or inadequate independent samples block qualification. Validate the scoring procedure with extra refusals and a deadline-compliant slowdown. Measure startup, IPC, readiness, rendering, prefill, decode, encoding and retirement lag separately. Enable a second strict row only on measured throughput benefit without safety, yield or interference regression.

Freeze revisions, task population, oracles, exclusions, sample size, Mac, variant, sampling, cache state, background load, deadlines and budgets before confirmation. Randomize paired order and reset comparable state. Compare CLI against the same adapter in process over the same strict route. Separately compare ordinary clients against fork main on the same machine. Do not use a less safe baseline for strict performance claims.

Time externally from arrival through parsing and exit, including failures. Report counts, p50/p95, correct deadline-complete answers per arrival, refusals, timeouts, incomplete and unknown outcomes. Separate successful latency from all arrivals. Stratify concurrency 1/2/3, short, selected default and maximum budgets; record actual generated and cached prompt tokens. Measure short-call p95 with and without long traffic. For default selection require no increase in matched short-call p95 against the 2,048 policy under the same traffic mix and at least 95% development macro success. If none qualifies, do not release a default. Keepalive bytes are not first-token latency. Consider scheduling only if matched bursts improve yield without sacrificing short-call tails or safety.

**Pilot, not a reliability claim.** Use 30 development and at least 10 independent held-out pilot tasks, at least three paired repeats per task per arm. Score each run against its predeclared oracle; a refusal passes only when expected. Average within task, then equally across tasks. Require at least 95% macro success separately per split and no observed regression over two percentage points. Missing repeats block qualification. Ten perfect independent tasks have a two-sided 95% Wilson lower bound of about 72%; three repeats do not create thirty independent tasks.

**Confirmatory gate.** Use a fresh, independently sampled held-out set, never pilot tasks used to tune policy. Predeclare exactly three paired runs per task per arm for the primary endpoint: a task passes only if all three meet its oracle by deadline. Report exact counts and two-sided 95% Wilson intervals over independent task outcomes. Require the candidate's lower bound to be at least 95%. Report paired candidate-minus-baseline deltas with 95% paired task-bootstrap intervals, resampling whole tasks with both arms and all repeats together.

For the two-percentage-point non-inferiority gate, use a conservative bound that still works when the bootstrap sees no discordant pairs. Count tasks where baseline passes and candidate fails. The true net regression cannot exceed this harm probability. Require its one-sided 95% exact binomial upper bound to be below 2% for each required comparison. Even with zero harms this takes at least 149 independent tasks (`1 - 0.05^(1/n) < 0.02`); plan larger samples for expected failures before collecting data. Do not add cases until a result passes. Insufficient evidence is inconclusive, not equivalence. Report separate results for strict and legacy comparisons. No reliability claim beyond the sampled population.

**Efficiency is optional.** Compare TOON against JSON by encoding the same captured synthetic or explicitly approved evaluation results in memory, with the same consuming tokenizer. Report framing and answer costs separately. For a workflow efficiency claim, predeclare at least 20 verbose paired tasks against the same strict adapter's JSON workflow, include all task tokens and interventions, and require at least 25% median reduction without quality loss or more intervention. Never shorten the answer to win. Otherwise report the interoperability result and leave efficiency unqualified.

## Adoption and rollback

Require all deterministic assertions, independent review, no unresolved high/critical defects and the applicable qualification gates. The pilot permits only supervised evaluation; general release requires confirmation. Publish the exact qualified configuration and limits. Requalify affected gates when runtime, parser, sandbox, model variant or policy changes. Unsupported configurations fail closed.

On failure stop issuing capabilities, revoke access, disable new strict admissions, drain or quarantine outstanding work and disable strict routing before rolling back either peer. Never downgrade workers to ordinary chat. Leave operator and ordinary inference surfaces independent.
