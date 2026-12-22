# omlx-axi: one complete answer from a resident local model

Design for `bigshort2022/omlx`, based on `2dc5fa69e833e30fa5b1dc8a49c5aa3d471f149f`. The AXI v1 result schema, the wire contract and the quality-evaluation spec do not exist yet; they are prerequisites. `axi-toolkit` commit `38e4406` (`38e4406c8f831b9e5a1f93ec8e0af743d391f7ff`) contains none of `docs/contracts/wire-v1.md`, `docs/contracts/result.schema.json` or `SPEC-quality-evals.md`, and no commit in its history ever did. The [draft digests](../../../tests/fixtures/worker/contracts/qualification.json) identify separate local drafts only. Decision B cannot pass, and nothing may claim AXI conformance, until an approved, immutable revision of each exists and is pinned. Nothing here is implemented.

## Decision

**Proposed, not enabled.** Improve end-to-end agent productivity. Use recovered frontier-model capacity as the primary economic proxy, subject to correctness, latency, safety and ordinary-service limits. Cost savings are secondary when actual prices exist. See the [delegation glossary](../../../CONTEXT.md) and the [runtime ownership decision](../../adr/0001-separate-delegation-from-execution.md).

Turn compute we already own into checked, useful work. A caller on the same Mac gets at most one inference attempt on a specific, already running local model and receives one complete visible answer or a machine-readable failure that says whether inference ran or is unknown. A caller cannot start, load, change or administer a model. An operator starts the services, preloads the model and authorizes individual jobs or a bounded policy. Ordinary oMLX clients keep their existing behavior.

The path has three processes: a caller-side client, a supervisor and the inference server. The supervisor is the only author of execution evidence. The server is the only owner of execution, memory and retirement. The client only parses arguments and renders the result.

**First prove the launch channel, peer identity, queue and listener custody without a model.** Then qualify one exact local text-only Qwen4 instance with one strict row, one caller and one task class, with no speculative, helper or distributed paths. A second row, mixed traffic and further task classes are separate opt-ins, each behind its own gate. A client that sends one request is not proof of one inference. A successful inference is not proof the caller received an answer. A delivered answer is not proof the answer is correct. Support stays disabled until the contracts below qualify together on a named configuration.

The first candidate is read-only CI failure classification for one same-host OMP parent. The operator stages approved numbered excerpts. The parent selects an item through `omlx-delegate triage`, not a model, prompt, URL or token budget. The trusted checker returns only an independently supported category and evidence IDs, or a blocked decision. No generated command is executed.

The chosen path and the alternatives it replaces are recorded in [Path and rejected alternatives](#path-and-rejected-alternatives) and [ADR 0004](../../adr/0004-three-process-strict-path.md).

The first residency target is [mlx-community/Qwen4-35B-A3B-4bit-text](https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit-text/tree/a273992c21ffb7ce7fdfd67c360a6497d5bb364f) at `a273992c21ffb7ce7fdfd67c360a6497d5bb364f`, affine 4-bit, group size 64. Bind exactly one local physical ID to that verified snapshot. The repository name, directory name, discovery, pinning and successful preload are not interchangeable evidence. An absent or mismatched instance means no eligible capacity, never Qwen3.6 or another Qwen4 build.

Qualify only the native `qwen4_moe` text conversion. Discovery reports it as `llm` with engine `vlm` (`omlx/model_discovery.py:838,1844`); it runs on `VLMBatchedEngine` with no vision tower and resident PLE tables, not on `BatchedEngine`. Strict-path changes therefore land in `omlx/engine/vlm.py`, and `BatchedEngine` stays an ordinary-client control. One strict text row; no media, adapters, MTP, speculation, helpers or distributed execution. Do not force an engine override or accept loader fallback. Pin the Mac, model bytes, quantization, MLX, mlx-lm, mlx-vlm, compatibility patch, engine signature, effective chat encoder, tokenizer, parser, kernels, memory envelope, caller, checker and policy. The [residency plan](../plans/2026-12-21-omlx-axi-qwen4-residency.md) separates artifact checks, operator preload and strict qualification. Unknown capabilities block admission.

Do not expand the first deployment into a provider, remote pool, autonomous coding agent, streaming or multi-turn workflow. Defer other parents, shared caches, model routing and dashboards. Keep strict routing disabled outside explicitly authorized tests until the three contracts qualify together.

### Interfaces and trust

| Installed identity | Authority | Explicit exclusions |
| --- | --- | --- |
| `omlx-operator` | Private operator socket: `open`, `stage`, `close`, `authorize`, `budgets`, `suspend`, `reconcile`, `revoke`, and read-only `explain-admission`, `capacity`, `profiles` and `outcomes` | No inference, general agent execution or caller access |
| `omlx-delegate triage` | Parent selects an operator-staged item by opaque job and item references over the caller socket | No arbitrary prompt, path, model, credential or budget |
| `omlx-axi ask` | Client over the caller socket for one bounded inference under a job that permits caller text | Holds no credential and signs nothing; no server access, service control, shell or unsupervised use |

Share validation code, not privilege. Keep the `ask` result distinct from the parent verifier's decision. Propose reusable schema changes to `axi-toolkit` separately. `mlx-lm-axi` handles fitting and standalone experiments; `omp-local` retains its ordinary interactive workflow. Neither is a fallback. Keep portable contracts, task policies and scoring independent of MLX internals in this repository.

OMP remains the orchestrator. A thin native tool adapter discovers explicit commands, checks approval, propagates cancellation and accounts for context. Prefer **pre-context delegation**: pass an approved reference before large logs enter the frontier context. Still support explicit parent selection after inspection, charging tokens already consumed. Never globally intercept tool output. Start with `omlx-delegate triage`; future `extract-evidence` and `consolidate-tests` share the same dispatcher but require their own contracts. No generic task runner, MCP server or provider replacement.

Assume hostile repository inputs and an actively untrusted caller, not a multi-tenant host. The parent integration must not turn model output into commands, forward secrets or provide an alternate route through general tools. Qualify only a parent whose tool permissions and data retention respect these restrictions.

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

The cost is explicit: less recovery and sometimes fewer admissions in exchange for bounded work and honest failure. Optimize **independently correct, complete answers delivered per arrival within deadline**, subject to these safety rules. A complete answer by deadline is necessary but insufficient: the parent must obtain verified work with a measurable benefit. Neither tokens generated nor HTTP successes measure that outcome.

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

Run the supervisor and server under a dedicated non-login service account, for example `_omlxworker`, that is not any caller identity. It owns the caller and operator socket directory, the private listener directory, the control socket and the journal. The service account is a requirement: without it there is no isolation claim and no T1-P or T2 tier. A caller that shares the service UID is inside the trust boundary: it can reach the private listener, and the host is recorded as single-principal. Mutually untrusted callers need distinct OS principals; callers sharing one UID are one principal and share its limits.

### Caller channel

The caller-facing entry points are two packaged commands, `omlx-axi ask` and `omlx-delegate triage`, defined in Contract C. Both open one Unix-domain stream socket in an operator-controlled directory. The supervisor reads the kernel peer identity (`LOCAL_PEERCRED` or `getpeereid`) on every accepted connection and matches it against the job's principal. A job reference or item reference is a selector, never an authorization.

One connection carries one request and one terminal reply. Each direction is one four-byte unsigned big-endian length, exactly that many UTF-8 JSON bytes and EOF. Bound the announced length before allocation, validate actual length and EOF, and reject empty, partial, extra or multiple frames. The prefix is outside the payload limit. The caller half-closes after its frame and keeps the reply side open. A half-close is not a cancellation. Loss of the reply side, an authenticated `cancel` action bound to the same job, request and peer, job expiry or operator revocation requests cancellation. A lost reply never authorizes replay.

Requests are closed objects with unique keys. `ask` carries caller text; `triage` selects an operator-staged item:

```json
{"version":1,"action":"ask","job":"pilot-7","request":"r-1","model":"qwen4-local","text":"Summarize the excerpt.","max_tokens":8192,"timeout_ms":900000}
```

```json
{"version":1,"job":"pilot-7","item":"case-12","request":"r-1","action":"triage"}
```

`model` is an assertion that must equal the job profile's physical model ID; it never selects a model. `timeout_ms` is relative. Each process starts its own monotonic cutoff when the frame arrives; absolute clock values never cross a process boundary.

### Operator, parent and jobs

Only the operator can open, stage, fund or revoke a finite job, or install the policy under which the supervisor opens one. Bind the authenticated principal, expiring window, approved items, task profile and checker revision on the private operator socket. A job or item ID selects work; it does not authorize it. Use rules first. If they settle the case, return a checked rules result outside `ask`, without a dispatch record or inference debit. If no independent check fits the deadline, leave the item with its original authorized workflow before dispatch.

The parent expresses intent. A deterministic router checks the task contract, expected incremental benefit, checker availability, deadline and opportunistic capacity. The supervisor independently enforces policy. No inference just to route a request. Consider a learned router only after labeled outcomes demonstrate incremental benefit. Ineligible work stays with the original approved workflow before submission. After submission return a checked result, a known failure for separate disposition, or freeze on uncertainty. Never resend, export private inputs or escalate automatically.

A job can contain a fixed, bounded set of independently checkable tasks. Freeze each item's input scope, checker, time and token allowance before authorization. One task per item, one active row initially. Charge all items against the same job and principal limits; no recursive spawning, duplicate aliases, continuation or unbounded fan-out. Trusted aggregation preserves failed, conflicting and missing items. It cannot turn an incomplete set into a complete resolution.

**[One attempt per logical task](../../adr/0002-one-attempt-per-logical-task.md).** Atomically claim an invocation and reserve its full allowance before dispatch. A validated refusal still consumes the invocation. Only authoritative `not_started` evidence that fences all pending work permits an operator to explicitly reauthorize the same task within its original scope, deadline and remaining budgets. Close the prior invocation first; allocate a fresh invocation, operation ID and dispatch record in state `unused`. Never reset a spent dispatch record. Only transient busy sets the retry hint. Other proven refusals require operator disposition, not caller retry. Changing a request ID, reconnecting or renewing a policy cannot revive work. `started` and `unknown` are never replayable. Freeze the job and principal on unresolved execution.

### Versioned task contract

The unit of delegation is an approved task, not a prompt. The operator installs an immutable contract and binds its exact revision to a job. Example classification candidate, not a qualified default:

```json
{
  "schemaVersion": "1.0",
  "taskClass": "ci.failure_classification",
  "taskVersion": "1.0",
  "inputPolicy": "approved_diagnostic_excerpts_v1",
  "outputSchema": "failure_category_v1",
  "verificationPolicy": "runner_evidence_v1",
  "executionProfile": "local_classification_v1",
  "maxGeneratedTokens": 256,
  "deadlineMs": 30000,
  "maxAttempts": 1,
  "allowTools": false,
  "allowPersistence": false,
  "allowRemoteExecution": false
}
```

Resolve the named policies locally to pinned revisions, including the redactor, evidence selector, prompt template, model signature, deadline reserves and checker. Reject unknown fields, missing dependencies, unqualified combinations and attempts to relax the fixed restrictions. Changes require a new binding and requalification of the affected gates. Never substitute a new revision during an invocation. This adds no caller flags or fields to the strict HTTP body.

### Evidence-preserving preparation

Before freezing an item, the trusted staging path bounds and redacts the source, parses diagnostics, groups exact duplicates and selects evidence under the input policy. Preserve original line IDs, provenance, failure context and contradictory evidence; keep the mapping in memory. Do not collapse identical lines from different tests into one claim. Keep withheld labels and independent runner facts out of the prompt. Accept only complete evidence sets within the approved byte and token limits. If coverage cannot be established, decline delegation rather than truncate, fetch more data or ask another model. After staging, render the authorized selection once; the server's exact context and memory checks still apply.

### Evidence packages and coverage

Start with bounded, explicitly supplied excerpts. Evaluate large-log and repository evidence extraction separately from CI classification. Future automatic retrieval belongs to the trusted input owner, not the inference service. Within one active job it may reuse approved source bytes, deterministic parsing and line mappings in bounded memory. Never reuse generated answers, reasoning, KV state or prompt fingerprints. Wipe transient material on close, expiry, revocation or loss of custody. No cross-job cache.

For a separately qualified extraction contract, the checker projects verified findings and source IDs, conflicting references, unresolved questions and explicit coverage. For example:

```json
{
  "schemaVersion": "1.0",
  "taskClass": "diagnostic.evidence_extraction",
  "coverage": "partial",
  "findings": [{"category": "assertion", "sourceRefs": ["L71", "L72"], "verification": "passed"}],
  "conflictingEvidence": ["L19"],
  "unresolved": ["root_cause"],
  "completeResolution": false
}
```

A complete, genuinely terminated generation is mandatory. Partial **semantic coverage** is allowed only when the contract defines the requested units, checked subset and remaining gaps. Never accept a truncated response. Classification is indivisible. Check deterministic constraints first, then independent source or runner evidence, then approved blinded adjudication if necessary. Separately authorized frontier review is a new, charged decision; model agreement alone proves nothing. No independent proof means no verified credit.

Return references by default. If disclosure is explicitly approved, the trusted owner may resolve specific live references without inference. Enforce source, recipient, byte, token and retrieval-count limits before disclosing. Charge every package and retrieval, including duplicates, to a cumulative job disclosure budget. Report exhaustion rather than silently dropping evidence. Never restore discarded material or persist protected excerpts in tool history. Count routing, retrieval, review and redo against actual frontier savings.

### Jobs, budgets and the bounded queue

In supervised evaluation only the operator opens jobs and stages approved items, over a separate operator socket. Under a qualified policy the supervisor can open finite jobs for a trusted source within the operator's window. A job fixes the principal, permitted action and task class, profile, verifier revision, expiry and budgets. For `triage` the supervisor holds the approved bytes in memory and builds the prompt itself. `ask` is permitted only when the job policy allows caller-supplied text. The first deployment enables `triage` only.

Each valid request is charged, in one serialized decision, to the job ledger and to the principal's ledger across jobs: one invocation, the full token ceiling, the permitted execution time and one outstanding-operation place. A refusal inside the invocation cap still consumes the invocation. Return unused reservations immediately for an undispatched refusal or a validated server refusal proving no start and no outstanding work. Otherwise settle using the retirement protocol below. Unknown outcomes keep the full debit and freeze the job and principal. A durable operator-only journal holds opaque reservation and window keys, aggregate debits, unresolved markers, suspension and settlement state, never prompts, answers, content hashes or raw identities. Missing or corrupt accounting fails closed. Never reclaim capacity from a timeout, crash or window rollover. Compact settled records after window expiry and reconciliation; unresolved markers and suspensions survive until explicitly cleared.

Requests that pass the ledger wait in a bounded FIFO per profile, served round-robin across principals. Initial depth is 4; the operator may set 0 to 16. Before queueing, compute a lower bound on prompt tokens from the byte length and the profile's longest token; refuse `BUDGET_EXCEEDED` if that bound already exceeds the context. Refuse `RATE_LIMITED` when the queue is full or the estimated wait plus the required duration exceeds the remaining deadline. Dispatch only while the remaining deadline covers the required duration. Cancellation or expiry while queued removes the entry and is `not_started`. The queue is the only waiting anywhere in the path; there is no retry, re-queue or adaptive routing.

### One dispatch commit

Immediately before sending, the supervisor rechecks scope, expiry, revocation, cancellation and deadline and changes the request's dispatch state from `unused` to `spent` in one serialized step. If cancellation or revocation wins, send nothing. If the commit wins, the item stays spent even on a failed send, across reconnects and fresh request IDs. No credential leaves the supervisor.

The supervisor then opens one dedicated connection to the server's private Unix listener and sends one `POST /worker/v1/ask` with the body `model`, `text`, `max_tokens` and trusted headers `X-Worker-Operation-Id`, `X-Worker-Epoch`, `X-Worker-Instance` and a positive decimal `X-Worker-Timeout-Ms`. The server rejects a target incarnation other than its own before admission, so a replacement cannot execute work charged to its predecessor. No pooling, pipelining, redirects, proxies, compression, retries or reconnects for inference. The server echoes the operation ID and its instance ID. The supervisor is the only component that turns the server's response into `execution`, and it never strengthens ambiguous evidence.

### Custody and restart

Unix sockets in service-owned directories replace loopback TCP ports, which any local process could squat or probe. launchd owns the caller and operator sockets and hands them to the supervisor by socket activation, so a supervisor crash drops neither the listening socket nor the server. Tests pass pre-bound descriptors through the same code path. The server binds its private listener inside a directory only the service account can traverse, or accepts it as an inherited descriptor through the pre-bound interface at `omlx/cli.py:392–434`.

The supervisor is restartable independently of the server. A new supervisor loads the journal, takes the next epoch and restores unresolved accounting, never executable requests. The server fences older dispatch epochs, cancels work whose connection was lost, and keeps reservations and quarantine through supervisor restarts. A different instance ID invalidates any unverified reply from the old instance. It does **not** prove the old process exited. Keep unresolved obligations charged until a matching retirement receipt or verified teardown.

While strict work is queued or running the server holds a power assertion against idle sleep. Forced sleep still happens. Python's `time.monotonic` is `mach_absolute_time` and does not advance while asleep, so compare it against a clock that does. On a detected wake the supervisor takes a new epoch, removes queued entries as `not_started` and requests abort for started work.

Keep one operation record per dispatch, with one writer per fact. The supervisor owns authorization, the budget ledger, the dispatch commit and observed delivery. The pool owns the lease, admission owns resource charges, the scheduler records execution and generation, the executor proves device completion and the runtime registry alone authorizes retirement. The trusted checker owns the verdict. Join their events by incarnation, epoch and operation ID; do not infer one fact from another. If attribution cannot be recovered after a restart, block the affected windows or all dispatch until operator reconciliation.

Keep one production scheduler, one runtime registry, one authoritative budget ledger and one dispatch commit owner, the supervisor. The existing engine performs inference. No automatic retries. At M1, M5 and M7 justify each additional process, store or protocol by a distinct safety invariant or measured benefit. A test reference model is not a second production scheduler.

## Contract B: strict resident inference service

### Selection and immutable input

During qualification rank eligible configurations by safety, independent verification, accuracy and deadline compliance first. Among passing models prefer the least costly for the class using recovered capacity per occupied hour, then memory and energy. Bind the task profile to one physical model before a job opens. No live model competition or substitution.

Register `POST /worker/v1/ask` on a separate application bound only to the private listener. The ordinary application and listener never contain the route, the debug body-logging middleware (`omlx/server.py:1323–1390`) is never installed on the strict application, and old servers reject the unknown route.

On the pool event loop, check eligibility and increment the lease without an intervening await. Reuse the atomic portion of `omlx/engine_pool.py:2841–2878`, **not** its ability to fill in a missing runtime signature or fall through to `get_engine`. Require an exact physical local LLM ID, known matching construction signature, healthy started instance and qualified scheduler, tokenizer and parser. Reject pending unload, failure, initialization, lazy start, distributed or external execution, and engines unable to enforce this policy. No aliases, defaults, profile switches, fallback, draft attachment, load, start or admission eviction.

Pin the instance and settings generation while preparing one plain user message with explicit `tool_choice: none`. Omitting tools alone permits exposed MCP tools (`omlx/server.py:5086–5111`). No tools, MCP, file preprocessing, custom stops or second lookup. Freeze template, tokenizer, parser, sampling, reasoning policy and context settings. The operator pins the reasoning policy per profile; a caller cannot change it.

Caller text is data. Encode it with special-token parsing disabled so that a literal control-token string in a log excerpt becomes ordinary text tokens. A profile whose tokenizer cannot do this is ineligible. Count the exact rendered token IDs including template tokens and submit those same IDs. If the snapshot cannot be honored at execution, refuse before starting. An operator unload must drain or cancel protected work, never substitute another engine.

### Atomic admission

Let `P` be the rendered prompt length, `N` the requested completion ceiling including reasoning, and `C` the effective context. Require `P + N <= C`. When `P >= C` report `safeMaxTokens: 0`. For the qualified variant derive a conservative incremental charge `R(P,N)` from:

- KV storage for `P + N` positions, rounded up to allocator blocks using the actual per-layer layout, precision, metadata and alignment; assume no reusable prefix;
- peak prefill and decode workspace for the permitted batch shape, plus request buffers and any per-row state not already charged.

At one serialized admission point check and charge the strict slot, the long-job allowance for `N > 8192`, and `base + outstanding + R(P,N) + headroom <= limit`. `base` is the current measured use by weights, ordinary rows and the rest of the process. `outstanding` is every admitted strict charge not yet retired, including quarantined work, counted once. `limit` is the lesser of the operator ceiling and the current process and Metal limits. A free-memory sample is not a reservation; the charge is.

Use host observations for **admission**, not forced preemption, in this priority order: system safety, interactive humans, active primary agents, local delegation, then evaluation. Account for current reservations, ordinary arrival patterns, expected duration, thermal and memory pressure, GPU headroom and measured interference. Unknown fit means refusal. Never unload, resize, delay or interrupt ordinary work to admit a strict row. Mixed batching needs independent qualification. Do not add a host-wide governor.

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
| Generated tokens including reasoning | 2,048 general control; profile selected on development data | 32,768 |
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

Delegated work uses an explicit operator-selected pair instead of inheriting the general default. These are experimental starting points, not measured limits or permission to route new classes:

| Task profile | Generated tokens including reasoning | End-to-end seconds | Independent check |
| --- | ---: | ---: | --- |
| CI failure classification | 256 | 30 | Runner facts and cited failure |
| Evidence extraction | 512 | 45 | Supplied source references |
| Structured log triage | 1,024 | 90 | Failed test and evidence |
| Complex diagnosis | 2,048 | 120 | Independent diagnosis checker |
| Technical explanation | 4,096 | 300 | Predeclared rubric and reviewer |
| Extended reasoning | 8,192 | 900 | Task-specific oracle |

Start only with classification. Compare the first four budget pairs on the same cases, not different classes, against the 2,048/120 control. Measure completion lengths, truncation and end-to-end tails including verification. Hold the parent deadline fixed; an inner cutoff can only shorten it. Select the smallest pair passing the class quality, useful-yield, false-acceptance and latency gates. Freeze before held-out testing. No qualifying pair means no routing. Never infer a longer deadline or clamp an authorized request.

Start with a fixed qualified budget. Separately compare deterministic bands based on approved input tokens: up to 1,024 → 256 generated; through 4,096 → 512; through 16,384 → 1,024; above → 2,048. These are experiments, not overrides. Adopt only for measured yield or efficiency improvement without regression. Freeze the band before authorization using the pinned input accounting policy, then independently check exact rendered context. Never silently clamp, extend or continue.

### Deadline and stdout

The client starts a local timer at process start, subtracts its own elapsed startup and stdin time, and sends the remainder as `timeout_ms`. The supervisor starts its cutoff when the frame arrives and caps it by the job and operator limits. The server starts its own cutoff from `X-Worker-Timeout-Ms`, set slightly inside the supervisor's so that the server normally reports its own timeout with evidence. Never reset on activity. No process compares another process's clock.

Cover stdin, connect, queueing, admission, headers, body, validation, encoding, output and process exit. Buffer a bounded result and serialize once. Respect backpressure. On a broken or stalled pipe stop writing, never append a second envelope, and exit nonzero if possible. At the supervisor cutoff it closes the caller connection and requests cancellation; cleanup is separately bounded. A caller accepts success only after parsing one entire valid result and observing exit 0 **by the deadline**. A complete but late result, fragment, absent output or kill is not success and never authorizes replay. Delivery failure does not undo inference.

For delegation the parent starts its clock before preparation. Carry the earliest cutoff from the parent, task profile, job and supervisor as remaining time, converted to a local monotonic cutoff at each boundary; staging and dispatch do not restart it. Reserve measured time for independent checking and final delivery before dispatch:

```text
D_final  = min(parent cutoff, task cutoff, job cutoff, supervisor cutoff)
D_check  = D_final - delivery reserve
D_infer  = D_check - verification reserve
```

Inference must end with a validated terminal reply by `D_infer`, and for `ask` the client must have parsed the result and exited by then. The checker must finish by `D_check`, and the originating parent must receive the checked result by `D_final`. The supervisor caps `X-Worker-Timeout-Ms` at `D_infer`. Before queueing and again at the dispatch commit, check that the qualified tail of the remaining stages fits; never charge elapsed stages twice. Use separately approved calibration cases until measurements exist. Do not borrow from downstream reserves. Late results are failures, not permission to retry; cancellation and retirement remain independent of caller wait.

### AXI result for `ask`

There is one encoder: the client renders the supervisor's typed reply as an AXI v1 result. The supervisor does not read the client's output. The AXI v1 result schema is an unwritten prerequisite: until an approved, immutable revision is pinned, the shape below is provisional and no result claims AXI conformance. Never use v0 execution authorization. Exceptions: this profile permits the single local operation and treats the answer as indivisible data, not detail subject to a 1,000-code-point preview. Default TOON and requested JSON must decode to the same result. Use string `schemaVersion: "1.0"`, `command: ask`, `context.scope` identifying the local worker operation and `context.source` of `local` before sending or `live` after. Include profile version, safe phase, monotonic elapsed milliseconds through validation and, when relevant, sanitized cause and safe budget. No raw paths, credentials or input. Empty `evidence` and `nextSteps` arrays require `noNextStepsReason`.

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

### Value before implementation

At M0 Task 1A, before any runtime work, freeze the population, independent oracle and frontier capacity measure: metered quota where attributable, otherwise total frontier tokens as a labeled proxy. Compare five arms on the same frozen items: A (existing parent, no local inference), B (the same rules and preparation as E, then bounded local delegation on eligible residuals, verification and authorized review or rework), C (strict local alone), D (frozen rules only, no model or parent, abstentions scored) and E (B's rules and preparation, then the same parent on residual items, never local inference). E isolates the value of inference. Match permissions, parent revision, deadlines and review policy; never prime one arm with another's findings. The [WP1 value screen](../plans/2026-12-21-omlx-axi-wp1-value-screen.md) executes this offline from real runner outcomes. Verified local work cannot exceed the share of arrivals the frozen rules leave unresolved.

Bound the opportunity offline; apply the [workflow gates](#6-workflow-acceptance-per-task-class) to the optimistic case before building. Prefer sufficient cheaper rules. Include implementation quota, engineering hours, qualification expense, ongoing operation and maintenance. Financial break-even months equal implementation cost divided by monthly gross benefit less monthly ongoing cost, only for priced inputs and a positive net benefit. Otherwise report no financial break-even or unavailable evidence. Assess quota recovery and personal research value separately.

Use synthetic safety fixtures, pinned public cases, approved redacted incidents and authorized shadow work in that order. Never export private cases for benchmarking. Limit claims to comparable populations. Before any live trial fund a separate, finite evaluation allowance for frontier tokens and billed spend, local generated tokens, slot-hours, energy where metered, human hours, failed trials and calendar expiry. Stop at any limit without borrowing deployment funds or extending the sample to pass. Insufficient evidence is inconclusive.

### Shadow evaluation

After offline and launch-channel checks, a separately authorized engineering trial (M6.5 Task 15C) may run a fixed, disjoint set of approved items in shadow. The parent completes its ordinary workflow without seeing or waiting for local findings. Only the independent evaluator compares results. Spend a separate finite evaluation budget, never mirror live submissions automatically, and never reuse a spent dispatch record or turn shadow output into an accepted answer. Charge shadow work as evaluation expense, not savings. Shadow evidence permits a decision about a controlled comparison, not operational reliance or a new deployment tier.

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

Use a test-only reference state machine to generate reproducible event orderings from job claim through settlement. Compare observed effects after every event, including crashes, delayed acknowledgments and repeated notifications. Require at most one start, debit and settlement per reservation, no early release, no promotion of unknown execution to a safe refusal, no unverified acceptance, no persistent strict payload and no revival of expired authority or suspended profiles. Verification requires a delivered result. Retirement can precede or follow either event.

### 2. Launch channel, queue and custody

Use disposable local services with synthetic inputs. Demonstrate actual kernel behavior, not configuration inspection.

- Create or verify the dedicated service account first. Run the synthetic supervisor and peer under it, prove the caller UID differs from the service UID, and prove a caller can neither connect to the private listener or control socket nor read the journal. Record the privilege provisioning needed. Missing administrator rights stop this gate for operator action; they never yield a weaker claim.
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

**Independence unit.** Split by root incident or related task family before generating variants. Keep excerpts, rewrites, duplicates and any repeated runs together. Use one prespecified representative per independent group for primary task counts, Wilson intervals and exact harm bounds. Extra variants are diagnostic, not additional independent trials. Resample whole matched groups or independent traffic blocks. The 149-task minimums in gates 4 and 5 mean 149 independent groups even with zero harms; size each verifier denominator separately.

**No harm relative to direct use.** Compare the full path against the same adapter calling the same strict route in process. Use one greedy paired run per task per arm on fresh, independently sampled tasks. Count tasks where the direct arm passes its oracle and the full path fails. Require the one-sided 95% exact binomial upper bound on that harm probability to be below 2%. With zero harms this takes at least 149 independent tasks (`1 - 0.05^(1/n) < 0.02`); plan larger samples if harms are expected, before collecting data. Do not add cases until a result passes. Insufficient evidence is inconclusive, not equivalence.

| Design | Runs per comparison | GPU time at 60 s per run | GPU time at 300 s per run |
| --- | ---: | ---: | ---: |
| Three sampled repeats per arm, all must pass | 894 | 14.9 h | 74.5 h |
| One greedy run per arm | 298 | 5.0 h | 24.8 h |

The all-three-repeats rule also gated the service on the model: a 95% Wilson lower bound of 95% needs 147 of 149 tasks to pass every repeat. It is replaced. Greedy decoding removes sampling variance from a comparison whose question is about the path.

**Latency.** Pre-register numerical p95 ceilings and maximum paired slowdowns for short calls with and without long traffic, plus ordinary clients versus fork main. On fresh data require the observed p95 within each ceiling and the one-sided 95% upper confidence bound for each p95 increase within its margin. Resample paired tasks or independent traffic blocks for shared batches. Missing thresholds or inadequate independent samples block qualification. Measure client start, channel transfer, queue wait, rendering, prefill, decode, encoding and retirement lag separately. Enable a second strict row only on measured throughput benefit without safety, yield or interference regression.

**Quality is reported, not gated, for the service.** Freeze revisions, task population, oracles, exclusions, sample size, Mac, variant, sampling, cache state, background load, deadlines and budgets before confirmation. Separate answer-required and expected-refusal strata. Useful yield is correct, complete, on-time answers divided by all answer-required arrivals; a refusal in that population is a failure regardless of latency. Report counts, p50/p95, yields, refusals, timeouts, incomplete and unknown outcomes with two-sided 95% Wilson intervals over independent tasks. Pilot on 30 development and at least 10 independent held-out tasks; ten perfect independent tasks have a Wilson lower bound of about 72%, so a pilot is never a reliability claim. Safety failures always block release.

### 6. Workflow acceptance per task class

Compare the five arms defined in [Value before implementation](#value-before-implementation) on the same frozen items. Score every assigned parent arrival, including ineligible cases, refusals, unknowns, late results, wrong answers, verification, parent redo and human review. A verified resolution completes the assigned work correctly on time without redo. A verified contribution is an independently checked intermediate result that measurably reduces remaining work against matched E under the frozen attribution rule. An extraction can resolve a subtask but only contribute to the larger workflow. At parent level count the union once per arrival, giving resolution precedence. No credit for rules alone, unverified, unused or late findings. Report subtask counts separately; contributions cannot rescue a failed workflow in the correctness metric.

The checker cannot be its own oracle. Audit against withheld truth or blinded adjudication, including wrong diagnoses citing real but irrelevant IDs. False acceptance is incorrect accepted findings divided by all accepted findings. Missing labels or zero acceptances cannot qualify a class.

Qualify the checker independently of model quality. Cross the withheld verdict (correct/incorrect) with acceptance (accepted/rejected). The proposed initial targets below must be frozen before sampling. Report counts and confidence bounds; an empty denominator is unavailable, not a perfect score.

| Verifier measure | Denominator | Proposed gate |
| --- | --- | --- |
| Accepted-answer precision | All accepted findings | At least 99% correct |
| Incorrect-answer escape rate | All incorrect proposals | At most 1% accepted |
| Correct-answer acceptance rate | All correct proposals | At least 95% accepted |
| Evidence validity | All accepted citations | 100% valid |
| Verification coverage | All accepted findings | 100% independently checked |
| Unsupported acceptance | All accepted findings | Zero without sufficient authorized proof |

Use a representative stream for precision and a separate challenge set for rare wrong proposals. Do not pool deliberately enriched errors into the deployment mix. Require one-sided 95% bounds on the appropriate side of the first three thresholds for T2. The last three are hard checks; any observed violation blocks qualification.

Use a scorecard, not a weighted average. Measure incremental frontier recovery, verified useful work per occupied hour and parent completion time together. Before trials freeze numerical limits for startup, verification, parent latency, retirement, quarantine and ordinary-client interference. Require no safety violations and no increase in human intervention or parent rework rates against A or E. A faster refusal cannot compensate for lost answers. If rules alone win, use them.

Require at least **20% total recovery** (`1 - B/A`), **10% incremental recovery** (`1 - B/E`) and **25% verified local work** (distinct credited parent arrivals divided by **all answer-required arrivals**, not just eligible ones). Report `1 - E/A` separately; percentages are not additive. Include routing, staging, approvals, checks, escalations and failures. Apply quality and harm gates against both baselines. Require observed thresholds for T1-P and fresh one-sided 95% lower bounds for all three in T2. Zero or unmeasured baselines cannot substantiate savings. A pilot is not confirmation.

For T2, resample matched independent groups with all arms together for the two recovery ratios. For verified work, use an exact binomial lower bound on one prespecified representative run per independent answer-required group. Report each operating profile's evidence independently: pass, fail or inconclusive. None is permission to execute.

Report frontier input, cached input and output separately, including reasoning only once in the provider's billing categories. Distinguish measured quota recovered, actual charges avoided and token counts. Report verified resolutions, incremental savings and net economic value per occupied strict slot-hour, energy per correct completion, review minutes and impact on other workloads. Include quarantine time; do not equate a reserved slot with measured GPU activity. Without defensible pricing, report capacity, not money. Missing energy, review pricing or billing evidence blocks a total-cost claim.

**Encoding efficiency is optional.** Compare TOON against JSON by encoding the same approved results in memory with the same consuming tokenizer. For a workflow claim, predeclare at least 20 verbose paired tasks, include all task tokens and interventions, and require at least 25% median reduction without quality loss. Otherwise report interoperability and leave efficiency unqualified.

### 7. Productivity accounting

Use `worker-productivity/v1` for local, payload-free window summaries. Key by opaque Mac alias, window bounds, task class, difficulty band, policy, verifier and qualified profile revisions. Include assigned and eligible counts, deterministic resolutions, checked model resolutions without redo, rework, unknowns, occupied slot-seconds including quarantine, reload downtime, frontier tokens, intervention minutes and cost availability. Include failures in time and spend. Report unresolved exposure separately and mark incomplete windows provisional.

Productive rate is checked model resolutions without redo divided by occupied strict slot-hours. Report deterministic wins separately. Aggregate compatible, disjoint windows by summing counts and durations before dividing, never by averaging rates. Missing measurements or zero denominators give `unavailable`. No raw cases, answers, user IDs or operation keys in summaries. Comparing approved summaries from different Macs offline does not authorize remote execution, shared queues or cross-host routing.

## Adoption and rollback

Require independent review, all applicable deterministic checks, no unresolved high or critical defects and explicit operator approval. Publish the exact qualified configuration. A pilot never confers standing access.

| Tier | Permitted use | Authority |
| --- | --- | --- |
| T0 — offline | Synthetic fixtures and approved offline scoring, including the M0 Task 1A value screen; no live inference | No jobs or dispatch |
| T1 — supervised evaluation | One Mac, one named parent, one class, one strict row; operator approves each item in an expiring window and every result is checked | Expiring operator job after safety, hardware, OMP, pilot and rollback gates |
| T1-P — controlled personal | One named operator, parent, Mac, class and strict row on a host with the dedicated service account. A revocable policy permits one trusted same-host runner to stage eligible, redacted items for that parent without per-item operator action. No general `ask`, second row or additional callers. Every accepted result independently verified | Explicit expiring class policy after T1 gates and observed pilot thresholds for service, workflow and verifier; no general reliability claim |
| T2 — general production | Only confirmed classes and exact qualified configurations; each expansion in callers, concurrency or shared traffic separately qualified; still same-host only | Explicit expiring operator policy after fresh statistical confirmation per configuration and class |

T0 and T1 are evaluation stages. [T1-P and T2 are separate operating profiles](../../adr/0003-separate-personal-and-production-qualification.md), not automatic promotions. Trials confer no deployment rights. Both profiles require independent review, all safety, launch-channel, hardware, OMP, rollback and pilot gates, and no unresolved high or critical defects. T1-P uses observed pilot results without claiming production confidence. Pin trusted sources, principal, classes, checker, disclosure limits, retention, budgets, expiry, kill switch and rollback. No agent replenishment or automatic escalation.

Only the operator installs or renews a policy. Bind the trusted input source, redactor and checker revisions, principal, permitted action, profile, cumulative limits, review window and hard expiry. The supervisor may create finite jobs within that authorization, never replenish the parent window. Preserve existing parent tool approvals. Recheck policy before staging and dispatch. Expiry, revocation or revision drift fences new work, cancels outstanding items and requires fresh authorization; no restart resets debt, lifts suspension or renews a policy. Safety breaches suspend the affected profile immediately. Missing evidence or a missed review threshold disables new assignments for the affected class. Keep unsent work with its parent; never reroute submitted work.

On failure stop accepting requests, revoke jobs, empty the queue as `not_started`, disable new strict admissions, drain or quarantine outstanding work and unregister the strict listener before rolling back either process. Never downgrade callers to ordinary chat. Leave operator and ordinary inference surfaces independent.

### Controlled personal policy

Candidate limits for evaluation, not live permissions. Apply job, principal, host and profile limits together. A fresh policy cannot reset hourly or daily exposure, unresolved debt or suspensions.

| Principal limit | Per hour | Per day |
| --- | ---: | ---: |
| Validated invocations | 12 | 60 |
| Generated tokens including reasoning | 24,576 | 122,880 |
| Reserved execution seconds | 1,440 | 7,200 |

Maximum policy lifetime 8 hours, one active operation through retirement, no automatic renewals. One unknown outcome freezes the caller. Quarantine capacity on missing retirement proof. Suspend the affected profile immediately on a safety breach, memory undercharge or lost custody. Pause the job for independent evaluation after two consecutive verification failures or repeated deadline misses. Stop new admissions on exhausted economic budgets and additional disclosure on exhausted evidence allowances. Suspend persistent interference. No automatic restarts, provider switching or effects on unrelated jobs.

### Qualification and retention

A task contract defines work; an operator-controlled qualification manifest records eligibility; a spent dispatch record permits one execution now. The manifest identifies the exact hardware, packaged artifacts, upstream and fork revisions, MLX libraries, affected interfaces, model, task and verifier versions, limits, permitted topology, test evidence, review date and expiry. It contains neither payloads nor authority. `omlx-operator explain-admission` reports advisory readiness and the first failed condition without opening a job, creating a reservation, loading or dispatching, for example `{"eligible":false,"reason":"MODEL_NOT_RESIDENT","execution":"not_started","reservationCreated":false,"dispatched":false}`. Always repeat real admission.

Keep the last qualified installation separate while testing replacements. No automatic upgrades. Requalify runtime and quality for weight or quantization changes, safety and hardware for MLX changes, replay and retirement for scheduler changes, answers and verifier for parser changes, the launch channel for service-account, socket-permission or launchd changes, and affected hardware and launch-channel checks for OS changes. Reassess task changes and population drift for quality and economics. Validate reduced limits and requalify affected resources before increasing limits. Invalidate affected eligibility immediately; an operator promotes only a passing replacement.

Separate the durable accounting ledger from optional performance history. Retain only coarse, payload-free class/profile aggregates for a rolling 30 days. Suppress small groups, raw identifiers, source references, prompts, hashes and generated text. Allow operator deletion without clearing debts or suspensions. Review every 30 days. At 90 days require explicit requalification and a continue/limit/stop decision based on the scorecard, maintenance costs and available evidence. Use privacy-safe review decisions, not archived raw observations, across windows. Missing evidence never renews authority. Qualification renewal never authorizes execution.

The smallest useful deployment is one existing Mac, one qualified resident model, one authenticated OMP parent and one strict row for read-only CI classification. Require runner evidence, independent evaluation and incremental value over E. Expand by separately verified task class first: source-backed extraction, diagnostic clustering, test summaries, supplied repository facts, then review candidates subject to independent technical review. Additional parents and model profiles each need separate qualification. None of these candidates authorizes repository changes, shell access, remote delegation or automatic model switching.
