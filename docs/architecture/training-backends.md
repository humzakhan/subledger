# Training backends

Status: planning, revised 2026-12-21 (D1, D5). **M0 builds only in-process train and predict behind these method signatures** ([ADR-016](../adr/ADR-016-proof-first-m0.md)). Entry points, the fake server and the conformance suite arrive with the second backend (`local-mlx`, M1). The ledger, reservation and cap watcher arrive with the first paid backend (M3). The exact interface, JobSpec fields and conformance tests are in
SPEC-009. This file explains the architecture. Decision record:
[ADR-007](../adr/ADR-007-backends-entry-points-jobspec.md). Outcome served:
OUT-08 (a new backend is a package), OUT-06 (controlled spend), OUT-03 (local
first).

Related: [overview.md](overview.md), [data-flow.md](data-flow.md),
[security-privacy.md](security-privacy.md).

## 1. What a backend is

A backend is a training execution adapter. It takes a neutral JobSpec, runs the
training somewhere (this machine, or a vendor) and returns artifacts. It does
not decide whether the run is allowed, affordable or good. The core decides
those things before and after the backend runs.

Planned backends:

| Backend | Runs on | `data_leaves_machine` | Used for |
|---|---|---|---|
| `local-cpu` | This machine, CPU | false | M0: in-process baselines (majority class, keyword rules, TF-IDF with logistic regression). Later small rungs (embeddings plus head, LightGBM) |
| `local-mlx` | This machine, Apple silicon (MLX-LM) | false | LoRA on Qwen3.5 on a Mac (M1) |
| `together` | Vendor API (fine-tuning service) | true | Cloud LoRA, opt-in tasks only |
| `tinker` | Vendor API | true | Cloud LoRA, opt-in tasks only |
| `runpod` | Rented GPU pod running a checksummed training image (Unsloth/PEFT) | true | NVIDIA training without owning a GPU, opt-in tasks only |

Cloud backends are candidates. The brief does not assign them to a milestone
(see the roadmap's open questions). A local NVIDIA backend (Unsloth/PEFT) arrives
with M5.

## 2. Architecture

```
 core API ---> jobs service ---> privacy gate ---> budget gate ---> backend adapter
                   |                (task class vs       (reserve           |
                   |                 data_leaves_        quote + 30%)       |
                   |                 machine)                               v
                   |                                              +-----------------+
                   |  events (progress, metric, cost,             | local process   |
                   |  log, state)                                 |  or vendor API  |
                   |<---------------------------------------------+-----------------+
                   |
                   +--> fetch_artifacts --> normalise --> convert --> registry (candidate)
```

Backends are separate installable packages discovered through a Python entry
point group (name set in SPEC-009, for example `subledger.backends`). The core
imports no vendor SDK. A vendor name never appears in core code.

## 3. The interface

Seven operations (names from the brief):

| Operation | Purpose | Notes |
|---|---|---|
| `capabilities()` | Declare what the backend can do | Supported methods and shapes, base-model families, max parameters, hardware, `data_leaves_machine`, `requires_network` (a backend that needs the network is treated as leaving the machine for `local_only` tasks, whatever it declares), whether `estimate` is a firm quote or a heuristic, supports `cancel` |
| `estimate(job)` | Return a cost and time estimate for a JobSpec | Pure, no spend. Returns integer micro-USD and a confidence label (quote, measured or heuristic) |
| `submit(job)` | Start the job, return an opaque handle | Idempotent on the JobSpec hash plus the idempotency key |
| `status(handle)` | Return state and progress | State moves forward only. Includes cost accrued so far if known |
| `logs(handle)` | Return log lines, paged | Must not contain dataset content |
| `cancel(handle)` | Stop the job | Idempotent. The core treats cost after cancel as billable until reconciled |
| `fetch_artifacts(handle)` | Return the output files | Returns a manifest the core verifies (section 7) |

Adapters translate. The core defines the neutral shapes.

## 4. JobSpec

The JobSpec is the neutral description of one training execution. Fields (brief):

| Field | Meaning |
|---|---|
| base model | Registry ID and revision of the base model |
| method | Training method: `lora`, `classifier_head`, `lightgbm`, `fine_tune`, and so on |
| dataset content hash | The staged dataset's hash. The JobSpec carries the hash, not the data |
| params | Method parameters (rank, learning rate, epochs, seed, and so on) |
| budget cap | Hard USD cap for this job |
| privacy class | Copied from the task. A backend sees it so it can refuse |

The JobSpec has a canonical serialisation and a hash. The hash goes into lineage
(OUT-04). The core adds fields such as `run_id` and an idempotency key. A backend
must not require any field outside the JobSpec to run.

## 5. Privacy

Each backend declares `data_leaves_machine` (true or false). The rule is
enforced before `submit`:

```
if task.privacy_class == local_only and (backend.data_leaves_machine or backend.requires_network):
    refuse  (exit code 8, error code E_PRIVACY_REFUSED)  -- no network call is made
if backend.data_leaves_machine and no recorded cloud opt-in for this task:
    refuse  (exit code 8)
```

Further rules:

- **Staging.** The core exports exactly the rows a job needs (train and dev) to a
  staging area. It never gives a backend the project directory, the holdout or
  the protected store. A backend can never read holdout rows because they are
  not in the staging area.
- **Credentials.** Vendor keys come from the OS keychain or an environment
  variable the user set. They never appear in a JobSpec, a log, an event or
  `config.json`.
- **Logs.** `logs()` and event messages must not echo dataset rows. The
  conformance suite plants canary strings in the fixture dataset and fails the
  backend if one appears in logs or events.
- **Local backends** are tested with outbound sockets blocked. A backend that
  declares `data_leaves_machine: false` and opens a connection fails
  conformance.
- **Opt-in.** The cloud opt-in lives in the task, records which backend and which
  data, and is part of the plan a human approves.

## 6. Cost reservation

Earlier work found vendor quotes about 27% below the real bill. So cost is
reserved with a buffer and reconciled after.

```
estimate(job) = quote Q                              (integer micro-USD)
reservation   = ceil(Q x 1.30)                       (30% buffer on vendor quotes)
check         : reservation <= job cap  AND  reservation <= task budget remaining
if not        : refuse, exit code 5, nothing submitted
submit        : reservation is held in the ledger
while running : accrued cost (from status or from rate x elapsed time) is compared
                with the job cap; at the cap the core calls cancel
finished      : actual cost is fetched; ledger records actual and estimate error;
                unused reservation is released
```

Rules:

- The ledger is in the protected store. Agents cannot write to it or raise a cap.
- Reconciliation runs for succeeded, failed and cancelled jobs.
- If actual cost exceeds the reservation, the job is flagged, no further
  cloud jobs run for the task until a human reviews, and the overrun is recorded
  as a ledger breach (a RISK-03 early-warning signal).
- The 30% buffer is the default. The ledger records per-backend estimate error
  (actual divided by quote). Changing the buffer is a spec change, not a runtime
  setting.
- Local backends estimate zero USD. They still record time and resource use.
- Money in the ledger is integer, never floating point
  ([ADR-004](../adr/ADR-004-money-as-integer-minor-units.md)).

## 7. Artifact normalisation

Backends return different things: a LoRA adapter folder, a merged model, a
vendor model ID, a LightGBM text dump. The core needs one thing.

```
backend output --> normalise --> candidate bundle
                                   |-- adapter.safetensors (or head.safetensors, or model file)
                                   |-- manifest.json
                                   |-- tokenizer reference (hash), config
                                   `-- (converted) MLX adapter | GGUF LoRA
```

`manifest.json` records: JobSpec hash, backend name and version, base model ID and
revision, method, adapter config (rank, alpha, target modules), file list with
sha256, dtype, parameter count, training metrics, cost, and licence references.

Steps:

1. **Fetch** through `fetch_artifacts`.
2. **Normalise** to safetensors plus manifest. A vendor that only returns a hosted
   model ID cannot meet the local-first goal for serving. Such a backend must
   export weights, or it is marked `serve_remote_only` and is refused for any
   task that needs local serving.
3. **Verify:** the hashes match the manifest, the base model ID and revision match
   the JobSpec, the parameter count is at most the cap and the task's
   `max_params`, and the licence is allowed.
4. **Convert** for the runtime: an MLX adapter for Apple silicon, a GGUF LoRA for
   llama.cpp.
5. **Parity check.** Run a fixed set of dev-split inputs through the original and the
   converted artifact. Outputs must agree within the tolerance in SPEC-009. A
   conversion that changes behaviour is rejected.
6. **Register** as a candidate. A candidate is not a champion.

## 8. Conformance

OUT-08 says a new backend passes conformance with no core change. So the suite
is shared and runs against every backend.

```
conformance suite
   |
   +-- fake server  (in-process, deterministic, fault injection)
   |      - quote undercount, latency, 429 and 5xx, partial logs, status lag,
   |        cancel races, bill-after-cancel, artifact corruption
   |
   +-- recorded HTTP fixtures per vendor (scrubbed, replayed offline)
          refreshed by a maintainer with a small real spend, outside CI
```

CI spends no money and needs no network. What it checks, in groups:

| Group | Examples |
|---|---|
| Interface | All seven operations exist and return valid typed results |
| Capabilities | `data_leaves_machine` is declared and truthful (local backends: no sockets) |
| Estimate | Deterministic for the same JobSpec; integer money; never negative |
| Submit | Idempotent under retry; the JobSpec hash is honoured |
| Status | State moves forward only; terminal states are final |
| Cancel | Idempotent; no cost accrues after confirmed cancel unless declared |
| Logs | Paged; no canary strings from the dataset |
| Artifacts | Manifest valid; hashes match; weights load; parity within tolerance |
| Cost | The core's ledger invariants hold under each fault (never above cap) |
| Packaging | Entry point loads; no import of core internals beyond the public API |

A backend package ships its recorded fixtures and runs the suite in its own CI.
A backend that cannot pass a test must declare the missing capability in
`capabilities()`, and the core refuses jobs that need it. The suite is a
contract, so it cannot be bypassed by a flag.

## 9. Risks and ownership

| Risk | How this design answers it |
|---|---|
| [RISK-03](../risks.md) Budget overrun, quote undercount | Reservation with buffer, in-flight cap watcher, reconciliation, fault-injection tests |
| [RISK-04](../risks.md) Data leaks | Privacy gate before `submit`, staging, no-canary tests, socket-blocked local tests |
| [RISK-14](../risks.md) Backend API drift, lock-in | Neutral JobSpec, recorded fixtures, backends as packages, no vendor code in core |
| [RISK-08](../risks.md) Hardware variance | `capabilities()` declares hardware needs, the planner filters rungs by the hardware profile |
