# M3: reading benchmark for tm-reader-9b

- Status: draft
- Written: 2026-11-19 by Codex design sub-agent (gpt-6.1-sol)
- Owners and execution roles are listed in section 8.
- Related: [NORTHSTAR](../../NORTHSTAR.md), [M3](../../ROADMAP.md),
  [components](../../docs/northstar/02-components.md), [acceptance](../../docs/northstar/03-acceptance.md),
  [privacy](../../docs/northstar/04-data-privacy.md), [bench guide](../../bench/README.md),
  [FT evaluation](../../bench/FT_EVAL.md), [original bench plan](2026-10-28-bench-v1.md),
  [fresh protocol](../../docs/fresh-tests.md) (protocol shape only).

## 1. Problem

bench-v1 is a fictional smoke test, not evidence of real reading. The reader must
consume actual extracted PDF/OCR text, preserve rows across pages, and use code
for arithmetic. M3 needs frozen extraction and history Q&A cohorts, baselines,
and a separate fresh-real extraction scorer. Existing fresh tooling scores
categorizer/matcher only; it is not an extraction scorer.
Source review at revision `7d2284a` found the dated bench-v1 plan linked above.
Actual cohort counts and licences remain unknown.

## 2. First principles

The model sees raw page text with fixed page separators, instructions and output
schema; no pre-split fields, generator IDs, truth sidecars or answer hints.
Gold starts as code-generated fictional truth, then is checked against rendered
and extracted evidence. Alignment, schema validity and balanced totals alone do
not establish gold. Code interprets explicit sign/product rules and computes
Decimal totals; unknown evidence remains unknown. No model invents FX rates.

## 3. Decisions

### Cohorts (proposed budgets, not existing inventory)

| Cohort | Dev | Sealed test | Design |
| --- | ---: | ---: | --- |
| Fictional extraction | 120 parent statements | 240 parents: 120 seen-family, 120 unseen-family | Each parent has native PDF text and one local OCR derivative |
| History Q&A | 40 independent ledgers × 5 questions | 80 independent ledgers × 5 questions | EN/FR, CAD/USD, no extraction errors injected |
| Permissioned public bank samples | Inventory first | Separate supplemental cohort; count unknown | No dilution or replacement of fictional headline |
| Fresh real | None in this plan | Target ≥30 statements, ≥1,000 rows | Local Claude only; actual coverage reported |

Fictional extraction: balance EN/FR × CAD/USD equally within each split, family
and input type. At least half of parents are 2–5 pages; at least one quarter have
FX rows with distinct original/posted amounts and explicit currencies; at least
one quarter have multiple account sections. Include repeated amounts/descriptions,
wrapped lines, repeated page headers, refunds, fees and credit-card/chequing signs.
Use 20–100 rows per parent, at most 10 pages and the shared intake limits.
Record construction failures and oversized cases.
Freeze eight structural families. Seen shared families are f01 ledger, f02
banded, f03 compact and f04 dual-date table. Unseen reserved families are
f05 sectioned debit/credit, f06 wrapped continuation and two out-of-generator
families, f07 and f08. The separate unseen/sealed builder makes f07 and f08
with a different PDF producer, independent truth and wording code, and
different fonts from the other families. Group cosmetic variants and structural
relatives with their families. Freeze replacements before baselines.
Seen test uses new parent/account/period groups in f01–f04. Unseen families
stay out of dev, prompts and M4. Keep correlated parents, accounts, ledgers
and derivatives together. About 50% of sealed test descriptions come from
a vocabulary pool M4 never sees. All sealed test questions use templates
reserved from M4.

The noise cohort runs actual local OCR on degraded renders with frozen
M3-reserved degradation presets. Simulated text noise is secondary and
reported separately. Review visible targets. Illegible fields become null
with a reason. Retain full truth and report information loss.
Use a public, hand-set checklist for CR and trailing minus, NBSP and thin
space in FR amounts, missing year, interleaved columns, ligatures and split
tokens. Report coverage and gaps per phenomenon by split and input type.

Supplemental bank samples must be institution-owned and nonsensitive. Record
URL, retrieval date, size, hash and separate access, evaluation, training and
redistribution permissions with evidence. Unknown permission blocks the relevant
use. Blind human gold needs a second review. Record single-reviewer double passes.

### History tools and gold

Ledger schema: opaque row/account IDs, ISO date, fictional description/category,
explicit currency, signed amount as Decimal string; original FX fields separate.
No cross-currency sum without an explicit conversion table (v1 asks per currency).
Questions cover date/account/category filters, totals, counts, largest transactions,
and missing/ambiguous information, equally in EN/FR. Each ledger is an independent
fictional account history; all its questions remain in one split.
M3 owns and freezes `schemas/reader/tools-v1.json`. M4 adopts it verbatim.
Use strict objects with `additionalProperties: false`. Expose the full list at
bench time. Calls to unavailable tools are invalid.

| Tool | Contract |
| --- | --- |
| `query` | Scoped ledger rows by account, date, currency and category, with bounded pagination and result IDs |
| `filter` | Allowlisted field/operator/value on a result ID issued in this session |
| `aggregate` | `sum`, `count`, `max`, `min` or `list` on a complete result, per explicit currency |
| `money.reconcile` | Account, period and evidence row IDs. Code returns balance delta and status |
| `tm-cat` | Transaction, descriptor, candidate categories and chart version. Return ranked candidates |
| `tm-gate` | Transaction, cat-result ID and policy version. Return file, ask or suggest |

Use deterministic fictional fixtures for tm-cat and tm-gate routing cases.
Max 8 calls/question, 100 rows/page, 1,000 ledger rows and 180 seconds/question.
Code computes every count, max, min, sum and reconciliation from the ledger.
Use independent code gold and exact Decimal money. Match value, currency and
row ID set or order as declared. The answer has `status` (`ok|unknown|clarify`),
`reason` (enum `none`, `missing_evidence`, `empty_result`, `ambiguous_currency`,
`ambiguous_date`, `ambiguous_account`, `ambiguous_question`, `tool_error`,
`budget_exhausted`), value, currency and row IDs. Match status and reason exactly.
Tool validity covers schema, references, scope and execution. Report valid
calls over attempted calls and wholly valid required traces over all questions.
An answer must cite a valid supporting tool result. Keep invalid, missing and
failed answers in the denominator.

### Shared intake and row contracts

M3 owns `schemas/reader/intake-v1.json` and `schemas/reader/rows-v1.json`.
M3, M4 and M7 use both verbatim. Intake pins the PDF text extractor, version
and options, page separator, tokenizer and windowing policy. Use the whole
document if input plus output fits 16,384 tokens. Otherwise use harness windows
with page boundaries and a versioned continuation-state schema for context
available at inference. Preserve extractor reading order and pin OCR version
and options. The row schema defines extraction targets, raw lexemes, visible
evidence references and unknown reasons. M3 scores exactly what the harness
produces.

## 4. Scope and constraints

This task writes this plan only: no models, OCR, rendering, APIs, tests, commits,
pushes, ROADMAP or notebook edits. Never open private storage, Statements,
`experiments/fresh`, `experiments/v7`, or `experiments/public_ledgers`.
Later public execution is local and bounded; released data/weights use audited
public or hand-set inputs only, including vocabularies, prompts and noise rules.
No private-derived calibration, even from aggregate statistics.
Audit existing synth code, templates and assets using `reports/m4/generator-audit.md`.
Fixture alignment produces references for review. The legacy v4 generator's
printed references and schema-like field names disqualify its raw inputs.
Implement under `src/finlab/reading_bench/` with public artifacts outside Git
under `<data root>/bench/reading-v1/`. Keep sealed inputs, gold and seed and all
unseen-family templates and generators under `<data root>/bench/reading-v1/sealed/`.
Commit only hashes of those assets. Use bounded local workers and offline assets.
Log failures, latency, peak RSS, GPU, runtime, context and quantization.

## 5. Expected outcomes (pre-registered, do not edit after start)

| Metric | Stock local 9B expectation | Future tm-reader target |
| --- | --- | --- |
| Extraction headline / row recall / precision | 0.65–0.85 / 0.75–0.95 / 0.85–0.98 | Statistically beat both LLM baselines; recall/precision ≥0.98 |
| Signed exact / strict JSON / reconcile | 0.90–0.99 / 0.90–0.99 / 0.50–0.85 | ≥0.99 / ≥0.99 / ≥0.90 |
| Unseen headline loss / unsupported rows | 0.03–0.12 / 0.001–0.02 | ≤0.03 / ≤0.001 |
| History valid traces / exact tool-supported answers | 0.85–0.98 / 0.70–0.92 | ≥0.99 / ≥0.95 |
| Fresh real row recall | 0.00–0.50 | See section 7 |

The v5.3 4B negative control must score ≤0.30 on public dev. A higher headline
means the bench does not separate input formats. Expect the open comparator
to exceed stock 9B by 0–0.15 and limited parser coverage outside supported formats. For stock 9B, a public dev headline
minus the fresh real headline >0.15 means the public split does not predict
real. Apply this check when a fresh local result exists. If stock clears every
gate, report it before justifying any training.

## 6. Procedure

1. Close the Opus-high review fixes. Audit generator ancestry and permissions,
   freeze all eight family designs and approve the contracts and rubric.
2. Generate truth, split groups, render PDFs, extract native text and run local OCR.
   Review representative pages per family/language/currency and ambiguous, FX and
   noisy targets. Freeze only after gold and evidence review.
3. Freeze manifests with hashes and sizes, group IDs, splits, slices, ancestry,
   versions, asset hashes, seeds and review and permission receipts. Keep sealed
   details outside Git. M3 owns and freezes `configs/reader/m3-exclusions-v1.json`.
   M4 pins its hash. List family IDs, aliases and ancestors with `role`
   (`seen_shared` f01–f04 or `unseen_reserved` f05–f08 and relatives), template,
   generator, noise-preset and question-template hashes, reserved vocabulary-pool
   hashes, all eval parent, derivative and ledger content hashes and structural
   fingerprints, and seed namespaces. Keep reusable design hashes in their own
   inventory fields. Include bench-v1 `test` and
   `test_unseen_layout` parents (hashes and fingerprints), unseen layout families
   and seed. M4 needs zero overlap with any listed content hash or fingerprint.
   M4 uses seen family designs with fresh truth and M4-only seeds. The custodian
   checks M4 structural fingerprints against reserved families and returns an
   aggregate gate receipt.
4. Before M4 data is built, freeze and hash a deterministic code adapter from
   rows-v1 to bench-json-1 for tm-reader on bench-v1. Map harness-produced rows
   to legacy fields, preserve missing values and use the legacy scorer. Report
   adapter revision and legacy results. Freeze model IDs, prompts, templates,
   quantization, runtime and decoding. Run stock Qwen3.5-9B, v5.3 4B negative
   control and the code parser (`experiments/real-extract/extract.py`) locally
   on public dev. Compare on the same supported-bank subset and report
   inapplicable formats.
   DeepSeek V4.1 Flash via OpenRouter receives public inputs only.
   **Comparator run HALTED until the user approves budget and access. All other
   M3 work proceeds locally. M5 cloud GPU work is also halted pending user
   budget and access approval.** Verify availability, licence and price before
   running. If unavailable, freeze a replacement before scoring.
   Hard comparator cap $25 across dev now and sealed later, including retries.
   Estimate about $18 with headroom. Budget up to 720 extraction calls plus 600
   Q&A questions at up to 8 turns each. At 4k input and 2k output tokens per call,
   illustrative rates of $0.30/M input and $0.75/M output give about $14.90 before
   20% headroom. Reprice using measured token counts and verified rates.
5. Implement proposed CLI (not existing commands):
   `finlab reading-bench score --manifest <hash-pinned> --predictions <file> --split dev --checkpoint <hash> --out <dir>`.
   On checkpoint completion, run local dev inference and this scorer. Cache by
   checkpoint, manifest and prompt hash. Block promotion on failed or missing
   scores. Default cloud cap is zero. Report aggregate JSON/Markdown and public
   per-statement counts and paired comparisons.
   The root orchestrator (Claude Opus) is the sealed-test custodian. Unseal once
   with a frozen candidate receipt and predeclared baselines. Write an unlock
   receipt with candidate, baseline and manifest hashes and timestamp. Run M3
   baselines on dev first and sealed baselines with the candidate. Later tuning
   requires a new test version.
6. For fresh real, register only statements never used in parser or reader design
   or tuning, after model and code freeze. Local Claude Opus labels all extraction
   rows blind with no model outputs visible, following the fresh-test protocol.
   Freeze reviewed gold, model and import-closure hashes. Local Claude Haiku runs
   `finlab reading-bench local-score --receipt <local-only> --counts-only --offline`
   once for stock and the supported-bank parser in M3. Later candidate scoring
   uses a new fresh set with frozen candidate and baselines. Opus provides the
   labels. Keep sensitive artifacts in owner-controlled local
   storage. Export only counts, denominators, CIs, coverage and opaque freeze ID.
   Atomic started/spent receipts enforce one use. Keep these statements out of
   Open training. Below 30 eligible statements or 1,000 eligible rows, close M3
   with the explicit blocker "fresh local result: pending".

## 7. Acceptance gates

Freeze metric formulas before inference; show counts and CI90 for each slice.
Match duplicate rows one-to-one within account using date/normalized description
and fixed occurrence order, independent of amount/sign; ambiguous matches are
unresolved and reported. No amount-based join that hides signed-amount mistakes.
Recall = matched/gold rows; precision = matched/emitted rows; also report complete
row exactness. Unsupported rows = unmatched emitted/gold rows (fixed denominator).
Strict JSON uses the original entire response, before cleanup. Missing/invalid
outputs are misses, not dropped observations; zero/undefined denominators cannot pass.
Signed amount exact is exact Decimal signed value + currency on matched rows.
Reconcile requires every account's opening + signed posted rows = closing under
product rules; ineligible/missing cases count against all-statement reconcile rate.
Reading headline = equal-weight seen/unseen macro field exactness over required
visible fields, with extras penalized and null/abstention wrong for known fields;
equal-weight native/noise within each parent. Publish EN/FR, CAD/USD, FX, multi-page,
input-type and family slices. Real headline is field exactness over required
visible fields in one stratum. History gate = exact and tool-supported answers /
all questions.
Use 2,000 paired whole-statement bootstrap draws, percentile CI90 (5th/95th),
seed 2026111904; reuse identical sampled clusters for both arms and recompute metrics.
Keep variants/questions together; history clusters are independent ledger histories
(the statement-equivalent unit). Stratify extraction by seen/unseen so draws retain
both. Publish dev truth/Q&A seeds and nonsealed run seeds in their namespaces.
Keep sealed generation seeds outside Git and commit their hashes only. Record
unsupported endpoint seeds and limits on reproducibility.

| Gate | Required outcome |
| --- | --- |
| M3 build complete | Frozen reviewed cohorts, licences/exclusions, scorer and local baseline reports including the negative control. Track comparator as pending until approved and scored. Local interface implemented, fresh local result or explicit pending blocker |
| Reader extraction | Recall/precision ≥0.98 each; unsupported rows ≤0.001 per gold row; strict JSON ≥0.99; unseen headline loss ≤0.03 |
| Public statistical win | Reading headline beats stock and best open measured, paired delta CI90 lower bound >0 against each |
| History | Wholly valid required traces / all questions ≥0.99 and exact and tool-supported answers / all questions ≥0.95 |
| Local real success | Recall/precision ≥0.98; matched signed exact ≥0.99; reconcile ≥0.90; candidate lower CI90 > stock upper CI90 on headline; paired CI90 lower bound ≥0 vs parser on supported-bank headline, and no lower point recall/precision/signed exact/reconcile |
| Existing bench-v1 | core300 headline ≥0.87 and above every measured model (historical best 0.867); row/JSON/hallucination/unseen bars from acceptance also apply, with legacy metric definitions reported separately |

Signed exact ≥0.99 and reconcile ≥0.90 are additionally adopted for fictional
reading inputs; acceptance mandates them on real data. New row hallucination is
not bench-v1's unsupported-value-lexeme metric: report both without relabelling.
M3 baseline failure is diagnostic, not a requirement that stock pass reader bars.
No M5/release success claim without later candidate gates; no real win with a
pending local result. Data/scorer/permission failures block freeze; insufficient
CIs block claims. Never tune using sealed/fresh outcomes; new version/set required.

## 8. Deliverables

Deliver shared contracts, rubric, audit inventory, permission ledger, frozen
manifests and exclusion file, reviewed gold/evidence, CLI, checkpoint hook,
local-only scorer and baseline/cost/resource reports.
Effort estimate (agent wall-clock, uncalibrated): design S 15 min; contracts/audit
M 30 min; generation/freeze plumbing L 60 min; scorer/tool/checkpoint hook L 60 min;
local interface M 40 min; baseline/report wiring M 30 min. Serial authoring path
235 min across bounded assignments, excluding runtime, review and local annotation.
Risks include gold review, family independence, endpoint availability, context
overflow and too few eligible real statements. The no-lower-point rule on
supported banks may require near-perfect output. Keep the stricter bar.

### Ownership

- M3-public builder is GPT Sol, responsible for public dev, contracts and scoring.
- A separate GPT context from M3-public and M4 builds unseen families and
  the sealed test.
- M4 builder is GPT Sol in its own context.
- Root orchestrator Claude Opus holds sealed assets and runs the overlap check
  and unlock. Local private work uses Claude Opus for labels and Haiku for scoring.

## 9. Results (filled after execution)

Not run. This task authored the plan only; no benchmark, models or scorer built.

## 10. Expected vs actual

| Metric | Expected | Actual | Verdict |
| --- | --- | --- | --- |
| Public extraction/history and local real | Section 5 hypotheses; section 7 gates | Not run | Pending |
| Artifacts, hashes, runtime and cost | Section 6 frozen receipts | Not produced | Pending |

## 11. Deviations and follow-ups

- Public gold re-review prompted a scoring rubric revision: null-description fallback excludes surplus keyed identities, and unmatched emitted transaction rows carry a fixed 15-field penalty. The public extraction indexes record the reviewed aligner and base manifest. Re-score with the revised rubric before comparing baselines.
- Public gold review prompted a pinned OCR text rebuild that recovered 30 dev and 28 seen-family diagnostic descriptions, recorded character-loss subtypes for 14 remaining nulls, and added unique account/date pairing for gold rows with null descriptions. See [public results](../../reports/m3/public-results.md).

- The custodian froze the [M3 exclusion inventory](../../configs/reader/m3-exclusions-v1.json)
  at SHA-256 `32506ac701417ed3a1c7188a66e088a5cad656712d3d46ebb4a9afb6d77c7493` after applying the public gold review 2 handoff.
  The [Phase A overlap rerun](../../reports/m3/sealed-overlap-receipt.json)
  found one prohibited structural relative. M4 admission is **BLOCKED**.
  Retire M4 layout `f09` and avoid grouping the primary transaction register
  into activity-day blocks. Recheck the replacement before admission.

- Sealed gold review prompted 32 evidence-backed OCR description repairs
  across 28 parents after scanning all 240 OCR parents. The custody receipt
  pins the original aligner and the span repairs. The scorer pairs incomplete
  gold keys in unique row-local or surviving-key scopes, and unresolved rows
  stay in the denominator. Exact-gold replay matched all 12,608 sealed and
  10,546 public rows. The refreshed sealed manifest is SHA-256
  `d6c8f5761d3ea632b47210724cf9c9f50e3f2790e821d03add4b6cd3641bdfb8`
  and the frozen exclusion inventory is SHA-256
  `853dc4e9472a2267d70418c131e732cc46909aeb8e21f620e2ba1b92649fc2db`.
  The public manifest pins still apply. Re-score baselines with the revised
  scorer and apply the new exclusion pin before the next M4 admission check.

Open items are eligible fresh-set coverage and comparator budget/access approval.
Verify endpoint availability, licence and price before any approved run.

