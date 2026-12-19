# omlx-axi: one complete answer from a resident local model

Design for `bigshort2022/omlx`, based on `2dc5fa69e833e30fa5b1dc8a49c5aa3d471f149f`. Reference contracts: `axi-toolkit` at `38e4406`, `docs/contracts/{wire-v1.md,result.schema.json}` and `SPEC-quality-evals.md`. These are design inputs, not proof of compatibility, isolation or performance. Nothing here is implemented.

## Decision

Turn compute we already own into checked, useful work. A caller on the same Mac gets at most one inference attempt on a specific, already running local model and receives one complete visible answer or a machine-readable failure that says whether inference ran or is unknown. A caller cannot start, load, change or administer a model. An operator starts the services, preloads the model and authorizes individual jobs or a bounded policy. Ordinary oMLX clients keep their existing behavior.

The path has three processes: a caller-side client, a supervisor and the inference server. The supervisor is the only author of execution evidence. The server is the only owner of execution, memory and retirement. The client only parses arguments and renders the result.

**First prove the launch channel, peer identity, queue and listener custody without a model.** Then qualify one exact local text-only Qwen4 instance with one strict row, one caller and one task class, with no speculative, helper or distributed paths. A second row, mixed traffic and further task classes are separate opt-ins, each behind its own gate. A client that sends one request is not proof of one inference. A successful inference is not proof the caller received an answer. A delivered answer is not proof the answer is correct. Support stays disabled until the contracts below qualify together on a named configuration.

### What counts as productive work

The unit is one independently verified, on-time finding used by the parent without redo. Count it once per assigned item, not per call, token, evidence line or verifier pass. Distinguish a rule-based resolution from a model-assisted one. Compare like task classes and difficulty bands; never add unrelated findings into a fleet productivity score.

Before changing the runtime, estimate the opportunity from representative, approved workflow counters. **Run deterministic rules first.** A trusted runner can settle an unambiguous failure from structured facts without staging an inference item, opening a worker socket or spending a model allowance. Return the checked finding through the parent's existing tool, with rule provenance, not a fictitious `started` model reply. Missing or conflicting facts are not a match. Only unresolved, permitted, independently checkable items go to the local model. Unqualified work stays with the approved parent workflow. Never automatically escalate a submitted item.

Measure both the adoption benefit versus today's workflow and the incremental benefit versus rules plus the existing parent. If rules alone solve the class, adopt those rules and stop. If the remaining work cannot plausibly justify the engineering and occupied Mac time, leave inference disabled. This is a valid outcome.

## Reasoning from first principles

Start with the decision the caller must make: **Can I use this answer? If not, do I know that no inference ran?** Those are different questions. Imagine the connection drops immediately before the server starts work, or immediately after it finishes. The caller sees the same disconnect. Retrying is safe in the first history and duplicates work in the second. A better timeout cannot tell them apart.

For each promise, identify the irreversible action, the last component that can prevent it, and what evidence remains if that component fails. Enforce the rule there; do not infer it from a convenient observation elsewhere.

| Promise | Insufficient observation | Decisive evidence and owner |
| --- | --- | --- |
| Only authorized work | A local address or a secret read once | Kernel peer identity on the caller socket, an operator-opened job and one atomic dispatch commit in the supervisor |
| No model change | Health says a model is loaded | Pool leases the exact resident instance and frozen variant without a load path |
| Work fits | Free memory observed twice | Server atomically charges a conservative allowance against the current base and all outstanding strict work |
| At most one attempt | One POST or one request ID | A per-row position ledger refuses any forward that does not continue at the next unprocessed position |
| No persistent prompt state | Normal cache store disabled | Every storage path excludes strict data, including recovery and deferred writes |
| Visible answer only | Nonempty chat content and `stop` | Model-aware parser proves a final answer before any compatibility recovery |
| Capacity is reusable | Socket closed or abort enqueued | Scheduler acknowledges retirement including outstanding device work, or the server process has exited |
| Caller succeeded | HTTP 200 or a successful write | Caller parsed one valid result and observed exit 0 within its deadline |
| The answer was useful | A normal stop | An independent checker accepted it for a qualified task class |

A client-only check fails when A disappears while B remains: `omlx/gateway.py:142–160` checks for *some* resident model. A front-door decision still races selection: `omlx/server.py:1548–1602,5201–5210` can resolve aliases, fall back, load or switch variants. Choose a dedicated `POST /worker/v1/ask` in the server, plus a request policy that reaches the scheduler. Never downgrade to general chat, messages or the ordinary listener.

The cost is explicit: less recovery and sometimes fewer admissions in exchange for bounded work and honest failure. Optimize **independently correct, complete answers delivered per arrival within deadline**, subject to these safety rules. Neither tokens generated nor HTTP successes measure that outcome.

## Path and rejected alternatives

| Path | Process boundaries | HTTP hops | Node starts per call | Codecs that must agree |
| --- | ---: | ---: | ---: | ---: |
| Rejected: launcher parser, supervisor, sandboxed signed child, gateway, server | 5 | 2 | 2 | 3 |
| Chosen: caller client, supervisor, server | 2 | 1 | 1 | 1 |

**Rejected: a signed App Sandbox child with a per-job OS identity.** That child held no credential, socket or model state; the sandbox protected a process with nothing to steal while adding signing, entitlement, container-cleanup and pipe-relay failure modes. The caller is already untrusted, so run the client on the caller's side of the boundary and keep everything worth protecting behind the supervisor socket.

**Rejected: the gateway hop for strict work.** A second HTTP hop needs a bearer grant, a second set of slot counters and a second evidence relay. Each relay can only weaken evidence. The supervisor connects directly to a private server listener. `omlx/gateway.py` stays unchanged for ordinary clients.

**Rejected: refusing every arrival that finds the slot busy.** With one slot and no waiting room, an Erlang-B model loses 33%, 50% and 67% of arrivals at offered loads of 0.5, 1 and 2. Four waiting places reduce the same model to 1.6%, 16.7% and 50.8%. These are model outputs, not measurements; they justify a small bounded queue and nothing more.

**Rejected: reserving the worst-case future growth of ordinary traffic.** Ordinary growth is unbounded under the legacy policy, so the envelope can never be satisfied on a shared server. Admit against what is measured now and make the strict row yield first under pressure.

## Contract A: trusted launch and custody

### Principals and trust

Trust the operator, supervisor, server and host OS. Treat every caller, its input, its environment and its client process as untrusted. Do not claim protection against a compromised host, administrator or inference service.

Run the supervisor and server under a service account that is not a caller identity. A caller that shares the service UID is inside the trust boundary: it can reach the private listener and no isolation claim applies on that host. Mutually untrusted callers need distinct OS principals; callers sharing one UID are one principal and share its limits.

### Caller channel

The caller-facing entry points are two packaged commands, `omlx-axi ask` and `omlx-delegate triage`, defined in Contract C. Both open one Unix-domain stream socket in an operator-controlled directory. The supervisor reads the kernel peer identity (`LOCAL_PEERCRED` or `getpeereid`) on every accepted connection and matches it against the job's principal. A job reference or item reference is a selector, never a bearer.

One connection carries one request and one terminal reply. Each direction is one four-byte unsigned big-endian length, exactly that many UTF-8 JSON bytes and EOF. Bound the announced length before allocation, validate actual length and EOF, and reject empty, partial, extra or multiple frames. The prefix is outside the payload limit. The caller half-closes after its frame and keeps the reply side open. A half-close is not a cancellation. Loss of the reply side, an authenticated `cancel` action bound to the same job, request and peer, job expiry or operator revocation requests cancellation. A lost reply never authorizes replay.

Requests are closed objects with unique keys. `ask` carries caller text; `triage` selects an operator-staged item:

```json
{"version":1,"action":"ask","job":"pilot-7","request":"r-1","model":"qwen4-local","text":"Summarize the excerpt.","max_tokens":8192,"timeout_ms":900000}
```

```json
{"version":1,"job":"pilot-7","item":"case-12","request":"r-1","action":"triage"}
```

`model` is an assertion that must equal the job profile's physical model ID; it never selects a model. `timeout_ms` is relative. Each process starts its own monotonic cutoff when the frame arrives; absolute clock values never cross a process boundary.

### Jobs, budgets and the bounded queue

In supervised evaluation only the operator opens jobs and stages approved items, over a separate operator socket. Under a qualified policy the supervisor can open finite jobs for a trusted source within the operator's window. A job fixes the principal, permitted action and task class, profile, verifier revision, expiry and budgets. For `triage` the supervisor holds the approved bytes in memory and builds the prompt itself. `ask` is permitted only when the job policy allows caller-supplied text. The first deployment enables `triage` only.

Each valid request is charged, in one serialized decision, to the job ledger and to the principal's ledger across jobs: one invocation, the full token ceiling, the permitted execution time and one outstanding-operation place. A refusal inside the invocation cap still consumes the invocation. Return unused reservations immediately for an undispatched refusal or a validated server refusal proving no start and no outstanding work. Otherwise settle using the retirement protocol below. Unknown outcomes keep the full debit and freeze the job and principal. A durable operator-only journal holds opaque reservation and window keys, aggregate debits and settlement state, never prompts, answers or raw identities. Missing or corrupt accounting fails closed.

Requests that pass the ledger wait in a bounded FIFO per profile, served round-robin across principals. Initial depth is 4; the operator may set 0 to 16. Before queueing, compute a lower bound on prompt tokens from the byte length and the profile's longest token; refuse `BUDGET_EXCEEDED` if that bound already exceeds the context. Refuse `RATE_LIMITED` when the queue is full or the estimated wait plus the required duration exceeds the remaining deadline. Dispatch only while the remaining deadline covers the required duration. Cancellation or expiry while queued removes the entry and is `not_started`. The queue is the only waiting anywhere in the path; there is no retry, re-queue or adaptive routing.

### One dispatch commit

Immediately before sending, the supervisor rechecks scope, expiry, revocation, cancellation and deadline and changes the request's dispatch state from `unused` to `spent` in one serialized step. If cancellation or revocation wins, send nothing. If the commit wins, the item stays spent even on a failed send, across reconnects and fresh request IDs. No credential leaves the supervisor.

The supervisor then opens one dedicated connection to the server's private Unix listener and sends one `POST /worker/v1/ask` with the body `model`, `text`, `max_tokens` and trusted headers `X-Worker-Operation-Id`, `X-Worker-Epoch`, `X-Worker-Instance` and a positive decimal `X-Worker-Timeout-Ms`. The server rejects a target incarnation other than its own before admission, so a replacement cannot execute work charged to its predecessor. No pooling, pipelining, redirects, proxies, compression, retries or reconnects for inference. The server echoes the operation ID and its instance ID. The supervisor is the only component that turns the server's response into `execution`, and it never strengthens ambiguous evidence.

### Custody and restart

Unix sockets in service-owned directories replace loopback TCP ports, which any local process could squat or probe. launchd owns the caller and operator sockets and hands them to the supervisor by socket activation, so a supervisor crash drops neither the listening socket nor the server. Tests pass pre-bound descriptors through the same code path. The server binds its private listener inside a directory only the service account can traverse, or accepts it as an inherited descriptor through the pre-bound interface at `omlx/cli.py:392–434`.

The supervisor is restartable independently of the server. A new supervisor loads the journal, takes the next epoch and restores unresolved accounting, never executable requests. The server fences older dispatch epochs, cancels work whose connection was lost, and keeps reservations and quarantine through supervisor restarts. A different instance ID invalidates any unverified reply from the old instance. It does **not** prove the old process exited. Keep unresolved obligations charged until a matching retirement receipt or verified teardown.

While strict work is queued or running the server holds a power assertion against idle sleep. Forced sleep still happens. Python's `time.monotonic` is `mach_absolute_time` and does not advance while asleep, so compare it against a clock that does. On a detected wake the supervisor takes a new epoch, removes queued entries as `not_started` and requests abort for started work.

## Contract B: strict resident inference service

### Selection and immutable input

Register `POST /worker/v1/ask` on a separate application bound only to the private listener. The ordinary application and listener never contain the route, the debug body-logging middleware (`omlx/server.py:1323–1390`) is never installed on the strict application, and old servers reject the unknown route.

On the pool event loop, check eligibility and increment the lease without an intervening await. Reuse the atomic portion of `omlx/engine_pool.py:2841–2878`, **not** its ability to fill in a missing runtime signature or fall through to `get_engine`. Require an exact physical local LLM ID, known matching construction signature, healthy started instance and qualified scheduler, tokenizer and parser. Reject pending unload, failure, initialization, lazy start, distributed or external execution, and engines unable to enforce this policy. No aliases, defaults, profile switches, fallback, draft attachment, load, start or admission eviction.

Pin the instance and settings generation while preparing one plain user message with explicit `tool_choice: none`. Omitting tools alone permits exposed MCP tools (`omlx/server.py:5086–5111`). No tools, MCP, file preprocessing, custom stops or second lookup. Freeze template, tokenizer, parser, sampling, reasoning policy and context settings. The operator pins the reasoning policy per profile; a caller cannot change it.

Caller text is data. Encode it with special-token parsing disabled so that a literal control-token string in a log excerpt becomes ordinary text tokens. A profile whose tokenizer cannot do this is ineligible. Count the exact rendered token IDs including template tokens and submit those same IDs. If the snapshot cannot be honored at execution, refuse before starting. An operator unload must drain or cancel protected work, never substitute another engine.

### Atomic admission

Let `P` be the rendered prompt length, `N` the requested completion ceiling including reasoning, and `C` the effective context. Require `P + N <= C`. When `P >= C` report `safeMaxTokens: 0`. For the qualified variant derive a conservative incremental charge `R(P,N)` from:

- KV storage for `P + N` positions, rounded up to allocator blocks using the actual per-layer layout, precision, metadata and alignment; assume no reusable prefix;
- peak prefill and decode workspace for the permitted batch shape, plus request buffers and any per-row state not already charged.

At one serialized admission point check and charge the strict slot, the long-job allowance for `N > 8192`, and `base + outstanding + R(P,N) + headroom <= limit`. `base` is the current measured use by weights, ordinary rows and the rest of the process. `outstanding` is every admitted strict charge not yet retired, including quarantined work, counted once. `limit` is the lesser of the operator ceiling and the current process and Metal limits. A free-memory sample is not a reservation; the charge is.

Admission does not reserve future ordinary growth and never constrains, delays, evicts or aborts ordinary work. Instead **the strict row is the designated victim.** When the memory enforcer sees pressure it fails and retires strict rows first, as `started` with `RESOURCE_EXHAUSTED`, before any ordinary requeue or abort decision. The guarantee is honesty, not completion: a strict answer is complete or it is a typed failure. If strict work cannot be failed quickly enough to leave ordinary outcomes unchanged, sharing is not permitted and only an operator-separated service qualifies.

Reserve the full ceiling `R(P,N)` first. Block-wise reservation, in 1,024-token blocks, may replace it for a profile only when measured answer lengths show the 95th percentile at or below half the ceiling. A block refused mid-decode is `started` with `RESOURCE_EXHAUSTED`, never `OUTPUT_LIMIT` and never a shorter answer presented as complete.

Also require the deadline to be feasible. With the profile's measured overhead and rates, the required duration is `t_overhead + P / r_prefill + N / r_decode_p10`. If it exceeds the remaining deadline, refuse `BUDGET_EXCEEDED` before starting and report the largest `N` that fits. A profile without measured rates is unqualified.

Reject unknown fit or insufficient capacity before inference. `safeMaxTokens` is the largest `N` satisfying context, memory, deadline, job and route ceilings at that decision, not a promise of future availability. Never trim input or silently lower a default or explicit request. Include Qwen4-specific index capacity, alignment and non-KV state where present; unknown layouts or underestimated peaks block that configuration.

### One attempt, including recovery

The server owns the task, lease and reservation before scheduler submission. Assign an immutable strict policy and stable operation ID before crossing into the executor. Track insertion even if the awaiting coroutine is cancelled. The scheduler is authoritative for these transitions:

| State | Permitted transition | Required effect |
| --- | --- | --- |
| Admitted, not started | Start or refuse | Atomically mark started before the first model forward, including prefill; refusal fences any pending insert from starting |
| Started | Continue, finish or abort | Only advance the same live row; never clear progress and restart it |
| Aborting | Retire or quarantine | Prevent further scheduling, drain outstanding work and acknowledge cleanup |
| Finished | Retire or quarantine | Seal the genuine terminal evidence; do not start another generation |
| Quarantined | Retire after proof, operator recovery or process exit | Keep every affected reservation and engine protection charged |
| Retired | None | No pending insert, executable row, outstanding device work or deferred writer for this operation; release once |

Pausing between chunks with intact in-memory state and resuming at the next token is the same attempt. Replaying a processed prefix, recreating a lost row, restarting decode, repeating a failed packed forward, or continuing with a second generation is not.

Enforce this structurally rather than by reviewing every recovery path. Each strict row carries a position ledger with one monotone `next_pos`. Every site that feeds tokens to the model must first advance the ledger with the first position and count it is about to process. The ledger accepts only `start == next_pos`; anything else fails the strict row as `started` with `PROVIDER_ERROR` and forwards nothing. A recovery path that was missed therefore produces a typed failure, not a silent second attempt.

At the base revision the forward sites in `omlx/scheduler.py` are `_forward_helper_chunk` (7430), `_step_prefill_chunk` (7523), `_run_prefill_chunks` (7675), `_forward_prefill_chunk` (7836), `_forward_packed_prefill` (7907), `batch_generator.insert` (8070, 14660), `batch_generator.next` (near 13952) and `_step_vlm_mtp` (12430). There is no single choke point. A source-level guard test enumerates every function that calls the model or the batch generator and fails when one appears that does not pass through the ledger. Reject configurations with unobservable retries below the scheduler.

The ledger makes replay impossible; recovery-site handling keeps the outcome useful. Packed and pressure failures can retry prefill (`omlx/scheduler.py:8313–8340,8509–8514`). Interrupted prefill, cache corruption and generation overflow can reschedule running requests (`omlx/scheduler.py:16584–16640`); `tests/test_scheduler.py:5960–5992` shows partial output being cleared. At each of these decisions, partition strict rows out before resetting. Preserve an unaffected row if its state is intact; if a shared reset destroys it, fail it explicitly. Never cancel unrelated work merely because a neighbor disconnected. Retain ordinary recovery for legacy rows.

### No persistent worker state

Make non-persistence a property of the row and every derived buffer, not a request header. Keep strict KV and partial output request-local and transient. Do not publish them into shared caches that can later flush. Exclude strict data from prompt, prefix, terminal and boundary snapshots, cancellation retention, pressure spill, recovery, deferred writes and shutdown drains. Check before enqueueing a writer, not just at final completion. Do not write prompts, answers, token IDs, KV, reasoning or tool payloads to logs, traces, transcripts, AXI evidence or diagnostics. Allow only sanitized counters and timings.

In particular, ordinary abort requests can ask to keep cache (`omlx/engine_core.py:948–949`), and memory requeue can store live rows on SSD (`omlx/scheduler.py:16117–16184,16226–16274`). A mixed batch must never send a strict row through that store. If selective handling is impossible, fail and retire strict rows safely before legacy recovery or reject the configuration. This is an application persistence guarantee, not a claim about OS paging, transient memory, cache pressure or host forensics.

Reconcile [prefix bypass](https://github.com/jundot/omlx/pull/6430), [boundary suppression](https://github.com/jundot/omlx/pull/6311) and [live prefix sharing](https://github.com/jundot/omlx/pull/6465) before relying on these paths. Force both bypass and skip-store inside the server. Test strict rows as both waiter and producer; a zero-byte spill must not permit cold replay.

Every strict call therefore pays a cold prefill. A job-scoped, memory-only prefix cache that dies with the job would remove repeated prefill of a shared instruction block. It is **not part of this design.** Consider it only if the measured stage breakdown shows prefill dominating a qualified class, and only through a reviewed change to this section.

Emit only allowlisted diagnostic fields from validation, exception, parser and engine paths, including deferred and mixed-batch failures. Disable persistent logging in the isolated profile as additional protection, not as a substitute for source exclusions. Keep ordinary logging policy intact.

### Visible answer and terminal evidence

Use non-streaming semantics. Classify channels **before** legacy recovery, using the frozen template's initial channel and model-specific parser. Ordinary chat calls `extract_thinking` (`omlx/server.py:5533–5543`); `omlx/api/thinking.py:292–319` can promote an unclosed reasoning block into content. That fallback is forbidden here. An unterminated reasoning channel, including one opened by the prompt, ambiguous boundary, reasoning-only result or withheld tool payload is `INCOMPLETE_ANSWER` even with `stop`. Do not reject literal tag examples already proven to be visible text. Reject unsupported parsers at selection. Validate nonblank content without trimming the returned text.

Require a genuine terminal event, not a defaulted reason. Success is a complete HTTP 200 with one UTF-8 JSON object, actual leased model ID, exactly one index-zero assistant choice, explicit `stop`, nonblank visible string, no calls, reasoning text or error fields, and nonnegative integer usage. `promptTokens` must equal `P`. `completionTokens` includes reasoning and stays within `N`. `reasoningTokens` is the scheduler's count of generated reasoning IDs and never exceeds `completionTokens`. `totalTokens` equals prompt plus completion. Reject duplicate keys, conflicting framing, trailing objects and late errors. General chat can emit whitespace then an error (`omlx/server.py:3333–3378`); do not reuse its keepalive response writer. `stop` proves protocol completion, not factual accuracy.

The supervisor validates and projects only `model`, `answer`, `finishReason` and `usage`. Generated text is data, never executable instructions. Never return a prefix, regenerate, join generations or save a retrieval artifact.

### Failure evidence

The server and the supervisor use this closed failure shape. Example of a busy refusal:

```json
{"version":"1","execution":"not_started","code":"RATE_LIMITED","retryable":true}
```

Require exactly these fields, plus two optional ones: a nonnegative integer `safeMaxTokens` only for `BUDGET_EXCEEDED`, and a `usage` object of scheduler token counts only on `started` failures. Bind the response to the current operation with one matching `X-Worker-Operation-Id` header. Never forward raw exceptions, prompts or provider bodies. The HTTP status is diagnostic; the validated envelope supplies the evidence.

| Execution | Who may assert it | Codes and retry rule |
| --- | --- | --- |
| `not_started` | Supervisor before the dispatch commit, including queue removal; or server after it proves no forward ran and no pending insert can run | `INVALID_INPUT`, `AUTH_REQUIRED`, `FORBIDDEN`, `UNSUPPORTED_CAPABILITY`, `MODEL_NOT_RESIDENT`, `BUDGET_EXCEEDED`, `RATE_LIMITED`, `TIMEOUT`, `CANCELLED`, `PROVIDER_ERROR`; only a transient `RATE_LIMITED` may be retryable |
| `started` | Server with confirmed execution and a known failed or incomplete terminal outcome | `PROVIDER_ERROR`, `INCOMPLETE_ANSWER`, `OUTPUT_LIMIT`, `TIMEOUT`, `CANCELLED`, `RESOURCE_EXHAUSTED`; never retryable |
| `unknown` | Supervisor when execution or terminal evidence is missing after the dispatch commit | `OUTCOME_UNKNOWN` only; never retryable |

`TIMEOUT` and `CANCELLED` after start require the server's confirmed abort; without it the outcome is unknown. `RESOURCE_EXHAUSTED` covers victim retirement and a refused reservation block. A stall watchdog in the server watches the position ledger; no advance within the profile's stall limit aborts the row as `started` with `TIMEOUT`. The ledger position is a payload-free progress counter available to operator metrics.

Use 400 for invalid input, 401/403 for identity and authorization, 404 for unsupported capability, 409 for nonresidency or cancellation, 422 for budget or incomplete answer, 429 for busy, 504 for proven timeout, 507 for resource exhaustion, 500 for provider or encoding failure and 502 for unknown. Accept only matching strict failures. A bare HTTP error after the dispatch commit is not proof of anything.

Once the supervisor has committed dispatch, it cannot assert `not_started` on its own. It preserves trustworthy server evidence or weakens it to `unknown`. A server that still controls the response can report a known serialization failure after execution; a truncated transmission cannot convey that proof. A complete, verified answer too large to encode is `OUTPUT_LIMIT`; exceeding a receive cap before terminal proof is unknown. No automatic retries, even on 429. `retryable` means a caller may seek a **newly authorized** attempt, never replay a spent item.

### Cancellation, retirement and quarantine

Monitor caller loss before and throughout execution. If cancellation wins before the dispatch commit, send nothing. Otherwise request abort by operation ID. Fence pending executor insertion and wait for the scheduler's retirement acknowledgment, not just collector cleanup or the deferred abort return (`omlx/engine_core.py:895–949`). A late insertion must see the cancellation fence. Do not reuse an ID. The server cleanup owner outlives HTTP cancellation.

Retain engine protection, memory, strict slot and long allowance until retirement. On a missing acknowledgment quarantine the affected capacity and refuse work against it. The MLX executor is a single worker (`omlx/engine_core.py:434–435`), and its only barrier is a no-op task queued behind whatever is running (`omlx/engine_core.py:706`). Nothing can pre-empt a stuck forward, so one stuck row can hold the only slot forever. Give quarantine an explicit, operator-set action per profile:

- `hold` (default): keep the capacity charged until scheduler proof or operator-verified teardown.
- `restart_after(T)`: after `T` without proof the server exits. Process exit is retirement proof for everything in it. The service manager restarts it and the operator's pinned preload (`preload_pinned_models`, `omlx/engine_pool.py:4983`) runs again. Until the exact pinned model is resident with a matching signature, strict requests are `MODEL_NOT_RESIDENT`.

`restart_after` aborts ordinary work in the same process and costs a full reload. Permit it only on an operator-separated strict service or where the operator has accepted that cost in writing. A timeout, new supervisor, empty collector or disconnected socket is never retirement proof. The caller need not wait for retirement.

### Retirement receipts and reconciliation

The answer and the release of capacity are separate events. The server owns physical slots and memory. The supervisor owns job and principal accounting. The supervisor must be able to settle a charge after the caller exits, without issuing another inference request.

- Before committing dispatch, obtain the server incarnation from the private service handshake. Journal the key `(incarnation, epoch, operation_id)` with both opaque accounting window IDs. Only the key crosses to the server. Store no input or replayable authorization. If the journal write fails, do not dispatch.
- Use a separate, service-only Unix control socket for bounded `lookup` and `ack` messages keyed by that tuple. It cannot submit, list, cancel or administer work. A replacement supervisor can reconcile old keys but cannot dispatch under old epochs. A lookup returns `pending`, `retired` or `unresolved`; an absent key, mismatch, partial message or unreachable service is never a negative execution proof.
- Publish an immutable `retired` receipt only after the insertion fence, scheduler removal, device completion and writer drain. Include the started bit, actual occupied duration and available scheduler usage, never content. Retain unacknowledged receipts until settlement or process exit; bound the registry by reserving space before accepting a dispatch. Refuse admission rather than evict unsettled evidence.
- Apply a valid receipt once in a durable transaction across both ledgers, then acknowledge it. A duplicate receipt or lost acknowledgment cannot refund twice. Release the outstanding place, not the invocation. Refund unused reserves on proven non-start; on known started work charge actual duration and available usage, retaining the full debit for missing dimensions. For an unknown outcome keep the full debit and the item spent even after retirement. Clear the uncertainty freeze only after authoritative resolution of all affected obligations and operator review; never reinterpret missing delivery as success.
- If the server is gone, require trusted service-manager evidence of the exact predecessor's exit and exclusive listener succession, or operator-verified teardown. Preserve full debits without receipts. Recheck residual memory before admitting work. A new PID, socket, epoch, timeout or instance ID alone is insufficient. Neither settlement nor teardown triggers replay.

## Contract C: caller commands and delivery

### Commands and budgets

Package a standalone Node 24 / strict TypeScript ESM client in `apps/omlx-axi/` with its own bundled runtime at an operator-fixed absolute path. Never resolve Node from `PATH`; the host's default may be another major version. The server and supervisor have no Node dependency. The client holds no credential and receives no descriptor; it is untrusted by the supervisor and trusted only by its own caller. Keep the toolkit offline and `mlx-lm-axi` responsible for model fitting and supervised MLX-C runtimes. No worker daemon, remote access, streaming display, tools, transcript or service management.

`omlx-axi ask --job REF --model ID [--max-tokens N] [--timeout-ms N] [--format toon|json]` reads nonblank strict UTF-8 from stdin and prints one AXI result. `omlx-delegate triage --job REF --item REF` sends only selectors and prints one checked JSON result. Both reject unknown or repeated flags, noninteger budgets, invalid UTF-8 and oversized input before connecting. No arbitrary socket path, headers, raw JSON mode or preflight. `--help` and `--version` work offline.

| Strict operation | Initial policy | Hard ceiling |
| --- | ---: | ---: |
| Generated tokens including reasoning | 8,192 preferred candidate; 2,048 pilot control | 32,768 |
| Total deadline | 900,000 ms | 7,200,000 ms |
| Request frame and HTTP request body | 1 MiB | 1,048,576 bytes |
| HTTP response body and reply frame | 4 MiB | 4,194,304 bytes |
| Final AXI result including framing | 4 MiB | 4,194,304 bytes |
| Strict rows | 1 during initial qualification | 2 after mixed-load qualification |
| Requests budgeting more than 8,192 tokens | 1 | 1 |
| Waiting places per profile | 4 | 16 |

Token and millisecond budgets start at 1. Operators may tighten, never raise hard ceilings. Legacy defaults of 262,144 bytes and 2,048 tokens remain independent. Enforce limits on actual serialized bytes at each boundary, including whitespace and escaping. Bound stdin before serialization too. Refuse over-budget requests rather than silently clamping.

**A ceiling is not a target, and a budget needs a deadline that can hold it.** Decode must sustain the rates below for the pair to be feasible at all, before overhead and prefill.

| Token ceiling | Deadline | Minimum sustained decode rate |
| ---: | ---: | ---: |
| 2,048 | 120 s | 17.1 tokens/s |
| 8,192 | 900 s | 9.1 tokens/s |
| 32,768 | 7,200 s | 4.6 tokens/s |

Measure the profile's overhead, prefill rate and tenth-percentile decode rate before choosing defaults. A default token ceiling is eligible only if its required duration fits the default deadline at those rates. Compare 2,048, 4,096 and 8,192 under the same deadline on development tasks and, among eligible candidates, maximize correct deadline-complete yield on answer-required arrivals. Prefer 8,192 on an exact tie; otherwise choose the smaller tied winner. Freeze before held-out evaluation and publish the measured default with the qualified profile and help. A longer deadline is never inferred from a larger budget; an infeasible explicit pair is refused before starting.

### Deadline and stdout

The client starts a local timer at process start, subtracts its own elapsed startup and stdin time, and sends the remainder as `timeout_ms`. The supervisor starts its cutoff when the frame arrives and caps it by the job and operator limits. The server starts its own cutoff from `X-Worker-Timeout-Ms`, set slightly inside the supervisor's so that the server normally reports its own timeout with evidence. Never reset on activity. No process compares another process's clock.

Cover stdin, connect, queueing, admission, headers, body, validation, encoding, output and process exit. Buffer a bounded result and serialize once. Respect backpressure. On a broken or stalled pipe stop writing, never append a second envelope, and exit nonzero if possible. At the supervisor cutoff it closes the caller connection and requests cancellation; cleanup is separately bounded. A caller accepts success only after parsing one entire valid result and observing exit 0 **by the deadline**. A complete but late result, fragment, absent output or kill is not success and never authorizes replay. Delivery failure does not undo inference.

### AXI result for `ask`

There is one encoder: the client renders the supervisor's typed reply as an AXI v1 result. The supervisor does not read the client's output. Reuse the toolkit v1 result schema, not v0 execution authorization. Exceptions: this profile permits the single local operation and treats the answer as indivisible data, not detail subject to a 1,000-code-point preview. Default TOON and requested JSON must decode to the same result. Use string `schemaVersion: "1.0"`, `command: ask`, `context.scope` identifying the local worker operation and `context.source` of `local` before sending or `live` after. Include profile version, safe phase, monotonic elapsed milliseconds through validation and, when relevant, sanitized cause and safe budget. No raw paths, credentials or input. Empty `evidence` and `nextSteps` arrays require `noNextStepsReason`.

| Outcome | AXI result and exit |
| --- | --- |
| Valid terminal answer | `ok`, projected answer data, null error, 0 |
| Invalid invocation, input or local budget | `error`, `USAGE` or `INVALID_INPUT`, 2 |
| Refusal or removal before dispatch | `error`, mapped strict code, 1 |
| Validated failure after start | `error`, mapped strict code, 1 |
| Known local encoding overflow after validated success | `error`, `OUTPUT_LIMIT`, 1 |
| Missing or invalid reply after the request was fully sent | `error`, `OUTCOME_UNKNOWN`, 1 |

Errors have null data and a closed error object containing `code`, safe local `message` and boolean `retryable`. The client never retries.

Require `context.execution` on every `ask` result: `not_started`, `started` or `unknown`. The client copies it from the supervisor's reply. It may author the value itself in only two cases: `not_started` when it refused locally or had not yet written the final request byte, and `unknown` when it finished sending and no valid reply arrived. Validated success and encoding overflow after proven success are `started`. A missing envelope is a transport failure, not an invented server result.

### Checked result for `triage`

Delegation returns a decision, not model text. A trusted checker in the supervisor validates the model's inner answer against the staged item and independent runner facts the model never saw. The reply is a closed union:

```json
{"version":1,"job":"pilot-7","item":"case-12","request":"r-1","execution":"started","decision":"accepted","category":"assertion","evidence":["L7"],"retryable":false}
```

```json
{"version":1,"job":"pilot-7","item":"case-12","request":"r-1","execution":"unknown","decision":"blocked","code":"OUTCOME_UNKNOWN","retryable":false}
```

`accepted` requires started execution, one allowlisted category, at least one validated evidence ID and no error. `blocked` requires a strict code or the caller-only `CHECK_FAILED`, no answer fields and the matching execution class. `CHECK_FAILED` follows delivered `started` work and is never retryable. Exit 0 for checked acceptance, 1 for blocked or indeterminate, 2 for invalid invocation. The raw model answer and the internal operation ID are never exported.

## Qualification and release order

Follow the fork's new-subsystem discussion rule and the [M0–M8 implementation plan](../plans/2026-12-18-omlx-axi.md). Merge upstream v0.8.6 into the fork as a whole first and preserve ordinary-client baselines on both revisions. Each gate blocks independently. Static review is not runtime evidence. Live trials require separate permission.

**What a release gate may depend on.** The service is responsible for safety, honest evidence and faithful delivery. The model is responsible for whether an answer is right. Gate the service on the first three and on doing no harm relative to calling the same model directly. Report model quality; gate it only per task class, where an independent checker exists.

### 1. Runtime safety

Start offline with synthetic fixtures and controlled interleavings, no real models, credentials or outside network. Observe actual forward progress, admission balances, terminal effects and storage writes, not just HTTP counts. Then demonstrate the same invariants together on one named resident model, variant, scheduler, parser, cache configuration and Mac before authorizing real work.

| Controlled case | Required observation |
| --- | --- |
| A evicted while B remains with fallback enabled; pending unload, failed, lazy or unsupported engine; missing or mismatched signature | Zero load, start, fallback, switch, draft attachment, generation or admission eviction |
| Change settings between lease and prompt preparation; send literal control-token strings as text | Same pinned variant and token IDs throughout, no control token from caller text, or refusal before first forward |
| Race two individually affordable requests whose sum exceeds the allowance | Only one charge succeeds; no double spending or unsafe eviction |
| Cancel ordinary A while strict B decodes; reverse the roles | No regeneration of B, no unrelated cancellation; intact rows continue, lost strict state fails explicitly |
| Inject packed prefill failure, pressure retry, cache corruption after partial decode and generation overflow; add an unguarded forward site | Ledger refuses every non-continuing forward; no replayed prefix; ordinary recovery remains; the source guard fails on the new site |
| Apply memory pressure to a mixed batch during prefill, decode and retirement | Strict row fails first as `RESOURCE_EXHAUSTED`; ordinary outcomes match the same trace without strict work |
| Trigger pressure requeue with mixed rows, normal completion, cancellation, snapshots, deferred flush and shutdown | Inspect writer inputs and disposable storage after drain: zero persistent strict data, including derived KV; legacy-only control still stores when enabled |
| Stop with unclosed model- or prompt-opened reasoning, closed reasoning only, literal tags in a proven answer, tool payload or length stop | Only the genuine visible answer succeeds, byte-for-byte; private data never crosses the boundary |
| Cancel immediately after lease and during executor insertion; delay abort acknowledgment under both quarantine actions | No late start, no phantom row, no premature release; `hold` stays charged; `restart_after` exits, reloads the pinned model and refuses until it is resident |

### 2. Launch channel, queue and custody

Use disposable local services with synthetic inputs. Demonstrate actual kernel behavior, not configuration inspection.

- Verify one framed exchange per connection and peer identity from the kernel. A second UID, a wrong principal, another principal's item, a replayed item and a fresh request ID for a spent item all produce zero dispatch. Where no second UID is available the host is recorded as single-principal and no isolation claim is made.
- Fill the queue, cancel a queued entry, let one expire and let the deadline become infeasible while waiting. Each is `not_started` with zero server requests. Race cancellation against the dispatch commit; exactly one wins.
- Kill the supervisor while work is queued and while it is running. launchd keeps the socket; the new supervisor takes a new epoch, restores nothing, keeps journal debts and sends no second request. Restart the server during decode; outstanding operations become `unknown` and no capacity is released early by the supervisor.
- Exercise pre-commit refusal, post-commit bare 503, valid refusal, serialization failure, wrong operation ID, late 200 error, duplicate fields, wrong model, malformed usage, truncated framing and receive overflow. Assert the exact evidence class and retry flag.
- Simulate sleep with an injected clock pair, then confirm on hardware with separate permission: queued work is removed as `not_started`, started work is aborted and no deadline silently stretches.

### 3. Client and caller

- Exercise token values 0, 1, 2,048, 4,096, 8,192, 8,193, 32,768 and 32,769; exact remaining context, one over and a prompt that fills the context; an infeasible budget and deadline pair; reduced policy and unknown fit. Test exact and one-over byte limits for every representation, invalid UTF-8, escaped Unicode, a 1,001-code-point answer, quotes, newlines, significant whitespace and `status: error` as inert text. Round-trip both formats against the pinned schema.
- Block stdout indefinitely after successful inference, break the pipe mid-write and delay exit after a complete write. Verify the caller's wait is bounded, no second result or request occurs, and late or partial output never counts as success.
- Run the packaged client where the host's default Node is a different major version. It must use its bundled runtime.

### 4. Delivery fidelity

This is the release gate for the path itself. Under greedy decoding, the answer bytes the server sealed must equal the answer bytes the caller parsed, for both formats.

| Run | Size | Requirement | What zero mismatches bounds |
| --- | ---: | --- | --- |
| Synthetic engine emitting adversarial answers | 10,000 exchanges | Zero mismatches | Mismatch rate below 0.03% with 95% confidence |
| Nominated real model, approved tasks | 149 tasks, both formats | Zero mismatches | Mismatch rate below 2% with 95% confidence |

The synthetic corpus covers every Unicode plane in use, significant whitespace, control characters, encoder-hostile strings and the exact and one-over size limits. Compare digests inside the test harness only; never log answer bytes. One mismatch blocks release and is a defect, not a sampling outcome.

### 5. No harm, latency and reported quality

**No harm relative to direct use.** Compare the full path against the same adapter calling the same strict route in process. Use one greedy paired run per task per arm on fresh, independently sampled tasks. Count tasks where the direct arm passes its oracle and the full path fails. Require the one-sided 95% exact binomial upper bound on that harm probability to be below 2%. With zero harms this takes at least 149 independent tasks (`1 - 0.05^(1/n) < 0.02`); plan larger samples if harms are expected, before collecting data. Do not add cases until a result passes. Insufficient evidence is inconclusive, not equivalence.

| Design | Runs per comparison | GPU time at 60 s per run | GPU time at 300 s per run |
| --- | ---: | ---: | ---: |
| Three sampled repeats per arm, all must pass | 894 | 14.9 h | 74.5 h |
| One greedy run per arm | 298 | 5.0 h | 24.8 h |

The all-three-repeats rule also gated the service on the model: a 95% Wilson lower bound of 95% needs 147 of 149 tasks to pass every repeat. It is replaced. Greedy decoding removes sampling variance from a comparison whose question is about the path.

**Latency.** Pre-register numerical p95 ceilings and maximum paired slowdowns for short calls with and without long traffic, plus ordinary clients versus fork main. On fresh data require the observed p95 within each ceiling and the one-sided 95% upper confidence bound for each p95 increase within its margin. Resample paired tasks or independent traffic blocks for shared batches. Missing thresholds or inadequate independent samples block qualification. Measure client start, channel transfer, queue wait, rendering, prefill, decode, encoding and retirement lag separately. Enable a second strict row only on measured throughput benefit without safety, yield or interference regression.

**Quality is reported, not gated, for the service.** Freeze revisions, task population, oracles, exclusions, sample size, Mac, variant, sampling, cache state, background load, deadlines and budgets before confirmation. Separate answer-required and expected-refusal strata. Useful yield is correct, complete, on-time answers divided by all answer-required arrivals; a refusal in that population is a failure regardless of latency. Report counts, p50/p95, yields, refusals, timeouts, incomplete and unknown outcomes with two-sided 95% Wilson intervals over independent tasks. Pilot on 30 development and at least 10 independent held-out tasks; ten perfect independent tasks have a Wilson lower bound of about 72%, so a pilot is never a reliability claim. Safety failures always block release.

### 6. Usefulness per task class

Compare four arms on the same frozen items: existing parent (A), rules then bounded delegation (B), local only (C), and identical rules then the existing parent without inference (D). Score every assigned arrival including ineligible items, refusals, unknowns, wrong answers, parent redo and human review. Freeze one primary objective per class before the pilot: cost per correct on-time success or total frontier tokens. B must reduce it by at least 20% versus A and strictly improve on D, without reducing correct on-time completions, increasing interventions or missing latency limits. For standing use require the one-sided 95% paired lower bounds on fresh tasks to exceed 20% versus A and zero versus D. Require verified model resolutions without redo and zero accepted findings contradicted by the oracle. A pilot is not confirmation. Missing energy, review pricing or billing evidence blocks a total-cost claim. If rules alone win, use them.

**Encoding efficiency is optional.** Compare TOON against JSON by encoding the same approved results in memory with the same consuming tokenizer. For a workflow claim, predeclare at least 20 verbose paired tasks, include all task tokens and interventions, and require at least 25% median reduction without quality loss. Otherwise report interoperability and leave efficiency unqualified.

### 7. Productivity accounting

Use `worker-productivity/v1` for local, payload-free window summaries. Key by opaque Mac alias, window bounds, task class, difficulty band, policy, verifier and qualified profile revisions. Include assigned and eligible counts, deterministic resolutions, checked model resolutions without redo, rework, unknowns, occupied slot-seconds including quarantine, reload downtime, frontier tokens, intervention minutes and cost availability. Include failures in time and spend. Report unresolved exposure separately and mark incomplete windows provisional.

Productive rate is checked model resolutions without redo divided by occupied strict slot-hours. Report deterministic wins separately. Aggregate compatible, disjoint windows by summing counts and durations before dividing, never by averaging rates. Missing measurements or zero denominators give `unavailable`. No raw cases, answers, user IDs or operation keys in summaries. Comparing approved summaries from different Macs offline does not authorize remote execution, shared queues or cross-host routing.

## Adoption and rollback

Require independent review, all applicable deterministic checks, no unresolved high or critical defects and explicit operator approval. Publish the exact qualified configuration. A pilot never grants standing access.

| Tier | Authorization and evidence |
| --- | --- |
| Supervised evaluation | One Mac, class, named parent and strict row. Operator approves each item in an expiring window after safety and pilot checks. |
| Policy-controlled local operation | Full gates 1–7 on the exact configuration and fresh class evidence. A revocable policy permits one trusted same-host runner to stage eligible, redacted items for one named parent without per-item operator action. No general `ask`, second row or additional callers. |
| General production | Same gates for every additional configuration and class, plus explicit approval and separate qualification of each expansion in callers, concurrency or shared traffic. Still same-host only. |

Only the operator installs or renews a policy. Bind the trusted input source, redactor and checker revisions, principal, permitted action, profile, cumulative limits, review window and hard expiry. The supervisor may create finite jobs within that authorization, never replenish the parent window. Preserve existing parent tool approvals. Recheck policy before staging and dispatch. Expiry, revocation or revision drift fences new work, cancels outstanding items and requires fresh authorization; no restart resets debt, lifts suspension or renews a policy. Safety breaches suspend the affected profile immediately. Missing evidence or a missed review threshold disables new assignments for the affected class. Keep unsent work with its parent; never reroute submitted work.

On failure stop accepting requests, revoke jobs, empty the queue as `not_started`, disable new strict admissions, drain or quarantine outstanding work and unregister the strict listener before rolling back either process. Never downgrade callers to ordinary chat. Leave operator and ordinary inference surfaces independent.
