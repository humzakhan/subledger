# Synthetic statement generation (pilot-synth-v1)

Status: authored, **not executed**. No rendering, intake, alignment or tests have
run. Output PDFs are never committed; the user generates them locally.

Code: `src/finlab/synth/`. Spec: `configs/pilot-synth.json`. Everything here is
fictional, code-generated, and independent of private statements.

## Declarations (exact)

Seed namespace `finlab-pilot-synth-2026-10`, generator `synth-gen-1`,
source ID `synthetic-pilot-synth-gen-1`. Per-case seed = first 8 bytes of
`sha256(namespace 0x1f case_id)`.

| Family | Split | Layout | Group ID |
| --- | --- | --- | --- |
| `fam-a` | train | ledger | `grp-synth-fam-a` |
| `fam-b` | dev | banded | `grp-synth-fam-b` |
| `fam-c` | test | compact | `grp-synth-fam-c` |

Each family is one group: `SplitGroup(group_id, split, document_ids=[],
family_ids=[family], parent_ids=[its 8 parents])`. No parent is shared across
families, so groups never merge. Layout names are fixed in code
(`layouts.LAYOUT_BY_FAMILY`); a spec whose layout differs is refused.
The current spec requires a distinct parent for every case. Shared-parent scan
or render variants need a later spec and generation change; they are not silently
accepted by this pilot's freeze command.

24 cases = 3 families x 2 products x 2 languages x 2 parents. Parent -1 is CAD;
parent -2 is USD (fam-a), EUR (fam-b), JPY (fam-c, zero minor units).

| Case | Parent | Product | Lang | Currency |
| --- | --- | --- | --- | --- |
| `fam-a-dep-en-1` | `par-fam-a-dep-en-1` | deposit | en | CAD |
| `fam-a-dep-en-2` | `par-fam-a-dep-en-2` | deposit | en | USD |
| `fam-a-dep-fr-1` | `par-fam-a-dep-fr-1` | deposit | fr | CAD |
| `fam-a-dep-fr-2` | `par-fam-a-dep-fr-2` | deposit | fr | USD |
| `fam-a-card-en-1` | `par-fam-a-card-en-1` | credit_card | en | CAD |
| `fam-a-card-en-2` | `par-fam-a-card-en-2` | credit_card | en | USD |
| `fam-a-card-fr-1` | `par-fam-a-card-fr-1` | credit_card | fr | CAD |
| `fam-a-card-fr-2` | `par-fam-a-card-fr-2` | credit_card | fr | USD |
| `fam-b-dep-en-1` | `par-fam-b-dep-en-1` | deposit | en | CAD |
| `fam-b-dep-en-2` | `par-fam-b-dep-en-2` | deposit | en | EUR |
| `fam-b-dep-fr-1` | `par-fam-b-dep-fr-1` | deposit | fr | CAD |
| `fam-b-dep-fr-2` | `par-fam-b-dep-fr-2` | deposit | fr | EUR |
| `fam-b-card-en-1` | `par-fam-b-card-en-1` | credit_card | en | CAD |
| `fam-b-card-en-2` | `par-fam-b-card-en-2` | credit_card | en | EUR |
| `fam-b-card-fr-1` | `par-fam-b-card-fr-1` | credit_card | fr | CAD |
| `fam-b-card-fr-2` | `par-fam-b-card-fr-2` | credit_card | fr | EUR |
| `fam-c-dep-en-1` | `par-fam-c-dep-en-1` | deposit | en | CAD |
| `fam-c-dep-en-2` | `par-fam-c-dep-en-2` | deposit | en | JPY |
| `fam-c-dep-fr-1` | `par-fam-c-dep-fr-1` | deposit | fr | CAD |
| `fam-c-dep-fr-2` | `par-fam-c-dep-fr-2` | deposit | fr | JPY |
| `fam-c-card-en-1` | `par-fam-c-card-en-1` | credit_card | en | CAD |
| `fam-c-card-en-2` | `par-fam-c-card-en-2` | credit_card | en | JPY |
| `fam-c-card-fr-1` | `par-fam-c-card-fr-1` | credit_card | fr | CAD |
| `fam-c-card-fr-2` | `par-fam-c-card-fr-2` | credit_card | fr | JPY |

## Freeze and generate

1. Freeze: `FrozenSplitManifest(groups=synth_split_groups(spec),
   spec_sha256=spec_identity(spec), ...)`, published under named reference
   `split_manifest` keyed by the opaque manifest ID.
2. `generate_synthetic(session, manifest_id, *, spec, copy_to_source=None)` loads
   it and refuses (before any truth exists) if the spec hash differs, a family or
   parent is undeclared, a family has two splits, or a layout differs.
3. Phase 1 per case: `generate_truth` -> publish truth -> `run_worker(task="render")`
   -> publish PDF as original -> `register_document` with a derived permission.
4. One `RenderManifest` is published, then phase 2 per case: `process_document`
   (same intake as real files) -> `align_truth` -> alignment record + manifest.
5. A `SyntheticRun` index is published and returned.

Named references written: `synth_truth`, `synth_render_manifest`,
`synth_alignment`, `synth_run`, `synth_template_approval`. Truth, original,
render manifest, evidence, alignment record and alignment manifest are separate
artifacts. A rerun with changed PDF bytes gets a new render manifest ID and new
names; it never overwrites.

### Return schema (`SyntheticRun`)

`spec_sha256, split_manifest_id, render_manifest_id, template_set_sha256,
asset_set_sha256, template_approval="not_recorded"`, and `cases[]` of
`CaseResult`: `case_id, family_id, parent_id, group_id, split, product, language,
currency, status (aligned|partial|intake_failed|alignment_failed), document_id,
original_sha256, truth_artifact_id, render_manifest_id, evidence_artifact_id,
draft_artifact_id, alignment_manifest_id, alignment_record_id, source_copy,
alignment (status/reason counts), issues (stable codes only)`.

## Permissions and approval

Each original gets `PermissionRecord(origin="synthetic")` derived from the
packaged asset manifest: access permitted; training and redistribution permitted
only if every asset's license allows it, else `unknown`. Evidence lists the asset
hashes and license IDs. The license reading (OFL-1.1 for Liberation; Bitstream
Vera terms for DejaVu) is the author's, taken from the copyright files in
`assets/licenses/`; it is not a legal review.

Template approval is separate and never automatic. `approve_template(...)`
needs `human_reviewed=True`, a human method, a named reviewer, representative
pages for every family, and explicit field/row check flags. Unresolved findings
leave state `findings_open`. It applies only to the render manifest's exact
template and asset hashes. `fixture_authored` is refused here.

## Alignment (fixture_reference only)

Input is the evidence of the actual rendered PDF. Per page the aligner finds the
header row, anchors columns on header geometry, groups words into rows, merges
wrapped description lines, and matches truth rows in order using several columns,
so repeated amounts cannot bind by global search. Facts (account, currency,
period, balances, institution) are read from rows left of the table by label.
Boxes and token IDs come only from evidence words. Clipped text is `unreadable`,
a disagreement is `ambiguous`, and invisible values are `absent`, each with a
reason. The record is `state="fixture_reference"`, adapter `synthetic-alignment-v1`,
and the alignment manifest has `human_approved=false`.
Aligned records then pass through the same deterministic normalizer as drafts.
Printed signed columns enter `amount`; derived signs/currencies/reconciliation
stay distinct from the visible-copy fields. Matching uses printed separators.

## Visible conventions (for the generic extractor)

ISO `YYYY-MM-DD` dates everywhere; language never implies date order. Labels:
Account/Compte, Currency/Devise, Statement period/Période du relevé (two dates) or
Period start/Début de période + Period end/Fin de période, Opening balance/Solde
d'ouverture, Closing balance/Solde de clôture. Products: Chequing, Checking,
Savings, Compte chèques, Épargne, Credit card, Carte de crédit. Columns: Date,
Posting date/Date comptabilisation, Description (Details in fam-c EN)/Libellé,
Debit/Débit, Credit/Crédit, Signed amount/Montant signé, Balance/Solde.

| Family | Deposit columns | Card columns | FR grouping |
| --- | --- | --- | --- |
| fam-a ledger | Date, Description, Debit, Credit, Balance | same | U+202F |
| fam-b banded | Date, Posting date, Description, Signed amount, Balance | Date, Posting date, Description, Debit, Credit, Balance | U+202F |
| fam-c compact | Date, Description, Credit, Debit, Balance | same | U+00A0 |

Signed amount: credit unsigned, debit with ASCII `-`. Card balance is the amount
owed; debits and fees raise it, credits lower it. No `$` symbol is printed; the
currency is the printed code. Footer states the sample is fictional.

## Rendering safety

Jinja sandboxed environment with autoescape, packaged templates only. WeasyPrint
(>= 68 `URLFetcher` API) uses a fetcher that serves only the six hashed fonts via
`finlab-asset:///`; every other URL stops the render. Assets are hash-verified
before each render. Fontconfig can still supply system fallback fonts for a glyph
the packaged fonts lack; this is not blocked and is a provenance gap.

Assets: Liberation Sans R/B, DejaVu Serif R/B, DejaVu Sans R/B, copied from the
host's Debian packages (no network). Hashes are in `synth/assets.py`.

## Known limitations

- Three layouts share a table skeleton; they differ in header block, fact grid,
  column order/headers, fonts, spacing and separators. They are not three
  unrelated designs, and design inspection means no unseen-layout claim.
- No FX original/posted amount columns, scan variants, or multiple accounts yet.
- Alignment assumes templates keep one fact per row and a single table per page.
- Facts need a label chunk separated by more than 7pt from its value.
- The generator source must be configured as `kind: synthetic`; registration
  uses that `SourceConfig` and a stable observation identity for unchanged bytes.
  Reimported copies use their separately declared source permissions.
- Optional source copies use descriptor-based directory traversal, a fsynced
  temporary file, and an atomic no-overwrite link. Existing bytes must match.
- Nothing was executed: expect first-run defects in rendering and alignment.
