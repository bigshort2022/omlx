# omlx-axi Qwen4 Residency Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the operator a reproducible way to preload and retire one exact Qwen4 text checkpoint for isolated qualification without changing ordinary oMLX or giving the parent model-management rights.

**Architecture:** Use the existing discovery, native Qwen4 loader and admin API in a disposable, operator-only service. Its load state is evidence for a residency rehearsal, not an execution authorization; only the supervised server may lease a qualified instance. Strict work reaches that instance only through the supervisor's dispatch to the private listener, never through the admin API.

**Tech Stack:** Apple Silicon, macOS, Bash, Python 3.12, jq, curl, the fork's pinned MLX 0.32.5, mlx-lm and mlx-vlm, pytest.

---

**Status: selected on disk, not qualified. Runtime work waits for the WP1 value screen.** This is the model-specific procedure for [Tasks 1, 1A, 2B and 3](2026-12-18-omlx-axi.md), not another milestone. The [design](../specs/2026-12-16-omlx-axi-design.md#decision) controls. Tasks 1–3 are offline. Stop before Task 4 until the WP1 screen reports `candidate`, the model-free service-account and caller-channel probe passes and the operator explicitly authorizes this preload. No downloads, inference, ordinary service changes or auto-start registration in the offline phase.

## File map and ownership

- Read `tests/fixtures/worker/contracts/{triage,qualification}.json` and `tests/fixtures/worker/economics/screen.json`. Keep model `A` and `qualified:false` as negative controls. Never promote a synthetic record.
- Read `omlx/model_discovery.py:838,1844,2066`, `omlx/engine_pool.py:4525,4613,4983`, `omlx/engine/vlm.py:1249,2247,4264,4936` and `omlx/patches/mlx_vlm_qwen4_exp_compat/vendor/mlx_vlm/models/qwen4_exp/qwen4_exp.py:151–214`. Discovery chooses the loader; the running instance determines eligibility.
- Use `omlx/cli.py`, [admin API](../../admin-api.md#models) and `omlx/admin/routes.py:2567,2906,3003,3127` unchanged. The operator creates only `$BASE/settings.json` and `$BASE/admin.header` in a private temporary directory. oMLX owns its `model_settings.json`. No changes to `~/.omlx`, `omp-local`, the model tree or the shipped defaults.
- The evaluation owner supplies approved aggregate counters on stdin. Keep the real qualification matrix, authority, expiry and evidence outside the repository. This is an operator configuration change: no new server code, persistent scripts, test credentials or model files to commit. Commit any separately approved runtime work under its owning roadmap task, not as part of this rehearsal.

Use a clean Bash shell from the reviewed checkout with its development environment active. Run steps in order in the same shell. Stop on a failed expectation, including a skipped required test. After service startup use Task 5 for cleanup on every exit path.

### Task 1: Freeze the trust boundary and references

**Files:** [design](../specs/2026-12-16-omlx-axi-design.md), [roadmap Task 1](2026-12-18-omlx-axi.md#task-1-merge-v086-and-freeze-the-evidence-boundary-decision-b), `tests/fixtures/worker/contracts/qualification.json`.

- [ ] **Step 1: Confirm the recorded architecture.** The [three-process decision](../../adr/0004-three-process-strict-path.md) fixes a caller-side client, a supervisor under a dedicated service account that owns dispatch and budgets, server-owned execution and retirement, and a whole v0.8.6 merge. Record that reference and the reviewed integration SHA. A different topology needs a replacement contract, not a change to this procedure.
- [ ] **Step 2: Demonstrate why the old toolkit pin fails.** Run from the oMLX root with the sibling toolkit checkout available:

```bash
set -o pipefail
QFIX=tests/fixtures/worker/contracts/qualification.json
check_contracts() {
  python - "$QFIX" "$1" <<'PY'
import hashlib, json, re, subprocess, sys
from pathlib import Path

pins = json.loads(Path(sys.argv[1]).read_text())["revisions"]["untrackedDraftSha256"]
rev = sys.argv[2]
if not re.fullmatch('[0-9a-f]{40}', rev):
    sys.exit('HOLD: immutable revision required')
for name, digest in pins.items():
    data = subprocess.run(['git', '-C', '../axi-toolkit', 'show', f'{rev}:{name}'],
                          capture_output=True)
    if data.returncode or hashlib.sha256(data.stdout).hexdigest() != digest:
        sys.exit(f'HOLD: missing or changed {name}')
print('reference bytes match')
PY
}
check_contracts "$(jq -r .revisions.toolkitBase "$QFIX")"
```

Expected: nonzero, `HOLD: missing or changed docs/contracts/wire-v1.md`. The working directory's loose files cannot satisfy this check.

- [ ] **Step 3: Check the approved replacement.** Run `check_contracts "${APPROVED_AXI_SHA:?operator-supplied reviewed toolkit commit required}"`. Expect `reference bytes match`. If bytes differ, review the contract delta, update the affected vectors and digests together in the contract owner's change and rerun conformance first. Matching bytes alone do not prove approval, redistribution permission or interoperability.

### Task 2: Screen matched CI counters

**Files:** `tests/fixtures/worker/{manifest,oracles}.json`, `tests/fixtures/worker/economics/screen.json`, [roadmap Task 1A](2026-12-18-omlx-axi.md#task-1a-measure-the-opportunity-after-rules-decision-a).

- [ ] **Step 1: Replay the offline controls.** Run the [WP1](2026-12-21-omlx-axi-wp1-value-screen.md) rule replay and recovery checks:

```bash
python -m pytest -q tests/test_worker_replay.py tests/test_worker_recovery.py
```

Expected: pass. They pin 15 arrivals, zero wrong and six abstentions, and the screening controls in `economics/screen.json`, where only `exact-floors` misses no floor. None supplies real A or E.

- [ ] **Step 2: Freeze a representative window before seeing savings.** Use consecutive answer-required CI assignments from one approved, closed workload window. Record start/end, arrival count, parent build, rule and checker revisions, oracle, deadline and permissions. Join A, D and E by ephemeral root incident and assignment within operator custody. Reject missing pairs, duplicate assignments or different inputs, time limits or review policies. Retain failures, rework and ineligible arrivals; report expected refusals separately. Do not read agent transcripts or send inputs to obtain missing counts.
- [ ] **Step 3: Define the offline arithmetic.** Sum attributable quota units for A and E, or use total frontier tokens for both with cached input counted once. A is the existing parent, E the same preparation and rules as B with parent handling residuals. Label reconstructed E as estimated. `maxAvoidable` is the portion of E attributable to removable, permitted residual work, `minOverhead` the unavoidable extra routing, verification and redo in those same units. `maxCredited` counts independently checkable, deadline-feasible D abstentions at most once per assignment. Record D correct, wrong and abstained counts separately. Use this shell function only for the upper bound:

```bash
screen_ci() {
  python -c '
import json, sys
from pathlib import Path

limits = json.loads(Path("tests/fixtures/worker/economics/screen.json").read_text())["thresholdsPercent"]
keys = "A E maxAvoidable minOverhead answerRequired abstained maxCredited".split()
try:
    row = json.load(sys.stdin)
except ValueError:
    sys.exit("HOLD: invalid aggregate")
if type(row) is not dict or set(row) != set(keys) or any(type(x) is not int or x < 0 for x in row.values()):
    sys.exit("HOLD: missing or invalid counters")
a, e, avoid, overhead, n, residual, credit = (row[k] for k in keys)
if not a or not e or not n or avoid > e or not credit <= residual <= n:
    sys.exit("HOLD: inconsistent or empty baseline")
b = e - avoid + overhead
ratios = {"total": (a-b, a), "incremental": (e-b, e), "verifiedWork": (credit, n)}
miss = [k for k, (num, den) in ratios.items() if 100*num < limits[k]*den]
print("optimistic B:", b, "misses:", miss)
sys.exit(bool(miss))'
}
```

- [ ] **Step 4: Test the reject and boundary cases before using real data.** Run each command independently:

```bash
screen_ci <<< '{}'
screen_ci <<< '{"A":100000,"E":70000,"maxAvoidable":4000,"minOverhead":2000,"answerRequired":15,"abstained":6,"maxCredited":6}'
screen_ci <<< '{"A":90000,"E":80000,"maxAvoidable":10000,"minOverhead":2000,"answerRequired":20,"abstained":5,"maxCredited":5}'
```

Expected: nonzero `HOLD`, nonzero `optimistic B: 68000 misses: ['incremental']`, then zero `optimistic B: 72000 misses: []`. Exact equality meets the screening floors, not production confirmation.

- [ ] **Step 5: Apply the calculation only to reviewed counters.** Run `screen_ci < "${APPROVED_CI_TOTALS:?approved seven-counter JSON required}"`. A missing or unmatched window is inconclusive. Any miss stops investment for CI; sufficient cheaper rules win. No miss means only that 20% total recovery, 10% incremental recovery and 25% verified work remain possible. Before releasing WP1 require operator review of intervention and redo, build and maintenance hours, qualification cost, normal service demand, scheduled capacity and finite evaluation funding. No price means no monetary claim. Never pool extraction with CI.

### Task 3: Identify the exact native text conversion

**Files:** `~/models/qwen4/mlx-4bit-text/` (read-only), `omlx/model_discovery.py`, `tests/test_mlx_vlm_qwen4_exp_compat.py`, `tests/test_vlm_qwen4_exp_loader.py`, `tests/test_qwen4_exp_residency.py`.

- [ ] **Step 1: Check identity and discovery without loading weights.** In the operator's shell define:

```bash
ROOT="$HOME/models/qwen4"
MODEL=mlx-4bit-text
REV=a273992c21ffb7ce7fdfd67c360a6497d5bb364f
inspect_qwen() {
  HF_HUB_OFFLINE=1 python - "$ROOT" "$1" "$REV" <<'PY'
import hashlib, json, sys
from pathlib import Path
from omlx.model_discovery import discover_models

root, mid, rev = sys.argv[1:]
models = discover_models(Path(root))
if set(models) != {mid} or mid != 'mlx-4bit-text':
    sys.exit('HOLD: wrong physical inventory')
m = models[mid]
p = Path(root) / mid
if Path(m.model_path).resolve() != p.resolve() or (m.model_type, m.engine_type, m.config_model_type) != ('llm', 'vlm', 'qwen4_moe'):
    sys.exit('HOLD: wrong path or engine')
cache = p / '.cache/huggingface'
raw = (cache / 'trees' / f'{rev}.json').read_bytes()
if hashlib.sha256(raw).hexdigest() != '36482385f3c6febf0fa1dd61161dcf0105890ba96e462d27ab32ea78f491bced':
    sys.exit('HOLD: changed snapshot inventory')
files = json.loads(raw)['files']
if {f.name for f in p.iterdir() if f.name != '.cache'} != set(files):
    sys.exit('HOLD: unexpected or missing files')
for name, meta in files.items():
    f = p / name
    sidecar = cache / 'download' / (name + '.metadata')
    if f.is_symlink() or not f.is_file() or f.stat().st_size != meta['size'] or sidecar.read_text().splitlines()[0] != rev:
        sys.exit('HOLD: mixed revision or size mismatch')
cfg = json.loads((p / 'config.json').read_text())
index = json.loads((p / 'model.safetensors.index.json').read_text())['weight_map']
shards = {name for name in files if name.endswith('.safetensors')}
if cfg.get('vision_config') or cfg['quantization'] != {'mode':'affine','bits':4,'group_size':64}:
    sys.exit('HOLD: incompatible configuration')
if set(index.values()) != shards or any(set(k.split('.')) & {'visual','vision_tower','mtp'} for k in index):
    sys.exit('HOLD: wrong weight layout')
print(mid, m.model_type, m.engine_type, m.config_model_type, len(shards), sum(files[s]['size'] for s in shards))
PY
}
```

- [ ] **Step 2: Reject a repository name as a physical ID.** Run `inspect_qwen mlx-community/Qwen4-35B-A3B-4bit-text`. Expect nonzero `HOLD: wrong physical inventory`. Do not create an alias to fix it.
- [ ] **Step 3: Inspect the selected directory.** Run `inspect_qwen "$MODEL"`. Expect `mlx-4bit-text llm vlm qwen4_moe 7 31261776175`. The 29.11 GiB is file size only. The tree hash pins this local metadata serialization, not an independently trusted weight digest. A missing sidecar or differently serialized inventory requires reconciliation rather than a bypass.
- [ ] **Step 4: Verify all artifact bytes before preload.** Independently review the published file inventory for [this revision](https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit-text/tree/a273992c21ffb7ce7fdfd67c360a6497d5bb364f) against the frozen manifest under the operator's provenance policy. With an approved disk window, run locally:

```bash
python - "$ROOT/$MODEL" "$REV" <<'PY'
import hashlib, json, sys
from pathlib import Path

p = Path(sys.argv[1])
raw = (p / '.cache/huggingface/trees' / (sys.argv[2] + '.json')).read_bytes()
if hashlib.sha256(raw).hexdigest() != '36482385f3c6febf0fa1dd61161dcf0105890ba96e462d27ab32ea78f491bced':
    sys.exit('HOLD: changed snapshot inventory')
files = json.loads(raw)['files']
for name, info in files.items():
    with (p / name).open('rb') as f:
        if 'lfs_sha256' in info:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
            expected = info['lfs_sha256']
        else:
            h = hashlib.sha1(f"blob {info['size']}\0".encode())
            for block in iter(lambda: f.read(1048576), b''):
                h.update(block)
            digest, expected = h.hexdigest(), info['blob_id']
    if digest != expected:
        sys.exit('HOLD: file digest mismatch')
print(len(files), 'files verified')
PY
```

Expected: `17 files verified`. Keep the verified tree immutable to the service through teardown. Do not fetch replacements, change `config.json`, install the model card's development branch or enable remote code.

- [ ] **Step 5: Exercise the existing synthetic loader controls on the reviewed build.** Run:

```bash
HF_HUB_OFFLINE=1 python -m pytest -q \
  tests/test_mlx_vlm_qwen4_exp_compat.py::test_qwen4_moe_resolves_to_vendored_qwen4_exp \
  tests/test_mlx_vlm_qwen4_exp_compat.py::test_qwen4_mlx_lm_conversion_loads_like_the_runtime_layout \
  tests/test_vlm_qwen4_exp_loader.py tests/test_qwen4_exp_residency.py
```

Expected: no failures or skips. These test synthetic weights and both PLE modes. Only resident PLE qualifies for this profile. Record `mlx-vlm` revision `36494b42c7676081aa3c14878b3175b90c2fedf4` alongside the MLX and mlx-lm pins and the reviewed fork revision. A different build needs its own controls.

### Task 4: Rehearse an isolated operator preload

**Files:** temporary `$BASE/{settings.json,admin.header,model_settings.json}` only. **Gate:** WP1 screen passed, model-free Task 2 (service account, caller channel and custody) passed, reviewed artifacts, approved one-load window including possible loader warmup, operator-controlled service identity and exclusive loopback listener, no other model load or ordinary arrivals. No inference request. Do not expose the admin interface to workers. If the operator cannot protect this listener, stop.

- [ ] **Step 1: Confirm capacity and controls.** Run `ram-axi status`, `gpu-axi status`, `pmset -g therm` and `lsof -nP -iTCP:18083 -sTCP:LISTEN`. Require no listener, no competing allocation or pressure warning, and documented headroom for resident weights, PLE, transient load, kernel workspace, the OS and other workloads. Use only the preapproved numeric ceiling `GUARD_GB`; neither 64 GiB RAM nor the checkpoint size supplies that ceiling. Stop on missing evidence. Do not stop other processes or relax the guard.
- [ ] **Step 2: Create disposable settings.** Run as the operator in a private, non-traced shell with the intended service account and read-only access to the model. Require a clean environment without inherited oMLX settings, provider credentials or proxies.

```bash
umask 077
BASE=$(mktemp -d "${TMPDIR:-/tmp}/qwen4-rehearsal.XXXXXXXX") || exit 1
python - "$BASE" <<'PY'
import json, secrets, sys
from pathlib import Path

base = Path(sys.argv[1])
key = secrets.token_hex(32)
auth = dict(api_key=key, skip_api_key_verification=False, allow_unauthenticated_inference=False)
(base / 'settings.json').write_text(json.dumps({'auth': auth}))
(base / 'admin.header').write_text('Authorization: Bearer ' + key + '\n')
PY
```

Expected: exit 0, no key displayed. Never place a key on the command line or in source control.

- [ ] **Step 3: Start only the disposable service.** Run:

```bash
HF_HUB_OFFLINE=1 omlx serve --base-path "$BASE" --model-dir "$ROOT" \
  --host 127.0.0.1 --port 18083 --headless --no-cache \
  --memory-guard-gb "${GUARD_GB:?approved process ceiling required}" &
SERVER_PID=$!
```

Wait for the server's startup-complete event within the approved window. Verify the process and bind with `lsof -nP -a -p "$SERVER_PID" -iTCP:18083 -sTCP:LISTEN`. Expect only `127.0.0.1:18083`. Do not attach to a pre-existing listener. This ordinary headless process is only a rehearsal, never the strict service. `--no-cache` does not prove row isolation.

- [ ] **Step 4: Test the unloaded state before changing settings.** Define the operator-only commands:

```bash
admin() {
  curl -q --noproxy '*' --silent --show-error --fail --max-time "${ADMIN_SECONDS:?bounded by approved window}" \
    --header "@$BASE/admin.header" --header 'Content-Type: application/json' \
    --request "$1" "http://127.0.0.1:18083/admin/api/models$2" "${@:3}"
}
state() {
  admin GET '' | jq -e --arg path "$ROOT/$MODEL" --arg id "$MODEL" \
    --argjson loaded "$1" --argjson pinned "$2" '
    [.models[] | select(.virtual != true)] as $m |
    ($m | length) == 1 and ($m[0] |
      .id == $id and .model_path == $path and .model_type == "llm" and
      .config_model_type == "qwen4_moe" and .engine_type == "vlm" and
      .distributed == false and .is_helper == false and .is_loading == false and
      .qwen4_ple_ssd_offload_supported == true and .qwen4_ple_resident_bytes > 0 and
      .qwen4_ple_ssd_offload_forced == false and
      (.pinned == false or (.settings | .trust_remote_code == false and
        .mtp_enabled == false and .dflash_enabled == false and
        .specprefill_enabled == false and .qwen4_ple_ssd_offload == false and
        .moe_expert_offload_enabled == false and .model_type_override == null)) and
      .loaded == $loaded and .pinned == $pinned)'
}
state false false
```

Expected: `true`. `state true true` must now print `false` and exit 1. A 401, an absent field or an extra physical model is not a successful negative control. Do not issue a load after an unexpected result.

- [ ] **Step 5: Pin only the test instance and disable optional paths.** Run:

```bash
admin PUT "/$MODEL/settings" --data '{"is_pinned":true,"is_default":false,"trust_remote_code":false,"mtp_enabled":false,"dflash_enabled":false,"specprefill_enabled":false,"qwen4_ple_ssd_offload":false}' >/dev/null && state false true
```

Expected: `true`; a pin alone must not count as a loaded model. Never restart this base automatically: startup can preload pinned models.

- [ ] **Step 6: Load once, then observe the actual inventory.** Run only inside the authorized window:

```bash
admin POST "/$MODEL/load" | jq -e --arg id "$MODEL" '.status == "ok" and .model_id == $id' && state true true
```

Expected: two `true` results. Stop on 409, 507, a lost reply, forced mmap, engine fallback or any mismatch. Do not retry. Use read-only inventory to reconcile an ambiguous load. `preload_pinned_models` logs failures and continues; a healthy process or HTTP 200 alone is not evidence. No request to `/v1/chat/completions` or `/worker/v1/ask` belongs here.

### Task 5: Retire the rehearsal and hand off evidence

**Files:** `$BASE` from Task 4; [roadmap Tasks 2B–10](2026-12-18-omlx-axi.md#task-2b-prove-the-memory-envelope-and-the-token-rates-are-measurable).

- [ ] **Step 1: Unpin and unload only the instance owned by this rehearsal.** Confirm listener custody and `state true true` first. Run:

```bash
admin PUT "/$MODEL/settings" --data '{"is_pinned":false}' >/dev/null &&
  state true false &&
  admin POST "/$MODEL/unload" | jq -e --arg id "$MODEL" '.status == "ok" and .model_id == $id' &&
  state false false
```

Expected: all `true`. If pinned but never loaded, only unpin and check `state false false`. For a pending unload (202), lost reply, wrong state or lost custody, stop issuing mutations. Keep capacity unavailable until the operator confirms the process and device have drained. A rejected or failed trial never licenses a second load.

- [ ] **Step 2: Close the isolated process.** After drain, check `jobs -l` for the original child, then `kill -INT "$SERVER_PID"; wait "$SERVER_PID"`. Confirm graceful shutdown, no remaining listener with `lsof -nP -iTCP:18083 -sTCP:LISTEN`, and settled memory using `ram-axi status`. If startup failed before binding, reap only the original job. Never signal another service. Destroy only the verified disposable directory and credentials after the child exits:

```bash
python - "$BASE" <<'PY'
import shutil, sys, tempfile
from pathlib import Path

p = Path(sys.argv[1])
if p.is_symlink() or p.parent.resolve() != Path(tempfile.gettempdir()).resolve() or not p.name.startswith('qwen4-rehearsal.'):
    sys.exit('HOLD: unexpected cleanup path')
shutil.rmtree(p)
PY
```

Expected: exit 0. The rehearsal ends unloaded. Do not point the supervisor at this process or preserve its credentials.

- [ ] **Step 3: Record the result without enabling work.** Record separately `artifact verified`, `discovered`, `operator load observed`, `drained`, `strict qualified` and `authorized`, with the last two false. Keep the service's effective context, batch shape, kernel set, PLE mode, segment encoder and parser unknown until observed from the reviewed runtime. Only a new, approved supervisor-owned epoch may preload the verified image for the roadmap's hardware tests.
- [ ] **Step 4: Apply the existing gates at their owning milestones.** After the roadmap creates the named tests, run `python -m pytest -o addopts='' -m integration -q tests/integration/test_worker_memory.py -k feasibility` under the separate Task 2B budget. Require observable allocator growth and bounded release. At M2 require a known matching live `VLMBatchedEngine` signature, no vision tower and zero execution on a mismatch. At M3 require no replay, cache publication or early release. At M4 run `python -m pytest -q tests/test_qwen4_qsa_prefill_memory.py tests/test_qwen4_qsa_reserved_capacity.py tests/test_thinking.py tests/test_vlm_engine.py` and require QSA/workspace coverage and strict rejection of unclosed reasoning. A successful rehearsal satisfies none of those gates.
- [ ] **Step 5: Keep the profile disabled until the integrated contract passes.** Under M5–M8 use the client, supervisor and private-listener path, not the admin API, for trials. For the initial CI candidate count reasoning inside 256 generated tokens and fit delivery and verification inside 30,000 ms (2,000 ms verification and 1,000 ms delivery reserved, at most 27,000 ms to inference completion including startup). Reject insufficient context, time or memory without clamping. Require the five-arm comparison, independent verification, review, rollback and separate authorization for the chosen tier. On any identity or policy change invalidate affected evidence, stop admissions and drain or quarantine. Never switch to `omp-local`.
