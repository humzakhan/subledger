# Local Temporal orchestration

This implementation is authored, not runtime-validated. **NO EXECUTION PERFORMED**:
no tests written, service stack started, application/CLI run, PDF rendered, OCR/model
invoked, or lint/type workloads executed. OVH execution remains blocked by the
account isolation restriction. These commands are for the operator's authorized
local machine, after runtime storage and process confinement are provisioned.

Temporal durably sequences existing domain commands; SQLite and immutable artifacts
remain the domain source of truth. Temporal PostgreSQL is separate from the dataset
store. No private paths, PDF text, fictional truth, financial values, annotation
content or human names belong in workflow inputs, results, signals, IDs or failures.

## Local deployment

1. Install Docker Compose on the local machine under its own authorization. Prefetch
   the images and locked Python `orchestration` extra during networked setup. Do not
   install/start Docker on this coding host. Compose pins multi-platform image
   digests retrieved from Docker Hub registry metadata on 2026-10-09. Record
   pulled platform digests locally during prefetch; no image was run here.
2. Copy `infra/temporal/env.example` to a local file outside this checkout, set a
   random PostgreSQL password and mode `0600`. Store Docker's volume on encrypted
   local storage. Docker environment variables contain this local secret; do not
   collect inspect output in coding-agent logs.
3. Start PostgreSQL and Temporal on that machine:

   ```sh
   docker compose --env-file /local/operator/temporal.env -f infra/temporal/compose.yaml up -d postgresql temporal
   ```

   Optional UI:

   ```sh
   docker compose --env-file /local/operator/temporal.env -f infra/temporal/compose.yaml --profile ui up -d
   ```

4. Use `bootstrap_namespace(TemporalSettings())` once through the root CLI or a
   local Python entry point. Registration is explicit; ordinary worker startup
   never initializes missing domain storage or namespaces. After service readiness,
   a namespace becomes available asynchronously; reconnect/retry startup locally
   if the newly registered namespace has not propagated yet.
5. Start the root's main worker only after it opens the configured coordinator and
   writer lock. Do not start a second Temporal worker against the same data root.
   The UI is available at `http://localhost:8080`, gRPC at `127.0.0.1:7233`. Stop with
   `docker compose ... stop`; do not use `down -v` unless intentional destruction
   of all Temporal history is authorized.

`compose.yaml` uses PostgreSQL 16.10, Temporal auto-setup 1.29.1 and optional UI
2.34.0. PostgreSQL has no published port; gRPC/UI bind loopback only.

The [upstream image repository](https://github.com/temporalio/docker-builds)
deprecates auto-setup. This pinned image is a local development bootstrap, with
schema initialization included; production deployment and upgrades need an
explicit server/schema setup rather than relying on this helper indefinitely.
Docker Engine 28 or newer is required for the documented localhost port isolation
([Docker's published-port warning](https://docs.docker.com/engine/network/port-publishing/)).
PostgreSQL stays on an internal bridge; only Temporal/UI also join a host-facing
bridge for published-port compatibility. That bridge also allows outbound
connectivity for Temporal/UI. They receive only opaque metadata; their network
is not the private processing policy. Local Docker bindings and network
configuration require operator inspection on the actual platform. This development auto-setup
image initializes/upgrades Temporal schemas; do not point it at an existing
production database. Pin digests, back up PostgreSQL, and review schema upgrade
compatibility before changing server images. Resource limits are declarations,
not measured usage or a workload isolation guarantee.

The Compose stack has no domain worker container and mounts no private dataset
root. The root worker stays in the separately confined local runtime. It needs
local gRPC connectivity to Temporal; PDF/OCR/model subprocesses must deny outbound
network access. Temporal/UI receive opaque metadata only. The stack does not
establish the separate OS identity or enforce private processing confinement.

## Integration APIs

The optional SDK is `temporalio==1.34.0` (root owns `pyproject.toml`/`uv.lock`).
`finlab.orchestration.__init__` imports no SDK or domain modules.

```python
from finlab.orchestration.settings import TemporalSettings
from finlab.orchestration.models import WorkflowRequest
from finlab.orchestration.client import (
    bootstrap_namespace, connect, start_workflow, signal_workflow,
    query_workflow, cancel_workflow,
)
from finlab.orchestration.worker import run_worker, create_worker

settings = TemporalSettings()  # loopback:7233, finlab, finlab-domain-v1
# Explicit setup (local operator only): await bootstrap_namespace(settings)
# Runtime: client = await connect(settings)
# await run_worker(settings, already_started_coordinator)
```

`TemporalSettings(address, namespace, task_queue, max_concurrent_activities=1,
namespace_retention_days=7)` rejects any activity capacity other than one. Namespace
retention applies only at creation; bootstrap preserves an existing namespace.
`create_worker(client, settings, coordinator) -> Worker` supports a root-owned
shutdown loop. `run_worker(settings, coordinator) -> None` connects and awaits
`Worker.run()`. Neither function starts/closes the coordinator. Root must own its
OS lock, coordinator startup, stop admission, await job termination/quarantine,
and finally close the coordinator. Temporal's 60-second graceful-shutdown period
is not proof that a subprocess died.

`start_workflow(client, kind, request, workflow_id, settings)` returns the Temporal
handle; `kind` is `format`, `statement`, `dataset` or `release`. IDs are local opaque
catalog identities (1–128 ASCII letters/digits/underscore/hyphen), never paths or
names. The workflow ID reuse policy rejects an already-used ID. Resume a paused
workflow with a signal; to recover a failed or cooperatively cancelled workflow,
start a new opaque workflow ID from its committed cursor. Domain stage receipts
prevent repeated side effects across this new execution.

`WorkflowRequest` is a frozen dataclass with version `1`, optional `document_id`,
`recipe_id`, `release_id`, `artifact_sha256`, `approval_artifact_sha256`, `start`,
`completed_count`, `shard_count`, `window_size=32`, `paused=False`. Batch/release
Continue-As-New carry only these bounded cursors and control state. IDs/artifact
hashes must have been registered locally before starting the workflow.

| Kind / versioned workflow name | Required request fields | Domain stages |
| --- | --- | --- |
| `format` / `finlab.FormatRegistration.v1` | `document_id` | Propose `format.register`, wait for receipt SHA, call `format.register` with receipt |
| `statement` / `finlab.RealStatement.v1` | `document_id` | `document.process` |
| `dataset` / `finlab.DatasetBatch.v1` | `recipe_id` | `recipe.freeze`, bounded `recipe.window`, sequential `synth.case` |
| `release` / `finlab.Release.v1` | `release_id`, `artifact_sha256` (selection), `shard_count` | Wait for reviewed template receipt, sequential `release.shard`, `release.finalize` |

A batch does not require approval to produce fictional fixtures. Release domain
gates require genuine registered template review and release permissions. The
release selection artifact hash and approval receipt hash identify different
artifacts. Root registers `recipe_inputs` and `release_spec` in the local catalog;
Temporal never receives their file paths or selections. Root must bind release
specification to exact recipe, selection, shard count and approval subject, and
reject attempted changes under an existing ID.

## Wire commands and bounded results

Activities receive `CommandEnvelope(version=1, command, payload, request_id)`.
The request ID is `stage_` plus SHA-256 of canonical JSON containing version,
command and validated payload. It never includes Temporal workflow/run/activity
IDs. Coordinator idempotency must also check persisted immutable domain identities;
a request hash alone does not prevent two changed payloads targeting one stage.

| Command | Exact payload |
| --- | --- |
| `format.register` | `document_id`, optional `approval_artifact_sha256`, `profile_artifact_sha256` |
| `document.process` | `document_id` |
| `recipe.freeze` | `recipe_id` |
| `recipe.window` | `recipe_id`, `start`, `limit` (1–64) |
| `synth.case` | `recipe_id`, `case_index` |
| `release.shard` | `release_id`, `shard_index`, `approval_artifact_sha256`, `artifact_sha256` |
| `release.finalize` | `release_id`, `approval_artifact_sha256`, `artifact_sha256` |

Window results are exactly `{case_indices: [integers], next_start: integer,
total_count: integer}` plus optional safe result fields. Each window must be the
contiguous range `[start, min(start+limit,total_count))`, at most 64 indices. The
workflow rejects gaps, duplicates, invalid totals and non-progressing cursors.
One activity is outstanding per workflow and one activity is admitted by the
worker globally. There are no child workflows to abandon. Batch continues as new
after at most 16 windows, 256–319 cases (last complete window can cross 256), or the
server history hint; release continues after at most 16 shards or the hint. Both
drain handlers and finish all activities before continuing. Ledger/receipts and
shard artifacts stay in domain storage instead of accumulating in workflow state.

`safe_result` rejects unknown fields and nested content. Allowed IDs include
`document_id`, `profile_id`, `recipe_id`, `case_id`, `artifact_id`, `release_id`,
`shard_id`, `receipt_id`, `ledger_id`, `attempt_id`, `profile_artifact_id`,
`case_result_artifact_id`, `render_manifest_id`, `evidence_artifact_id`,
`draft_artifact_id`, `alignment_manifest_id`, `alignment_record_id`,
`shard_artifact_id`, `manifest_artifact_id`. Hashes are lowercase 64-character
SHA-256; numeric counters are nonnegative integers bounded by one billion. `counts`
is a bounded dictionary of the numeric counter names declared in `models.py`.
`status`/`state` and `error_code` use finite vocabularies; no free-text message is
accepted. Registration producers are responsible for issuing opaque IDs: lexical
checks alone cannot detect a financial value deliberately encoded as an ID.

## Approval and operational controls

`signal_workflow(client, workflow_id, signal, approval_artifact_sha256='')`
supports `pause`, `resume`, `cancel`, `approve`. The approval signal requires a
well-formed SHA of a **pre-existing actual human-review receipt**. The first valid
SHA is selected durably; subsequent approval signals do not replace it. Domain
handlers verify receipt existence, exact profile/document/template subject,
operator-declared review claims and relevant permissions. A signal never creates
a review receipt or proves review. Rejected receipt selection fails closed;
recover under a new workflow ID with a correct locally registered receipt.

`query_workflow(client, workflow_id)` returns `state`, `completed_count` and a
boolean `paused`. Pause takes effect at the next stage boundary.
An activity already running completes and publishes according to domain rules.
The cooperative `cancel` signal also stops at the next boundary, returning state
`cancelled`, and does not represent a partial release as completed.

`cancel_workflow(client, workflow_id)` sends native Temporal cancellation to stop
an active activity. The activity requests cancellation of `coordinator.execute`
and waits for its cleanup; workflows use `WAIT_CANCELLATION_COMPLETED`. Heartbeats
are emitted every five seconds while waiting, with only stage identity and state.
Heartbeat timeout is 30 seconds, activity start-to-close 45 minutes and
schedule-to-close three hours. These durations detect lost work and bound Temporal
retry scheduling; they do not terminate subprocesses. The coordinator must retain
stage ownership/quarantine until scoped physical termination is confirmed, before
allowing any retry or output publication.

Retries are finite (20 attempts, two-second exponential backoff capped at
30 seconds, about eight minutes of backoff). Coordinator/store busy and storage-unavailable codes may retry; invalid input/result,
permission/review failures, conflicts, unsupported commands, uncertain termination
and unknown domain failures are nonretryable. Workflow automatic retries are not
enabled. Missing storage never initializes a substitute store: restore the same
local storage identity before recovery. Keep committed receipts, resume cursor
from the ledger, then start a new workflow ID if the original has failed.

## Replay, failures and retained evidence

Workflow imports contain only Temporal primitives and deterministic pure models.
The models module is explicitly passed through; no coordinator/domain imports are
passed through. Worker uses the SDK's default sandbox restrictions. There are no
prior deployed histories to patch in this first v1 implementation. Future changes
to command ordering, queue routing or signal schemas require a new workflow name
or an explicit patch migration preserving retained v1 history. Never disable the
sandbox to silence a replay problem.

The client installs `SafeFailureConverter`; the activity raises payload-free
code-only errors without exception chaining. Failure conversion removes free-text
messages, stack paths, nested details and encoded attributes while preserving
SDK cancellation/timeout metadata. Do not add logging of coordinator payloads,
raw exceptions or activity results. Use fixed client/worker identities. Never put
sensitive identifiers in Temporal memo, search attributes or workflow IDs.

Back up Temporal PostgreSQL consistently with its own tools and domain storage
with the coordinator's snapshot/object-copy protocol. These are separate recovery
surfaces; copying a running PostgreSQL volume is not a consistent backup. Domain
artifacts and receipts are retained beyond Temporal namespace history expiry.

Primary references consulted: [Python SDK source](https://github.com/temporalio/sdk-python),
[Continue-As-New](https://docs.temporal.io/develop/python/workflows/continue-as-new),
[message passing](https://docs.temporal.io/develop/python/workflows/message-passing),
and [official PostgreSQL Compose example](https://github.com/temporalio/docker-compose/blob/main/docker-compose-postgres.yml).
Installed 1.34.0 source signatures were inspected without importing or executing
the SDK. Server/UI image choices follow the official Compose example's explicit
versions; compatibility, local connectivity, cancellation, replay and actual
private runtime isolation remain unexecuted operator verification.
