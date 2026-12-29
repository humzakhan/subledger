# SPEC-008 Jobs, budget ledger, event stream

- ID: SPEC-008
- Status: draft
- Serves: [OUT-03](../01-outcomes.md#out-03), [OUT-05](../01-outcomes.md#out-05), [OUT-06](../01-outcomes.md#out-06)
- Milestone: M1 (deferred from M0 by ADR-016). M0 keeps only REQ-008-04, the reservation arithmetic.
- Built by: S-M0-01 (REQ-008-04 only); the rest has no slice until M1
- M0 scope accepted: REQ-008-04 (2026-12-22)

**Status of this spec in M0.** M0 trains in process and spends nothing, so the detached
runner, the ledger, the hash chain, the event stream and the reservation checks wait for
their triggers (the first paid backend; the first job longer than about a minute). Each
requirement below carries its `Trigger:`. The text is kept so that the M1 slice starts
from a reviewed contract. The ledger hash chain is weaker than its name: it has no secret
and a same-user writer can recompute it, so M1 either drops it or uses a keyed MAC with
the key outside the agent's reach (R-01, F-01-08). ADR-015 is amended: M0 runs jobs in
process, the detached subprocess comes in M1, and this spec's two departures (a module
entry point instead of a hidden command, and orphans settled at the reservation) are
recorded there.

A job is one backend execution. This spec covers how a job is submitted, how its
cost is reserved and reconciled, how a detached worker supervises it, how its
state and events are recorded, and how a caller waits for it. It follows the
recommended decision in ADR-015: one detached worker process per job, and
`events.jsonl` as the source of truth for job state.

Decisions behind this spec: [ADR-007](../adr/ADR-007-backends-entry-points-jobspec.md),
[ADR-015](../adr/ADR-015-job-runner-model.md),
[ADR-016](../adr/ADR-016-proof-first-m0.md).

## 1 Contract

Code: `src/subledger/jobs/` (`models.py`, `service.py`, `budget.py`, `ledger.py`,
`events.py`, `runner.py`). It depends on `subledger.backends.base` (SPEC-009) for
`JobSpec`, `BackendProtocol` and `JobStatus`, and on `subledger.storage`.

### 1.1 Job state machine

```python
class JobState(StrEnum):
    QUEUED = "queued"; RUNNING = "running"; CANCELLING = "cancelling"
    SUCCEEDED = "succeeded"; FAILED = "failed"; CANCELLED = "cancelled"
```

Allowed transitions (anything else is an error, `E_INTERNAL`):

| From | To |
|---|---|
| `queued` | `running`, `cancelling`, `failed` |
| `running` | `succeeded`, `failed`, `cancelling` |
| `cancelling` | `cancelled`, `succeeded`, `failed` |
| `succeeded`, `failed`, `cancelled` | none (terminal) |

### 1.2 Files

```
jobs/<job_id>/jobspec.json     the JobSpec, written before the worker starts
jobs/<job_id>/state.json       JobRecord without `state` (below), rewritten atomically by the worker
jobs/<job_id>/heartbeat.json   {"pid": int, "ts": UtcTimestamp}, rewritten by the worker every second on its own timer
jobs/<job_id>/cancel           empty marker file, created by `job cancel`
jobs/<job_id>/worker.log       stdout and stderr of the worker process
runs/<run_id>/events.jsonl     one event per line, append only; the source of truth for job state
runs/<run_id>/cost.json        derived from the ledger, rewritten on settle
```

The state of a job is the `state` of the last `StateEvent` for that job in
`events.jsonl`. `state.json` and the `jobs` table in `project.sqlite` are caches.
`refresh` rebuilds them from events when they disagree.

```python
class JobRecord(BaseModel):
    job_id: str; run_id: str; task: str; backend: str
    state: JobState                      # from the last StateEvent
    reason: str | None                   # "budget_cap_hit", "worker_lost", "dev_predictions_missing", a known backend code, an exception reason (REQ-008-25), else "backend_failed"; never row text
    handle: str | None                   # backend handle id; None until backend.submit returns
    worker_pid: int | None
    quote_micro_usd: int; reserved_micro_usd: int
    cap_micro_usd: int                   # JobSpec.budget_cap_micro_usd
    unreconciled: bool; artifacts_fetched: bool
    last_log_offset: int; last_progress: tuple[int, int | None] | None; last_cost_micro_usd: int
    created_at: str; updated_at: str
```

`job_id = content_id("job", {"spec": <JobSpec as JSON>, "key": idempotency_key or random_id("n")})`.
With an idempotency key the ID is deterministic.

### 1.3 Budget

```python
RESERVE_BUFFER_MIN_PCT = 30
def reserve_amount(quote_micro_usd: int, buffer_pct: int = 30) -> int:
    # ceil(quote * (100 + buffer_pct) / 100) in integers: (quote * (100 + buffer_pct) + 99) // 100
    # raises E_VALIDATION if buffer_pct < 30 or quote < 0
```

Vectors with `buffer_pct = 30`: `0 -> 0`, `1 -> 2`, `7 -> 10`, `10 -> 13`, `100 -> 130`, `333 -> 433`.

Caps. For a submit with reserve `R`:

```
job_remaining     = JobSpec.budget_cap_micro_usd
task_remaining    = task.budget_micro_usd    - (spent(task)    + held(task))
project_remaining = config.budget_total_micro_usd - (spent(all) + held(all))
allowed           = min(job_remaining, task_remaining, project_remaining)
```

The submit fails with `E_BUDGET_WOULD_EXCEED` (exit 5) when `R > allowed`. `R = 0` with
`quote.confidence == "exact"` always passes (local backends). Any other job is refused when
`task_remaining < 0` or `project_remaining < 0`, even if `R = 0`. `spent` is the sum of `settle` rows, and `held`
is the sum of `reserve` rows minus the sum of `release` rows.

### 1.4 Ledger (`protected.sqlite`, table `ledger_entries`, DDL in SPEC-001 section 1.7b)

```python
class LedgerEntry(BaseModel):
    seq: int; ts: str; task: str; run_id: str | None; job_id: str | None
    kind: Literal["reserve", "release", "settle"]
    micro_usd: int; note: str | None; prev_hash: str; entry_hash: str
    # entry_hash = sha256_bytes(canonical_json({"ts","task","run_id","job_id","kind","micro_usd","note","prev_hash"}))
    # the first row has prev_hash = "0" * 64

class Ledger:
    def __init__(self, store: ProtectedStore, clock: Callable[[], datetime]) -> None
    def reserve(self, *, task: str, run_id: str, job_id: str, micro_usd: int, allowed_micro_usd: int) -> LedgerEntry
        # BEGIN IMMEDIATE; re-reads held/spent; raises E_BUDGET_WOULD_EXCEED if it no longer fits
    def settle(self, *, job_id: str, actual_micro_usd: int | None) -> SettleResult
        # writes release(full reservation) then settle(actual); None actual -> settle at the reservation, note "unreconciled"
    def release(self, job_id: str) -> None            # release only, for jobs that never ran
    def totals(self, task: str | None = None) -> Totals     # Totals{spent_micro_usd, held_micro_usd}
    def verify(self) -> VerifyResult                 # VerifyResult{ok, first_bad_seq: int | None}
```

An overrun is `actual > reserved`. The settle row holds `actual` and the note is
`overrun`. The job record gets a `budget_overrun` warning. Later submits see the
real spend because `spent` includes it.

### 1.5 Events

```python
class EventBase(BaseModel):                  # extra="forbid"
    seq: int                                 # 1, 2, 3 ... per run, no gaps
    ts: str                                  # UtcTimestamp with milliseconds
    run_id: str; job_id: str | None

class ProgressEvent(EventBase): type: Literal["progress"]; done: int; total: int | None; unit: str
class MetricEvent(EventBase):   type: Literal["metric"];   name: str; step: int | None; value: float   # training metrics such as loss; not money
class CostEvent(EventBase):     type: Literal["cost"];     reserved_micro_usd: int; spent_micro_usd: int; cap_micro_usd: int
class LogEvent(EventBase):      type: Literal["log"];      level: Literal["debug","info","warning","error"]; message: str; source: Literal["core","backend"]
class StateEvent(EventBase):    type: Literal["state"];    state: JobState; previous: JobState | None; reason: str | None
Event = Annotated[ProgressEvent | MetricEvent | CostEvent | LogEvent | StateEvent, Field(discriminator="type")]
```

```python
class EventWriter:
    def __init__(self, events_path: Path, clock: Callable[[], datetime]) -> None
    def append(self, event: EventDraft) -> Event          # assigns seq = last + 1 under flock, writes one line, flushes
def read_events(events_path: Path, since_seq: int = 0) -> list[Event]       # ignores one trailing partial line
def follow_events(project: Project, job_id: str, since_seq: int = 0, poll_interval_ms: int = 1000) -> Iterator[Event]
    # yields new events, calls refresh() between reads, stops after the job's terminal StateEvent
```

### 1.6 Service, runner and worker

```python
class SubmitRequest(BaseModel): run_id: str; job_spec: JobSpec          # JobSpec from SPEC-009
class SubmitPlan(BaseModel):    backend: str; quote_micro_usd: int; reserve_micro_usd: int; allowed_micro_usd: int; privacy: Literal["allowed"]

def submit_job(project: Project, req: SubmitRequest, task: TaskSpec, backend: BackendProtocol, runner: JobRunner,
               *, dry_run: bool, idempotency_key: str | None) -> OpResult[JobRecord | SubmitPlan]
def refresh(project: Project, job_id: str) -> JobRecord      # no backend call, except the best-effort cancel for an orphan; reads events, heartbeat, state.json
def wait_job(project: Project, job_id: str, *, timeout_s: int | None, poll_interval_ms: int = 500) -> JobRecord
def cancel_job(project: Project, job_id: str) -> OpResult[JobRecord]
def list_jobs(project: Project, run_id: str | None = None) -> list[JobRecord]
def recover_jobs(project: Project) -> list[str]              # runs the orphan check on every non-terminal job; returns failed IDs

class JobRunner(Protocol):
    def start(self, project_root: Path, job_id: str) -> int | None: ...    # returns the worker pid, or None for inline

class SubprocessRunner:   # default
    # Popen([sys.executable, "-m", "subledger.jobs.worker", "--project", root, "--job", job_id],
    #       start_new_session=True, stdout/stderr -> jobs/<job_id>/worker.log)
class InlineRunner:       # tests and tiny local runs only: calls run_worker in this process, synchronously

def run_worker(project: Project, job_id: str, backend: BackendProtocol, *, poll_interval_ms: int = 1000) -> JobRecord
```

`python -m subledger.jobs.worker` loads the project and the backend by name (`load_backend`) and calls
`run_worker`. ADR-015 names a hidden `subledger worker` command; a module entry point does the same work and keeps the
command table in SPEC-013 closed (see ADR-015 as amended).

`submit_job` order (a failure stops all later steps):

1. Validate: `job_spec.task == task.name`, `job_spec.task_spec_hash == spec_hash(task)`, and `job_spec.privacy_class` is the task's class or a stricter one (a chain over two tasks, SPEC-015 section 1.10). Else `E_VALIDATION`.
2. `enforce_privacy(policy, Destination(kind=BACKEND, name=backend_name, data_leaves_machine=caps.data_leaves_machine))`, where `caps = backend.capabilities()` and `policy` is the stricter of the task's policy and the policy stored in the run. A refusal is `E_PRIVACY_REFUSED` (exit 8). This runs for `dry_run` too. Then, if `caps.ready` is false: `E_BACKEND_UNAVAILABLE` with `caps.not_ready_reason` as the hint.
3. `backend.estimate(job_spec)` and `reserve_amount`. Check against the caps in section 1.3.
4. If `dry_run`: return `SubmitPlan`; stop with no writes.
5. Write `jobspec.json`. Write the ledger `reserve`. Append `StateEvent(queued)`. Write `state.json`.
6. `runner.start(...)`. If it raises: ledger `release`, `StateEvent(failed)`, return `E_BACKEND_UNAVAILABLE`. Otherwise store `worker_pid` and return the record. The CLI can exit now.

`run_worker` order:

1. `backend.submit(job_spec)`. On exception: ledger `release` (no cost was incurred), `StateEvent(failed, reason=<the exception class, plus the code of a SubledgerError; never the message>)`, stop. Otherwise store `handle`.
2. Loop every `poll_interval_ms` (the heartbeat is written on its own 1 s timer, not in this loop): if the `cancel` marker exists, call `backend.cancel(handle)` and move to `cancelling`; call `backend.status(handle)`; map to `JobState`; append one `StateEvent` per transition; one `ProgressEvent` when progress changed; one `CostEvent` when cost changed; one `LogEvent(source="backend")` per new log line from `backend.logs(handle, last_log_offset)`.
3. If `status.cost_micro_usd >= cap_micro_usd` and the job is not terminal: `backend.cancel`, then end the job as `failed` with reason `budget_cap_hit`.
4. On `succeeded`: `backend.fetch_artifacts(handle, runs/<run_id>/artifacts)`, `verify_manifest`, copy `dev_predictions.parquet` to `runs/<run_id>/predictions.parquet`, set `artifacts_fetched`. A manifest that lists no `dev_predictions.parquet` ends the job as `failed` with reason `dev_predictions_missing`. A manifest failure ends the job as `failed` with reason `artifact_hash_mismatch`.
5. On any terminal state: `Ledger.settle` with the last reported cost, write `cost.json`, append the terminal `StateEvent` last, so a reader that sees the terminal state sees final cost and artifacts.
6. On SIGTERM: behave as if the `cancel` marker was seen.

`refresh` rules: state is the last `StateEvent`. If the state is not terminal and
`heartbeat.json` is older than `max(10 * WORKER_POLL_MS, 30_000)` ms (the heartbeat beats every `WORKER_POLL_MS` = 1 s on its own timer, so a slow backend call does not stall it), or is missing more than 120 s after the job was submitted (worker start-up on Windows can take over 10 s), the worker is lost, whether or not the pid is alive. Then: append `StateEvent(failed, reason="worker_lost")`; if `worker.lock` is still held, end the worker's process tree as `job cancel` does, so the training slot is freed (REQ-008-33);
call `backend.cancel(handle)` if a handle exists (errors ignored), settle the ledger at the reserved amount with `unreconciled` true, and write `cost.json`.
(ADR-015 keeps the reservation held; settling at the reservation counts the same against the caps and needs no human step in M0. See ADR-015 as amended.)

`cost.json`:

```json
{"run_id": "run_...", "jobs": [{"job_id": "job_...", "backend": "local-cpu", "state": "succeeded",
  "quote_micro_usd": 0, "reserved_micro_usd": 0, "actual_micro_usd": 0,
  "quote_error_bp": null, "unreconciled": false}],
 "total_actual_micro_usd": 0}
```

`quote_error_bp = ((actual - quote) * 10000) // quote` when `quote > 0`, else `null`.

### 1.7 Operations

| Operation | Request | Response | Mutating | Costly | Dry-run |
|---|---|---|---|---|---|
| `job.status` | `{job}` | `JobRecord` (runs `refresh`) | no | no | no |
| `job.wait` | `{job, timeout_s?}` | `JobRecord` | no | no | no |
| `job.cancel` | `{job}` | `JobRecord` | yes | no | yes |
| `job.events` | `{job, since?, follow?}` | events | no | no | no |
| `job.list` | `{run?}` | `list[JobRecord]` | no | no | no |
| `ledger.show` | `{task?}` | `{spent_usd, held_usd, entries?, verified}` | no | no | no |

Job submission is part of `run.start` (SPEC-013), not a separate command. `follow_events` calls `refresh` between reads.

`job.wait` result codes: `succeeded` is `ok`; `failed` gives `E_JOB_FAILED`;
`cancelled` gives `E_JOB_CANCELLED`; elapsed timeout gives `E_JOB_TIMEOUT` and
the job keeps running.

## 2 Requirements

- **REQ-008-01** `[M1 · S-M1-02]` The job state machine MUST accept exactly the transitions in section 1.1, and a transition out of a terminal state MUST raise. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-02** `[M1]` `submit_job` MUST run its steps in the order in section 1.6 and MUST NOT perform any later step after a failure, as checked with a spy backend, a spy runner and a spy ledger. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-03** `[M1 · S-M1-02]` `submit_job` MUST raise `E_PRIVACY_REFUSED` before calling `backend.estimate`, and before any file or ledger write, when the task is `local_only` and the backend's `data_leaves_machine` is true or unknown, including in dry-run. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-04** `[M0 · S-M0-01]` `reserve_amount` MUST return the vectors in section 1.3, MUST use only integer arithmetic, and MUST raise `E_VALIDATION` for `buffer_pct` below 30 or a negative quote.
- **REQ-008-05** `[M1]` `submit_job` MUST fail with `E_BUDGET_WOULD_EXCEED` when the reserve exceeds the minimum of the job cap, the task's remaining budget and the project's remaining budget (all three read from the protected store), MUST pass `R = 0` only when `quote.confidence == "exact"`, MUST refuse any other job when `task_remaining < 0`, and MUST NOT start the runner or write a ledger row in that case. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-06** `[M1]` `Ledger.reserve` MUST be atomic across processes: with 8 processes each trying to reserve more than a quarter of the cap, the sum of reservations that succeed MUST NOT exceed the cap. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-07** `[M1]` `Ledger.verify` MUST return ok for an untouched ledger and MUST return the first bad `seq` when any stored field of any row is changed with SQL that bypasses the triggers. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-08** `[M1]` `Ledger` MUST reject a float or negative `micro_usd` with `E_VALIDATION` before touching the database. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-09** `[M1]` `Ledger.settle` MUST write a `release` of the full reservation and a `settle` of the actual cost, after which `held` for the job is zero and `spent` has grown by the actual cost. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-10** `[M1]` When actual cost exceeds the reservation, `settle` MUST record the actual cost with note `overrun`, the job result MUST carry a `budget_overrun` warning, and a following submit MUST see the larger spend. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-11** `[M1]` When a terminal job has no actual cost, `settle` MUST settle at the reserved amount, set `unreconciled` true and emit an `unreconciled_cost` warning. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-12** `[M1]` `run_worker` MUST call `backend.cancel` and end the job as `failed` with reason `budget_cap_hit` (reported to callers as `E_BUDGET_EXCEEDED`) when reported cost reaches the job cap while the job is not terminal. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-13** `[M1]` `cost.json` MUST have the shape in section 1.6, and `quote_error_bp` MUST be `null` when the quote is 0 and otherwise `((actual - quote) * 10000) // quote`. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-14** `[M1 · S-M1-02]` The five event models MUST validate through the `Event` discriminated union, reject unknown fields, and use the `ts` format `YYYY-MM-DDTHH:MM:SS.mmmZ`. Trigger: the first job that runs longer than about a minute (detached worker, ADR-015).
- **REQ-008-15** `[M1 · S-M1-02]` `EventWriter.append` MUST write one complete JSON line per event with `seq` equal to the previous `seq` plus one, and 4 concurrent writers appending 50 events each MUST produce `seq` 1 to 200 with no gap and no duplicate. Trigger: the first job that runs longer than about a minute (detached worker, ADR-015).
- **REQ-008-16** `[M1 · S-M1-02]` `read_events` MUST ignore a final line that is not valid JSON, and `since_seq` MUST return only events with a higher `seq`. Trigger: the first job that runs longer than about a minute (detached worker, ADR-015).
- **REQ-008-17** `[M1 · S-M1-02]` `follow_events` MUST yield every event once and MUST stop after the terminal `StateEvent` of the job. Trigger: the first job that runs longer than about a minute (detached worker, ADR-015).
- **REQ-008-18** `[M1 · S-M1-02]` `run_worker` MUST write exactly one `StateEvent` per state transition and MUST NOT write a progress or cost event when the value has not changed since the previous one. Trigger: the first job that runs longer than about a minute (detached worker, ADR-015).
- **REQ-008-19** `[M1 · S-M1-02]` `wait_job` MUST map `succeeded` to `ok`, `cancelled` to `E_JOB_CANCELLED`, `failed` with `reason == "budget_cap_hit"` to `E_BUDGET_EXCEEDED`, and every other `failed` to `E_JOB_FAILED`, and MUST return `E_JOB_TIMEOUT` when `timeout_s` elapses while leaving the job running. Trigger: the first job that runs longer than about a minute (detached worker, ADR-015).
- **REQ-008-20** `[M1 · S-M1-02]` `cancel_job` MUST be idempotent, MUST end a running fake job as `cancelled` through the worker, and cancelling a terminal job MUST return ok with an `already_terminal` warning and change nothing. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-21** `[M1]` `submit_job` with an idempotency key MUST give the same `job_id` on a repeat, MUST hold only one reservation, and MUST NOT start a second worker. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-22** `[M1 · S-M1-02]` `refresh` MUST fail a non-terminal job whose heartbeat is stale or missing, whatever the worker pid says (a reused pid does not keep a job alive), with reason `worker_lost`, settle its ledger at the reserved amount with `unreconciled` true, and write `cost.json`. Trigger: the first job that runs longer than about a minute (detached worker, ADR-015).
- **REQ-008-23** `[M1 · S-M1-02]` Events with `source = "core"` MUST NOT contain any value from the training dataset, as checked with sentinel strings in the rows. Trigger: the first job that runs longer than about a minute (detached worker, ADR-015).
- **REQ-008-24** `[M1]` `submit_job` with `dry_run` MUST return a `SubmitPlan` and MUST leave `jobs/`, `runs/` and the ledger byte-identical. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-25** `[M1 · S-M1-02]` When `backend.submit` raises inside the worker, the job MUST end `failed` with `reason` set to the exception class name, or `<class>:<code>` for a `SubledgerError` (for example `SubledgerError:E_BACKEND_TRANSIENT`), and never the message; the reservation MUST be released with no spend, and `wait_job` MUST return `E_JOB_FAILED`. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-26** `[M1 · S-M1-02]` With `SubprocessRunner`, the worker MUST keep running after the process that started it exits, and the job MUST reach `succeeded` with its terminal event last in `events.jsonl`. Trigger: the first job that runs longer than about a minute (detached worker, ADR-015).
- **REQ-008-27** `[M1 · S-M1-02]` On `succeeded`, `run_worker` MUST fetch and verify the artifacts and write `predictions.parquet` before it appends the terminal `StateEvent`, and a failed verification MUST end the job `failed` with reason `artifact_hash_mismatch`. Trigger: the first job that runs longer than about a minute (detached worker, ADR-015).
- **REQ-008-28** `[M1 · S-M1-02]` `refresh` MUST take the job state from the last `StateEvent` and MUST rewrite `state.json` and the `jobs` index row when they disagree with it. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-29** `[M1 · S-M1-02]` `submit_job` MUST return `E_BACKEND_UNAVAILABLE` with `not_ready_reason` as the hint, and start no worker, when `capabilities().ready` is false. Trigger: the first paid backend (ledger, reservation and budget) or the first job that runs apart from the CLI process.
- **REQ-008-30** `[M1]` Any log sink MUST declare `data_leaves_machine` and MUST pass `enforce_privacy` with kind `log_sink` before it receives an event.

M1 consolidation (ADR-021, `plans/M1-consolidated/INPUT.md`):

- **REQ-008-31** `[M1 · S-M1-02]` With no paid backend in this M1, `submit_job` MUST use a quote of 0 and write no ledger; a backend with a non-zero quote MUST be refused with `E_BUDGET_WOULD_EXCEED`. Ledger clauses in other requirements apply when the ledger is built.
- **REQ-008-32** `[M1 · S-M1-02]` The worker MUST start with `python -m subledger.jobs.worker` as a new process (never `fork`), detached on Linux, macOS and Windows, and `cancel` MUST end its whole process tree on each; event and lock writes MUST work on Windows without `fcntl`.
- **REQ-008-33** `[M1 · S-M1-02]` At most one local training job MUST run at a time per machine; a second job MUST stay queued until the first is terminal or its worker is lost.

## 3 Acceptance

- **AC-008-01** `[REQ-008-01]` `tests/jobs/test_state.py::test_req_008_01_transition_table`
- **AC-008-02** `[REQ-008-02]` `tests/jobs/test_service.py::test_req_008_02_step_order_and_stop_on_failure`
- **AC-008-03** `[REQ-008-03]` `tests/jobs/test_service.py::test_req_008_03_privacy_refusal_before_estimate`
- **AC-008-04** `[REQ-008-04]` `tests/jobs/test_budget.py::test_req_008_04_reserve_vectors`
- **AC-008-05** `[REQ-008-05]` `tests/jobs/test_budget.py::test_req_008_05_cap_hierarchy_refusal`
- **AC-008-06** `[REQ-008-06]` `tests/jobs/test_ledger.py::test_req_008_06_concurrent_reserve_respects_cap`
- **AC-008-07** `[REQ-008-07]` `tests/jobs/test_ledger.py::test_req_008_07_hash_chain_detects_tamper`
- **AC-008-08** `[REQ-008-08]` `tests/jobs/test_ledger.py::test_req_008_08_rejects_float_and_negative`
- **AC-008-09** `[REQ-008-09]` `tests/jobs/test_ledger.py::test_req_008_09_settle_releases_and_spends`
- **AC-008-10** `[REQ-008-10]` `tests/jobs/test_ledger.py::test_req_008_10_overrun_recorded`
- **AC-008-11** `[REQ-008-11]` `tests/jobs/test_ledger.py::test_req_008_11_unreconciled_settles_at_reserve`
- **AC-008-12** `[REQ-008-12]` `tests/jobs/test_worker.py::test_req_008_12_cap_hit_cancels_job`
- **AC-008-13** `[REQ-008-13]` `tests/jobs/test_worker.py::test_req_008_13_cost_json_shape`
- **AC-008-14** `[REQ-008-14]` `tests/jobs/test_events.py::test_req_008_14_event_models`
- **AC-008-15** `[REQ-008-15]` `tests/jobs/test_events.py::test_req_008_15_concurrent_writers_contiguous_seq`
- **AC-008-16** `[REQ-008-16]` `tests/jobs/test_events.py::test_req_008_16_partial_line_and_since`
- **AC-008-17** `[REQ-008-17]` `tests/jobs/test_events.py::test_req_008_17_follow_stops_at_terminal`
- **AC-008-18** `[REQ-008-18]` `tests/jobs/test_worker.py::test_req_008_18_no_duplicate_events`
- **AC-008-19** `[REQ-008-19]` `tests/jobs/test_service.py::test_req_008_19_wait_result_mapping_and_timeout`, `tests/jobs/test_commands.py::test_req_008_19_job_wait_command`
- **AC-008-20** `[REQ-008-20]` `tests/jobs/test_service.py::test_req_008_20_cancel_idempotent`, `tests/jobs/test_commands.py::test_req_008_20_job_cancel_command`
- **AC-008-21** `[REQ-008-21]` `tests/jobs/test_service.py::test_req_008_21_submit_idempotency`
- **AC-008-22** `[REQ-008-22]` `tests/jobs/test_worker.py::test_req_008_22_worker_lost_detected`
- **AC-008-23** `[REQ-008-23]` `tests/jobs/test_events.py::test_req_008_23_core_events_have_no_dataset_values`
- **AC-008-24** `[REQ-008-24]` `tests/jobs/test_service.py::test_req_008_24_dry_run_changes_nothing`
- **AC-008-25** `[REQ-008-25]` `tests/jobs/test_worker.py::test_req_008_25_submit_exception_releases_reservation`
- **AC-008-26** `[REQ-008-26]` `tests/jobs/test_subprocess_runner.py::test_req_008_26_worker_outlives_starter`
- **AC-008-27** `[REQ-008-27]` `tests/jobs/test_worker.py::test_req_008_27_artifacts_fetched_before_terminal_event`, `tests/jobs/test_worker.py::test_req_008_27_missing_dev_predictions_fail_the_job`
- **AC-008-28** `[REQ-008-28]` `tests/jobs/test_service.py::test_req_008_28_state_from_events`, `tests/jobs/test_commands.py::test_req_008_28_job_status_and_list_commands`
- **AC-008-29** `[REQ-008-29]` `tests/jobs/test_service.py::test_req_008_29_backend_not_ready`
- **AC-008-30** `[REQ-008-30]` `tests/jobs/test_events.py::test_req_008_30_log_sink_privacy`
- **AC-008-31** `[REQ-008-31]` `tests/jobs/test_submit.py::test_req_008_31_local_jobs_quote_zero`
- **AC-008-32** `[REQ-008-32]` `tests/jobs/test_process.py::test_req_008_32_detach_and_cancel_tree`
- **AC-008-33** `[REQ-008-33]` `tests/jobs/test_process.py::test_req_008_33_one_training_job`, `tests/jobs/test_process.py::test_req_008_33_lost_worker_frees_the_training_slot`

## 4 Failure modes

- [RISK-03](../risks.md#risk-03) Budget overrun and quote undercount. Reservation uses a 30% buffer that the project can raise but not lower (REQ-008-04). The cap is checked at three levels (REQ-008-05). A worker that outlives the CLI cancels a job at its cap (REQ-008-12, REQ-008-26), so enforcement does not depend on someone polling. Real spend is recorded even when it exceeds the reserve (REQ-008-10). `quote_error_bp` in `cost.json` measures how wrong each quote was, so the buffer can be tuned from data. The private lab saw cloud quotes about 27% low; the 30% buffer is chosen to cover that, and `cost.json` will say whether it did.
- [RISK-04](../risks.md#risk-04) Real data leaks. Privacy is enforced before the estimate (REQ-008-03). Core events hold no row values (REQ-008-23). Backend log lines are tagged `source = "backend"` so surfaces can withhold them; the MCP server will when backend events arrive (M1).
- [RISK-14](../risks.md#risk-14) Backend API drift. Backend errors are mapped at the worker boundary (REQ-008-25), so core does not depend on vendor error shapes.
- Crash between the ledger write and the worker start. The job stays `queued` with no `worker_pid` and no heartbeat. `refresh` fails it as `worker_lost` and settles at the reservation (REQ-008-22).
- The worker dies after `backend.submit` returned a handle. `refresh` calls `backend.cancel(handle)` best effort (REQ-008-22). A vendor job that cannot be cancelled keeps costing; the reservation is settled at its full amount so the cap stays honest. Paid backends must pair this with a vendor-side limit (Q-008-1).
- Two processes call `refresh` on the same dead job. Both append events through the file lock. The second sees the terminal state and does nothing, because `refresh` re-reads events under the project lock before it acts (REQ-008-28).
- Clock goes backward. `seq`, not `ts`, orders events.
- Ledger edited in SQLite by hand. Triggers block `UPDATE` and `DELETE`. Someone who drops the trigger breaks the hash chain, which `ledger show` verifies (REQ-008-07). This is tamper evidence, not prevention.
- Worker pid reused by another process. The heartbeat file also holds a timestamp, and `refresh` treats a live pid with a stale heartbeat as lost.

## 5 Out of scope

- Paid backends, vendor quotes and HTTP fixtures (SPEC-009 M1 items).
- A daemon or queue service. ADR-015 rules out a daemon in M0.
- Event streaming over HTTP or SSE (SPEC-013, M4).
- Retry policy. M0 does not retry a failed job. The caller resubmits.
- More than one local training job at a time. M0 does not queue; a second `run start` starts a second worker (M1 builds the queue if needed).
- Multi-job pipelines and task chaining (M3).

## 6 Open questions

- **Q-008-1** Paid backends need a vendor-side limit in addition to the worker's cap watch. Resolved as REQ-009-29 (M1): a paid backend must declare `supports_vendor_cap` and pass the cap on. The poll overshoot of an uncapped vendor is accepted for M0 and recorded under RISK-03. Owner: coordinator. Due: before the first paid backend (M1).
- **Q-008-2** Notes for the M1 slice that builds this spec (from R-02, F-02-09): its `Reads` must include SPEC-002, SPEC-003, SPEC-001 section 1.7 and SPEC-009 section 1.2; define `EventDraft` and `LedgerSummary` (money as 6-place strings) before building the writer; list `subledger.jobs.worker` in its owned files; state in its tests that fixtures use a small train and dev Parquet pair; say that `refresh` makes no backend call except the best-effort cancel for an orphan. Owner: coordinator. Due: when the trigger fires.
