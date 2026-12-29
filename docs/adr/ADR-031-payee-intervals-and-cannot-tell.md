# ADR-031 Wider intervals for repeat payees, and a "cannot tell" outcome

- Status: accepted (by the owner, 2026-12-29)
- Date: 2026-12-28
- Deciders: project owner
- Serves: OUT-03
- Related: ADR-019, SPEC-007 (Q-007-4)
- Amends: ADR-019 (how the interval of a proportion is computed for Classify)
- Evidence: `docs/research/library/01-measurement.md`

## Context

Four Classify metrics use a Wilson interval. It treats rows as unrelated. Rows of one payee are related, so the interval can
be too narrow (`2411.00640`, `2606.03656`). SPEC-007 asks this in Q-007-4.

`eval.compare` says `beats_reference: true` when the run files one row more at the same accuracy. That can be luck. Small
comparisons often cannot detect the gain they look for (`2010.06595`).

## Options considered

| Option | For | Against |
|---|---|---|
| A. At each end, take the wider of Wilson and the payee bootstrap. Add an outcome with three values | Safe with repeat payees and with zero errors | Some models that pass today may fail |
| B. Payee bootstrap only | One method | With zero errors it gives an interval of zero width, which claims too much |
| C. Keep Wilson and add a warning | No scorer change | The gate still uses the narrow number |

## Decision (recommended)

Take option A.

1. For a Classify proportion, the lower bound is the lower of the two methods and the upper bound is the higher.
2. `eval.compare` returns `outcome`: `better`, `worse` or `cannot_tell`. `beats_reference` stays as it is.
3. A comparison states the smallest gain in filed rows that its interval could probably have seen.
4. The change is made once, together, because each scorer change makes earlier reports unusable for promotion.
5. Match metrics do not change here. ADR-027 defines their units.

## Consequences

- The gate becomes stricter for Classify. This is intended.
- The scorer hash changes. A run needs a new evaluation before promotion, and that spends a holdout look. Re-score the current
  champion and the final candidate only.
- `cannot_tell` will be common on small data. It is an honest answer, not a fault.

## Open questions

- None that block the build.
