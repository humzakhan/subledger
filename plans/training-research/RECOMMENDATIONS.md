# Recommendations from the research

- Status: accepted by the owner, 2026-12-29. See ADR-030, ADR-031, SPEC-016 and SPEC-017.
- Date: 2026-12-28
- Evidence: [research library](../../docs/research/README.md). Keys such as `2608.18033` are in the [bibliography](../../docs/research/BIBLIOGRAPHY.md).
- Build order: [BUILD-PLAN.md](BUILD-PLAN.md)

## 1. The answer first

1. **Measure better before training more.** Add a month-by-month replay on train and dev rows. Nothing else can be trusted without it.
2. **Give the linear model more to see.** Add character pieces, amount and date. This is the cheapest likely gain.
3. **Build the small fine-tuned encoder.** It has the closest match in published work, with caveats given in R3.
4. **Tune LoRA properly before judging it.** One learning rate and one seed is not a fair test.
5. **Report the risk of the accept rule, but do not enforce the strict version yet.** With about 300 dev rows it
   would often file nothing.

The core design stays. Research supports 7 of the 14 decisions tested, is mixed on 4 and has no direct evidence on 3.
It contradicts none of them.

## 2. What changed since the preliminary plan

| Topic | Before | Now | Why |
|---|---|---|---|
| Safer accept rule | First idea | Report it, do not enforce it | In our [simulation](../../docs/research/SIMULATION.md) with 300 rows, it filed nothing in 58% to 68% of trials |
| Out-of-fold scores for a guarantee | Assumed to work | Estimate only | No result found that certifies one final model from out-of-fold scores (`2401.11974`, `1905.02928`) |
| Small encoder | Shared fifth place | Third | 0.961 accuracy after fine-tuning, 0.87 frozen, 0.89 for vendor lookup, on 2,168 invoices (`2608.18033`) |
| Label audit | High hopes | Useful, modest | 55% to 88% of flagged text rows were real errors, on sets with more rows than ours (`2103.14749`) |
| Reinforcement learning | Not now | Still not now | Alone, it lost to plain fine-tuning in all 12 pairs. Mixed with fine-tuning it won all 12, but by 0.1 to 1.3 points and with no seeds reported (`2509.12108`) |

## 3. Recommended changes

Gains are **guesses** in points of filed rate at the same error. No source measures our case.

### R1. Replay by month, with payees kept together (S-M3-14)

- **Change:** train up to month *m*, score month *m+1*, repeat. Also give out-of-fold scores where no payee is on both
  sides. Report repeat and new payees separately. Use train and dev rows only.
- **Why:** a comparison based on one training run had about 75% false negatives (`2103.03098`). Random splits overstate
  results on data that drifts (`2211.14238`, `1807.07838`). At one accounting vendor, nearest neighbours scored 79.72% where the
  category was in the client's history and 0.16% where it was not (`2506.09234`).
- **Gain:** none directly. It makes every other gain visible.

### R2. More inputs for the linear model (S-M3-15)

- **Change:** character pieces of 3 to 5 letters, accented letters kept, money direction, amount size and weekday.
- **Why:** macro F rose from 42% to 87% when character pieces joined word pieces on bank text (`2404.08664`). The word-only
  baseline was unusually weak, so expect far less. Amount and date together added about 4 points to one version there.
- **Gain guess:** 0 to 4 points. **Keep it only if** it gains in at least 4 of 5 replay windows.

### R3. A fine-tuned small encoder (S-M3-19)

- **Change:** build the `encoder_finetune` rung. Compare one sentence encoder, last layers unfrozen, with ModernBERT.
- **Why:** the invoice result above. It is not a clean comparison: the best run also used a business-type prefix, invoices
  are longer than bank lines, and vendors repeat across its splits. Fine-tuned BERT also beat the same frozen BERT 83.4 to 67.6 with 10 rows per class. But a
  good frozen sentence encoder reached 85.2 in the same table (`2003.04807`), and we already have a frozen one. So the gain
  may be small.
- **Gain guess:** 0 to 6 points. **Drop it if** it does not beat the frozen embedding over 3 seeds.

### R4. A fair LoRA sweep (S-M3-17)

- **Change:** score dev after every epoch and keep the best, add a learning-rate schedule, and run several seeds. A
  classification head waits: the encoder tests a similar idea first.
- **Why:** learning rate mattered far more than the LoRA variant (`2602.04998`). Sources disagree on batch size: another found
  it can move accuracy by over 10% (`2602.09492`), so sweep both. A head beat letter answers by about 1.5 to 2.5 points on small
  models on one task, and by almost nothing at 4B (`2607.03801`). A second study found no significant difference
  (`2512.12677`). Neither scored full category names, as our code does.
- **Gain guess:** 0 to 3 points. **Drop it if** the best of 12 runs is still behind the encoder.

### R5. A label review queue (S-M3-18)

- **Change:** rank train rows by how strongly out-of-fold scores disagree with the label. Mix them with random rows, so the
  person's judgement stays independent. The holdout is never scanned.
- **Why:** `1911.00068` gives the method. With a 3.3% error limit, a few wrong labels can hide a gain.
- **Gain guess:** 0 to 2 points. **Stop if** fewer than 20% of the first 50 rows are real errors.

### R6. Similar past rows, and combined scores (S-M3-20)

- **Change:** a nearest-neighbour vote over the embeddings, and a blend of two models with a fixed weight. A trained combiner waits:
  scores made without a row's payee would teach it to ignore the payee lookup.
- **Why:** nearest neighbours scored 65.8 against 62.5 for the live system at Intuit (`2506.09234`). Stacking is proven on
  tables, not on short text (`2003.06505`).
- **Gain guess:** 0 to 3 points. **Drop it if** the blend does no better than its best member.

### R7. Honest limits in every report (S-M3-16 and S-M3-21)

- **Change:** `decision.json` records an upper bound on error. `eval compare` says "better", "worse" or "cannot tell", and
  states the smallest gain it could have seen. Every Classify interval allows for repeat payees.
- **Why:** repeat groups made honest error bars 1.1 to 3.05 times wider (`2411.00640`). Raw thresholds broke their limit in
  49% to 73% of synthetic trials (`2606.15153`). This also answers open question Q-007-4 in
  [SPEC-007](../../docs/spec/SPEC-007-scoring-gates-promotion.md).
- **Gain:** none. Some results that look like wins today will read "cannot tell".

### R8. Safer automatic loops (hand over)

- **Change:** an agent that tries many recipes sees "improved" or "not improved", never dev rows, and the report shows the
  number of tries.
- **Why:** with row access, 38 of 102 checkpoints looked over 10% better on validation than on held-back data (`2606.11045`).
- **Who:** branch `docs/match-pipelines-plan` already plans a count of earlier runs. Give it this evidence.

## 4. Keep, and do not claim more than this

| Decision | Finding | Action |
|---|---|---|
| Code and labels decide, sealed holdout, time split, baselines first | Supported | Keep, and cite |
| Quota of 20 holdout looks | Limiting looks is supported. The number 20 is not | Keep. Never call 20 validated |
| 9B limit | No evidence for that number | Keep as a hardware and product choice |
| Local only | It stops data going to a third party. A shared adapter can still reveal whether a row was in its training data (`2311.06062`) | Treat every adapter trained on private rows as private data |
| Document text never in instruction position | Right, but not enough alone | Keep outputs limited to known labels |

## 5. Do not build now

Pre-training from scratch, new tokenisers, preference tuning, reward models, reinforcement learning, LoRA variants,
thresholds per category, drift detectors, and tuning frameworks. Reasons are in the
[concept map](../../docs/research/CONCEPT-MAP.md).

## 6. How to present this publicly

This wording is true today:

> Subledger compares its design with published research and shows its work. The public library covers 150 sources. It says
> where research supports the design, where it is mixed, and where no evidence was found. AI agents wrote the notes, and
> other AI agents checked each one against its source.

After the first slices are merged, this is also true:

> Changes to how Subledger trains and measures models cite the research behind them.

Avoid "built from 150 papers", "proven by research" and "peer reviewed". The first design came before the library, both
readers were AI agents, and many sources are preprints. Read the ten most cited sources yourself before a launch.

## Open questions

| Question | Owner | Due |
|---|---|---|
| Is there an unlabelled transaction history, and how large? It decides whether encoder adaptation is worth a slice | project owner | before any slice on unlabelled rows |
| Should "better" allow a small loss of accuracy? The spec says no (SPEC-007 section 1.7) | project owner | before S-M3-21 |
| Should the strict accept rule become the default once more rows exist? | project owner | after the first replay on real data |
