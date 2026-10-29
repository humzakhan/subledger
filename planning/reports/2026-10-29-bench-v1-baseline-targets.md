# bench-v1 baseline and fine-tune targets (2026-10-29)

Source: `bench/reports/bench-v1.md` and the bench-v1 Tier A run files (fictional statements only). OpenRouter spend was $18.42 of a $20 key limit. Local runs used llama.cpp on an RTX 3080 Ti.

## Metrics

**Extraction.** The headline is the macro average of field accuracy over two splits: `test`, and `test_unseen_layout` (layouts never seen in training). Row recall is the share of gold transactions that were found. Row precision is the share of predicted rows that are real. Hallucination is the rate of values that appear nowhere in the source.

**Categorizer.** Exact L3 accuracy on a frozen, seeded, stratified 1,000-row subset. Every model saw the same rows.

**Caveat.** Comparison models ran on core300. Our 4B and 9B ran on the full 1,000, which is a superset of core300. Matched core300 re-scoring of our models is in progress; expect small shifts.

## Leaderboard

| Model | Tier | Extraction | Test | Unseen | Row recall | Row precision | Categorizer L3 | USD |
|---|---|---|---|---|---|---|---|---|
| DeepSeek V4.1 Flash | large open | 0.867 | 0.864 | 0.869 | 1.000 | 0.993 | 0.781 | 0.17 |
| Claude Sonnet 5.5 | closed | 0.863 | 0.869 | 0.857 | 1.000 | 0.993 | 0.861 | 6.12 |
| Qwen3.8 2.4T A95B | large open | 0.863 | 0.862 | 0.864 | 0.998 | 0.992 | partial | 3.11+ |
| GLM-5.3 | large open | 0.860 | 0.853 | 0.867 | 1.000 | 0.993 | 0.842 | 0.94 |
| Gemma 4 31B | size peer | 0.855 | 0.856 | 0.854 | 1.000 | 0.993 | 0.783 | 2.11 |
| GPT-6 Luna | closed | 0.852 | 0.847 | 0.857 | 0.980 | 0.973 | 0.831 | 0.20 |
| Qwen3.8 27B | size peer | 0.823 | 0.828 | 0.819 | 0.822 | 0.815 | 0.732 | 0.43 |
| gpt-oss-20b | size peer | 0.804 | 0.792 | 0.815 | 0.759 | 0.752 | 0.524 | 0.16 |
| gpt-oss-120b | size peer | 0.800 | 0.810 | 0.790 | 0.967 | 0.961 | 0.751 | 0.45 |
| Claude Haiku 5.5 | closed | 0.784 | 0.754 | 0.814 | 0.990 | 0.985 | 0.771 | 0.58 |
| Gemma 4 26B A4B | size peer | 0.773 | 0.762 | 0.783 | 0.639 | 0.651 | 0.703 | 1.09 |
| **qwen3.5-9b-instruct (ours, base)** | — | **0.741** | 0.771 | 0.711 | 0.879 | 0.863 | **0.536** | local |
| **qwen3.5-4b-instruct (ours, base)** | — | **0.488** | 0.445 | 0.531 | 0.687 | 0.681 | **0.422** | local |

**Observations**
- The top tier clusters at 0.85–0.87 extraction, regardless of size or price.
- Our gap is mostly missed and spurious rows: recall is 0.88 for the 9B and 0.69 for the 4B, against about 1.00 at the top.
- The 9B drops 0.06 on unseen layouts. Layout generalisation is the second gap.
- The 4B also hallucinates more (0.0039, against about 0.0005–0.001 for the others).

## Targets after fine-tuning

| Target | Extraction (macro) | Categorizer L3 | Beats |
|---|---|---|---|
| **9B, must** | **≥ 0.86** | **≥ 0.79** | Every size peer (best: Gemma 4 31B at 0.855 / 0.783), GPT-6 Luna on extraction, Haiku |
| **9B, stretch** | ≥ 0.87 | ≥ 0.86 | Every model tested, including Sonnet 5.5 and DeepSeek V4.1 |
| **4B, must** | **≥ 0.81** | **≥ 0.71** | Extraction: Haiku 5.5, Gemma 4 26B, gpt-oss-20b and 120b. Categorizer: Gemma 4 26B and gpt-oss-20b |
| **4B, stretch** | ≥ 0.83 | ≥ 0.77 | Qwen3.8 27B and Haiku on both tasks |

**Gates for both models**
- Row recall ≥ 0.98 and row precision ≥ 0.98.
- Hallucination ≤ 0.001.
- Strict JSON ≥ 0.99, against 0.978 for the 9B base and 0.948 for the 4B base today.
- The unseen-layout score is within 0.03 of the test score.

**Statistical margin.** With 300 extraction examples, differences of about 0.01 can be noise. Claim a win only where the statement-clustered bootstrap CI in `scores.json` separates the two models.

## Limits

- This is Tier A: fictional statements from the same generator family as the training data. Fine-tuned scores here will overstate real-world accuracy.
- The decisive test is Tier B, the user's real holdout, run locally only and after label review.
- The closed models ran through OpenRouter. Further OpenAI or Claude runs will use the user's own subscriptions.
