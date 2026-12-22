# ADR-019 Metrics, gates and splits

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner and coordinator (`plans/planning-brief.md` section 14, D4, D6, D7)
- Serves: OUT-01, OUT-04
- Related: R-03 (F-03-01, F-03-04, F-03-05), ADR-004, ADR-005, ADR-006, ADR-017, RISK-01, RISK-12, RISK-13, RISK-15, R-01 (F-01-03, F-01-04, F-01-05, F-01-06, F-01-10, F-01-13)
- Amends: ADR-004 (the no-float rule applies to money only), `plans/planning-brief.md` section 3 constraint 8 wording for OUT-01

## Context

Gates in the v0.1 design could pass without predicting production: splits were
random per row, near-duplicates could straddle train and holdout, reports carried
no confidence interval and the threshold was a point value (F-01-03). The gate
measured mean accuracy over all rows, although the product routes doubtful rows
to a person (F-01-06). OUT-01 required a comparison with the teacher, who may not
see `local_only` data (F-01-05). The no-float rule had been stretched from money
to metrics, which blocked confidence intervals (F-01-13). A planner that climbs a
rung on holdout results does model selection on the holdout (F-01-10). Labels:
"review about 30 items" cannot feed a gate, and starter models trained on
synthetic data repeat a known failure (F-01-04).

## Options considered

| Option | For | Against |
|---|---|---|
| A. Absolute thresholds on a point metric, random splits | Simple | Overstates real performance. No uncertainty. Leaks near-duplicates |
| B. Gates relative to the best baseline plus absolute floors, with confidence intervals; accuracy at coverage; time- or group-based splits by default; planner reads dev only | Measures what users rely on. Honest about uncertainty. Closer to production | More to specify. Needs enough holdout rows for useful intervals |
| C. Require a teacher comparison on every gate | Matches the headline claim | Impossible for `local_only` data |

## Decision

Take option B.

1. **Gates.** A gate is relative to the **best baseline** (majority class, rules
   and each lower rung) plus **absolute floors**. Each gated metric is judged on
   the **lower bound of a confidence interval** (Wilson for proportions, bootstrap
   otherwise). A report lists the baselines table.
2. **Accuracy at coverage.** The model emits a confidence. The report shows
   accuracy at a stated coverage, with abstained rows routed to review. This is a
   first-class metric. The coverage threshold is chosen on the dev split.
3. **Floats.** The no-float rule applies to **money only** (ADR-004). Metrics may
   be floats. The record keeps exact counts (numerator and denominator), and
   derives any basis points or intervals from them.
4. **Splits.** The default is **time-based** (the holdout is the latest period) or
   **grouped** (near-duplicates and vendor groups stay on one side). A random split
   needs an explicit flag and is labelled in the report. Splits are `train`,
   `dev` and `holdout`.
5. **Planner.** The planner climbs a rung only on dev results. The holdout is
   scored once per final candidate, within the evaluation quota.
6. **OUT-01 wording.** OUT-01 reads "beats baselines on a real holdout". The
   comparison with the teacher is an extra line, only where the teacher may see
   the data (not `local_only`).
7. **Labels (D7).** Importing the user's history (past categorised transactions
   from their books) is the premise for presets. Review is label verification for
   the holdout. A starter model is optional and labelled `smoke`. It is never a
   requirement for a preset.
8. **Proven means more than one set of books.** A preset counts as proven on a real
   holdout only when it has passed on more than one unrelated set of books, or the
   report says it is a single-entity result.
9. **Names (D4).** Privacy classes are `local_only | cloud_allowed | public`.
   Splits are `train | dev | holdout`. Exit 1 is an internal error. Error codes
   are UPPER_SNAKE with an `E_` prefix. `cost_usd` is a 6-place decimal string of
   micro-USD (SPEC-002).

## Consequences

- RISK-15 ("metric gates don't predict production") records what remains: split
  leakage and thin holdouts. Its early-warning signal is the gap between holdout
  scores and later correction rates.
- A small holdout gives a wide interval and the gate fails honestly. This pushes
  users to import more history, which is the intended pressure.
- SPEC-004, SPEC-006, SPEC-007 and SPEC-011 follow this ADR where they differ.
- The M0 report includes the baselines table, the interval, accuracy at coverage
  and the `evidence` field (`smoke` or `real`).

## Amendment (D16, 2026-12-21)

R-03 found that the gate as worded could not establish a win, and that a real score
alone cannot show whether learning is worthwhile. The decisions above stand, with these
semantics made exact.

1. **The candidate is never its own baseline.** The scorer marks the preselected
   candidate separately from its eligible comparators. The gate compares the candidate
   with the best comparator. A learned rung that is also the candidate (for example
   TF-IDF with logistic regression) is excluded from the comparator list for that
   run. Every row is still shown in the baselines table for display.
2. **A train-only recurring-payee lookup is a required baseline.** For each normalised
   payee it predicts the account most often used in the training period, with a fallback
   for payees not seen. It uses only columns available at prediction time. A direct
   mapping from the target column is rejected. Keyword rules alone are not enough to
   count as the bookkeeper's own rule.
3. **One frozen dev threshold.** The confidence threshold is chosen once on the dev
   split and frozen. The same threshold is used for evaluation and for prediction, so the
   reported coverage is the coverage production gets. Accuracy at coverage is not computed
   by taking the top fraction of the holdout.
4. **The report carries the decision inputs.** It states the primary metric, floors,
   minimum holdout size, margin, tie rule and comparator IDs, so the verdict can be
   replayed from the report alone.
5. **The M0 measure** is incremental automation over the payee lookup: reviews saved and
   accepted errors per 100 transactions. A negative result is valid evidence and completes
   M0 (OUT-01, `plans/roadmap.md`).
6. **Where this conflicts with D1 to D15**, the simpler option that keeps the M0 scope
   was chosen: no new baseline family beyond the payee lookup, and no new rung.
