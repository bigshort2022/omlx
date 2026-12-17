# omlx-axi: one complete answer from a resident local model

Design for `bigshort2022/omlx`, based on `2dc5fa69e833e30fa5b1dc8a49c5aa3d471f149f`. Reference contracts: `axi-toolkit` at `38e4406`, `docs/contracts/{wire-v1.md,result.schema.json}` and `SPEC-quality-evals.md`. These are design inputs, not proof of compatibility or measured performance.

## Decision

Give a sandboxed worker on the same Mac a standalone `omlx-axi ask` command. It reads one prompt, attempts at most one inference, and emits one complete visible answer or a machine-readable error. The worker cannot start, load, change or administer a model. An operator starts the services and preloads the model. Ordinary oMLX clients keep their existing behavior.

Use a small, separately packaged Node 24 / strict TypeScript ESM client in `apps/omlx-axi/` in the fork. Keep argument parsing, the reusable single-request adapter and the AXI emitter separate. The server does not depend on Node. Use the toolkit as a contract and offline evaluation reference; do not add network execution to its offline runtime. Do not extend `mlx-lm-axi`, which owns model fitting and supervised MLX-C runtimes, or put a privileged operator CLI inside the worker sandbox.

The in-process adapter is the latency baseline. It avoids startup but cannot serve arbitrary shell callers alone. A Python command in the server package shares a language but couples worker distribution to the service environment. The standalone entry point buys a uniform shell contract, not an assumed speedup. No daemon, client queue, bulk scheduler, remote access, stream display, tools, persistent transcript, model fitting or service management.

## Why a client alone is insufficient

At the base revision, `omlx/gateway.py:142–160` checks that *some* model is loaded. If A disappears while B remains, a request for A still passes that check. `omlx/server.py:1548–1602,5201–5210` resolves profiles and aliases, can fall back, and uses acquisition that may load or switch variants. Neither a prior status snapshot nor the echoed model name proves which engine served a request.

Use a distinct `POST /worker/v1/ask` at **both** hops. Older peers must reject the unknown route, never interpret a missing flag as permission to use general chat. Add no fallback to `/v1/chat/completions`, `/v1/messages` or the upstream server. Unsupported pairs fail closed. Share the existing generation path *after* model selection, not its load-capable selection policy.

## Boundary and request flow

1. **Trusted launcher.** An operator-controlled supervisor retains exclusive custody of both numeric loopback listeners for the job, including through child failure, and verifies the service bindings before handing out access. No check-then-reconnect port discovery. Stop issuing access if custody is lost; stop workers before releasing sockets. The sandbox denies direct upstream connections, other destinations, access to settings, operator keys, token maps and sibling jobs. Owner-only files alone cannot isolate unrestricted processes under the same user. If isolation or listener custody cannot be established, refuse launch.
2. **Worker.** The launcher passes only this job's random, expiring bearer capability via an inherited read-only descriptor (fd 3); read once and close. Never use argv, environment variables or repository configuration for credentials. Bind the capability to the strict operation, permitted physical model and operator budget. Use `127.0.0.1:18080` only. Disable proxy inheritance, redirects, implicit retries and compressed responses on both strict hops. No token or prompt in diagnostics.
3. **Gateway.** Authenticate before parsing the body. Strict and legacy credentials are disjoint, including uniqueness checks; reject cross-use before forwarding. No worker access to raw status, health, legacy inference or admin. Check expiry and revocation on every call, revoke on job teardown and do not restore old jobs on restart. The gateway replaces the worker credential with its own protected upstream credential. Require authenticated upstream service, no keyless loopback exception. Only the gateway performs fresh health/status checks under bounded admission. A positive result is not a lease.
4. **Server.** Authenticate the dedicated route and enforce the same narrow request schema. Require exact physical local LLM identity and a compatible, already running, healthy variant. Reuse the non-awaiting loaded-engine check and lease increment in `omlx/engine_pool.py:2841–2878`; fail before the load-capable `get_engine` path. Do not treat missing variant evidence as proof of compatibility. Reject unloading, failed, initializing, incompatible, lazy-start, distributed, external or internally retrying engines. Never default, alias, remap, switch profiles, attach a draft or load on a miss. Operator unload must drain or cancel protected work, never silently replace it.
5. **Generation.** Use the leased engine and its tokenizer, one plain user message, non-streaming chat semantics, explicit `tool_choice: none`, no MCP, file processing, custom stops or tool calls. Omitting tools alone does not disable exposed tools (`omlx/server.py:5086–5111`). Share prompt preparation and generation without another model lookup. Identify the actual leased engine in the result. Disabled trace/body logging and sanitized errors are required throughout. Do not persist worker prompts or answers as AXI evidence; disable persistent prompt-cache writes for this profile. Do not claim absence of transient memory use or cache pressure.
6. **Return.** Buffer one bounded terminal result, not a stream of partial answers. The gateway validates the upstream terminal payload and passes only allowed fields. The CLI validates the complete strict response before serializing once. Treat generated text as data, never instructions or executable next steps.

## Request and resource policy

`omlx-axi ask --model ID [--max-tokens N] [--timeout-ms N] [--format toon|json]` reads nonblank, strict UTF-8 from stdin. `--help` and `--version` work without credentials or network. Reject unknown or repeated options, noninteger budgets, invalid UTF-8 and oversized input before dispatch. The JSON body contains only `model`, `text` and `max_tokens`; the client resolves the default. No arbitrary URL, headers, flags for raw JSON, or automatic preflight.

| Strict operation | Default | Hard ceiling |
| --- | ---: | ---: |
| Generated tokens, including reasoning | 8,192 | 32,768 |
| Total deadline | 900,000 ms | 7,200,000 ms |
| Serialized request body per hop | 1 MiB | 1,048,576 bytes |
| Response body per hop | 4 MiB | 4,194,304 bytes |
| Final encoded AXI result including framing | 4 MiB | 4,194,304 bytes |
| Shared gateway inference slots | 2 | At most 2 available to strict workers |
| Requests budgeting more than 8,192 tokens | 1 | 1 within shared slots |

Token and millisecond budgets start at 1. The operator can tighten limits, never raise the hard ceilings. Legacy body/reply defaults of 262,144 bytes and 2,048 tokens do not constrain the new route and are not raised. Apply byte limits to the actual serialized bytes, not character counts or token estimates. Count all received bytes, even chunked data and whitespace. Bound concurrent body reads and reject excess before buffering; reserve shared inference capacity and the long-job allowance atomically before readiness checks, not after dispatch. No unbounded waiting queue. Return a typed busy refusal when full. One long-job slot limits contention; it does not reserve capacity against ordinary callers or guarantee fairness. The server must independently enforce the strict running-job limits through retirement, even after a gateway slot is released.

After acquiring the lease, count the exact templated prompt, including special tokens. The admissible reply is the minimum of the route ceiling, job policy, remaining effective context and verified resource allowance. Reject unknown or insufficient capacity before generation, reporting the safe maximum when known. Never trim the prompt, silently lower the requested or default budget, or evict another model to admit a request. Keep existing runtime memory protections. A long budget is not a reservation of visible text or a promise to finish within the deadline. Even 8,192 tokens may be too many for a small context. At an illustrative 10 generated tokens/s, 32,768 tokens take about 55 minutes before prompt processing; request a longer deadline explicitly when needed.

## Completion, deadlines and cancellation

The strict upstream success contract retains chat's one index-zero assistant choice, actual leased model ID, visible text, finish reason and usage. Require complete HTTP 200 framing and exactly one well-formed UTF-8 JSON object, unique keys, no error, matching identity, explicit `stop`, nonblank string content, no calls and consistent nonnegative integer usage within budget. No synthesized success. The gateway projects only `model` (leased ID), `answer`, `finishReason` and `usage` (`promptTokens`, `completionTokens`, `totalTokens`, with total equal to their sum). The adapter validates this projection and returns it as AXI `data`. Never substitute private reasoning. The worker receives no tool arguments or raw server errors. Preserve returned visible text exactly. A normal stop proves protocol completion, not factual accuracy.

`length`, unknown stop, reasoning-only output, duplicate fields, malformed usage, wrong identity and byte overflow are not successful answers. A 200 alone is insufficient: general chat can send whitespace then an error (`omlx/server.py:3333–3378`). Reject ambiguous framing and late errors. Never emit a prefix, join a second generation, issue `--full` to regenerate or save a retrieval artifact.

Start a monotonic deadline before stdin. Pass a decreasing remaining-time budget in `X-Worker-Timeout-Ms` (one positive decimal integer), capped at each hop by local policy; each hop enforces its own absolute deadline and subtracts time spent before forwarding. Do not reset timers on activity. Bound input, connect, admission, headers, body, validation and emission. Monitor downstream cancellation throughout, including before headers. Suppress dispatch if cancellation already won. No automatic retries, redirects, alternative routes or continuation, even on 429 or 503.

Transport and generation have distinct lifetimes. Close upstream resources with bounded cleanup and return each transport slot exactly once, even on close failure. The server owns the task and lease before any response write. Cancel only the affected request, request scheduler abort and confirm retirement before releasing engine protection. If retirement cannot be confirmed, quarantine the affected capacity, including its long-job allowance, and refuse further strict work against it until retirement or operator recovery. A disconnected socket does not prove GPU work stopped (`omlx/engine_core.py:921–949`). The CLI never waits indefinitely for this cleanup. At-most-one dispatch is not exactly-once execution.

## AXI worker profile

Reuse the toolkit v1 result schema, not its v0 execution authorization. Explicit exceptions: this profile allows the single local operation and treats an answer as indivisible data, not long detail subject to a 1,000-code-point preview. TOON by default and JSON on request must decode to the same result. Use `schemaVersion: 1.0` as a string, `command: ask`, `context.scope` identifying the local worker operation and `context.source` of `local` before network use or `live` after dispatch. Include the worker profile version, safe phase, monotonic elapsed milliseconds through validation and, when relevant, sanitized cause and safe budget in context. No raw paths, tokens or input. Use empty `evidence` and `nextSteps` arrays with `noNextStepsReason` explaining why no automatic follow-up is appropriate.

| Outcome | Result and process exit |
| --- | --- |
| Valid terminal answer | `ok`, answer data, null error, 0 |
| Invalid syntax, missing input or invalid local budget | `error`, `USAGE` or `INVALID_INPUT`, 2 |
| Proven pre-dispatch timeout or cancellation | `error`, `TIMEOUT` or `CANCELLED`, 1 |
| Auth, incompatible route, nonresident engine, capacity or context refusal | `error`, `AUTH_REQUIRED`, `FORBIDDEN`, `UNSUPPORTED_CAPABILITY`, `MODEL_NOT_RESIDENT`, `RATE_LIMITED` or `BUDGET_EXCEEDED`, 1 |
| Known terminal failure or proven incomplete answer | `error`, `PROVIDER_ERROR`, `INCOMPLETE_ANSWER` or `OUTPUT_LIMIT`, 1 |
| Possible dispatch without trustworthy terminal evidence, including an ambiguous 502, disconnect, timeout or truncated transport | `error`, `OUTCOME_UNKNOWN`, 1 |

Every error has null data and a closed `code`, safe `message`, `retryable` object. Set `retryable` false for unknown outcomes and after generation; only a proven transient pre-generation refusal can indicate safe retry by the caller. Distinguish a valid answer too large to encode from a receive overflow before completion, which leaves the outcome unknown. No success until the caller parses one entire result and observes exit 0. A fatal kill or broken output pipe can prevent delivery; absence or a fragment is not success and must not trigger replay.

## Evidence and release gates

Seven independent algorithm, networking and reuse reviews converged after cross-examination on the dedicated route, a single bounded attempt and server-owned lease. The strongest counterexample to client-only protection was eviction between readiness and dispatch. The strongest objection to a standalone process is startup cost. These are static findings and testable hypotheses, not measured wins.

**Offline first.** Use deterministic synthetic fixtures and controlled interleavings, no real models, credentials or outside network. Check actual responses, effects, slot counts, retirement and lease balance. Preserve ordinary route behavior and test new/old combinations in both directions. Include:

- Cross-scope, revoked and expired tokens, wrong listener, direct upstream and file denial, proxy/redirect attempts and redaction on success, denial and failure. Verify isolation separately in a disposable supervised local environment before any real workload.
- A evicted with B resident and fallback enabled; variant mismatch, pending unload, failed engine, unsupported engine, cancellation just after lease. Require zero load/start, fallback, draft attachment, generation or admission eviction on refusal.
- Token values 0, 1, 8,192, 8,193, 32,768 and 32,769; exact remaining context and one over; reduced policy; unknown fit. Exact and one-over byte limits for each representation, escaped Unicode, a 1,001-code-point answer, embedded quotes, newlines and `status: error` as inert text. Round-trip both formats.
- Late 200 errors, duplicate finish fields, length stop, wrong model, malformed usage, truncated framing, stalled headers, whitespace drips, early disconnect, failed close and delayed scheduler retirement. Assert one terminal result where deliverable, no partial success or second POST, bounded wait and no premature release.
- One long and one short call, two long calls, third arrival, legacy overlap and abandoned long work. No capacity leak, limit overrun or hidden retry.

**Paired evaluation.** Freeze revisions, task oracles, Mac, resident model and variant, sampling, cache state, background load, deadlines and input/output budgets before testing. Compare the CLI with the same adapter in process over the same strict route, not a less safe baseline. Randomize paired order and reset comparable state. Separately compare normal-client behavior against fork main on the same machine. Live model trials require separate permission; do not infer a speedup from static inspection.

Time externally from caller arrival through parsed result and process exit, including startup and failures. Report count, p50/p95, completed answers per arrival within deadline, refusal, timeout, incomplete and unknown rates. Separate successes from all attempts. Stratify concurrency 1/2/3, short (2,048), default and maximum budgets; record actual generated tokens and cached prompt tokens. Compare short-call tails with and without long traffic. A larger requested budget is not evidence of a longer generated answer. Do not label keepalive bytes as first-token latency. Consider scheduling only if matched bursts improve deadline-complete yield without sacrificing short-call tails or safety.

Require all deterministic and safety assertions, no unresolved high/critical defect, 30 development and at least 10 independent held-out tasks, at least three repeats per arm, at least 95% macro success separately per split and no regression over two percentage points. Expected refusal counts only against its predeclared oracle. Missing repeats or independent review block qualification. Report exact counts, Wilson intervals for binary outcomes and paired case-level bootstrap intervals for deltas. For efficiency claims use at least 20 predeclared verbose pairs and full task token accounting; target 25% median reduction without quality loss or more intervention. Otherwise document the measured interoperability benefit or leave efficiency unqualified. Never shorten an answer to win a metric.

## Adoption and rollback

Before implementation, follow the fork's new-subsystem discussion rule. Qualify the server invariant before granting worker credentials. Enable the strict operation only for supervised jobs whose isolation was demonstrated. If a gate fails, stop issuing capabilities, revoke active access, drain or quarantine work, and disable strict routing before rolling back either peer. Never downgrade workers to ordinary chat. The existing operator and general inference surfaces remain independent.
