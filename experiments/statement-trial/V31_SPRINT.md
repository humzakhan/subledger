# v3.1 sprint (2026-10-26): 6-hour budget

Source of truth: `V31_PLAN.md`. This file narrows that plan to a 6-hour budget and assigns file ownership.

The pilot is mandatory before the full build.

## Execution context

This runs on Humza-Desktop (the user's own PC, under Windows/WSL). It is not OVH.

The user has authorized these runs locally:
- builds, rendering, OCR (GPU), gates;
- categorizer and matcher retrains.

No LLM training, no uploads, no commits.

Use the existing project environment, with uv and the OCR dependency group already declared in `pyproject.toml`.

## Privacy

- Never open `F:/projects/finance-models-data/private/**` contents in your own context, and never open `C:/Users/humza/Documents/Statements`.
- Existing local scripts (`gate4_realism.py`, `shape_profile.py`) may *run* on WORK data, because they print aggregates only.
- The holdout is never read.
- Nothing real goes into code, logs, prompts or the export.

## Timeline (T = launch)

| When | What |
| --- | --- |
| T+0:00 → T+2:00 | Code. Each owner works only in their files. |
| T+2:00 | `INT` runs the pilot: 50 households, all formats, all stages. |
| T+2:45 | Orchestrator reviews the pilot. Go/no-go. |
| T+3:00 → T+6:00 | Full build into `synthetic/v3.1-full`. Up to 4 parallel workers. GPU jobs run one at a time. |

## Process cap

At most 4 heavy processes machine-wide.

Before the pilot:
- `DESC` gets 1 slot.
- `OCR` gets 1 slot (GPU).
- `INT` gets 1 slot.
- `EVAL` gets 1 slot.

From the pilot on, `INT` owns all 4.

## Ownership (do not edit files owned by someone else; coordinate via the notes files below)

- **INT (Sol), integrator.**
  - Owns: `V31_CONTRACTS.md`, `tickmark-extract-2.schema.json`, new `chunking.py`, `pilot_tasks.py`, `full_tasks.py`, `full_build.py`.
  - Runs the pilot and the full build.
- **EVAL (Sol).**
  - Owns: `export_guard.py`, `smoke_common.py` (bounded full-scale loader), new `eval_protocol.py`, `gate4_realism.py` (exit code and confidence intervals only), new `gate4b_ngram.py`.
  - `gate4b` is a held-out realism check: a gradient-boosted classifier on character n-grams, using the same aggregate-only privacy rules as gate4. Its results go only to the orchestrator; never write them where DESC reads.
- **DESC (Luna).** Owns `descriptors.py`, the descriptor parts of `world.py`, and `realism_gates.py/.yaml` (additions only).
- **OCR (Sol).** Owns new `ocr_stage.py`, new `ocr_align.py`, and `capture_ocr_edges.py`.

Each owner writes progress and interface notes to `V31_NOTES_<OWNER>.md`. Read the other owners' notes for interfaces.

## Contract summary (INT writes the full version in `V31_CONTRACTS.md` by T+0:40)

1. **Line-preserving serialization.** Native PDFs use pdfplumber words grouped into visual lines, top to bottom, pinned flags. OCR uses OCR lines in reading order. Both use the same page joiner and the same line ids `p<page>l<line>`. Thinking is disabled. Prompts are fixed.
2. **Schema `tickmark-extract-2`.**
   - Rows carry: account, date(s), descriptor, amount and currency.
   - FX rows add original amount and currency.
   - Every row has an evidence ref (line ids).
   - Printed opening/closing balances and printed totals.
   - Null with reason when unreadable.
   - The model never computes sums; code does.
3. **Chunking.**
   - Chunks break at row boundaries, using a shared input budget (about 3k tokens) measured with the 4B tokenizer and checked with the 9B tokenizer. Fetch the 9B tokenizer files only, hashed.
   - A code-built header carries account section, page index and last row ref.
   - About 15% of headers are stale or incomplete, so the model learns to recover.
   - Code merges chunks and dedupes overlaps.
4. **Tasks.**
   - Assigned per source document before chunking.
   - Token budget per task, format, language and length bucket.
   - At least 20 QA templates.
   - Negative reconciliation documents: missing page, duplicated page, misprinted total, damaged amount. The model reports printed values plus a flag; code reconciles.
5. **Splits.** The existing `v3-full` household → split manifest is frozen and reused. Layout families, merchant families and all derivatives follow it. Assert it.
6. **Evaluation protocol** (`eval_protocol.py`).
   - Row key: account + date + amount + currency + descriptor.
   - Critical-field exact match; missed-row and unsupported-row rates.
   - Abstention reported separately.
   - Evidence-ref validity.
   - Per-slice results with bootstrap 95% CI.
   - Output caps from input length only.

## Pilot thresholds (preregistered)

- `world_verify`, render verify, all 32 realism gates and export guard: pass.
- Native PDFs: amount exact match against the printed-text reference ≥ 99.5%.
- Captures: CER ≤ 5% on legible captures.
- Zero OCR-wrong amounts labelled as resolved.
- Chunk merge: 0 lost and 0 duplicated rows, in code.
- Every assistant target validates against schema v2. Evidence refs point to real line ids.
- Gate 4 calibrated row AUC ≤ 0.75. This is reported, and it is a hard gate only for the full build.
