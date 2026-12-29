# R-19 S-M3-06 stage B Match evaluator

- Review: R-19
- Scope: S-M3-06 stage B, `0ea76a3..24de96a` in `scoring`, `core/errors.py` and `tests/scoring`, against SPEC-007
- Reviewer: slice reviewer, Claude Opus 5.6. Not the author.
- Author(s) of the work: the S-M3-06 builder, Claude Sonnet 5.6
- Date: 2026-12-28
- Verdict: approve
- Serves: SPEC-007, ADR-027, S-M3-06

## Summary

No blocker and no major finding. The reviewer found no wrong score, no leak and no result released before the quota charge.
The three minor findings are missing tests. They are fixed at `e7f9246`. The
coordinator, who is not the author, read those tests and merged stage B as `2de044a`. The builder reports that each
break now fails a test; the coordinator did not repeat those breaks.

## What was checked

- The order is charge, then read, on every scored run. A replay does neither. Only `evaluator.py` reads the holdout.
- A wrong `output_kind` is refused with no charge for both Match comparators and the candidate, and for a Classify candidate.
- 14 Classify setups give the same reports and predictions as before stage B, apart from hash and ID fields.
- 13 kinds of bad predictor output give a typed error with no row text and no report file. Each attempt costs one charge.
- `match_dev_metrics` and full reports equal an independent scorer on 34 random benches.
- 300 synthetic cases went through import, carve, scoring and a refused promotion.
- 23 deliberate breaks: 15 were caught, 6 are the gaps below and 2 showed no gap.

Not checked:

- GPU tests, Linux, macOS and `python -m tools.check` as one command.
- Quota charges from separate processes, and speed on a large Match holdout.
- Promotion of a Match report on real evidence, and the comparator artifacts that S-M3-07 writes.

## Findings

### F-19-01 No test notices when `unit_fields` is ignored

- Severity: minor
- Claim: the scorer can build units without `unit_fields` and every test passes.
- Evidence: `src/subledger/scoring/match_rows.py:77` and `tests/scoring/match_bench.py:43` at `24de96a`.
- Fix: add a record that changes the units only through `unit_fields`.
- Status: fixed
- Resolution: `e7f9246`.

### F-19-02 Four more Match behaviours have no test

- Severity: minor
- Claim: swapped links or a wrong threshold in the protected file, `min_units` of 0 in the increment, and no
  `output_kind` check in `match_dev_metrics` pass every test.
- Evidence: `src/subledger/scoring/evaluator.py:296`, `:310` and `match_rows.py:114` at `24de96a`.
- Fix: assert each one.
- Status: fixed
- Resolution: `e7f9246`.

### F-19-03 No test fixes the order of charge and read

- Severity: minor
- Claim: the holdout can be read before the charge and all scoring tests pass (REQ-007-03). This is older than stage B.
- Evidence: `src/subledger/scoring/evaluator.py:496-498` at `24de96a`; the reviewer moved the read and 36 tests passed.
- Fix: make the read fail once the quota is used up, and still expect `E_HOLDOUT_QUOTA`.
- Status: fixed
- Resolution: `e7f9246`.

## Known limits

- `scorer_hash` does not cover the comparators' predictor code or `core/ids.py`. REQ-007-29 sets the list.
- An edited `generated_at` in a stored report is returned as it stands, because it is outside `report_id`.

## Sign-off

- Reviewer confirms all findings are closed (no `open`): yes, confirmed by the coordinator, who is not the author
- Date closed: 2026-12-28
