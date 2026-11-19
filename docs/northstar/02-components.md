# 02 · Components

Back to [NORTHSTAR.md](../../NORTHSTAR.md). Bars for each piece are in
[03-acceptance](03-acceptance.md). Live scores are in [STATUS.md](../../STATUS.md)
and [reports/opencat/STATUS.md](../../reports/opencat/STATUS.md).

## tm-reader-9b

The flagship. An LLM agent that reads statements and drives the other pieces.

| Field | Spec |
| --- | --- |
| Base | Qwen3.5-9B (Apache-2.0, card hashed in `reports/opencat/s1bc-models-r3.md`) + LoRA |
| Input | Raw rendered-PDF or OCR text, exactly as the harness extracts it. Never pre-split fields |
| Output | Strict JSON rows; plain answers; tool calls |
| Skills | (1) read statements, (2) answer spending-history questions via tools, (3) route rows to tm-cat / tm-gate, (4) say "unknown" for missing values |
| Never | Arithmetic, totals, sign or FX guesses, inventing rows. Code owns these |
| Train on | Fictional rendered statements (many layouts, EN/FR, noise), fictional ledgers for history Q&A, public data with licence evidence |
| Test on | bench-v1, the reading bench (M3), real statements locally (eval only) |
| Runs on | 12 GB GPU at 4-bit, fully offline |
| Lesson | v5.3 4B scored 0.98 on fictional data and 0 of 1,112 real Amex rows: train inputs must look like real extracted text |

## tm-cat-0.6b

| Field | Spec |
| --- | --- |
| Base | Qwen3-Reranker-0.6B (Apache-2.0) + LoRA, recipe C |
| Task | Rank the user's candidate categories for one transaction (open set; categories are text, not fixed IDs) |
| Data | Public ledgers + fictional pairs, frozen mix, 135k pairs (3× more did not help) |
| Today | E-dev-select top-1 **k0** (plan headline): C 56.64 (Beam) / 55.94 (local retrain); TF-IDF+LR 49.8 (canonical slice); stock 9B 38.3 (v2 prompt, 512 episodes). Top-1 all: C 61.74 / 59.49 |
| Plan | [2026-11-16-open-cat-line.md](../../planning/plans/2026-11-16-open-cat-line.md) |
| Note | The planned `tm-cat-4b` failed the transfer check (+0.47 pp < +2); S4 decides go/no-go for the 0.6b |

## tm-gate

| Field | Spec |
| --- | --- |
| Kind | Calibrated classifier over tm-cat outputs (logistic/isotonic or LightGBM; simpler wins within 0.5 pt) |
| Job | File silently, or ask with top-3 suggestions |
| Fit | E-dev-calib only; threshold frozen there, never on E-test |

## Benchmarks

| Bench | Content | Status |
| --- | --- | --- |
| `na-txcat` | Public North American transaction categorization: E-dev, sealed E-test | Built (opencat S0/S2); E-test scored once in S6 |
| Reading bench | Statement → rows, plus history Q&A; public/fictional split for release, real split local only | To build (M3) |
| bench-v1 | Fictional extraction core300/1k + cat-1k | Exists ([bench/](../../bench/README.md)); smoke test, never "done" alone |

## Harness

Deterministic code that wraps the models: PDF/OCR text intake, known-bank code
parsers, Decimal money core (raw-string Decimals, signs, currencies, FX kept
separate), reconciliation, the tool API the reader calls, memory of user
answers, export. Offline, no cloud API. Lives in `src/finlab`; the public
subset is chosen in M7.

## Not in v0

The matcher (transfers/duplicates) has only 26 labelled pairs; it stays private
and returns in a later release. See [06-non-goals](06-non-goals.md).
