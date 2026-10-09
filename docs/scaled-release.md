# Incremental scale releases

The release layer publishes local immutable objects and references. It does not
upload a dataset. Fictional alignments remain `FIXTURE_ONLY_NOT_TRAINING_READY`;
recipe template approval never turns alignment into human-reviewed gold.

No application, render, OCR, model, test, lint or type workloads were executed
for this implementation. Syntax parsing and source review are authoring evidence
only. Use the user-operated local runtime under its own execution permissions.

## Operator sequence

1. Register and freeze a compact recipe, then generate its canonical cases and
   declared scan variants through the local intake/alignment pipeline.
2. Inspect actual generated representatives from every family, including every
   declared scan preset. Register explicit operator template-review claims using
   `approve_recipe_templates`. Keep unresolved findings open; do not invent review.
3. Register a bounded JSON release spec. Retain its `artifact_sha256`, the exact
   release spec SHA, separately from `approval_artifact_sha256`.
4. Publish each registered shard using both exact SHAs, then finalize with those
   same SHAs. A missing shard or changed permission/review gate blocks completion.

The `scale-release-spec-v1` JSON object uses `release_version` as its version key:

```json
{
  "release_version": "scale-release-spec-v1",
  "recipe_id": "local-recipe",
  "purpose": "fixture_test",
  "task": "visible_extraction",
  "shard_size": 16,
  "approval_artifact_sha256": "<exact registered recipe-template approval SHA>",
  "max_shard_bytes": 16777216
}
```

Replace the approval placeholder with its actual 64-character lowercase SHA.
`purpose` accepts `fixture_test`, `private_benchmark`, `training`, or
`redistribution`. `task` accepts `visible_extraction` or `normalization`.
The optional `reviewed_selection_artifact_id` points to an immutable
`release-selection-v1` object containing exact existing `ReleaseSelection`
entries. It is mandatory for nonfixture releases. Every canonical and declared
variant document must be selected exactly once; the selection file is capped at
1000 documents and 1 MiB. Larger genuinely reviewed releases need a future
reviewed-selection shard contract; this implementation refuses to expand that
bounded file into a universal unbounded selection mechanism.

## Python boundaries

`finlab.release.approve_recipe_templates(session, recipe_id, *, reviewer_id,
method, human_reviewed, representative_case_indices, visible_fields_checked,
rows_checked, findings, unresolved_findings) -> ArtifactRef` registers
`scale-template-approval-v1`. Methods are `independent_review` and
`single_annotator_two_pass`. All three review/check booleans must explicitly be
true, the reviewer must be identified, and unresolved findings must be empty.
Claims are `operator_declared`; the tool records that it cannot verify attention.
Representatives are 1–128 distinct generated case indices covering every family.
Each representative binds its canonical PDF/evidence and every declared variant.
Partial/cropped alignment can be inspected without becoming usable task gold.

The approval pins the exact frozen recipe SHA, template/asset hashes, family,
layout/options/profile approval/group/split mapping, declared presets, and
`scan-variants-1` transform version. A changed mapping requires a new freeze and
approval. Frozen templates do not prove an untouched holdout; later tuning from
holdout contents still invalidates that claim.

`finlab.shards` exposes:

```python
register_release(session, path: Path, *, release_id: str | None = None) -> dict
release_shard(session, release_id, shard_index, approval_artifact_sha256,
              *, artifact_sha256: str) -> dict
finalize_release(session, release_id, approval_artifact_sha256,
                 *, artifact_sha256: str) -> dict
```

Registration returns `release_id`, `registration_artifact_id`,
`spec_artifact_id`, `artifact_sha256` (the same spec SHA), `total_count`,
`shard_count`, and `status="completed"`. This completes registration only.
A completed shard returns `release_id`, `shard_index`,
`shard_manifest_artifact_id`, `selected_count`, `eligible_count`, `excluded_count`,
and `status="completed"`. Finalization returns `release_id`,
`manifest_artifact_id`, `shard_count`, `case_count`, `selected_count`,
`eligible_count`, `excluded_count`, and `status="completed"`.
Blocked summaries carry opaque IDs, numeric counts/indices and `status="blocked"`.
No document contents, financial fields, reviewer names or local paths enter these
summaries or Temporal history. Gate exceptions use fixed data-free messages.

Both release operations require the spec SHA to equal registration before any
cache acceptance or publication, and the approval SHA to equal the spec's selected
registered receipt. Shard identities include release ID, window index and both
SHAs. Catalog names never authorize a different selection under a stable ID.

## Bounded publication and recovery

The coordinator delegates receipt ownership for `release.shard` and
`release.finalize` to this module. Its flat 4096-object command cache is skipped,
so a large finalization can stream all case audits without collecting every
artifact hash in memory. Immutable request bindings remain. Domain replay still
verifies exact shard/spec/approval hashes, and finalization still rechecks every
included case's current eligibility before publishing.
Cooperative cancellation is checked between case/preset audit units and claim
publications. It raises the fatal cancellation code; it never becomes a release
exclusion or a completed receipt. A single bounded file read can still finish
before cancellation is observed.

A shard window contains 1–1000 canonical cases, each plus up to four declared
variants. At most 20,000 shards are registered. Increasing shard size is required
when a recipe would exceed that count; no case list is allocated. JSONL writes
stream into private coordinator staging under the locked data root. The total
example bytes and audit bytes each have the spec's 1 KiB–64 MiB bound, additionally
limited by configured worker publication bytes. Audit entries have a 1 MiB line
bound. Bounds fail the shard without truncating or publishing a success receipt.

Immutable per-split JSONL objects and an audit JSONL object are verified/published
before the shard receipt. Original claims reject duplicates or group/split changes
across windows, including excluded cases. Retrying after object/claim publication
but before the receipt is safe for unchanged exact inputs; orphan objects may
remain for normal storage recovery. Cancellation cannot produce a completed
receipt until all publication steps finish. A physical storage failure is not a
successful cancellation or rollback.

Finalization scans complete receipts and their bounded audit lines. It rechecks
current permissions, human review, exact supported targets and normalization
before publishing a completed manifest. Existing exclusions remain exclusions;
changed eligibility needs a new release. Missing/unfinished case artifacts block
publication rather than manufacturing evidence. Source-code fingerprint changes
require a new release ID. Immutable existing shards are never rewritten.

The final `scale-dataset-manifest-v1` references one immutable JSONL shard index
per split. Each index references per-split data objects and exact shard receipts.
It records input/spec/approval hashes, counts, exclusions and coverage without
concatenating data or building a giant reference list in memory. Index bytes are
bounded to 64 MiB and the configured publication limit. No eligible examples means
blocked finalization, even when all windows have exclusion receipts.

## Evidence, grouping and labels

Each case is cross-checked with lazy `case_at`, its frozen recipe, legacy frozen
split, render trace, exact family layout/options, truth/snapshot hashes and actual
alignment/evidence. Variant IDs and 63-bit scan seeds derive from
`identity({"recipe_id": id, "case_index": index, "preset": preset})`. Variant
truth, family, parent, group and split equal the canonical case; render provenance
also binds the canonical original, preset, seed and transform version. Actual
variant intake is required. Raw raster objects alone cannot be selected.

Existing `selected_gold`, task eligibility and normalization gates remain in
force. The explicit global approval path verifies the registered recipe receipt
and selected actual case; it replaces only repeated per-render template review.
Nonfixture selection still needs an existing registered genuinely human-reviewed
revision and attestation. Access permission is always required; training and
redistribution purposes require their corresponding existing permission gates.
Families using local reference geometry also require an exact registered format
approval with matching family/layout/group and current reference access. Training
and redistribution additionally require those permissions on the reference source;
a layout approval alone never grants them.

The sole model input builder retains its evidence text/geometry allowlist.
Generator truth, parent/family IDs, answer sidecars and approval details stay out
of model input. Visible extraction exports raw printed lexemes; normalization is
a separate task with exact rules and an immutable currency snapshot.

Coverage counts retain every source alignment row, unresolved/missing critical
row fields, field statuses, included rows, exclusions, intake backends and scan
presets. These are availability counts, not model accuracy or real-bank support.
Excluded/cropped cases remain in source coverage denominators. No throughput,
RSS, rendering quality, OCR performance or runtime success is claimed.
