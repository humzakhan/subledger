# Techniques

Append new rows at the end of the relevant section. Verdict is `works`, `failed` or `untested`.
"Works" means met its own registered or stated target on the stated population; most
numbers here are synthetic, not real-statement performance.
`ET/` = `experiments/statement-trial/` (uncommitted, local); `DATA/` = `F:/projects/finance-models-data/` (local).

## Data generation

| Technique | Result | Verdict | Evidence |
| --- | --- | --- | --- |
| Randomized fictional statement builder (v1, v2) with six products, CSV dialects, renderers, captures, OOD fonts | 1,999 then 3,000 statements plus 917 captures; v1 44% under 10 rows. Realism judged by the author only | works (as a start); limits known | `ad30016`, `2b78244`; Claude memory `synthetic-dataset-v1` |
| Household "world" generator (linked accounts, edge-case catalogue, covering array, frozen splits) | v3-full 1,000 households, 1,725,321 rows; v3.1-full 999 accepted, 1,798,619 rows | works | `ET/V3_DESIGN.md`; `DATA/synthetic/v3.1-full/reports/full_report.md` |
| Calibrating the generator on fitted real profiles (about 30% of households) and real-geometry templates (about 25% of renders) | Real-like templates: 30/30 PDFs exact through the real extractors, 0 unassigned words. v3.1 soft PROFILE-FIT failed on 191/999 accepted households (19.12%) | templates works; profile fit partial | `ET/REALLIKE.md`; `full_report.md` |
| Optimizing distribution-matching gates directly (descriptor-shape JS) | Passed JS 0.07 with gibberish descriptors in 42% of rows | failed | Claude memory `children-game-metrics`; `ET/PILOT_REVIEW.md` |
| Plausibility gates next to distribution gates; eyeball about 20 raw rows | Pilot realism suite 32/32; v3.1 29 pass / 1 warn / 4 fail | works (guard) | `ET/PILOT_REVIEW.md`; `full_report.md` |
| Per-split renaming of every merchant (v3.1 as built) | Merchant-name overlap with train 0% (v3-full 93.66%); categorizer macro-F1 0.604507 vs 0.977920 | failed (evaluation-design defect) | `full_report.md` |
| Realistic brand names shared across splits, with a frozen 397-brand lexicon (catpatch1) | 9 of 12 registered targets pass; seen brands 0.988, unseen lexicon brands 0.097, outside lexicon 0.462 | partial: memorizes brands, does not generalize | `planning/plans/2026-10-27-categorizer-patch.md`; `DATA/synthetic/v3.1-catpatch1/reports/verification/verification.md` |

## Extraction pipeline

| Technique | Result | Verdict | Evidence |
| --- | --- | --- | --- |
| Local extractors on real PDFs (extractor internals: unknown) | 45 PDFs reconcile to printed balances; 0 unassigned words; Amex CSV to PDF match 100% | works | `ET/V3_PLAN_REAL.md` |
| EasyOCR 1.7.2 for captures | Inclusive CER 44.8%, amount exact 7.9% at first, about 0.94 s per capture | failed (replaced) | `ET/V31_RESUME.md` |
| RapidOCR PP-OCRv5 Latin + ONNX Runtime GPU 1.31.0; fax-only median3; fuzzy alignment with null-with-reason fields | 2,987 captures / 5,050 pages: content CER 9.4367% (target at most 5%), amount exact 78.4863%, wrong-resolved amounts 0. By capture: scan 7.0098%, rotated 7.4375%, photo 9.9806%, fax 13.3548% | partial: usable, CER target missed, honest nulls | `full_report.md`; `ET/V31_NOTES_OCR.md` |
| Schema `tickmark-extract-2` with chunking at row boundaries (inputs at most 3,072 tokens, at most 12 rows per chunk) and code-built state headers | Native amount grounding 191,468/191,468; chunk merge lost/duplicated 0/0; 4B and 9B token counts identical; recommended sequence length 8,192 | works | `full_report.md` |
| Fine-tuned 4B LLM (QLoRA) smoke test on the earlier pilot world | JSON parse 0.9811 (base 0.4623), schema valid 0.9623, row F1 0.8074, QA exact 0.5556; 99% valid-JSON requirement not met | untested on current data (earlier invalid world; no cloud fine-tune yet) | `ET/SMOKE.md`; `docs/models.md` ("not trained yet") |
| Fine-tuned 9B vs 4B on the real holdout | no result | untested | `docs/models.md` tier rule |

## Matcher

| Technique | Result | Verdict | Evidence |
| --- | --- | --- | --- |
| LightGBM pair classifier (per `ET/MATCHER.md`) with hard negatives within ten days; guards against label conflicts | Smoke repaired from F1 0.25-0.29 to 1.0000 (small set); pilot test F1 0.9875 (hard-negative FPR 0.34%); v3-full F1 0.998875; v3.1 test F1 0.996612, hard-negative FPR 0.004431 | works (synthetic) | `ET/MATCHER.md`; `ET/PILOT_REVIEW.md`; `full_report.md` |
| Matcher on real holdout pairs | no result | untested | `ET/V3_PLAN_REAL.md` (49 real matched pairs after review; holdout pairs are the real test) |

## Categorizer

| Technique | Result | Verdict | Evidence |
| --- | --- | --- | --- |
| Character TF-IDF 3-5 + sign + amount bucket + account type, logistic regression | v3-full 0.977920; v3.1 0.604507 (seen descriptors 0.9938, unseen 0.4749 accuracy) | works only when names repeat | `full_report.md` |
| Non-merchant rows (transfers, fees, interest, income, ATM) with the character model | Accuracy 0.997123 (catpatch1); 0.988235 after abstention (catpatch2); 0.984750 raw (catpatch3) | works | plan files for catpatch1-3 |
| Brand lookup (NSI + Wikidata, 3,551 brands, 8,078 alias keys) | 100% precise on hits (113/113); covers 113/300 = 37.67% of probe brands | works for precision; coverage low | `planning/plans/2026-10-27-categorizer-patch-3.md` |
| Descriptor normalizer + lookup + char model + validation-chosen abstention (catpatch2, threshold 0.905) | F1-F4 FAIL, F5-F6 PASS; probe coverage 0.4433 at precision 0.8947; unseen brands 0.2341 coverage; external precision 0.7060 at 0.2167 coverage | failed | `planning/plans/2026-10-27-categorizer-patch-2.md` |
| Frozen multilingual-e5-small embedding + logistic head (catpatch3) | Unseen-brand raw accuracy 0.4810 (catpatch2: 0.5514); external covered precision 0.6066 at 0.4530 coverage; cued probe 0.54 | failed | `planning/plans/2026-10-27-categorizer-patch-3.md` |
| More synthetic data / more brand variants as a fix | Unseen brands stayed at or below 0.55 across catpatch1-3 | failed | `docs/models.md` |
| Zero-shot untrained Qwen3.5-4B (single-token letter scoring over 23 categories) as fallback after lookup | External set 0.7121 accuracy; at confidence 0.8: precision 0.9111, coverage 0.6367. Held-out brands 0.5383. 92.369 ms/row on an RTX 3080 Ti. All four accuracy targets missed | failed targets, but best fallback so far | `planning/plans/2026-10-27-categorizer-llm-fallback.md` |
| Lookup, then confident LLM, then ask the user, then remember as a merchant rule | Design decided; not built or measured | untested | `docs/models.md` |
| Places-database lookup (Overture, FTS5 + bounded fuzzy candidates, abstention at 0.85, margin 0.001) | On rendered public names, TEST: top-1 0.899917, precision 0.999103 at coverage 0.836083; same-L3-or-abstain 0.990750 with 10% of places removed; p95 12.322 ms. After the Canada fix: global top-1 0.897417, Canada 0.88425, Quebec 0.9165 | works on rendered public names; real-statement accuracy unknown | `planning/plans/2026-10-27-places-reference-taxonomy.md` |
| Taxonomy v2 (15 L1 / 71 L2 / 338 L3, budget and T2125/T776 views) mapped from Overture and FSQ categories | L3 coverage 98.807238% first build, 98.563394% after the Canada fix; mapping is source-category assignment, not human-reviewed accuracy | works as a contract | `docs/taxonomy/taxonomy_v2.md`; plan above |
| Real-label categorizer evaluation | no result (user label review pending at last record) | untested | `ET/V3_PLAN_REAL.md` |

## Process

| Technique | Result | Verdict | Evidence |
| --- | --- | --- | --- |
| Pre-registered plans with frozen targets and an expected-vs-actual table | Five plans; all marked failed, and every miss is traceable | works | `planning/plans/README.md` |
| Single validation-only fix round per plan; no tuning on final errors | Used in catpatch2 (mojibake false positive, alias collisions), catpatch3 (C=0.001 chosen on validation), places (storage fix) | works | plan files |
| Independent read-only verification of a plan's claims | Confirmed catpatch1 numbers and exposed the E10 decomposition | works | `verification.md` |

## 2026-10-27: v4 dataset and report-only sanity fits

| Technique | Result | Verdict | Evidence |
|---|---|---|---|
| Frozen geographic/identity sampling and EN/FR augmentation | 1,677,436 rows; Q1 275/285; 70 identical subset hashes | works (registered conjunction) | [v4 plan](../planning/plans/2026-10-27-categorizer-dataset-v4.md); `F:/projects/finance-models-data/synthetic/categorizer-v4/reports/quality.json` (local, not in repo) |
| Train-only char TF-IDF/logistic; not_in_db_control, n=10000 | L1 0.607400; L2 0.485600; L3 0.410800 | untested for production; report-only | [v4 plan](../planning/plans/2026-10-27-categorizer-dataset-v4.md); `F:/projects/finance-models-data/synthetic/categorizer-v4/reports/quality.json` (local, not in repo) |
| Train-only char TF-IDF/logistic; test_fr_qc, n=10000 | L1 0.513900; L2 0.370900; L3 0.298400 | untested for production; report-only | [v4 plan](../planning/plans/2026-10-27-categorizer-dataset-v4.md); `F:/projects/finance-models-data/synthetic/categorizer-v4/reports/quality.json` (local, not in repo) |
| Train-only char TF-IDF/logistic; test_unseen_chain, n=5250 | L1 0.204571; L2 0.185333; L3 0.132571 | untested for production; report-only | [v4 plan](../planning/plans/2026-10-27-categorizer-dataset-v4.md); `F:/projects/finance-models-data/synthetic/categorizer-v4/reports/quality.json` (local, not in repo) |
| Train-only char TF-IDF/logistic; test_unseen_city, n=10000 | L1 0.732500; L2 0.651400; L3 0.605300 | untested for production; report-only | [v4 plan](../planning/plans/2026-10-27-categorizer-dataset-v4.md); `F:/projects/finance-models-data/synthetic/categorizer-v4/reports/quality.json` (local, not in repo) |
| Train-only char TF-IDF/logistic; val, n=10000 | L1 0.628200; L2 0.534200; L3 0.470500 | untested for production; report-only | [v4 plan](../planning/plans/2026-10-27-categorizer-dataset-v4.md); `F:/projects/finance-models-data/synthetic/categorizer-v4/reports/quality.json` (local, not in repo) |


## 2026-10-28: v4.5 registration

Rules whack-a-mole -> LLM audit: retain v4.3 frozen parents/policy; schema-check local same-L2 merchant judgments, token-subsequence name edits, hashed cache and model/prompt receipts. Measure 500 identities before the full audit. Independent precision remains the acceptance evidence. See [v4.5 plan](../planning/plans/2026-10-28-categorizer-dataset-v4-5.md).


## 2026-10-28: v4.5 measured results

V4.5 local Qwen9B audit: 28,491 identities, no exemptions, same-L2 decisions, original-token name edits, active-leaf guard and measured repetition caps. First 500 1.8005/s; final phase 2.7580/s. Frozen source/caches, per-leaf/tier Decimal intervals, explicit fare products, recorded Q6, independent R6b pending. See [v4.5 plan](../planning/plans/2026-10-28-categorizer-dataset-v4-5.md).

## 2026-11-02: v7 ledger simulator and stage-2 S

Ledger-level simulator (19 archetypes, laws L01-L14, processor/payroll/tax flows, bounded matcher candidates) plus an HGB stage-2 over [PM out-of-fold prior + truth-blind ledger features], trained on synthetic rows only. Result: synthetic structure is cleaner than real (shortcut gap +38% after one re-mix); S loses real-dev coverage to PM (unseen -0.167, all -0.216) because synthetic-trained confidences are over-confident on real rows. The independent business set passes (+0.315). Verdict: dataset shipped, S not adopted. Real side is one household. See [plan](../planning/plans/2026-11-02-v7-ledger-dataset.md) and [report](../reports/v7-ledger-dataset.md).

## 2026-11-02: public-ledger M1/M2 (A-train tier plus ledger-aware HGB)

M1 adds Delaware train rows to the PM as weighted LR rows and a lookup tier; M2 is an HGB over the M1 out-of-fold prior and truth-blind ledger features, trained on stride-sampled synthetic, a 15% payee-grouped Delaware sample and household train; M2-L drops the ledger features. Verdict: `partial`. DC unseen coverage at the 0.95 target: M0 0.009, M1 0.030, M2 0.377, M2-L 0.200 (realized precision 0.662, 0.905, 0.889, 0.873); every comparison is a calibration fail; household dev coverage falls (M2 minus M0 -0.158 unseen). Evidence: [plan](../planning/plans/2026-11-02-public-business-ledgers.md), [report](../reports/public-business-ledgers.md).
