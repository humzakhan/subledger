# Research note: lessons from the predecessor lab

Source: `F:/projects/finance-models-lab`, read with `git show origin/main:<path>` at
`98fccaafc9565f18e4c2a1e022e260effc3826e6`. Only committed aggregate reports and code were
read. No private rows, holdout labels or per-row outputs were opened. Numbers are the lab's
own. They were not reproduced.

## Short answer

- **Matching.** An exact-amount rule solves most pairs. A small learned ranker helped only
  with ties, on 4 pairs. The evidence is too thin for a quality claim.
- **Rerankers as classifiers.** A trained 0.6B reranker beat its stock version by a wide margin
  on public data, then lost to the stock 4B model on private rows. The line was stopped.
- **Reranking only what was abstained on** gave a gain on a confirmation set, but smaller than
  the tuning set suggested, and it missed its overall gate.

## Matchers

| Evidence | Result | Source |
| --- | --- | --- |
| Rule with tie-break, 26 gold pairs | 22 correct, 4 wrong, 4 missed | `reports/rc2-cv.md` |
| Rule that abstains on ties | 22 correct, 0 wrong, 4 missed. Lower bound on precision 0.846 | same |
| LightGBM ranker plus greedy one-to-one | 26 correct, 0 wrong, 0 missed. Tied pairs 4 of 4, against 0 of 4 for the rule | same |
| Row-order test | 20 of 20 shuffles gave the same result | same |
| rc1 holdout, already used | Tie-break 18 of 18. Abstain 17 of 18. No wrong link | `STATUS.md` |
| Synthetic | F1 0.997 | `STATUS.md` |

Limits on that evidence:

- The 26 gold pairs were labelled by two model passes. No person reviewed them.
- The 4 tied pairs sit in **2** connected groups. The report itself calls the result
  "evidence of a tie-breaking signal, not a proof".
- One household supplied every real pair. The lab's plan says a proof needs multi-account
  ledgers from more clients (`planning/plans/2026-11-02-matcher-proof.md`).
- With no errors seen, 59 cases are needed for a 95% one-sided lower bound of 0.95, and 299
  for 0.99. This follows from `0.05^(1/n)`.

Failures that taught something:

- The first matcher scored F1 0.25 to 0.29. Twelve payments had identical visible inputs and
  contradictory labels (`experiments/statement-trial/MATCHER.md`). The fix was to deduplicate
  unordered pairs, and to reject label conflicts and feature collisions.
- An early 26 of 26 result depended on row order. A shuffle test found it.
- Recall was first measured only on pairs that the generator had proposed. Recall needs a pair
  list made without the generator.

**Discrepancy.** The planning material quotes a pilot F1 of 98.75%. In `MATCHER.md`, 98.75%
appears as *recall*, beside precision 95.18 and F1 96.93. Treat the F1 claim as unverified.

## Rerankers used to pick a category

| Evidence | Result | Source |
| --- | --- | --- |
| Public dev, no examples: stock 0.6B, stock 4B, TF-IDF with logistic regression | 10.4, 33.3, **49.8** top-1 | `reports/opencat/s0d-day0-v2prompt.md` |
| 0.6B with LoRA, 135k pairs | 61.74 top-1 over all, 56.64 with no examples | `s3-4b-transfer.md` |
| Same recipe on 4B | 62.21, a gain of 0.47 points (90% interval -4.08 to +4.79). It failed its +2 gate | `s3-4b-transfer.md` |
| Three times the pairs | 0.88 points worse | `s3-data-scale.md` |
| Private veto set | Trained 0.6B 32.84, stock 4B 39.30. **Stopped, 2026-11-19** | `planning/plans/2026-11-16-open-cat-line.md` |
| Same 0.6B recipe repeated on the local card | 59.49 over all, 55.94 with no examples. The 61.74 above was a rented-GPU run | `s3-c-local.md` |
| Cost | 0.6B on an RTX 3080 Ti: 3.48 h, 2.68 GiB peak reserved | `s3-c-local.md` |
| | 4B in 4-bit: 8.28 GiB peak reserved. Part of the run used a rented RTX 4090 | `s3-4b-transfer.md` |

What did not help: training only on rows with no examples (-6.07), no renamed labels (-8.63),
60% renamed labels (-2.58), LoRA rank 32 (collapsed to 4.98), stacked random negatives (-1.52).

## Reranking only the abstained rows

`experiments/rc3/`, `reports/rc3/h3.md`, `reports/rc3/confirm-03.md`:

- An untrained local 9B model reordered the top 10 candidates for rows the classifier had not
  accepted. On tuning rows, top-1 went from 47.7 to 66.9. On the confirmation set it went from
  49.43 to 56.82 (90% interval on the gain +1.14 to +13.64).
- Overall top-1 rose 1.74 points against a gate of 3. The release was not promoted.
- The candidate list held the right answer in 92.6% of rows. That is the ceiling for any reranker.
- Precision of silently accepted rows did not change, because the reranker only suggested.
- The model has 9.65B parameters, above Subledger's cap. Subledger cannot use it.

## Worth porting

Rewrite each one to Subledger's rules (integer minor units, no pandas, no pickle, typed).

| Idea | Lab source | Why |
| --- | --- | --- |
| Exact-amount rule with `abstain` and `tiebreak` | `experiments/release/matcher_rule.py` | Strong baseline, no training |
| Split by connected group of candidates | `experiments/rc2/matcher_m2.py` | Stops linked pairs landing in two splits |
| Competitor features: candidates per record, lag rank, count at the least lag | same | The signal that broke ties |
| Greedy one-to-one assignment and row shuffle test | same | Conflicts are resolved the same way each time |
| Pair guards: dedup, conflict and collision rejection | `experiments/statement-trial/MATCHER.md` | Prevents contradictory training data |
| Yes/no pair prompt and score | `experiments/opencat/reranker.py` | Standard form for Qwen3-Reranker |
| Hard negatives from the same candidate list | `experiments/opencat/pairs/build.py` | Matches production form |
| Generate, rerank what was abstained, suggest only | `experiments/rc3/` | The chained example in the plan |

Do not port: Hugging Face and pandas glue, `torch.load` resume state (it uses pickle), any
private data path, or the 9.65B model.

## Rules for the plan

1. A reranker must beat a rule **and** TF-IDF on the same rows before it is worth serving.
2. Report the ceiling set by candidate generation separately from ranking quality.
3. Tune on dev, confirm once. The rc3 tuning gain was about 2.6 times the confirmed gain.
4. Train on inputs in production form. A lab model scored 0.98 on invented payees and 0 of
   1,112 on real ones.
5. Keep the model suggest-only until a person has enough reviewed links to set a threshold.
