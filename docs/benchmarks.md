# Benchmark index

Every benchmark number we have, in one place, with its population and source.
**Population matters:** "fictional" means our own generator family and
overstates real accuracy; "real" means the user's statements, measured locally,
aggregates only. Add a row whenever a run finishes; link the report.

## 1. Benchmarks we use

| Benchmark | Population | What it measures | Location |
| --- | --- | --- | --- |
| bench-v1 core300 / 1k | Fictional, same family as training | Extraction field accuracy (test + unseen layout), row recall/precision, strict JSON | `bench/`, [bench-v1 report](../bench/reports/bench-v1.md) |
| bench-v1 cat-1k | Fictional | Categorizer exact L3 accuracy | `bench/subsets/` |
| Matcher v3.1 test / OOD | Fictional pairs | Precision, recall, F1 | [cat/matcher status](../planning/reports/2026-10-29-cat-matcher-status.md) |
| Real work split | **Real**, user's non-holdout statements: 20 Amex + 7 Tangerine card + 6 Tangerine chequing | Row match vs code-parser output and Amex CSV exports; reconciliation | `experiments/real-extract/`; data in `private/` (never open) |
| Real holdout | **Real**, latest 6 Amex + latest 3 per Tangerine account | Final confirmation only | Never read or tune on |
| Public benchmarks | Public | Survey pending, see section 4 | — |

## 2. Extraction results

| Date | System | Population | Headline | Row recall | Row precision | Other | Source |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| 2026-10-29 | DeepSeek V4.1 Flash (best open) | Fictional core300 | 0.867 | 1.000 | 0.993 | — | [baseline](../planning/reports/2026-10-29-bench-v1-baseline-targets.md) |
| 2026-10-29 | Claude Sonnet 5.5 | Fictional core300 | 0.863 | 1.000 | 0.993 | — | same |
| 2026-10-29 | Gemma 4 31B (best size peer) | Fictional core300 | 0.855 | 1.000 | 0.993 | — | same |
| 2026-10-29 | Qwen3.5-9B base | Fictional 1k | 0.741 | 0.879 | 0.863 | Strict JSON 0.978 | same |
| 2026-10-29 | Qwen3.5-4B base | Fictional 1k | 0.488 | 0.687 | 0.681 | Strict JSON 0.948 | same |
| 2026-10-29 | 4B pilot 3 (v5.3, no cat_full) | Fictional | Field-map 0.919 | — | — | Continuation 0.922, full extraction 0.853 | [v53 pilot](../planning/reports/2026-10-29-v53-pilot.md) |
| 2026-10-29 | **4B v5.3 full FT** | Fictional core300 | **0.981** [0.969, 0.991] | 0.930 | 0.927 | Strict JSON 100%; base 0.490 | [v53 full](../planning/reports/2026-10-29-v53-full-4b.md) |
| 2026-10-30 | **4B v5.3 full FT** | **Real** work, Amex CSV gold (1,112 rows) | — | **0.000** | **0.000** | 0 statements reconcile; strict JSON 0.733; length finish 0.267 | [real eval](../planning/reports/2026-10-30-real-eval-4b.md) |
| 2026-10-30 | Qwen3.5-4B base | **Real** work, same | — | 0.010 | 0.151 | 0 reconcile; strict JSON 0.267 | same |
| 2026-10-29 | **Code parser** (deterministic) | **Real** work 33 statements | — | Amex 1,112/1,112 vs CSV | — | Reconcile 33/33; holdout 12/12 | `experiments/real-extract/RESULTS.md` |

Note: the fictional row score does not check the separate sign field; the real
scorer requires a usable signed amount (branch `t3/fix-real-eval-harness`).

## 3. Categorizer and matcher results

| Date | System | Population | Score | Source |
| --- | --- | --- | --- | --- |
| 2026-10-29 | Claude Sonnet 5.5 | Fictional cat-1k | L3 0.861 | [baseline](../planning/reports/2026-10-29-bench-v1-baseline-targets.md) |
| 2026-10-29 | Qwen3.5-9B base / 4B base | Fictional cat-1k | L3 0.536 / 0.422 | same |
| 2026-10-29 | TF-IDF/logistic v4.5 | Fictional cat-1k | L3 0.702 | [status](../planning/reports/2026-10-29-cat-matcher-status.md) |
| 2026-10-29 | **e5-small v3-lite** | Fictional cat-1k | **L3 0.769** [0.718, 0.817]; at 85% coverage 0.847 | [v3-lite](../bench/reports/categorizer-v3-lite.md) |
| 2026-10-27 | Brand lookup + untrained 4B | External set | 71%; ~91% precision at 64% coverage | [models.md](models.md) |
| 2026-10-29 | **Matcher LightGBM v6** | Fictional test / OOD | F1 0.997 / 1.000 (no CI) | [status](../planning/reports/2026-10-29-cat-matcher-status.md) |
| — | Categorizer, matcher | **Real** | Not measured. Needs reviewed labels | — |

## 4. Public benchmarks and datasets

Survey pending (next step after the 2026-10-30 reorganisation). Each entry must
record: name, URL, licence, what it measures, whether it contains bank or card
statements, languages, published scores for models comparable to ours, and
whether we may use it for evaluation and/or training.
