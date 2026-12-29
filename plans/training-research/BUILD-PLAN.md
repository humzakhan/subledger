# Grand build plan

- Status: accepted by the owner, 2026-12-29. Step 0 is done. Replay, linear inputs, the small encoder, and neighbours and blend are built
  ([R-30](../../reviews/R-30-accuracy-loop.md)). The rest is not built. The text below is the plan as written on 2026-12-28.
- Date: 2026-12-28
- Why each change: [RECOMMENDATIONS.md](RECOMMENDATIONS.md). Evidence: [research library](../../docs/research/README.md)

## 1. Outcome

One system with three parts:

1. **Build.** An agent describes a model as a pipeline file. Branch `docs/match-pipelines-plan` builds this now.
2. **Choose.** A replay trains each pipeline on past months and scores it on the next one. It shows which model files more at the same error.
3. **Prove.** The locked scorer checks the final candidate once on the holdout. It can say "cannot tell".

This plan adds part 2, makes part 3 more careful, and adds four stronger candidates to part 1.

## 2. How it fits the pipelines branch

The first version of this plan said its first wave should go before that branch. That has changed. The pipeline engine (S-M3-01) is now merged on
that branch, and a replay can use the pipeline file as it is. So this plan is built **on top of** it. That removes a second
way to describe a candidate, and a second way to join models.

| That branch gives | This plan uses it for |
|---|---|
| S-M3-01, S-M3-02 pipeline engine and discovery | the candidate format of the replay |
| S-M3-07 Match blocks | nothing. It edits the same files, so it goes first |
| S-M3-03 GPU blocks for Classify | LoRA, the encoder and neighbours as blocks |
| S-M3-06, S-M3-13 scorer changes | the honest comparison comes last, so the scorer changes together |

Reranker training, Match and two-task chains stay on that branch.

## 3. Order

**Step 0. Join the two code lines.** The pipelines branch started before `main` got the real-data loop (commits `21961a6` to `8873cab`). So it has no
`eval compare`, no `--lookup-first` and no date split. A trial merge of `main` into it conflicts in 8 files, among them `api/run.py` and three files of the scorer.
The thread that owns that branch should do this merge, with a review. Every day of building makes it harder. My estimate is 45 agent minutes.

```
Step 0, then S-M3-02, 03, 07 and 08 merged on that branch
  |
  +-- S-M3-14 replay ------+-- S-M3-15 linear inputs --+-- S-M3-19 encoder --> S-M3-20 neighbours, blend
  |                        |                           +-- S-M3-16 error bound   (also after S-M3-06)
  +-- S-M3-17 LoRA --------(finish before 15 starts)
  |                        +-- S-M3-18 label review
  |
  +-- S-M3-21 honest comparison   (after S-M3-13; merge next to S-M3-16)

Then real experiments, run by the owner (section 5)
```

| Slice | Was | Agent minutes | Sensitive | Sources |
|---|---|---|---|---|
| [S-M3-14](slices/S-M3-14-replay.md) Replay | TR-1 | 80 | yes | `2103.03098`, `2211.14238`, `1807.07838`, `cawley2010` |
| [S-M3-15](slices/S-M3-15-linear-inputs.md) Linear inputs, lookup-first block | TR-2 | 55 | no | `2404.08664`, `2305.18430` |
| [S-M3-16](slices/S-M3-16-error-bound.md) Error bound | TR-3 | 30 | yes | `2110.01052`, `2606.15153`, `1705.08500` |
| [S-M3-17](slices/S-M3-17-lora-settings.md) LoRA settings | TR-4 | 60 | no | `2602.04998`, `2602.09492`, `2006.05987` |
| [S-M3-18](slices/S-M3-18-label-review.md) Label review | TR-5 | 45 | yes | `1911.00068`, `2103.14749` |
| [S-M3-19](slices/S-M3-19-small-encoder.md) Small encoder | TR-6 | 60 | no | `2608.18033`, `2003.04807`, `2006.04884`, `2412.13663` |
| [S-M3-20](slices/S-M3-20-neighbours-and-blend.md) Neighbours and blend | TR-7 | 45 | no | `2506.09234`, `2003.06505`, `1612.01474` |
| [S-M3-21](slices/S-M3-21-honest-comparison.md) Honest comparison | TR-8 | 60 | yes | `2411.00640`, `2010.06595`, `2606.03656` |

**Time.** 435 agent minutes in total, plus step 0. The longest chain is S-M3-14, 15, 19 and 20: 240 minutes. Reviews, fixes and merges could add 80 to 120
minutes. So plan for about 5 to 6 hours after the needed slices of the other branch are merged. These are estimates, not measurements.

**First stop.** S-M3-14, then S-M3-15: 135 minutes, or about 3 hours with reviews. They need no GPU. The owner can then replay
today's setup against the better linear model on real months. That result says if the rest is worth building.

## 4. Specs

| Document | What it fixes |
|---|---|
| [ADR-030](../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md) | Replay is how a model is chosen. It is not gate evidence |
| [ADR-031](../../docs/adr/ADR-031-payee-intervals-and-cannot-tell.md) | Wider intervals, and the outcome `cannot_tell` |
| [SPEC-016](../../docs/spec/SPEC-016-replay-and-label-review.md) | Replay and label review: 16 requirements |
| [SPEC-017](../../docs/spec/SPEC-017-stronger-classify-candidates.md) | The new candidates: 15 requirements |
| [SPEC-007](../../docs/spec/SPEC-007-scoring-gates-promotion.md) section 1.7 | The comparison: 5 requirements |
| [SPEC-009](../../docs/spec/SPEC-009-training-backends-and-conformance.md) section 1.4 | The error bound: 3 requirements |

**What changed while writing the specs:**

1. **No learned combiner.** With payees kept in one fold, a payee lookup never finds a match, so a combiner would learn to ignore it. A fixed
   blend needs no such data.
2. **The interval uses both methods.** The payee bootstrap alone has zero width when there are no errors.
3. **The label review hides the model's guess.** Otherwise the count of real errors would be biased.
4. **No classification head on LoRA yet.** The encoder tests a similar idea at lower cost.
5. **Lookup first becomes a block,** so a replay can use today's best setup as its reference.

## 5. Experiments on real rows

The owner runs these on the owner's machine. Agents see totals only. All use the replay, never the holdout. Write the rule for "better" first.

| Order | Experiment | Needs | Stop or drop when |
|---|---|---|---|
| 1 | Replay lookup first with today's linear model | 14, 15 | never. This is the reference |
| 2 | Add inputs one at a time | 14, 15 | keep an input only if it wins in at least 4 of 5 months |
| 3 | Review 50 suspects and 50 random rows | 18 | under 20% of the suspects are wrong |
| 4 | Encoder, 3 seeds | 19 | no better than frozen embeddings |
| 5 | LoRA settings from [05-fine-tuning.md](../../docs/research/library/05-fine-tuning.md) | 17 | still behind experiment 4 |

Then blend the best two if both help, and score the single best candidate **once** on the holdout.

**What would prove this plan wrong:** if no candidate files more rows than the reference at the same error, stop building models. Collect more
labelled months instead.

## 6. Decisions for the owner

| # | Decision | Recommendation |
|---|---|---|
| 0 | Tell the pipelines thread to merge `main` now (step 0)? | Yes. It blocks everything else |
| 1 | Accept ADR-030 and ADR-031? | Accepted by the owner, 2026-12-29 |
| 2 | Build S-M3-14 and S-M3-15 first, then decide on the rest? | Yes |
| 3 | Are amount and date known when a prediction is made? Is the account? | Use amount and date. Leave the account out until confirmed |
| 4 | May `modernbert-base` be downloaded for S-M3-19? | Yes, after a licence check. Not needed for the first stop |

## 7. Merge notes

1. This branch adds one more conflict to the eight of step 0: the ADR index. Keep both sides. SPEC-007 and SPEC-009 merge cleanly in a trial.
2. The numbers here start after a gap, so no ID is used twice: ADR-030, SPEC-016, RISK-17, S-M3-14, REQ-007-60 and REQ-009-50.
3. SPEC-016 and SPEC-017 name SPEC-015, which exists only on the other branch until it is merged.
