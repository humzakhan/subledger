# Bounded runtime coordinator

`RuntimeCoordinator` bridges asynchronous local orchestration to one dedicated
store owner thread. It opens an existing `LocalStore.session(write=True)` in
that thread **per request**, rechecks volume/dataset binding, completes the
handler and receipt publication, then closes SQLite and releases the OS lock
before delivering the result. Idle time and Temporal approval waits hold no
store lock. Existing operator review/approve commands can write between jobs.
No absent drive/store is initialized automatically.

This code is authored and source-inspected only. No application, CLI, PDF/OCR,
rendering, container, service, probe, test, lint or type-check workload was run.
Independent security/reliability review and operator execution are separate
integration gates; throughput and confinement behavior remain unmeasured.

## Public integration API

```python
RuntimeCoordinator(
    config: AppConfig,
    handlers: Mapping[str, Callable[[StoreSession, dict], dict]],
    *, max_pending: int = 8,
)

coordinator.start() -> RuntimeCoordinator
coordinator.close() -> None
await coordinator.astart() -> RuntimeCoordinator
await coordinator.aclose() -> None
await coordinator.execute(command: str, payload: dict,
                          *, request_id: str | None = None) -> dict
await coordinator.inspect_readiness() -> dict
coordinator.status() -> dict
```

Both `with` and `async with` manage startup/shutdown. Each instance has one
lifetime; create a new instance after shutdown or a blocked state. Startup
briefly opens/closes a session to check the existing store; it performs no worker
readiness inspection or recovery. Async lifecycle waits keep the event loop
available. Shutdown requests cancellation for active/queued commands and joins
the owner thread; a timeout is never treated as proof of worker death.

The command map is finite trusted root integration code, copied at construction,
with at most 64 names matching `[a-z][a-z0-9_-]{0,63}`. There is no document-driven
plugin loading. Handlers remain synchronous, use only their supplied session,
and never retain it, launch unmanaged work, or pass it to another thread.
Existing `process_document` and `run_worker` calls retain their defaults.

`max_pending` counts active plus queued operations, including readiness
inspection. It is bounded from 1 to 1024; the default is 8. Admission above the
bound fails immediately with `coordinator_busy`. The caller must use finite
backoff and bounded workflow windows; this is not an unbounded waiting queue.
The owner runs one request and one confined physical worker at a time.

## Handler and receipt contract

Root owns each command's schema, permissions, opaque IDs, and safe result summary.
Activity payloads/results contain IDs, hashes, indexes, counts, versions and
code-like states only. Do not pass financial values, paths, truth, OCR text or
annotations into Temporal history. The generic JSON bound does not establish
privacy or financial correctness. Exceptions cross the async boundary only as
finite allowlisted codes and constant messages; original exception strings,
causes and tracebacks stay out of returned failures.

Payloads/results are detached JSON objects, at most 1 MiB encoded, depth 32 and
65,536 nodes. Keys must be strings; nonfinite floats, invalid Unicode, non-JSON
objects and integers larger than 256 bits fail. Receipt envelopes, including
their object dependencies, also fit 1 MiB. Use incremental per-case operations
and release shards rather than a giant list of cases or PDFs.

A supplied request ID must match `[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}`. Choose a
stable domain operation ID independent of Temporal run IDs. Include command
contract/version and immutable semantic inputs in the ID/payload. A handler or
configuration change that changes the requested operation requires a new
versioned operation identity. `request_id=None` explicitly disables durable
coordinator replay, so domain stage identities must still support retries.

The coordinator hashes the request ID for its immutable named-object key. Before
calling the handler, it publishes a request binding under `runtime-requests-v1`
containing the command/payload fingerprint. Same ID with different command or
payload produces `request_conflict`, including after a failed handler. No raw
payload or request ID is persisted in that binding.

Handlers must durably publish/commit their domain artifacts before returning.
The session tracks up to 4096 hashes of objects actually read, verified or
published during the command. Before storing a success receipt under
`runtime-receipts-v1`, the coordinator verifies those objects, checks cancellation
and storage binding, then publishes the immutable JSON and commits its named
reference. Replay verifies the request binding, receipt bytes and each dependency
before returning the original detached result. Objects mentioned only in a
summary must also be verified through the session by the handler. Handlers must
verify transitive references when the command needs them; this ledger is not a
general recursive artifact-schema interpreter.

`domain_receipt_commands` defaults to `release.shard` and `release.finalize`.
Those handlers own immutable streamed shard receipts and indexes. They retain
the same request/payload binding, capacity, cancellation and owner-thread rules,
but bypass the coordinator's flat success cache and 4096-object dependency list.
On replay the domain handler verifies its registered spec/approval and shard
objects; finalization still streams every audit and rechecks current permissions,
review/evidence/normalization gates. No shard-size reduction or permission-check
removal is needed for larger recipes. A custom handler using this policy must
provide equally durable idempotence and verified replay itself.

Returned `status` values `failed`, `blocked`, `cancelled`, `canceled`, `waiting`,
`review_required`, `pending`, `running` and `paused` are not success receipts. A handler may return a durably
completed `partial` result, or a success summary without a `status` field.
Unsuccessful handlers should raise a `FinlabError` or return an explicit
incomplete status. Never return a bare success-shaped summary for failed work.

Filesystem publication and domain catalog commits are not atomically combined
with the receipt. A crash/cancellation after domain publication and before its
receipt can cause handler replay. Handlers must use existing exact stage/named
identities to reuse verified publication. Orphaned immutable objects/staging are
preserved; this implementation does not clean them up automatically.

## Cancellation and recovery

`StoreSession.cancellation_event: threading.Event | None` is scoped to a request;
`session.check_cancelled()` raises `command_cancelled`. Handlers should call it
between bounded cases/stages. It deliberately does not prohibit cleanup and
recovery writes through `guard()`.

`run_worker(..., cancellation_event: threading.Event | None = None)` defaults to
the session event. Checks cover input setup, startup handshake, completion
polling, output copying, and successful attempt publication. Cancellation follows
the existing scoped unit/cgroup termination path. Accepted output is copied only
after death confirmation. Finishing/retaining the durable attempt precedes unit
metadata release; prepared/running recovery, fixed-inode output binds,
bubblewrap/seccomp and startup inspection guards remain in place.

Cancelling `execute` sets the request event and waits for the owner to finish,
even through repeated task cancellation. It never cancels only an asyncio or
concurrent future. Queued cancellation is scoped to that request and may wait
for an earlier active request. A non-cooperative handler cannot be forcibly
killed as a Python thread; it must finish before shutdown/cancellation returns.

| Condition | Observable result | Recovery |
| --- | --- | --- |
| Queue full | `coordinator_busy`; no request binding or handler work | Finite caller backoff |
| Store temporarily locked by operator | `store_busy`; no concurrent writer | Retry after operator session ends |
| Same ID, changed input | `request_conflict`; no handler invocation | Use corrected domain operation identity |
| Known failed/incomplete handler | No success receipt | Retry same request against domain stage guards |
| Cancellation with confirmed worker death | Awaited cancellation; failed attempt retained | Retry same stable request ID |
| Worker death cannot be established | `recovery_blocked`; admission stops; no accepted output/receipt | Explicit owned-attempt recovery before restart |
| Storage disappears or integrity fails | Coordinator blocked; queued commands fail safely | Restore correct media/binding and inspect/recover |
| Crash after publication, before receipt | Existing domain artifacts may remain | Exact domain cache/recovery then same-ID replay |

When death cannot be established, `execute`, `close` and `aclose` report
`recovery_blocked`; they do not report terminal cancellation as successful
termination. No later queued request executes on that coordinator. The existing
unfinished-attempt guard also prevents another launcher from skipping recovery.
No root grants, broad process killing, active-session changes or implicit
operator abandonment are introduced.

## Readiness, capacity and task extension

`status()` is memory-only lifecycle/capacity state and always labels confinement
readiness `NOT_INSPECTED`. `inspect_readiness()` explicitly queues the existing
metadata inspection and returns `INSPECTION_ONLY`, `verified=false`, policy and
runtime hashes, and `job_inspection_required=true`. It launches no PDF task or
capability probe. Inspection does not prove execution; every real job still has
its startup confinement gate.

Before input import and again before attempt creation,
`session.require_worker_capacity()` checks available blocks through the anchored
store descriptor. It requires `max_pdf_bytes + 4 * max_worker_output_bytes` free
bytes to account for bounded input/staging/accepted/publication copies. This is
a conservative gate, not a reservation, quota, disk-usage measurement or guarantee
against later exhaustion. It creates/deletes nothing and reports
`storage_capacity_low` if insufficient.

Trusted `runtime.INPUTS` maps task/input names to media types; `runtime.OUTPUTS`
maps task/output names to fixed filenames. This cut implements only `intake`
(`original` PDF to `evidence.json`) and `render` (`truth` JSON to `statement.pdf`).
Root may extend both finite maps together with `worker.py` to add `ocr`
(`original` PDF to evidence) and `variant` (`original` PDF to PDF). Input mount
inspection and attempt task admission derive from those maps. A map entry alone
does not implement a worker/backend. Never derive task declarations from
untrusted data. Cache identities for render/other jobs must include the observed
runtime and executor policy identity alongside exact input/version dependencies.
