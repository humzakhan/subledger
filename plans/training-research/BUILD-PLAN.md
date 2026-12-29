# Build plan from the research

- Status: proposed. Nothing is built. The owner approves before TR-0 starts.
- Date: 2026-12-28
- Why each change: [RECOMMENDATIONS.md](RECOMMENDATIONS.md). Evidence: [research library](../../docs/research/README.md)

`TR-n` labels are working names. TR-0 assigns the real slice, requirement and ADR numbers, after the numbers that branch
`docs/match-pipelines-plan` proposes (ADR-026 to ADR-029, SPEC-015, RISK-16, S-M3-00 to S-M3-13).

## 1. Outcome

The owner can replay the past on their own rows, see which model files more at the same error, and see when the data
cannot tell. Four stronger candidates are ready to compare: better linear inputs, tuned LoRA, a small encoder, and a
combination. Each change cites its sources.

## 2. Order

```
TR-0 specs and ADRs
  |
  +-- wave 1, in parallel --+-- TR-1 replay
  |                         +-- TR-2 linear inputs
  |                         +-- TR-3 accept-rule bound
  |                         +-- TR-4 LoRA sweep support
  |
  +-- wave 2, in parallel --+-- TR-5 label review queue      (needs TR-1)
  |                         +-- TR-6 small encoder           (needs TR-4)
  |                         +-- TR-7 neighbours, combination (needs TR-1)
  |                         +-- TR-8 honest comparison       (needs TR-3)
  |
  +-- TR-9 real experiments, run by the owner
```

| Slice | Agent minutes | Sensitive | Mainly from |
|---|---|---|---|
| TR-0 Specs and ADRs | 45 | yes | all |
| TR-1 Replay and out-of-fold scores | 60 | yes, reads splits | R1 |
| TR-2 Linear inputs | 45 | no | R2 |
| TR-3 Accept-rule bound | 30 | yes, changes a decision file | R7 |
| TR-4 LoRA sweep support | 60 | no | R4 |
| TR-5 Label review queue | 45 | yes, shows rows to a person | R5 |
| TR-6 Small encoder | 60 | no | R3 |
| TR-7 Neighbours and combination | 60 | no | R6 |
| TR-8 Honest comparison | 60 | yes, changes the scorer | R7 |

**Time.** The slices add up to 465 agent minutes. With up to four builders at once, the longest path is about 165
minutes of building. Reviews, fixes and merges could add 80 to 120 minutes. So plan for about 4 to 5 hours. These are
estimates, not measurements.

**If only part is built:** TR-0, TR-1 and TR-2. They need no GPU and show whether the rest is worth it.

## 3. Slices

Exact requirement text comes in TR-0. Every new option keeps today's behaviour as its default.

### TR-0 Specs and ADRs

- **Owns:** `docs/spec/`, `docs/adr/`, `docs/glossary.md`, `docs/risks.md`, new slice files.
- **Writes:** an ADR for replay and out-of-fold evidence, an ADR for payee-level intervals and the "cannot tell" verdict,
  and spec changes to SPEC-001 (the import layers), SPEC-004, SPEC-006, SPEC-007, SPEC-009, SPEC-010 and SPEC-013 (commands).
  Each cites its source keys.
- **Done when:** `python -m tools.spec_check` passes and the owner accepts the ADRs.

### TR-1 Replay and out-of-fold scores

- **Owns:** new package `src/subledger/replay/`, `api/features/replay.py`, its line in `api/catalog.py`, `tests/replay/`,
  one new layer in `pyproject.toml`.
- **Builds:** rolling monthly windows. Payee-grouped folds. Stored out-of-fold scores per candidate. A report with filed rate,
  error among filed rows, repeat and new payees, and the spread over seeds.
- **Must not:** read the holdout or say which rows are in it. A test proves that no holdout reader is reachable.
- **Done when:** on a synthetic set with a planted drift, the replay shows the drop and a random split does not.
- **Risk:** some windows are small. Report the counts and refuse a window under a stated minimum.
- **Sources:** `2103.03098`, `2211.14238`, `1807.07838`, `cawley2010`, `2506.09234`.

### TR-2 Linear inputs

- **Owns:** `src/subledger/backends/local_cpu/{featurizer,train,params,predictor}.py`, their tests.
- **Builds:** optional character pieces of 3 to 5 letters. Accented letters kept. Money direction, digit count of the
  integer amount, and weekday, each as a marked token. No float is used for money. The settings are saved in the artifact.
- **Done when:** an old artifact gives the same predictions as before, and a synthetic set where only the amount decides the
  label becomes learnable.
- **How inputs are named:** with training parameters (`--param`), so the task file format and `api/run.py` do not change.
- **Risk:** an input may not exist at prediction time. The owner confirms each one before it is used.
- **Sources:** `2404.08664`, `2305.18430`.

### TR-3 Accept-rule bound

- **Owns:** `src/subledger/backends/threshold.py`, its test.
- **Builds:** in `decision.json`, the upper bound on error among filed rows (exact binomial, 90%), the rule name, and a status
  of `estimated`. The rule itself does not change. Old decision files still load.
- **Later, not here:** the strict `bounded` rule with status `certified`, and other confidence scores such as margin. Both need
  changes in every predictor and parameter model. Decide after the first replay on real rows.
- **Must not:** call the bound a guarantee. The same dev rows chose the threshold.
- **Done when:** the allowed errors match the table in [SIMULATION.md](../../docs/research/SIMULATION.md), and the default rule
  gives the same threshold as today.
- **Risk:** the bound assumes unrelated rows. The report must say that repeat payees weaken it.
- **Sources:** `2110.01052`, `2606.15153`, `1705.08500`, `2305.15508`.

### TR-4 LoRA sweep support

- **Owns:** `src/subledger/backends/torch_common/{lora,params,method,worker}.py`, their tests. NVIDIA only. The Mac trainer is
  separate and stays as it is.
- **Builds:** dev score after each epoch, with the best epoch kept. An optional schedule. A seed list. An optional
  classification head. The number of tries is saved.
- **Done when:** a planted overfit case keeps an early epoch, and default settings give today's result within the recipe tolerance.
- **Risk:** choosing the epoch on dev makes the dev score too good. Judge the result with TR-1.
- **Sources:** `2602.04998`, `2602.09492`, `2006.05987`, `2607.03801`.

### TR-5 Label review queue

- **Owns:** `src/subledger/data/label_review.py`, `api/features/label_review.py`, its line in `api/catalog.py`,
  their tests.
- **Builds:** a ranked list for a person, in a local file only. Fixes go through the existing `data.correct`. It logs how many
  flagged rows were real errors, next to a random sample of the same size.
- **Must not:** change a label by itself, print row text in `--json` or MCP output, or touch the holdout.
- **Done when:** with 3% planted wrong labels, the top of the list holds more of them than a random list.
- **Dependency choice:** write the small method in house. `cleanlab` is Apache-2.0 today, but older versions were AGPL.
- **Sources:** `1911.00068`, `2103.14749`.

### TR-6 Small encoder

- **Owns:** new `src/subledger/backends/torch_common/encoder.py`, `torch_common/params.py` (after TR-4), the method table in
  `local_cuda/__init__.py`, `registry/models.yaml`, the Classify ladder in `shapes/classify.py`, their tests. NVIDIA only.
- **Builds:** the `encoder_finetune` rung, with a minimum number of training steps, warm-up, and the best epoch kept.
- **Needs from the owner:** permission to download one or two encoders. Record licence, size and hash first.
- **Done when:** it passes the backend conformance suite and one synthetic GPU smoke run within 12 GB.
- **Risk:** some encoder settings collapsed to about 0.35 to 0.46 accuracy in `2608.18033`. Show every seed, not the best one.
- **Sources:** `2608.18033`, `2003.04807`, `2006.04884`, `2209.11055`, `2412.13663`.

### TR-7 Neighbours and combination

- **Owns:** new `src/subledger/backends/{neighbours,combine}.py`, and the places that build and serve a joined artifact:
  `api/{run,models,batch}.py`. Their tests.
- **Builds:** a nearest-neighbour vote over saved embeddings, a plain average, and a small combiner trained only on
  out-of-fold scores. The result is one artifact, like `lookup_first` today.
- **Overlap:** S-M3-01 also changes `api/run.py`. If it is merged first, build these as blocks there instead. Agree on one owner for
  out-of-fold scores. That branch calls the idea `crossfit`.
- **Done when:** a test proves the combiner never sees a score from a model trained on the same row.
- **Sources:** `2506.09234`, `2003.06505`, `1612.01474`.

### TR-8 Honest comparison

- **Owns:** `src/subledger/scoring/{compare,metrics,models,report}.py`, their tests.
- **Builds:** payee-level intervals for all metrics. The verdict `better`, `worse` or `cannot_tell`. The smallest gain the
  comparison could have seen.
- **Risk:** this changes the scorer hash, so earlier runs need a new evaluation before promotion, and each one spends a
  holdout look. Re-score only the current model and the final candidate. Land it together with the scorer change in S-M3-06.
- **Review:** by someone who did not write it.
- **Done when:** on synthetic pairs with no real difference, `better` appears in at most about 5% of trials.
- **Sources:** `2411.00640`, `2010.06595`, `2606.03656`, `dietterich1998`.

## 4. Experiments on real rows (TR-9)

The owner runs these on the owner's machine. Agents see totals only. Each uses the replay, never the holdout. Run all five,
combine the best two if both help, then score the single best candidate **once** on the holdout.

| Order | Experiment | Runs | Stop or drop when |
|---|---|---|---|
| 1 | Replay today's lookup, linear and embedding models | CPU, plus one embedding pass | never. This is the reference |
| 2 | Add inputs one at a time to the linear model | about 6, CPU | keep an input only if it gains in at least 4 of 5 windows |
| 3 | Review the top 50 and 50 random labels | about 1 to 2 owner hours | under 20% of the top 50 are real errors |
| 4 | Fine-tuned encoder, 3 seeds, two encoders | 6, GPU | no better than frozen embeddings |
| 5 | LoRA sweep in [05-fine-tuning.md](../../docs/research/library/05-fine-tuning.md) | 12, GPU | still behind experiment 4 |

Write the rule for "better" before the first run.

**What would prove this plan wrong:** if, after experiments 2 to 5, no candidate files more rows than lookup plus the
linear model at the same error, stop building models. Collect more labelled months instead.

## 5. Working with the other branch

1. Wave 1 does not edit `api/run.py`, which S-M3-01 changes.
2. TR-8 and S-M3-06 both change the scorer. Land them together.
3. TR-7 and `crossfit` share one implementation.
4. Reranker training stays on that branch.

## 6. Decisions for the owner

| # | Decision | Recommendation |
|---|---|---|
| 1 | Start with TR-0, TR-1 and TR-2 only, or everything? | The first three, then decide |
| 2 | May the model use amount and date? Account too? | Amount and date now. Account after you confirm it is known in time |
| 3 | May one or two small encoders be downloaded for TR-6? | Yes, after a licence check |
| 4 | Which goes first, this plan or the match plan? | Wave 1 first. It is small and avoids that branch's files |
