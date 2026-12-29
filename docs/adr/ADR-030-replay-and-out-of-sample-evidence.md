# ADR-030 Replay past months to choose between models

- Status: accepted (by the owner, 2026-12-29)
- Date: 2026-12-28
- Deciders: project owner
- Serves: OUT-03, OUT-04
- Related: ADR-019, ADR-026, SPEC-016
- Evidence: `docs/research/library/01-measurement.md`

## Context

Today a candidate is chosen on one dev split. That is one stretch of time and one draw of luck. The same dev rows also set
the accept threshold. The holdout cannot help, because each look at it spends a limited quota.

Published work points one way:

- Results on later data are often worse than results on data from the same period (`2211.14238`, `1807.07838`).
- Choosing among many models on one small set makes the winner look better than it is (`cawley2010`).
- Data sampling is a larger source of variation than many reported gains (`2103.03098`).

## Options considered

| Option | For | Against |
|---|---|---|
| A. Replay past months on the visible rows, with a pipeline file as the candidate | Matches how the model is used. One format for every candidate. Spends no holdout look | Costs one training for each month and seed. Early months train on few rows |
| B. Random k-fold cross-validation | Uses every row | Lets the model learn from the future, and hides change over time |
| C. A larger dev split | No new code | Fewer training rows, and still one stretch of time |
| D. Score on the holdout more often | Direct | Uses up the only unbiased evidence |

## Decision (recommended)

Take option A.

1. A replay trains on the past and scores the next month, for several months, on train and dev rows only.
2. The candidate is a pipeline file (ADR-026). The replay changes the rows, not the pipeline.
3. A second mode keeps each payee in one fold. It answers a different question: how the model does on payees it has never seen.
4. A replay owns one run record, so its jobs can be tracked and cancelled. The record has the purpose `replay`. It cannot be evaluated, compared,
   promoted or served.
5. A replay result guides a choice. It is not gate evidence. The holdout is still scored once, for the final candidate.
6. Every replay counts as a try, and the result says how many pipelines were tried on the same data.

## Consequences

- A comparison costs more computing. Five months and three seeds are fifteen trainings.
- Repeated replays can still overfit the visible rows. The count of tries makes that visible. It does not prevent it.
- The replay needs the pipeline engine, so it is built after the pipeline slices.

## Open questions

- None that block the build.
