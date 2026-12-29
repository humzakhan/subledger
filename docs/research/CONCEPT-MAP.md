# Concept map: from research to this repo

- **Exists:** in the code today.
- **Small addition:** fits an existing module.
- **New slice:** needs its own work and usually a spec change.
- **Later:** wait for a condition.
- **Does not fit:** wrong for this data size or task.

Slice numbers are from the [build plan](../../plans/training-research/BUILD-PLAN.md). None of these slices is built.

## Data

| Concept | Status | Where or why | Sources |
|---|---|---|---|
| Payee history before any model | Exists | `backends/lookup_first.py` | [03](library/03-transactions.md): 2506.09234, 2608.18033 |
| Find likely wrong labels from out-of-fold scores | New slice, S-M3-18 | Ranks rows for a person. Never deletes | [06](library/06-data-and-labels.md): 1911.00068, 2103.14749 |
| Adapt an encoder to unlabelled transaction text | Later | Needs about 10,000 or more unlabelled rows, a figure borrowed from other tasks | [06](library/06-data-and-labels.md): 2004.10964, 2104.06979 |
| Self-training on unlabelled rows | Later | Same condition | [06](library/06-data-and-labels.md): 2108.12589 |
| Synthetic rows | Later | Only as marked additions to train, from a local model | [06](library/06-data-and-labels.md): 2310.07849, 2404.01413 |
| Model picks the next rows to label | Later | Gains over random choice are small and uneven | [06](library/06-data-and-labels.md): 2403.15744, 2305.13342 |
| Word-swap augmentation | Does not fit | Can destroy a payee name | [06](library/06-data-and-labels.md): 1901.11196 |

## Models and training

| Concept | Status | Where or why | Sources |
|---|---|---|---|
| Linear baseline that others must beat | Exists | `local_cpu/train.py` | [04](library/04-small-classifiers.md): 2306.07111 |
| Character n-grams, amount and date inputs | Small addition, S-M3-15 | `local_cpu/featurizer.py` | [03](library/03-transactions.md): 2404.08664, 2305.18430 |
| Fine-tuned small encoder | New slice, S-M3-19 | Rung named in [SPEC-004](../spec/SPEC-004-shapes-and-recipes.md), not built | [03](library/03-transactions.md): 2608.18033. [04](library/04-small-classifiers.md): 2003.04807, 2209.11055 |
| Learning-rate sweep, best epoch, seeds | Small addition, S-M3-17 | `torch_common/lora.py` | [05](library/05-fine-tuning.md): 2602.04998, 2602.09492. [04](library/04-small-classifiers.md): 2006.05987 |
| Classification head on the small language model | Later. The encoder (S-M3-19) tests a similar idea first | Gain shrinks as the model grows | [05](library/05-fine-tuning.md): 2607.03801, 2512.12677 |
| Nearest neighbours, and a fixed blend of two models | New slice, S-M3-20 | Uses embeddings we already make | [03](library/03-transactions.md): 2506.09234. [04](library/04-small-classifiers.md): 2003.06505 |
| Teaching from a larger local model | Later | No direct evidence at our size | [05](library/05-fine-tuning.md): 1503.02531, 2305.02301 |
| Averaging model weights | Later | Added 0.0 to 0.8 points on text classification | [05](library/05-fine-tuning.md): 2203.05482 |
| Tabular foundation model | Later | No result found for short text with 23 classes | [04](library/04-small-classifiers.md): 2602.11139, 2606.04876 |
| New LoRA variants | Does not fit | Gaps of 0.43 to 1.81 points after fair tuning | [05](library/05-fine-tuning.md): 2602.04998 |
| Pre-training from scratch, new tokeniser, scaling laws | Does not fit | Needs web-scale data and compute | [07](library/07-frontier-pipelines.md) |
| Preference tuning, reward models | Does not fit | One correct label per row already gives the training signal. This is our inference | [07](library/07-frontier-pipelines.md) |
| Reinforcement learning | Does not fit now | In one paper, GRPO alone lost to plain fine-tuning in all 12 pairs. A mix of both won all 12, by 0.1 to 1.3 points, with no seeds reported | [07](library/07-frontier-pipelines.md): 2509.12108 |

## Deciding and measuring

| Concept | Status | Where or why | Sources |
|---|---|---|---|
| Time split, sealed holdout, code as judge | Exists | [ADR-006](../adr/ADR-006-code-decides.md), [ADR-019](../adr/ADR-019-metrics-gates-splits.md) | [09](library/09-existing-design.md) |
| Replay by month, payees kept together, out-of-fold scores | New slice, S-M3-14 | Every later slice needs it | [01](library/01-measurement.md): 2211.14238, 1807.07838, 2103.03098 |
| State what a comparison could detect | New slice, S-M3-21 | `scoring/compare.py` | [01](library/01-measurement.md): 2411.00640, 2010.06595 |
| Payee-level intervals for every metric | New slice, S-M3-21 | Open question Q-007-4 in [SPEC-007](../spec/SPEC-007-scoring-gates-promotion.md) | [01](library/01-measurement.md): 2411.00640 |
| Upper bound on error among filed rows | Small addition, S-M3-16 | `backends/threshold.py` | [02](library/02-accept-rule.md): 2606.15153, 2110.01052 |
| Other confidence scores, such as margin | Later | Predictors return only the top confidence today. Which score wins here is unknown | [02](library/02-accept-rule.md): 2305.15508 |
| Threshold per category | Does not fit | Each needs at least 69 filed rows with no error | [02](library/02-accept-rule.md): 2306.09335 |

## Pipeline and agents

| Concept | Status | Where or why | Sources |
|---|---|---|---|
| Lineage, seeds, library versions | Exists | REQ-007-46 in [SPEC-007](../spec/SPEC-007-scoring-gates-promotion.md) | [08](library/08-pipelines-and-loops.md): 1810.03993, 2103.04514 |
| Evaluator and sealed rows out of the agent's reach | Exists at T2 | [ADR-017](../adr/ADR-017-isolation-tiers.md) | [08](library/08-pipelines-and-loops.md): 2603.11337 |
| "Improved or not" feedback to an agent loop, with a count of tries | Hand over | Fits branch `docs/match-pipelines-plan` | [08](library/08-pipelines-and-loops.md): 2606.11045 |
| Scheduled retraining with a check against the current model | Later | S-M3-14 will show if quality falls with age | [08](library/08-pipelines-and-loops.md): 2608.19488 |
| Drift detectors, Hyperband, Bayesian search | Does not fit | Too few rows and tries | [08](library/08-pipelines-and-loops.md): 1603.06560, 1807.01774 |
