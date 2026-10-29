# Tickmark v3.1 contracts

Frozen integration interface, 2026-10-26. Fictional data only. No LLM training,
uploads or commits. `v3-full` is read-only; its plan supplies frozen split and
layout assignments. Pilot output: `synthetic/v3.1-pilot`; full: `synthetic/v3.1-full`.

## Serving serialization (tickmark-lines-1)

`chunking.py` owns this path for serving, training inputs and native reference
measurement. Pages are `[{page:1,lines:[{id:"p1l1",text:"...",bbox:[...]}]}]`.
Page and line numbers are one-based. IDs are unique within an input document.
Native PDF: pdfplumber **0.11.10**, `extract_words(x_tolerance=3,y_tolerance=3,
use_text_flow=False,keep_blank_chars=False,split_at_punctuation=False,
expand_ligatures=True)`. Group words whose top coordinate differs by at most
3 points from the first word in the group; sort lines by top, words by x0.
Join words with one ordinary space; preserve case, accents and line boundaries.
OCR: actual detected lines in reading order, never clean-PDF text substituted
for OCR. CSV: decoded physical lines, preserving CSV syntax. Package: its actual
pages, including cover, with IDs from that package. A line serializes as
`[p1l1] text`; lines join with `\n`, pages with `\n\f\n`. No Unicode normalization
or simulated OCR character edits occur in model input.

System text and one prompt per task are constants in `pilot_tasks.py`. The user
message is prompt, scope, a JSON `<state>` header, then `<document>` serialized
lines. Source identifiers, canonical truth, field status sidecars and alignment
answers never appear in user text. Thinking is disabled with
`enable_thinking=False`. Serving uses greedy decoding (`do_sample=False`,
`num_beams=1`). Output cap is `min(8192-input_tokens,12288,max(1024,4*input_tokens))`, using the
larger of the two tokenizer input lengths, never gold length or expected rows.
Evaluation records the actual Q4 quantization build/hash; Q4_K_M is the intended
local deployment. No latency or served-model accuracy is claimed without a run.

## Assistant schema (tickmark-extract-2)

The normative JSON Schema is `tickmark-extract-2.schema.json`. The v1 flat
structure remains: schema/task/metadata/summary/transactions/answer/explanation/
unresolved; v2 adds document_flags. Every transaction carries account,
transaction_date, posting_date, description, amount, posted_amount, currency,
original_amount, original_currency, raw_amount and evidence_refs. `amount` and
`posted_amount` are equal holder-cashflow decimal strings: debit negative,
credit positive, using printed product/column/sign evidence. They are **not**
FX-converted by the model. Original FX amount/currency remain separate and null
when not printed. The printed original amount keeps its printed polarity.

Each summary item has field/value/unit/account/currency/evidence_refs/reason.
Summary includes only printed opening/closing balances, printed totals and
other printed summary values. Printed debt balances stay amounts owed; they do
not acquire the transaction cashflow sign. Metadata has evidence_refs too.
Dates require printed year/column context, currencies require printed currency
context (`$` alone is insufficient). Every non-null extracted value is grounded
in actual line IDs in that chunk, or the explicitly referenced printed context.
Null scalar fields require `unresolved` entries with precise paths, e.g.
`transactions[0].original_amount`; summary nulls also carry `reason`. Null
answer has its own reason. Unrequested arrays are null with a not-requested
reason. QA answers are printed values, not arithmetic; trace remains an empty
array for compatibility. Reconciliation targets contain printed evidence and
observable document flags; code computes sums, balance differences and state.
Schema validity is structural, not evidence correctness.

## OCR and field visibility

OCR owns `ocr_stage.run_stage(root, *, output_root=None, limit=None,
model_dir=None, gpu=True)`. Hash-addressed outputs are
`ocr/<capture_sha256>.json`, `ocr/reference/<clean_sha256>.json`,
`ocr/aligned/<capture_sha256>.json`, `ocr/manifest.json` and
`reports/ocr_metrics.json`. Aligned schema is `tickmark-ocr-aligned-1`:
input_sha256/reference_sha256/pages/line_alignment/fields/metrics. `pages` holds
actual OCR. `line_alignment` maps printed-reference IDs to OCR IDs. Field entries
are target_id/field/status/value/reason/evidence_refs/reference_refs/observed_text.
`read` requires an exact printed field match; `recoverable` requires matching
alternate printed evidence; `illegible` yields null with reason. Confidence or
fuzzy similarity alone cannot resolve an incorrect amount. No arithmetic
recovery. Unreviewed image failures are `ocr_error_or_unreviewed_image`, distinct
from confirmed image illegibility. INT constructs field requests from rendered
printed evidence, never hidden ledger values. Full canonical truth remains in
`statements`, and task scoring sidecars retain missed/unresolved rows separately.

## Chunking and merge

Shared input budget **3072** chat tokens, checked with both 4B and 9B tokenizers,
including fixed system/prompt/state/context/role markers. Reject an indivisible
row that exceeds the budget. Never silently drop a row. Group wrapped row lines
and FX continuations into an indivisible block; boundaries fall only between
blocks. Preserve headers and footer lines. Code-built state carries
account_section, page_index, last_row_ref and seen_row_refs (bounded suffix).
Printed header context is copied verbatim with real line refs, not truth-derived.
About 15% of training headers are deterministically stale or incomplete (selection
by source/chunk hash); record the mode outside messages. State is advisory;
printed evidence wins. Chunk overlap is evidence-based. Merge deduplicates only
the same row evidence identity (account + evidence refs); legitimate identical
transactions on different lines remain distinct. Conflicting overlap raises.
Code checks the expected row-ref multiset against merged row refs: zero loss,
zero duplication. Per orchestrator direction on resume, chunks have at most
12 rows to reserve output space, and **every complete chat must fit 8192 tokens**
with both tokenizers. The shared training sequence length is **8192**. The longest
1% histogram and their tasks are reported; no source is silently dropped.

## Document task assignment and token budgets

Freeze one task per source statement **before** chunking; derivatives inherit
the task except explicitly separate negative-reconciliation records. Deterministic
split-stratified task cycle: extraction 50%, summary 15%, QA 25%, reconciliation
10%. All chunks inherit source task. Report both document and emitted-token mix;
never stop selection based on chunk count. Token accounting keys are
task/format/language/length_bucket; both tokenizers are counted. Length buckets
are short (<=25 rows), medium (26-75), long (76-150), very_long (>150), plus page
and chunk distributions. Real WORK shape aggregates may set selection weights;
without that aggregate evidence, report observed synthetic mix and do not claim
real-distribution matching. At least 20 distinct QA templates select specific
printed fields, with genuine value and missing-evidence cases.

Negative reconciliation derivatives: missing page, duplicated page, misprinted
total, damaged amount. Retain parent/split/provenance and separate full truth.
Record exact intentional transformation; exclude these from clean OCR/CER
threshold denominators and report them separately. Never alter text to improve
realism or OCR metrics. Missing/duplicated page uses actual page content;
misprinted total is a declared fictional negative; damaged amount becomes null.
The model reports printed evidence plus observable flags, code reconciles.

## Split freeze and release gates

Pin SHA256 of `v3-full/plan.json`, household specs, account layout assignments,
family_splits and original parent ownership. Pilot uses a stratified 50-household
subset; full reuses all 1000. Never call make_plan(50) to choose new membership.
Assert each household's frozen split, each layout family's frozen owner, each
parent/derivative's split and held-out merchant-family ownership. Ordinary
merchant overlap already allowed by the v3 contract is reported honestly;
reserved merchant families cannot occur in train and belong to one eval split.
No stronger all-merchants-disjoint claim is made. Every variant follows parent.

Approved sprint amendments: pilot-only deterministic edge rescheduling retains
household IDs/seeds/months/account identities/layout assignments/splits; opening
exceptions and account-close fixtures are realized in setup. Full-1000 injection
schedules are unchanged. Pilot volume uses the sum of actual v3-full ledger row
counts for the exact selected 50 households, retaining the existing +/-20%
ratio tolerance and reporting every household's ratio. The flat 75k comparison
is information only. The raw legacy checker report is retained separately.
ATM withdrawals are bank boilerplate with merchant_id null, like payments,
fees and interest. Reserved families come from merchant categories; all
merchant-ID collision/ownership guards remain strict, without string whitelists.
The parent-approved revised catalogue is frozen by its code hash before this
pilot generation. Bounded pilot rendering selects 150 captures and 150 native
controls by family/language/length; this is a coverage sample, not a population
mix estimate. The full build retains the v3-full PDF count and seeded capture
selection. RapidOCR PP-OCRv5 Latin is the production OCR default; the selected
engine, providers, hashes and strict field decisions are recorded per capture.

Pilot minimum: 150 captures; PDF/capture/CSV/package; every layout family with
OOD; EN/FR; all length buckets; >=3-chunk multipage statements; FX and all four
negative types. Bounded rendering is authorized. Full render counts match
v3-full. Gates: world_verify, render_verify, all 32 realism gates, schema/evidence,
export guard; native amount exact >=99.5%; legible-capture CER <=5%; zero
OCR-wrong resolved amounts; zero merge loss/duplication. Gate4 calibrated row AUC
<=0.75 is reported for pilot and hard for full. Gate4b results go only to the
orchestrator. Run no real holdout. After pilot report, stop for orchestrator go.


Summary provenance amendment (2026-10-26): render sidecars carry
`summary_provenance` (`tickmark-summary-provenance-1`). Logical keys are
`summary:<index>` for positioned reference layouts and `a<account-index>.<field>`
for synthetic layouts. The renderer identifies label/header and value cells
separately; cell coordinates are top-left PDF points with one-based pages.
Source cell geometry is resolved against actual native PDF words and pinned
visual-line IDs. Each binding stores label/value line refs, exact native word
boxes and character spans, source PDF hash and serializer hash. Summary targets
cite label/header and value lines (one line when shared). Equal values in another
field are never a source of evidence. Package refs have an explicit page offset;
capture targets use the clean-source binding remapped through actual OCR.
Declared negative views preserve those physical bindings, and summary-value edits
use the field's exact value-cell span. Missing/removed/damaged evidence remains
unresolved; absence of a label on the same visual line alone is not a null reason.
Metadata-only reconstruction may add a scratch sidecar for an existing fictional
PDF, but must verify its original bytes unchanged and never rewrite media.
