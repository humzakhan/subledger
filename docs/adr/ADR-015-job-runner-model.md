# ADR-015 Job runner model

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner and coordinator (`plans/planning-brief.md` section 14, D1, D5). Recommended by the planning run, amended and accepted 2026-12-21.
- Serves: OUT-05, OUT-06
- Related: ADR-003, ADR-007, ADR-016, SPEC-008, RISK-03, RISK-06, R-02 (F-02-05, F-02-10)

## Context

Training and scoring jobs take minutes to hours. The CLI returns a `job_id` at
once and the user (or agent) follows it with `job status | wait | cancel |
events`. The runner has to:

1. Keep running when the CLI command that started the job exits.
2. Cancel reliably, including killing a local training process that holds GPU or
   unified memory.
3. Release memory when a job ends. Training libraries do not always return it.
4. Survive crashes of the CLI, sidecar or machine, and leave a correct job and
   cost state afterwards.
5. Enforce the budget cap while the job runs (OUT-06).
6. Work the same on Mac, Windows and Linux (M5), and under the desktop sidecar.
7. Not require infrastructure like Temporal, which was built before a model
   worked in earlier private work (RISK-06).

## Options considered

| Option | For | Against |
|---|---|---|
| A. **Subprocess per job**, started detached by the core. State lives in `events.jsonl` (append-only) and SQLite. A heartbeat marks it alive | Crash isolation: a job crash does not take down the core. Memory returns to the OS at exit. Cancel is a signal. Survives the CLI exit. No extra infrastructure. Same on every OS (process APIs differ, wrapped in one module) | Process management code (spawn, detach, heartbeat, orphan detection) to write and test. Needs a protocol between core and worker |
| B. **In-process** threads or asyncio inside the core | Simplest to build. Easy debugging | Dies with the CLI. Cancel is cooperative and unreliable in native training code. Memory is not released. One crash takes down everything. The CLI must stay alive for the whole job |
| C. **Long-lived daemon** with a job queue | Central scheduling. Natural fit for a desktop app | A new service to install, update and secure from M0. Against RISK-06. The CLI would need to start or find the daemon |
| D. **External orchestrator** (Temporal, Celery, Ray) | Mature durability and retries | Heavy infrastructure before any proof. Not local-first friendly. Rejected by lessons from prior work |
| E. **OS schedulers** (launchd, systemd, Task Scheduler) | Survive reboots | Three platform integrations. Poor visibility and cancel |

## Decision

Use **a subprocess per job** (option A), behind a small `JobRunner` interface with
two implementations: `SubprocessRunner` (the default) and `InlineRunner` (tests
and tiny local operations only).

Design:

1. `job submit` writes a job record, applies the privacy and budget gates and
   reserves cost. It then starts a detached worker, `subledger worker <job_id>`
   (hidden command), in its own session and returns `job_id`.
2. The **worker is core code**. It calls the backend adapter, writes typed
   events to `runs/<id>/events.jsonl`, writes a heartbeat, enforces the in-flight
   cost cap and reconciles the ledger at the end, including after failure and
   cancel. If the starting CLI has exited, the job is still reconciled.
3. **`events.jsonl` is the source of truth for job state.** The SQLite index is a
   cache that the core refreshes by replaying events. Workers do not write to the
   index directly, so there is one SQLite writer.
4. **Cancel:** `job cancel` sets a cancel marker and sends SIGTERM (Windows:
   the equivalent), waits a grace period, then SIGKILL. The worker also calls
   `backend.cancel` for remote jobs. Reconciliation still runs.
5. **Orphans:** on every core start and on `job status`, a job with a stale
   heartbeat and a dead process is marked `failed` with reason `worker_lost`, and
   its reserved cost is reconciled conservatively (the reservation stays held
   until a human clears or the vendor reports actuals).
6. **Concurrency:** the hardware profile and backend capabilities set limits.
   Default: one local training job at a time, and a configurable number of cloud
   jobs in flight, within budget.
7. **No daemon in M0.** The desktop sidecar acts as a supervisor in M4 by
   calling the same functions. It does not change the model.

## Consequences

- The core, CLI and sidecar all use the same job protocol: the events file and the
  heartbeat.
- A testable fake worker and the `InlineRunner` keep the test suite fast and
  deterministic.
- Process control differs on Windows. A small platform module hides it. The M5
  milestone covers it.
- A machine reboot kills local jobs. They are marked `worker_lost` and can be
  resubmitted idempotently. Resumable training is a recipe feature, not a runner
  feature.
- If a daemon later proves necessary (for example for many parallel cloud jobs),
  it replaces `SubprocessRunner` behind the same interface, and needs an ADR.

## Amendment (D5, 2026-12-21)

This amendment answers R-02 F-02-05 and records where SPEC-008 departs from the
design above. Where the amendment and the numbered design conflict, the amendment
wins.

1. **M0 runs jobs in process** with the `InlineRunner`. M0 trains a linear model in
   seconds at zero cost, so a detached worker would prove nothing (ADR-016). The
   `SubprocessRunner`, heartbeat and orphan handling are built in **M1**. The
   **trigger** is the first job expected to run longer than about a minute (MLX
   LoRA in M1).
2. **Departures recorded from SPEC-008.**
   1. The worker is started as `python -m subledger.jobs.worker`, not a hidden
      `subledger worker` command. Both call the same function. SPEC-008 names the
      module.
   2. A job whose worker is lost is **settled at its reservation**, not held until
      a human clears it. Settling at the reservation is the conservative amount
      (the most that could have been spent) and needs no human step. If the vendor
      later reports a lower actual cost, reconciliation corrects the ledger.
   3. **Cancel** in M0 is a marker file read by the runner. With the detached runner
      (M1), `job cancel` also sends SIGTERM, waits a grace period, then SIGKILL, as
      item 4 of the design says.
3. **Lost-worker rule.** A worker is lost when its heartbeat is stale, whatever the
   process ID says, because process IDs are reused. This resolves R-02 F-02-10(b).
4. **Concurrency.** The default is one local training job at a time, and a
   configurable number of cloud jobs within budget. This answers SPEC-008 Q-008-2.
5. The ledger hash chain, budget reservation and the paid-backend cap are deferred
   to the first paid backend (ADR-016). A poll-based cap can overshoot by one poll
   interval, so a paid backend must pass the job cap to the vendor or be refused
   (recorded under RISK-03).

## Open questions

- Exact heartbeat interval and the orphan timeout. Owner: SPEC-008 author, due M1.
