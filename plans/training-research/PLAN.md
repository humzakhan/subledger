# Training research plan

- Status: done. The owner approved it and the research ran on 2026-12-28. Results: [RECOMMENDATIONS.md](RECOMMENDATIONS.md), [BUILD-PLAN.md](BUILD-PLAN.md), [research library](../../docs/research/README.md). This file keeps the plan as it was before the research, so some views below have changed.
- Date: 2026-12-28
- Sources: [sources.md](sources.md) (57 papers and 7 other sources, each with date, licence and how far it was checked)
- Changes no code, spec, ADR or recipe.

## 1. The answer first

Most of what large labs do in training does not fit a problem with about 1,700 labelled rows. Their habits do:
a trusted test before any tuning, clean data, one change at a time, several seeds, and small fair sweeps.

The five ideas worth most here are cheap. Four of the five need no new large model.

**The main limit is measurement, not models.** The holdout has about 700 rows (2,400 minus 1,700; the owner should
confirm). A real gain of 3 points in the filed rate could easily be missed on it. The research must therefore start
with how to measure, or later experiments will produce noise.

The target: beat the old model, which files 76.5% of rows and is right on 96.7% of those, without being less accurate.

## 2. What the preliminary pass found

"Now" describes the code on this branch. Source claims are marked **(read)** when the passage was read in the paper,
**(abstract)** when only the abstract was, and **(unchecked)** when only a scout reported it.

### 2.1 Top five ideas

| # | Idea | Now | Why it may help | Cheapest test |
|---|---|---|---|---|
| 1 | **A safer accept rule, fed by more rows.** Score every train and tune row with a model that did not train on it, then choose the threshold with a margin for luck | `select_threshold` takes the lowest confidence whose raw dev error is under the limit. It has no margin for luck and uses dev rows only | On synthetic data, raw thresholds broke their own error limit in 49% to 73% of trials with 200 rows (abstract, [2606.15153](https://arxiv.org/abs/2606.15153)). My own toy simulation agrees (section 2.3) | Replay old months in date order on train and tune rows. Count how often each rule breaks the limit and how many rows it files. CPU only |
| 2 | **Give the model more than the description.** Add money in or out, amount size, day of month, account, and character pieces of words | Only text fields reach a model, and the transaction preset uses only `description`. TF-IDF uses whole words and word pairs, and drops accented letters | A bank-text study used character and word pieces with a linear model and reports macro-F1 of 91.12 on 15 classes, but on 30,844 rows (read, [2404.08664](https://arxiv.org/abs/2404.08664)). No source found isolates the gain from amount or date | Add one field at a time to the linear model and replay. CPU only |
| 3 | **Compare with similar past rows, then combine models.** File when lookup, linear model and nearest past rows agree | `lookup_first` uses exact payee history, then one model. Scores are never combined | At Intuit, nearest-neighbour scored 65.80 top-1 against 62.49 for the production model (read, [2506.09234](https://arxiv.org/abs/2506.09234)). It trained on 3 million transactions, so only the direction transfers | Nearest neighbours on the embeddings we already make, plus a small combiner trained on out-of-fold scores. CPU after one embedding pass |
| 4 | **Audit the labels.** List the train and tune rows whose label most disagrees with out-of-fold scores, for the owner to check | No label-error tool | Well-known test sets average at least 3.3% wrong labels (unchecked, [2103.14749](https://arxiv.org/abs/2103.14749)). The old model's error is also 3.3%, so label mistakes could hide or fake a gain | Rank rows, review the top 100 and a random 100, and compare error rates. Never touch the holdout |
| 5 | **Tune fine-tuning fairly, or replace it with a small encoder.** Sweep learning rate and length, use 3 seeds and keep the best dev checkpoint | LoRA uses one fixed learning rate, 3 epochs, one seed and no dev-based stopping. The `encoder_finetune` rung is named but not built | Nine LoRA variants came within 1% to 2% of plain LoRA once the learning rate was tuned (abstract, [2602.04998](https://arxiv.org/abs/2602.04998)). A fine-tuned sentence encoder reached 0.96 on invoices (abstract, [2608.18033](https://arxiv.org/abs/2608.18033)) | At most 12 short runs on the 0.8B model against one small encoder with the same rows and seeds. Needs the GPU |

Idea 1 will probably **lower** the filed rate at first, because it is stricter. That is a more honest starting point,
not a failure. Ideas 2 to 5 are where a real gain would come from.

### 2.2 Second tier: only if a condition holds

| Idea | Condition |
|---|---|
| Adapt a small encoder to raw transaction text, or self-train on unlabelled rows ([2004.10964](https://arxiv.org/abs/2004.10964), [2104.06979](https://arxiv.org/abs/2104.06979), abstracts) | A large unlabelled history exists. How large is a research question |
| Tabular foundation model, TabICLv2 ([2602.11139](https://arxiv.org/abs/2602.11139), part read) | The licence of the weights is acceptable. It was pre-trained with up to 10 classes and needs a workaround for 23 |
| Teach a small model from a larger **local** model, or write synthetic hard rows | Synthetic rows are added to real ones and never replace them. Synthetic-only training lost up to 41 points against real data (read, [2310.07849](https://arxiv.org/abs/2310.07849)) |
| Let the model choose which rows the owner labels next | It beats random choice in our replay. One large study found this helps only in narrow cases (abstract, [2403.15744](https://arxiv.org/abs/2403.15744)) |
| Monthly retraining | A replay by month shows that accuracy falls as the model ages |

### 2.3 What a small test can and cannot show

These are my calculations on made-up numbers. No project data was used. They assume 700 holdout rows, and that a
new model changes the file-or-review decision on 15% of rows.

| True gain in filed rate | Chance to detect it, all rows independent | Chance, when repeat payees halve the useful rows |
|---|---|---|
| +2 points | 27% | 17% |
| +3 points | 54% | 30% |
| +5 points | 94% | 69% |
| +8 points | about 100% | 98% |

- With about 535 filed rows, the smallest accuracy margin we could prove is about 2.7 points (one-sided 5% test, 80%
  power, both models equally accurate). So the holdout **cannot prove** "not less accurate" to within 1 point.
- To claim with 90% confidence that true error is at most 3.3% at one fixed threshold, 230 filed rows may hold at
  most 3 errors, and 1,300 filed rows at most 34. More scored rows allow a much less strict rule.
- In a toy model, today's rule broke a 3.3% limit in 62% of trials with 300 dev rows, and in 50% with 1,700. An
  approximate rule with a safety margin broke it in 2% and 7%, but filed 32% and 43% of rows, where the best possible
  rule files 52%. Real data will differ.

### 2.4 What does not transfer

| Large-lab idea | Why not here |
|---|---|
| Pre-training from scratch, scaling laws, data-mixing laws, new tokenisers | Olmo 3 took 56 days on 1,024 H100 GPUs (read, [2512.13961](https://arxiv.org/abs/2512.13961)). We start from a finished model |
| Preference tuning (DPO) and reward models | They help when quality is a matter of taste. We have a known correct label for each row, and normal training already uses it directly |
| Reinforcement learning with checkable rewards | In the one classification paper read, reinforcement learning alone lost to normal fine-tuning in all 12 comparisons. Mixing both gained 0.1 to 0.8 points on its only small dataset (1,225 rows, 5 classes), too little for our holdout to detect (part read, [2509.12108](https://arxiv.org/abs/2509.12108)) |
| New LoRA variants | Most of the reported gain disappears after fair tuning |
| A separate guarantee for each of the 23 categories | Too few rows per category |

What does transfer from those reports: sweep the learning rate, average or merge seeds, remove near-duplicates, check
for leaks between train and test, and measure after every stage.

## 3. Research questions, in priority order

Each question ends in a decision. A paper that cannot change a decision gets one line in the library and no more.

| # | Question | Evidence that would change a decision | Warning signs |
|---|---|---|---|
| Q1 | How do we measure a gain fairly with this little data? Replay by month, grouping by payee, holdout reuse, sample size | A method that stays valid when rows share a payee and time moves on | Random splits. Error bars that treat repeat payees as independent. The same test reused many times |
| Q2 | Which accept rule files the most rows and stays inside the error limit? | A rule tested on under 2,000 rows, with new groups or later dates, that reports both filed rate and overruns | Accuracy "above 0.8 confidence" with no filed rate. Guarantees that assume no drift |
| Q3 | Which inputs and small models win at 1,000 to 3,000 rows and 20 or more classes? | Fair comparison on short, messy text, with a tuned linear baseline and several seeds | Untuned baseline. One seed. Long clean text. Results from millions of rows |
| Q4 | How much do label errors, more labels and unlabelled rows matter? | Gain per hour of owner time. Results with label noise of 2% to 5% | Cleaning the test set with the model under test. Simulated labelling only |
| Q5 | When does fine-tuning beat frozen embeddings here, and with which settings? | Learning curves under 2,000 rows, with full sweeps and the cost in GPU time | A variant tuned harder than its baseline. Best seed reported |
| Q6 | What do the pre-training and post-training pipelines of 2024 to 2026 do that works at small scale? | An ablation showing that one step helps on its own, at 9B parameters or below | Only the final recipe reported. Gains on maths or chat only |
| Q7 | How should retraining, lineage and automatic experiment loops work on one computer? | Evidence on when to retrain, and on how agents overfit a test and how that was stopped | Loops that keep the best of many tries with no fresh check |

Q1 to Q4 decide the next experiments. Q5 to Q7 matter only after those answers, except where Q6 gives cheap habits.

## 4. How to run it

### 4.1 Work streams

At most two agents run at once.

| Stream | Questions | Finder | Reader |
|---|---|---|---|
| A. Measuring and accept rule | Q1, Q2 | Haiku | Sonnet |
| B. Small models, inputs, neighbours, LoRA | Q3, Q5 | Haiku | Sonnet |
| C. Labels, unlabelled and synthetic data, teaching from a local model | Q4 | Haiku | Sonnet |
| D. Full pipelines, pre-training to post-training: Olmo, SmolLM, Tulu, Qwen, Marin, NeMo, nanochat | Q6 | Haiku | Haiku |
| E. Retraining, lineage, tuning tools, experiment loops | Q7 | Haiku | Haiku |

The coordinator (Opus) writes the briefs, settles conflicts, writes the synthesis and reads the 10 most important
sources itself. Sonnet does not search, which follows the owner's routing policy.

### 4.2 Two stages, with a stop between them

1. **Stage 1, core:** streams A, B and C. Then a one-page result, and the owner decides whether stage 2 is worth it.
2. **Stage 2, breadth:** streams D and E, then the finished library and concept map.

### 4.3 Finding and checking sources

1. **Find.** Start from [sources.md](sources.md). Search arXiv, ACL Anthology, OpenReview, lab reports and repositories,
   then follow citations one step both ways from the strongest papers. Use general search terms only.
2. **Remove duplicates.** One entry per work, keyed by arXiv ID, DOI or repository. Note the version read.
3. **Rank.** Three quick scores: is the data small, is the task close to ours, is the comparison fair. Read in full only
   what scores well.
4. **Record.** Date, link, licence of paper, code and weights, dataset size, class count, baseline, seeds, the number
   claimed, and the page or table it came from.
5. **Check.** A different agent reopens every number used in a recommendation, without seeing our conclusion. A number
   that is not found is marked unchecked and cannot support a recommendation.

"All the white papers" is not possible. The aim is about 120 sources screened, 60 in the library and 25 read in full.

### 4.4 When sources disagree

1. First compare the settings: rows, classes, tuning effort, seeds. Most conflicts end there.
2. Prefer, in order: independent comparison, then the authors' own ablation, then a lab report, then a blog.
3. Prefer results below 5,000 rows to larger ones.
4. If it is still open, do not vote. Write it as an experiment for our own data, with the result that would settle it.

### 4.5 Stop rules

- Stop a question when 8 new sources in a row change no decision.
- Stop a question when two independent fair comparisons agree at our data size.
- Stop a stream at its token limit and report what is missing.
- Stop everything and tell the owner if a finding shows the current holdout can no longer give a fair answer.

### 4.6 Time and tokens

These are estimates. The basis is this pass: four Haiku scouts used about 98,000 to 106,000 tokens each and finished in
about 2 to 2.5 minutes each, mostly on abstracts. Full reading costs more.

| Part | Agents | Tokens | Agent time |
|---|---|---|---|
| Stage 1: find and read | 6 | about 0.9 million | 25 to 35 min |
| Stage 1: check and one-page result | 2 | about 0.3 million | 15 to 20 min |
| Stage 2: find and read | 4 | about 0.4 million | 15 to 20 min |
| Stage 2: check, library, map, drafts | 1 | about 0.3 million | 20 to 25 min |
| **Total** | **13** | **about 1.9 million** | **about 1.5 hours** |

Hard limit: 2.5 million tokens. No paid services, no training runs, no model downloads.

## 5. What the owner gets

1. **Annotated library**, about 60 sources: what it shows, at what data size, how far it was checked, licence.
2. **Concept map.** Every concept marked: exists, small addition, new slice, or does not fit, with the spec or module.
3. **Ranked experiment list**, at most 10. Each has a predicted gain as a range with its reason, cost in CPU or GPU time and
   owner hours, and the result that would kill it.
4. **Draft changes** for the top three only: spec or ADR text, for the owner to accept or reject. No IDs are reserved
   until then.
5. **One-page summary** in plain English, with one recommended next step.

First version of the concept map:

| Concept | Status | Where |
|---|---|---|
| Time split, sealed holdout, payee-based intervals, run comparison | exists | [SPEC-006](../../docs/spec/SPEC-006-data-import-datasets-splits-holdout-lock.md), [SPEC-007](../../docs/spec/SPEC-007-scoring-gates-promotion.md) |
| Accept rule with a safety margin | small addition | `src/subledger/backends/threshold.py`, [SPEC-009](../../docs/spec/SPEC-009-training-backends-and-conformance.md) |
| Character pieces, amount and date as inputs | small addition, needs a spec change | [SPEC-004](../../docs/spec/SPEC-004-shapes-and-recipes.md), `local_cpu/featurizer.py` |
| LoRA sweep, seeds, dev-based stopping | small addition | `torch_common/lora.py`, [SPEC-009](../../docs/spec/SPEC-009-training-backends-and-conformance.md) |
| Out-of-fold scores, replay by month | new slice | The other branch mentions a possible `crossfit` block. Agree on one owner |
| Neighbours and combined scores, label audit, small encoder | new slice each | Encoder rung is already named in [SPEC-004](../../docs/spec/SPEC-004-shapes-and-recipes.md) |
| Scratch pre-training, new tokeniser, DPO, reward models | does not fit | none |

**Overlap.** Branch `docs/match-pipelines-plan` covers pipelines, matchers, reranker training and orchestration tools. This
research will not repeat them. It will hand over findings on hard negatives and on shared blocks.

## 6. Success and failure

The research succeeds if the owner can pick the next three experiments from it and knows what result would stop each one.

It fails if it is only a reading list, if a recommendation rests on an unchecked number, or if it promises a gain that
our test cannot detect. "Nothing here beats a well-tuned linear model plus lookup" is a valid result.

## 7. Open questions

The owner answers all five, before stage 1 starts. The defaults apply if the owner only says "go".

| # | Decision | Default |
|---|---|---|
| 1 | What does "not less accurate" mean? The holdout cannot prove a difference under about 2.7 points | Observed accuracy among filed rows is not lower, and the report states the uncertainty |
| 2 | Is there a transaction history **without** labels, and about how many rows? | Assume none, and spend little on that part of stream C |
| 3 | Which fields may the model use besides description: amount, date, account? | Study amount and date. Leave account out until confirmed |
| 4 | How many hours can the owner give to checking or labelling rows? | 2 hours |
| 5 | Run both stages, or stage 1 first? | Stage 1, then stop and report |

Also useful: how often has the current holdout been scored already, the old model included? Each look makes it a weaker
test. The owner can answer from the quota record. No agent needs to open it.

## 8. Not checked in this pass

- Most papers were seen only as abstracts, or through a scout. [sources.md](sources.md) says which.
- Thin coverage: monthly retraining, new-versus-current model tests, weak supervision tools, tokenisers, Marin, NeMo,
  nanochat, MLX, repeatable GPU training, and the effect of quantisation on confidence.
- Three of the five top ideas rest partly on a claim read only in an abstract or not checked. Stage 1 checks those first.
- No test suite was run, because this plan changes no code.
