# R-17 S-M3-06 stage A Match scorer

- Review: R-17
- Scope: S-M3-06 stage A at `57269a1`, against ADR-027 and SPEC-007 section 1.2a
- Reviewer: slice reviewer, Claude Opus 5.6. Not the author.
- Author(s) of the work: the S-M3-06 builder, Claude Sonnet 5.6
- Date: 2026-12-28
- Verdict: approve with required fixes (the reviewer asked for changes; all are fixed at `0ea76a3`)
- Serves: SPEC-007, S-M3-06

## Summary

One major and three minor findings, no blocker. A replayed report could show an edited count of prior evaluations. All
four findings are fixed at `0ea76a3`. The coordinator, who is not the author, read the source fixes and merged
stage A as `1140ca7`. The evaluator does not score Match until stage B, which needs its own review.

## What was checked

- Every count, value, interval and automation number equals an independent brute-force scorer on 6,000 random cases.
- The selected threshold equals an exhaustive search on the same cases.
- A version 3 report still loads, and a version 4 report rewritten as version 3 is not replayed.
- 24 concurrent quota charges: 10 were charged with unique counts, and 14 failed without a charge.
- 17 deliberate breaks: 10 were caught and 7 were not (F-17-02 and F-17-03).

Not checked:

- Stage B wiring, Match report rendering and the bounds of the Match increment intervals.
- `python -m tools.check` as one command, GPU tests, Linux and macOS.
- Quota charges from separate processes. The race used threads.
- The reviewer did not see `0ea76a3`. The coordinator read the source diff. The builder reports that each break in
  F-17-02 and F-17-03 now fails a test; the coordinator did not repeat those breaks.

## Findings

### F-17-01 A replayed report can show a forged prior count

- Severity: major
- Claim: `eval.run` returns an edited `n_prior_evaluations` as genuine (REQ-007-51).
- Evidence: `src/subledger/scoring/evaluator.py:283-284` at `57269a1`; edits to 0, -7 and `true` were returned with no charge.
  Promotion already refused the edited file.
- Fix: compare the count with the rows of `holdout_evals` before the recorded `seq`.
- Status: fixed
- Resolution: `0ea76a3`. An edited count is not replayed; the run is scored and charged again.

### F-17-02 No test covers a unit with two true links

- Severity: minor
- Claim: `unit_recall` can count a unit with one of two true links accepted, and no test fails.
- Evidence: `tests/scoring/test_match_metrics.py:31` at `57269a1`.
- Fix: add a unit with two true links and one accepted.
- Status: fixed
- Resolution: `0ea76a3`.

### F-17-03 Five more behaviours have no test

- Severity: minor
- Claim: breaks in the error increment, `sufficient`, `candidate_recall`, version 4 fields and overlapping units pass.
- Evidence: `match_metrics.py:65`, `:146`, `:147`, `models.py:211` and `links.py:119` at `57269a1`.
- Fix: assert each one.
- Status: fixed
- Resolution: `0ea76a3`.

### F-17-04 The threshold accepts duplicate case IDs

- Severity: minor
- Claim: two dev cases with one ID merge into one unit and change the threshold. The scorer refuses them.
- Evidence: `src/subledger/backends/links.py:159` at `57269a1`.
- Fix: use the scorer's uniqueness check.
- Status: fixed
- Resolution: `0ea76a3`.

## Known limits

- A run stopped between the quota row and the report file can be charged once more instead of replayed.
- `eval.report` only reads the file, so it shows an edited count. Promotion refuses that file.

## Sign-off

- Reviewer confirms all findings are closed (no `open`): yes, confirmed by the coordinator, who is not the author
- Date closed: 2026-12-28
