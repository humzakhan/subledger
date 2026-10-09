# Temporal synthetic dataset build

Status: implementation authorized 2026-10-09; source review and limited authoring
checks, with the full local pilot owned by the operator. Existing pilot APIs stay
available. This document freezes interfaces before parallel work.

## Delivery boundary

Build a self-hosted local Temporal service with PostgreSQL and optional UI,
Python workers, a bounded single-writer dataset coordinator, reproducible scenario
recipes, reference-format profiles, reviewed packaged layouts and scan variants,
actual PDF/OCR evidence alignment, and incremental permission-checked releases.
Temporal coordinates domain code; it does not replace generation or extraction.
No private statement or derivative enters this hosted checkout or T3 prompts.
No hosted LLM, cloud runtime, authenticated banking, training, or internet scout.

The user requests Sonnet 5.5 and GPT-6.1-Sol medium for implementation, Opus 5.5
medium for reviews, autonomous decisions, and a four-to-six-hour delivery target.
Use one root plus at most three active implementation/review threads. Six
implementation threads run in independent app-bound worktrees. Three focused
review portfolios cover domain correctness, Temporal reliability, and security.
Only triggered portfolios review each cut; unaffected approvals carry forward.
No tests are authored. Account workload isolation is still unavailable, so no
application, rendering, OCR, model, service stack, lint, or type-check execution.
Dependency resolution/installation, syntax authoring checks, and source review
are allowed. Never call an unrun build or pilot a pass.

## Acceptance and ownership

| Requirement | Owner | Exact surface | Evidence before delivery |
| --- | --- | --- | --- |
| Local durable orchestration, deterministic workflows, finite retries, cancellation, bounded history and local deployment | D, GPT-6.1 medium | `src/finlab/orchestration/`, `infra/temporal/`, `docs/temporal.md` | Temporal/reliability source review; operator runbook |
| One writer, bounded activity queue, attempt lifetime and cancellation, local readiness | E, GPT-6.1 medium | `src/finlab/coordinator.py`, `store.py`, `batch.py`, `platforms/`, `docs/coordinator.md` | Independent security/reliability source review |
| Compact recipes, lazy case expansion, exact fictional arithmetic, optional local wording integration | B, Sonnet medium | `src/finlab/synth/recipe.py`, `scenarios.py`, `wording.py`, `truth.py`, `docs/scenarios.md`, `configs/scale-recipe.example.json` | Domain source review; no generated-data claims |
| Reference profiles and optional prefetched local OCR evidence | A, GPT-6.1 medium | `src/finlab/formats/`, `intake.py`, `ocr.py`, `docs/formats.md` | Evidence/privacy source review; no inspected-bank claim |
| Packaged template registry, bounded rendering and scan variants | C, Sonnet medium | `src/finlab/synth/render.py`, `layouts.py`, `assets.py`, `templates/`, `variants.py`, `docs/templates-variants.md` | Domain/security source review; no fabricated human approval |
| Incremental release shards, grouping/permission gates, coverage and alignment | F, GPT-6.1 medium | `src/finlab/release.py`, `evaluate.py`, `synth/align.py`, `shards.py`, `docs/scaled-release.md` | Domain source review; exact immutable selections |
| Shared contracts/config/CLI, dependencies, service bridge and integrated runbook | Root | `contracts.py`, `config.py`, `cli.py`, `worker.py`, `synth/service.py`, `pyproject.toml`, `uv.lock`, shared docs | Triggered reviewer approvals and exact pushed Git SHAs |

One writer per file. Workers commit only owned paths in their branch, do not push
or merge, do not spawn other workers, and send early typed API handoffs. Root owns
shared contracts, integration, conflict resolution and publication. No test fleet,
new service framework, general plugin system, or second orchestration product.

## Frozen boundaries

### Coordinator and Temporal

`RuntimeCoordinator(config, handlers, *, max_pending=...)` owns a dedicated
thread and serialized `LocalStore.session` access. A handler has the signature
`handler(session: StoreSession, payload: dict) -> dict`. Its public asynchronous
boundary is `execute(command: str, payload: dict, *, request_id: str | None = None)
-> dict`, plus explicit startup/shutdown and cancellation. The command map is
supplied by the root integration module, not dynamically loaded from documents.
Persist stable receipts or stage identities for retries; a fresh Temporal run ID
must not bypass domain idempotence. A cancelled activity is not proof that its
underlying job died. Confirm scoped cgroup termination before accepting output or
allowing retry. Keep one confined physical PDF/OCR/render job by default. Scaling
case count and resumability must work independently of higher concurrency.

Temporal activities receive and return versioned opaque IDs, artifact hashes,
numeric counts and code-like states only. File paths, PDF/OCR text, account labels,
truth, annotations and financial values never enter workflow history or errors.
Activities call the coordinator and heartbeat while waiting. Workflows are thin,
deterministic and use finite retries, nonretryable input/permission errors,
bounded windows and Continue-As-New only after outstanding children complete.
Four workflow boundaries: format registration, real statement, dataset batch,
and release. Durable signals carry selected approval artifact IDs, not booleans
that could manufacture human review. Pauses occur between stages. Missing media
is a recoverable waiting/blocked state, never automatic store initialization.

### Recipe and scale

`load_recipe(path) -> DatasetRecipe`, `recipe_identity(recipe) -> str`,
`iter_cases(recipe, *, start=0, stop=None) -> Iterator[RecipeCase]`, and
`generate_scenario(case, *, currency_snapshot: dict) -> SyntheticTruth`.
Recipes describe a bounded family list, each fixed to one split and group, plus
case counts and scenario ranges. Case/parent IDs and seeds derive from recipe
identity, family and ordinal. Do not allocate a list of every case or every PDF.
Freeze the immutable recipe and family/group/split mapping before augmentation.
All variants of a parent and all correlated profiles/templates stay together.
Keep the existing 24-case pilot contract backward compatible. Currency support
comes from the selected immutable snapshot, not a claim about all currencies.
Money/date/product arithmetic belongs to code. A local wording adapter may change
fictional descriptions only; accepted output is cached with model/prompt/version
identity. The deterministic built-in wording path remains fully usable offline.

### Formats, templates, variants and evidence

Reference-format profiles are local artifacts derived from access-permitted real
PDF evidence. They contain layout geometry and opaque metadata, not private
financial contents. A profile is a proposed format, not an automatically approved
rendering template. The local operator registers grouping and template review.
Packaged templates stay trusted code. No arbitrary reference PDF HTML/CSS is
executed. Renderer asset allowlists, bounds and escaped descriptions remain.
Native and raster derivatives are passed through actual confined intake. Optional
OCR uses prefetched pinned local artifacts, no remote services or automatic model
downloads. Geometry references come from the rendered/decoded document. If OCR
or cropping loses a value, visible targets stay unresolved; truth stays separate.

### Shards and publication

Incremental release consumes exact `ReleaseSelection` entries in bounded shards,
reuses existing permission/review/task gates, and publishes immutable objects
before catalog references. A frozen compact recipe records global family/parent
membership; per-case legacy manifests may be used for backwards-compatible pilot
generation but cannot allow cross-shard group leakage. Shard manifests record
their input hashes, split/task/purpose, exclusions and coverage. Final dataset
manifest references shards instead of concatenating the entire dataset in memory.
No partial/cancelled release is represented as completed.

## Integration order and done gate

1. Wave one: D Temporal, E coordinator/runtime, B recipes/scenarios.
2. As slots open: A profiles/OCR, C templates/variants, F sharded release.
3. Root wires dependency/config/CLI/service changes against the frozen APIs.
4. Review exact integrated cuts; fix material findings once and re-review the
   affected delta. Optional polish goes to the documented follow-up list.
5. Publish only approved logical cuts to `main`; push after every commit and
   verify origin SHA. Record handoff SHA, reviewed SHA and integration SHA.
6. Mark each thread DONE only after its scope is approved, integrated, pushed,
   and its ledger entry is complete. Settle the exact T3 thread ID with the app
   tool, verify settlement, retain worktree/history. Root remains active through
   the final integrated handoff.

Operator closeout provides installation, local Temporal deployment, runtime
prefetch/provisioning, one-format pilot, larger bounded batches, approval/release,
pause/cancel/resume and missing-drive recovery commands. Runtime evidence remains
the user's local pilot; source approval does not prove generated-PDF quality,
throughput, bank coverage, or private processing isolation.
