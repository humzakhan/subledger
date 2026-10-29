# Dataset v3.1 plan (final, after Opus 5.5 and Sol reviews, 2026-10-26)

Goal: one fictional dataset that accurately fine-tunes Qwen3.5-4B (flash) and
Qwen3.5-9B (main) for Tickmark, a fully offline accountant app. Training happens
later, in the cloud, on the fictional export only. `v3-full` stays as a
read-only backup.

## Hard constraints (unchanged)

- No cloud agent sees real content.
- Real data is used only through local scripts that print aggregates, and only on the WORK split.
- The holdout (latest 6 Amex cycles, latest 3 per Tangerine account) is never used for tuning or generation.
- At the end it is scored exactly once per final 4B/9B pair, locally, with the run logged.
- No metric gaming: every distribution gate has a plausibility gate, and corrupting text is banned.
- At most 4 heavy processes, and GPU jobs run one at a time.
- No uploads and no commits.
- Decimal strings for money. Missing evidence is null with a reason.

## Review dispositions

Accepted:
- order fixed (contracts → descriptors → render → OCR → alignment → tasks);
- OCR needs alignment, not exact-substring visibility;
- continuation needs a contract;
- code owns arithmetic and carried state;
- schema gaps (FX original/posted, evidence refs);
- Gate 4 misdescribed (reads WORK ledgers row-wise, prints aggregates) and exits 0 on FAIL;
- frozen classifier plus a held-out second classifier;
- scorer too lenient (row key ignores account and currency; null==null QA; first-200 val only; gold-derived output caps);
- three canned QA templates;
- task assignment after chunking skews the mix;
- 4B-only tokenizer;
- serving contract under-pinned (serialization, thinking, decoding, quantization);
- rebuild plumbing hardcodes v3-full;
- export guard rejects v3.1;
- categorizer loader is capped at 300k rows;
- categorizer is logistic regression, not LightGBM (docs corrected);
- "unseen accuracy must not jump" replaced by a direct merchant-family separation audit;
- the 25% long-example share replaced by real aggregates.

Rejected:
- Per-model chunk sizes (Opus). One shared serving chunk policy keeps the 4B/9B comparison fair and the app simpler.
- "Gate 4 reading synthetic households across splits is leakage" (Sol). The gate measures generator realism and trains no model. It is kept, but C may only tune against train-split households.
- Sol's 9–20 engineering-day estimate. Work is parallelised across children with bias-for-speed; see the timeline.

## Stage 0: contracts (orchestrator plus Sol, about half a day)

Everything downstream depends on these. They are written to `V31_CONTRACTS.md`.

1. **Serving input contract.**
   - One line-preserving text serialization for both native PDFs (pdfplumber, pinned version and flags) and OCR output (lines in reading order).
   - Same page joiner, prompts and system text.
   - Thinking disabled.
   - Greedy decoding with output caps derived from input length only.
   - Deployment quantization recorded (Q4 for evaluation as served).
   - The app uses exactly this code path.
2. **Schema `tickmark-extract-2`.**
   - Adds per-row account and currency.
   - Adds FX original amount/currency and posted amount.
   - Adds evidence references (page and line ids).
   - Keeps the null-with-reason fields.
   - The model extracts printed values only: rows, printed opening and closing balance, printed totals.
   - Code computes sums, reconciliation and carried state.
3. **Chunk/continuation contract.**
   - Chunks break only at row boundaries, using a shared token budget (about 3k input tokens; set by Sol from tokenizer counts).
   - Code carries account section, page index and seen-row ids, and dedupes overlaps.
   - The model gets a small code-built header of state and returns only that chunk's rows.
   - Training includes headers with stale or incomplete state, so recovery is learned.
4. **Split freeze.**
   - The manifest pins household, layout family, merchant family, parent record and every derivative to one split.
   - Validated by assertion.
5. **Evaluation protocol** (frozen before any training):
   - same test docs;
   - per-task, per-format, per-language and per-length metrics with 95% confidence intervals on the full test and OOD sets;
   - row key = account + date + amount + currency + descriptor;
   - critical-field exact match;
   - missed-row and unsupported-row rates;
   - abstention reported separately from value accuracy;
   - evidence-ref validity;
   - latency and memory at the deployed quantization.

   Training budget: identical data order and token budget, plus a small LR sweep per model chosen on validation only.
6. **Real-label check (aggregate only).**
   - Confirm whether `review.csv` and `review_holdout.csv` can grade extraction or only categories.
   - If only categories, D also needs an extraction-label spec, which goes to the user for review.

## Stage 1: generator fixes (parallel, about 1 day)

- **C. Descriptor realism (Luna).**
  - Layout fixes (spacing, fixed-width, truncation, prefix mix, city placement), tuned only against train-split households.
  - Gate 4 is frozen as it is now. A second classifier (gradient-boosted character n-grams) is added and run by the orchestrator only; C never sees it.
  - Gate 4 exits non-zero on FAIL and reports full plus calibrated results with confidence intervals.
  - I eyeball 20 rows before any AUC is shown.
  - Accept: both classifiers have calibrated row AUC ≤ 0.75, all 32 gates pass, and the merchant-family separation audit passes.
- **E. Plumbing (Sol).**
  - Parameterise roots and checkpoints in `full_build.py`.
  - Export guard accepts any approved synthetic version.
  - Bounded full-scale categorizer loading.
  - Schema v2 serializers.
  - Scorer rewritten to the Stage 0 protocol.
- **F. Task design (Sol).**
  - Tasks assigned per source document before chunking.
  - Token budget per task, format, language and length bucket, with the length mix from real WORK aggregates (pages per statement, rows per statement), built locally and aggregate-only.
  - At least 20 QA templates, including value questions where the abstain answer is not a fixed string.
  - Negative reconciliation cases: missing page, duplicated page, misprinted total, damaged amount.

## Stage 2: pilot integration (Sol, about 1 day)

- Small build: about 50 households, all formats.
- Render, then OCR (the OCR stage in the build, resumable, engine and model hashes recorded), then alignment, then tasks, then export.
- **OCR alignment.**
  - Fuzzy-align OCR lines to the printed-text reference, taken from the render, not the ledger.
  - Each field is classified as read / recoverable from other printed evidence / illegible → null with reason.
  - Full truth is kept separately, so missed rows still count in scoring.
- **OCR metrics.**
  - CER against the printed-text reference.
  - Amount exact match by capture type.
  - Image-illegible counted separately from OCR-error.
- **Preregistered thresholds**, fixed now and adjusted only with a recorded reason:
  - native PDFs: amount exact match ≥ 99.5%;
  - captures: CER ≤ 5%;
  - zero OCR-wrong amounts labelled as resolved;
  - chunk merge: zero lost or duplicated rows across chunks in code.
- I review the pilot before scaling: 20 rows, 5 chunked statements, 5 OCR examples.

## Stage 3: full rebuild v3.1 (Sol, about 1 day machine time)

- 1,000 households, the same split manifest, rebuilt in `synthetic/v3.1-full`.
- All gates, plus both realism classifiers.
- Retrain the categorizer and matcher locally and report against the v3-full baselines.
- Export `v3.1-full/export/llm` with:
  - SHA256 hashes and the guard;
  - a README pinning the serving contract;
  - token histograms from both the 4B and 9B tokenizers (the 9B tokenizer is fetched as hashed tokenizer-only prefetch);
  - the recommended training sequence length.

## Stage 4: final review (orchestrator)

- Spot checks and a private-reference grep.
- Before/after report to the user.
- Then the dataset is ready for cloud training.

## D. Real-holdout harness (Luna, parallel with Stages 1–3)

- Local scorer implementing the Stage 0 protocol on reviewed real labels.
- Develops on WORK labels only.
- The holdout run is logged and allowed once per final pair.

## Timeline and dependencies

- About 3–4 days wall-clock in total, of which about 1 day is unattended machine time.
- User: label review, plus an extraction-label spec if Stage 0.6 finds one is needed.
- Cloud access: needed for training only.
