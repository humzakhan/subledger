# Frozen datasets and explicit evaluation

This workstream authors local split freezing, gated JSONL export and explicit
artifact scoring. **NO EXECUTION PERFORMED.** No tests, test files, CLI runs,
validation jobs, schema runs, rendering, OCR, lint, type checking, benchmarks or
model inference were performed. Source review is not runtime validation. The
user operates the code later on their authorized machine; private data stays out
of this hosted checkout. No upload, training or model-selection stack is added.

## Public interfaces

Call these inside an appropriate `LocalStore(config).session(write=True)`; root
owns configuration and CLI wiring. The release/evaluation modules do not open a
second coordinator or choose a mutable latest artifact.

- `freeze_synthetic_splits(session, spec: SynthSpec, *, manifest_id: str | None = None) -> ArtifactRef`
- `freeze_splits(session, *, manifest_id: str, groups: list[SplitGroup], spec_sha256: str, correlation_links: list[CorrelationLink] | None = None, grouping_complete: bool = False) -> ArtifactRef`
- `export_dataset(session, manifest_id: str, selections: list[ReleaseSelection], *, purpose: ReleasePurpose, task: ReleaseTask, release_id: str | None = None) -> ReleaseResult`
- `evaluate_records(session, pairs: list[EvaluationPair], *, manifest_id: str, task: ReleaseTask = "normalization") -> dict`
- `save_evaluation(session, pairs: list[EvaluationPair], *, manifest_id: str, task: ReleaseTask = "normalization", report_id: str | None = None) -> ArtifactRef`

`ReleaseResult` has `release_id`, `manifest: ArtifactRef`, `bundle_path: Path`,
`eligible_count`, `excluded_count` and `label`. The release manifest hash is
`result.manifest.sha256`. Saved evaluation returns the report's `ArtifactRef`.
`load_release_selections`, `load_evaluation_pairs` and `load_real_split_spec`
read operator JSON, each with a 1 MiB limit and duplicate-key rejection. Strict
models reject unknown fields and produce payload-free typed errors. Selection
lists contain 1–1000 entries; duplicate document/original selections fail.

## Freeze before augmentation

Synthetic specs use `spec_identity(spec)` and `synth_split_groups(spec)`: one
frozen group per declared family, containing all parent records. Publication is
an immutable `FrozenSplitManifest` under `('split_manifest', manifest_id)` plus
an immutable `('split_grouping', manifest_id)` audit sidecar. Reusing an ID with
different groups/spec/grouping fails. No automatic rebalancing occurs.

Groups reject duplicate group IDs and duplicate/overlapping document, family and
parent identifiers, even between groups assigned to the same split. Real originals
with equal byte hashes cannot occupy different groups. Synthetic releases resolve
family, parent, original, truth, render, evidence and record relationships against
one exact render case and the frozen spec. Derivatives inherit that group.

Real split specs have this envelope:

```json
{
  "freeze_version": "grouped-real-v1",
  "manifest_id": "opaque-split-id",
  "groups": [
    {"group_id": "opaque-group", "split": "test", "document_ids": ["opaque-doc"],
     "family_ids": [], "parent_ids": []}
  ],
  "correlation_links": [],
  "grouping_complete": true
}
```

`RealSplitSpec` contains `manifest_id: str`, `groups: list[SplitGroup]` (1–1000),
`correlation_links: list[CorrelationLink]` (default empty, at most 10000), and
required `grouping_complete: Literal[True]`. A link has `kind` and
`document_ids` (2–10000). Kinds are `original`, `account`, `source`, `layout`,
`parent`, `variant`, `near_duplicate`, and `period`. Every linked document must
already be declared in the same group; duplicate members fail. Total split
memberships are bounded at 10000. IDs use safe opaque components up to 80 chars.

Use `identity(spec.model_dump(mode="json"))` as the real spec SHA and pass both
links and the completion declaration. An explicit CLI manifest ID must agree
with the file. The operator owns discovery of account/period/source/layout and
near-duplicate correlations: a boolean attestation cannot prove that discovery
was complete. Unresolved grouping blocks real export; private mappings remain
local. Adding later derivatives does not change frozen family/parent assignments.

## Exact selection and permission gates

Release selection JSON is:

```json
{
  "selection_version": "release-selection-v1",
  "selections": [{
    "document_id": "opaque-doc",
    "evidence_artifact_id": "<64 lowercase hex>",
    "record_artifact_id": "<64 lowercase hex>",
    "review_revision_artifact_id": null,
    "alignment_manifest_artifact_id": "<64 lowercase hex>",
    "template_approval_artifact_id": null,
    "group_id": "opaque-group"
  }]
}
```

Exactly one review revision or alignment hash is required. The original,
evidence and label hashes must agree; store reads verify object bytes. Template
approval is selected by exact hash or explicitly absent. Permissions use the
store's most restrictive live state across all observations, respecting audited
superseding revisions. Every observation and permission hash is recorded, together
with permission conflicts; no friendly-observation selection is available.

| Purpose | Permission and review requirements | Manifest label |
| --- | --- | --- |
| `fixture_test` | Access permitted; every observation fictional/synthetic; exact fixture-authored revision or synthetic alignment | `FIXTURE_ONLY_NOT_TRAINING_READY` |
| `private_benchmark` | Access permitted; genuine human data review | `PRIVATE_BENCHMARK_ONLY` |
| `training` | Access and training permitted; genuine human data review | `PERMISSIONED_HUMAN_REVIEWED` |
| `redistribution` | Access, training and redistribution permitted; genuine human data review | `PERMISSIONED_HUMAN_REVIEWED` |

Alignment is always `human_approved=false` and cannot authorize production labels.
Human review requires the exact registered `review_revisions` artifact, matching
`review_attestations` and matching immutable `review_candidates` hash. Candidate
labels may differ only in their state becoming `reviewed`. Critical-field and
all-row checks must be declared true; independent review requires distinct people;
single-annotator review requires the same person and a completed second pass.
The attestation explicitly says `tool_verified_human_attention=false`.

Real open review findings block release. Machine diagnostics for optional
`unresolved_fields:N` and `record_status:partial` retain uncertainty; required task
fields still must pass. Human-reviewed synthetic labels additionally require a
registered `synth_template_approval` for the exact render/template/asset hashes,
representative original hashes, completed visible-field/row checks and no open
findings. An approval for a different version does not transfer.

## Evidence-only input and task targets

`evidence_input` is the only model-input builder. Its allowlist includes task
instructions, selected evidence hash, page dimensions/coordinates, actual word
text/order/IDs/boxes and actual cell text/IDs/geometry. Original/local paths, gold,
normalized values, generator truth/IDs, reviewer metadata, backend issue text and
release labels do not enter `input`. The JSONL target is a separate object, never
an instruction or prompt field. Account/row IDs in targets are example-local.

`visible_extraction` targets retain raw printed lexemes, status, reason and evidence;
they omit normalized values, derived signed amounts, row currency inheritance,
and reconciliation. Printed account currency can remain as a raw field. The task
requires a visible account anchor, supported deposit/card semantics, visible date
and description, and at least one copyable actual amount/debit/credit column.
Exact supported raw text remains copyable when only its financial interpretation
is ambiguous: `03/04`, `1,234`, or `$` can remain visible targets without a guessed
date, numeric interpretation, or currency. Shared `visible_field_is_printed` and
`visible_field_supported` helpers allow known semantic-only normalizer reasons.
Unknown/annotator-declared ambiguity, absent/unreadable text, uncertain column/row
assignment and mismatched/clipped fixture text remain visually unresolved. A row
marked `fixture_visible_field_unresolved` is ineligible for a complete visible row.

`normalization` additionally requires resolved normalized date, signed amount and
posted currency with rule/sign semantics. It recomputes normalized values from
raw fields using the exact immutable currency snapshot recorded in alignment or
human candidate provenance, never the current configuration snapshot and never
full synthetic truth. Snapshot and rule identities are included in the manifest.
Optional visually unresolved fields have no copy answer; required visually
unresolved fields make a visible document ineligible. Normalization still requires
resolved interpreted values and deterministic semantics. Partial status caused
solely by optional fields can remain
eligible; failed/needs-OCR records cannot.

Every resolved claim needs real word/cell tokens. A box without tokens does not
establish support. Raw lexemes resolve to actual component text, with recorded
whitespace-only equivalence; extra period/account context can accompany the
printed span. Derived normalized claims require recognized rule/dependency
evidence. Component boxes must lie inside their pages; reference boxes require
IoU at least 0.80 with token geometry. Repeated tokens within a span fail; repeated
context references across fields can share actual tokens.

Release exports disjoint `train.jsonl`, `dev.jsonl`, `test.jsonl` and a manifest
under `exports/fixtures/<id>` or `exports/releases/<id>`. It records exact selected
artifacts, observation permissions, annotation method, split/group, schema/rule/
backend/template versions, byte identities, counts and exclusion reasons. Schema,
integrity and split conflicts fail the whole request; permission/review/task gates
exclude affected documents. Empty/ineligible output fails with `empty_release`,
not success. No input/row truncation occurs. Total exported bytes, including the
manifest, are limited by the store's configured output bound.

## Evaluation and denominators

Evaluation selection JSON is:

```json
{
  "selection_version": "evaluation-selection-v1",
  "pairs": [{
    "gold": {"document_id": "opaque-doc", "evidence_artifact_id": "<sha>",
             "record_artifact_id": "<sha>", "review_revision_artifact_id": null,
             "alignment_manifest_artifact_id": "<sha>",
             "template_approval_artifact_id": null, "group_id": "opaque-group"},
    "prediction_record_artifact_id": "<sha>",
    "prediction_evidence_artifact_id": "<sha>"
  }]
}
```

The scorer never generates predictions. Missing pairs fail with
`prediction_selection_required`. Saved reports bind immutable gold-set and
prediction-set manifests, exact original/evidence selections, review/fixture
provenance and source version. Partial usable gold retains every row and
unresolved status; failed/needs-OCR gold or unsupported resolved gold evidence
fails with `gold_ineligible`. Bad schema, identity and evidence artifacts fail
with typed payload-free errors, not a fabricated score.

Local account IDs do not establish cross-artifact correspondence. Account mapping
requires a mutually unique same-original canonical header anchor: same page/text
and component IoU at least 0.80. A containment fallback handles whole-line extractor
references versus gold value-only references: both printed labels must be supported
and equal, products must be equal and known, and one actual word-ID set must contain
the other on the same original/page. Across evidence artifacts the contained words
must also have equal actual text and token-box IoU at least 0.80; coincidental ID
equality cannot establish correspondence. Both paths must remain mutually unique.
This never uses arbitrary enclosing-box overlap or local account IDs.
Ambiguous/unmatched sections abstain; all their gold rows are missed and all
unmatched prediction rows are spurious. Wrong local row/account relationships are
spurious and counted for attribution. Incorrect printed account values still
score wrong when their actual header geometry identifies the correct section.

Mapped sections use bounded order-preserving one-to-one suffix DP:

- Gap cost 300; each unequal resolved date/signed amount/currency costs 200.
- Description cost is `100 - floor(100 * token-set Jaccard)`, using NFC/casefold/
  collapsed whitespace for matching only. Empty/empty is 100; one empty is 0.
- Position cost is the absolute difference of indices scaled by
  `floor(25 * index / max(1, count - 1))`.
- Ties prefer lowest cost, most exact critical keys, highest description similarity,
  least displacement, earliest indices, then match/delete/insert.
- Each account is bounded by `config.limits.max_rows_per_account_for_scoring`
  (default 1000), with at most 256 accounts/document. Oversized input fails rather
  than truncating. Metric storage is linear per DP row plus a bounded byte trace.

**Alignment tradeoff:** the approved plan uses the financial values being scored
in substitution costs. Several simultaneous wrong critical values can change
correspondence. The report states this limitation. Unresolved gold keys are
ignored in costs, and unmatched rows remain in the denominators. Visible-task
alignment uses copyable printed amount columns rather than derived signed values.

Amounts compare exact finite `Decimal` values from bounded strings; dates and
currency codes compare exact valid normalized strings. Raw description output
compares exactly, without the matching-only casefold normalization. Sign scoring
is separate. Evidence artifacts resolve independently: IDs need not be equal.
Span correctness requires same original/page, actual token support,
whitespace-equivalent text and component IoU at least 0.80. Wrapped spans compare
components, not a broad page enclosure. Text, geometry and missing/invalid
prediction evidence have separate counters.

Reports retain all gold/prediction row occurrences and show missed/spurious,
extra duplicates, duplicate-collapse errors, repeated-row occurrences, duplicate
prediction IDs, exact critical fields, status/coverage, unsupported predictions,
account mapping and reconciliation. Duplicate diagnostics use multisets and never
remove legitimate repeated rows. Rates are decimal strings with explicit integer
counts; a zero denominator is null. Unresolved gold is separate from resolved
field eligibility; emitted predictions cannot redefine gold denominators. In the
visible task, `gold_resolved` counts task-copyable raw claims, including supported
semantic abstentions; `prediction_resolved` counts emitted copy claims before the
separate evidence check. Original `gold_status` and `prediction_status` counters
still retain ambiguous/unsupported interpretation states. Visible exactness and
coverage require actual copy evidence. Semantic status differences do not change
visible duplicate keys or hide printed field denominators.

Slices include declared group/split, product, language, currency, input class and
fixture/human provenance. They can overlap. Declared withheld groups do not prove
unseen real layouts or untouched holdouts. Tiny pilot counts have no confidence
or bank-support claim. Reports identify supplied record artifacts, not a model
baseline unless actual model predictions are independently supplied. No resource
measurements, automatic reruns or fault suite are authored by this workstream.

Intake can retain a header and its value inside one actual word token. A unique
`inline_value_spans` match at the shared binder's exact boundaries is accepted;
its entire actual token/box is retained. Multiple occurrences or partial numeric
prefixes do not establish an inline match. Such evidence has coarse geometry,
not character-level boxes. The scorer reports `coarse_inline_prediction_spans`;
IoU on a coarse token cannot establish character-level localization accuracy.
This module depends on the root integration's shared `inline_value_spans` helper
and immutable alignment/candidate currency-snapshot provenance.

The account containment change was reviewed against integration `5f8dd3c` source:
`extract._label_value` captures the value substring but keeps full-line tokens and
geometry, while `_context` uses that captured text as raw/value. Synthetic
`align._fact` cites the value chunks without the caption and preserves the same
printed raw account label. This is the actual draft/fixture mismatch addressed by
containment. Strict component text/IoU comparison remains unchanged for evidence
quality metrics, so account mapping does not award a span-quality pass to a wider
prediction. This follow-up received source/diff review only;
**NO EXECUTION PERFORMED.**
