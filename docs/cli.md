# Local CLI reference

Authored commands; **not executed during this build**. Global `--config` precedes
the command. Use the same packaged interpreter as the confined worker after
[runtime preparation](storage-runtime.md); the examples abbreviate it as
`finlab`. Do not use a network-resolving launcher during private processing.

Terminal output contains safe summaries and opaque artifact IDs. Detailed local
records live in the store. A SHA addresses `objects/sha256/<first-two>/<sha>`;
exported companions live under `exports/`, editable sheets under `review/work/`.
No command publishes a dataset to the network or downloads model weights.

## Setup and finite processing

Temporal/scale commands are described in [the first-run guide](temporal-local-runbook.md)
and [the workflow API](temporal.md). New command groups are `format` and `temporal`;
`synth` adds recipe registration/freezing, reference presets, accepted wording,
one-case generation and recipe template approval. `dataset release-register`
binds an exact scale release spec before Temporal shard/finalize dispatch.

| Command after `finlab --config <yaml>` | Meaning |
| --- | --- |
| `storage probe` | Inspect the current mounted filesystem; create nothing |
| `storage init --bind` | Explicit idempotent initialization/binding |
| `runtime configure <setup.json>` | Record the immutable provisioned runtime setup |
| `runtime inspect` / `doctor` | Inspect prerequisites; never report an executor test pass |
| `source list` | List configured IDs/kinds without paths |
| `source import <source-id>` | Import one bounded local source; preserve provenance |
| `source import <source-id> --new-acquisition` | Explicit new acquisition/permission observation |
| `process --document <id>` | Produce native evidence and a normalized draft |
| `process` | Process the finite catalog sequentially |
| `pilot fictional --spec <json>` | One 24-case fictional batch with fixture-only exports/scores |
| `storage verify` / `storage recover` | User-invoked integrity inspection / interrupted-attempt recovery |
| `storage backup <empty-destination>` | Consistent manifest and immutable-object backup |
| `storage restore <backup-root>` | Restore to the configured empty uninitialized target |

`schema statement|evidence|permission|review|splits` emits the installed typed
schema and needs no storage config. `--help` and `--version` also need no config.
Native PDF parsing/rendering libraries load only in the dispatched worker.

## Blind human review and document companions

1. `review prepare --document <id> [--evidence <sha>]` creates blank local sheets
   and original/evidence references. If several evidence artifacts exist, select
   one explicitly. Read the original and fill sheets before seeing any prediction.
2. `review bind --packet <id> --fields <fields.csv> --rows <rows.csv>` binds actual
   page/row/token evidence and normalizes the candidate. An optional
   `--against-draft <sha>` creates a post-annotation disagreement artifact.
3. `review approve --candidate <id> --review-record <json>` records the user's
   explicit review claims and immutable reviewed revision.

The approval JSON has required `method`, `annotator_id`, `reviewer_id`,
`critical_fields_checked`, and `all_rows_checked`; optional
`second_pass_completed`, `parent_revision_id`, and `issues`. Independent review
requires distinct opaque annotator/reviewer IDs. A single annotator's second pass
uses `single_annotator_two_pass`, the same ID, and a completed second-pass claim.
Both check claims must be true after the human actually performs them. The CLI
cannot prove attention. See [sheet/rubric details](review-workflow.md).

Export a selected exact companion:

```sh
finlab --config <yaml> export document --document <id> --state draft --draft <sha>
finlab --config <yaml> export document --document <id> --state reviewed --revision <sha>
finlab --config <yaml> export document --document <id> --state fixture_reference --alignment <sha>
```

Each writes `record.json`, `transactions.csv`, and `document-manifest.json`.
Choose exactly one selector matching the state. Private own-document CSV requires
access permission; unknown training/redistribution permission does not block it.

## Synthetic generation and frozen releases

```sh
finlab --config <yaml> dataset freeze --spec configs/pilot-synth.json
finlab --config <yaml> synth generate --spec configs/pilot-synth.json --split-manifest <id>
finlab --config <yaml> dataset export --split-manifest <id> --selection <json> --purpose fixture_test --task visible_extraction
finlab --config <yaml> evaluate --split-manifest <id> --selection <json> --task normalization
```

Generation optionally copies originals using `--copy-to-source <configured-id>`.
Freezing supports `--manifest-id <id>`. For locally curated real correlations,
use `dataset freeze --groups <json>` instead of `--spec`. The strict group file is
`{"freeze_version":"grouped-real-v1","manifest_id":"opaque-id",`
`"groups":[...],"correlation_links":[...],"grouping_complete":true}`; each group has
`group_id`, `split`, `document_ids`, `family_ids`, and `parent_ids`. Include all
known correlated accounts, sources, layouts, parents and variants in one group;
the software cannot infer every real-world relationship from a PDF hash. Declare
known links as `{ "kind": "<documented-kind>", "document_ids": [...] }` and
attest grouping completeness only after local curation. See
[the release contract](dataset-release.md) for exact link kinds and checks.

Release selection file:

```json
{
  "selection_version": "release-selection-v1",
  "selections": [{
    "document_id": "opaque-document-id",
    "evidence_artifact_id": "<64-hex-sha>",
    "record_artifact_id": "<64-hex-sha>",
    "review_revision_artifact_id": null,
    "alignment_manifest_artifact_id": "<64-hex-sha>",
    "template_approval_artifact_id": null,
    "group_id": "opaque-group-id"
  }]
}
```

Exactly one review revision/alignment manifest is required. Purpose is explicit:
`fixture_test`, `private_benchmark`, `training`, or `redistribution`. Task is
`visible_extraction` or `normalization`. Fixture provenance permits only the
fixture purpose. Other releases require actual human review and applicable
permissions, plus exact template approval for synthetic originals. Export can
exclude unresolved/ineligible cases and records their reasons.

Evaluation selection file is
`{"selection_version":"evaluation-selection-v1","pairs":[...]}`. Each pair
has `gold` (one full release selection above),
`prediction_record_artifact_id`, and `prediction_evidence_artifact_id`.
`--report-id` selects an optional immutable report name. No `latest` labels or
wildcard prediction selection exists.

`synth approve-template --render-manifest <sha> --review-record <json>` records a
genuine representative-page review. Required JSON keys are `reviewer_id`,
`method`, `human_reviewed`, `representative`, `visible_fields_checked`, and
`rows_checked`; optional `findings`/`unresolved_findings` are string lists.
Each representative specifies `case_id`, `original_sha256`, and 1-based `pages`.
Every family needs a representative. Unresolved findings keep approval open.

## Failure status

Exit codes: `0` requested operation completed, `2` invalid usage/config,
`3` temporarily unavailable, `4` incompatible platform/identity/integrity,
`5` partial/failed document work, `6` permission/review/release refusal.
Typed JSON codes and private report artifacts explain the reason. A partial
draft remains useful for local review; exit 5 does not promote it to gold.
An absent source/drive does not create substitute storage. No automatic retries,
daemon watcher, authenticated bank collector, cloud fallback or training job runs.

If a recorded running unit's metadata is unavailable, recovery stays blocked
because disappearance does not prove that descendants terminated. After the
operator independently establishes quiescence, use
`storage recover --abandon-unavailable <exact-attempt-id>` (repeat for another ID).
This records an operator assertion, not verified process death. It never targets
or resets an unavailable unit. Ordinary recovery needs no assertion option.
