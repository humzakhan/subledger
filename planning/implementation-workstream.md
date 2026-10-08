# Local dataset pilot implementation workstream

Started 2026-10-08 23:00 UTC. Target integration/review: 2026-10-09 04:00 UTC.
Hard stop: 2026-10-09 06:00 UTC. Finish sooner when the authored scope and code
review are complete. The user requires no new tests and no validation runs.
All code remains execution-unverified until the user runs it locally.

The earlier executable capability-test suite and its verified receipt are not
being authored in this no-tests workstream. Runtime setup inspection must be
labeled `inspection_only`, not proof of enforcement. Processing still uses the
confined executor with actual job limits and no unconfined fallback. Missing
tools/controllers/platform or unsafe private deployment produces a typed refusal.
An unimplemented probe suite must not create a permanent fictional-pilot gate.
The user-operated deployment remains execution-unverified in this handoff.

## Scope and ownership

The approved pilot plan remains the data/behaviour specification. Its test
authoring, automated checks, and static rendered test-fixture obligations are
superseded by the user's instruction. Preserve runtime guards and honest gold,
permission, split, and evidence states. No private PDFs have been supplied.

| Owner | Branch | Allowed paths |
| --- | --- | --- |
| Orchestrator | `build/integration` | `contracts.py`, `config.py`, `errors.py`, `util.py`, `cli.py`, `pilot.py`, root policy, shared docs/configs, dependency metadata |
| Store/runtime | `build/storage` | `store.py`, `sources.py`, `batch.py`, `platforms/`, `worker.py`, `docs/storage-runtime.md` |
| PDF/finance | `build/extraction` | `intake.py`, `extract.py`, `normalize.py`, `docs/native-extraction.md` |
| Synthetic | `build/synthetic` | `synth/`, `configs/pilot-synth.json`, `docs/synthetic-generation.md` |
| Review/CSV | `build/review` | `review.py`, `csv_export.py`, `docs/review-workflow.md` |
| Release/scoring | `build/release` | `release.py`, `evaluate.py`, `docs/dataset-release.md` |

At most three implementation/reviewer threads run alongside the orchestrator.
Each implementation thread uses a T3-bound worktree and commits only its allowed
paths. Workers do not merge, push, edit shared contracts, or spawn more agents.
Request contract changes through the orchestrator. Return a complete coherent
commit, exact API names, unresolved limitations, and execution status. Reviewers
read concrete diffs and do not edit or execute application code.

## Shared interface baseline

All models are in `finlab.contracts`; config is in `finlab.config`. Errors are
`FinlabError(code, message, exit_code=...)` with payload-free messages. SHA-256
hex addresses actual object bytes. `ArtifactRef.artifact_id` equals `sha256`.
Canonical JSON and identities come from `finlab.util`. No artifact includes
its own content hash in the bytes being hashed. Document/revision/split IDs can
be opaque independent identifiers.

Optional geometry preserves `EvidencePage.backend_mediabox` and
`backend_to_canonical_offset` alongside canonical width/height/cropbox. Printed
FX rates/fees and typed raw extensions are representable in JSON. The CSV header
remains exactly `transactions-v1`; optional JSON fields imply neither parsing
coverage nor resolved financial semantics.

### Store/runtime

`LocalStore(config: AppConfig)` provides `probe()`, `initialize(bind=False)` and
`session(write=True)` as a context manager yielding `StoreSession`. Read-only
sessions never create paths/SQLite journals. Writer sessions hold the store lock,
volume guard, and manifest. `StoreSession` exposes:

- `config: AppConfig`; `publish_bytes(payload, media_type) -> ArtifactRef`;
  `publish_file(path, media_type, max_bytes=None) -> ArtifactRef`;
  `object_path(sha256) -> Path`; `read_bytes(sha256, max_bytes=None) -> bytes`;
  `read_json(sha256) -> dict`.
- `register_document(original, source, relative_path, permission,
  new_acquisition=False) -> str`; `document(document_id) -> dict` with
  `document_id` and `original_sha256`; `documents() -> list[dict]`;
  `observations(document_id) -> list[SourceObservation]`;
  `effective_permission(document_id, action) -> PermissionState`.
- `save_stage(document_id, result: StageResult) -> None`;
  `find_stage(stage_key) -> StageResult | None`;
  `stages(document_id) -> list[StageResult]`.
- `put_named(namespace, name, artifact: ArtifactRef) -> None` and
  `get_named(namespace, name) -> ArtifactRef | None` for immutable named
  references. Reusing a name with different bytes fails. `list_named(namespace)`
  returns name/reference pairs. Revisions, split manifests, template approvals,
  render manifests, evaluation selections and releases use these references.
- `export_bundle(parts: tuple[str, ...], files: dict[str, bytes]) -> Path` writes
  only below the guarded store's `exports` subtree, preserving existing bundles.
  All path components and filenames are validated; no arbitrary output path.
- `backup(target)` and explicit restore support, recovery/report inspection.

`sources.import_source(session, source, *, new_acquisition=False)` returns a safe
summary. Missing sources produce a typed unavailable result and do not create
directories. Import hashing is streamed; source files must not be symlinks.

`batch.process_document(session, document_id, *, adapter="generic-v1") -> StageResult`
launches confined intake then deterministic extraction/normalisation and publishes
the selected outputs. Cache keys include exact inputs, code/contract/backend/rule/
snapshot/options identities. Success is reused only after object verification.

`platforms.runtime.run_worker(session, *, task, inputs: dict[str, Path],
options: dict) -> dict[str, Path]` returns bounded declared staging outputs after
the worker/cgroup has terminated. Worker input names are opaque. The only tasks
are `intake` and `render`. The launcher durably records its transient unit before
launch, uses bubblewrap/systemd/cgroup limits and no unconfined fallback. The
task spec and every temporary artifact remain inside the store staging area.
Author prerequisites/readiness checks; do not execute probes on OVH.

`worker.py` dispatches at execution time:
- Intake inputs contain `original`; options contain `document_id`,
  `original_sha256`, and `limits`. Serialize `extract_native` to `evidence.json`.
- Render inputs contain `truth`; options contain `family_id`. Parse its JSON and
  call `synth.render.render_pdf` to produce `statement.pdf`. Runtime binds
  packaged templates/licensed assets read-only; render libraries are lazy.

### Native extraction and normalization

`intake.extract_native(path: Path, *, document_id: str, original_sha256: str,
limits: Limits) -> EvidenceDocument`. Evidence is top-left points, page-local,
and actual word/cell IDs are scoped by the outer immutable artifact. Bound words,
pages, cells, output and resources; preserve page status. OCR stays disabled.

`extract.extract_draft(evidence: EvidenceDocument, evidence_artifact_id: str,
*, adapter="generic-v1") -> StatementRecord`. Generic extraction is conservative;
native text alone is not completion. Preserve uncertainty, legitimate repeated
rows, account attribution, and unsupported formats.

`normalize.load_currency_snapshot(path: Path) -> dict` and
`normalize.normalize_record(record: StatementRecord, *, currency_snapshot: dict)
-> StatementRecord`. Construct Decimal from strings only; preserve raw lexemes,
date ambiguity, currency uncertainty, FX pairs and product sign conventions.
No parser output is promoted to reviewed gold.

### Synthetic generation

`synth.truth.generate_truth(*, family_id, parent_id, product, language, currency,
seed) -> SyntheticTruth` returns fictional code-owned truth (model local to that
module). Its JSON is independent of private records and renderer outputs.
`synth.render.render_pdf(truth: dict, output_path: Path, *, family_id: str) -> dict`
uses reviewed packaged templates/allowlisted local licensed assets and no network.
It runs only inside the confined render worker.
`synth.align.align_truth(truth, evidence, evidence_artifact_id) -> StatementRecord`
returns fixture-reference visible labels, never human-approved gold; repeated
values need row/column/account context, and missing/clipped values stay unresolved.
`synth.service.generate_synthetic(session, split_manifest_id, *, spec, copy_to_source=None)`
orchestrates the three-family, 24-PDF pilot through the store/runtime API. Frozen
family/parent assignments are mandatory before generation. Service records
separate truth, render, evidence/alignment references and explicit permissions.

### Second wave

Review owner implements blank local packets, binding, revision approval and the
exact `transactions-v1` CSV serializer in `csv_export.py`. CLI remains owned by
root. Release owner implements freeze specs, grouped JSONL, task/permission/review
gates, explicit gold/prediction selection and complete row metrics. Both use the
same store named-reference API. Agree further public entry points with root;
avoid writing to each other's files. No mutable "latest gold" convention.

## Review and publication

Provisional branch commits enable worktree handoffs; they are not main publication
or runtime claims. Root reviews each diff and has Claude Opus 5.5 medium review
concrete integrated cuts. Fix material findings; defer optional refinements.
Use reviewed, coherent main commits and push each published cut to origin.
No PR, runtime workload, private-data transfer, or deployment is implied.
