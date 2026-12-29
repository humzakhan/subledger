# R-30 Accuracy loop: replay, target check, clues, neighbours, blend and the encoder

- Review: R-30
- Scope: `git diff 8873cab..43e85ff` on branch `build/accuracy-loop`, reviewed in three parts: `1a029f5` (clues, neighbours, blend), `a2e61be` (replay, target check) and `0f5538a` with `38eb614` (encoder, fixes of the replay review).
- Reviewer: three independent Fable reviewers, one for each part. None wrote code in this diff. The coordinator wrote this file from their reports.
- Author(s) of the work: the build session
- Date: 2026-12-29
- Verdict: approve
- Serves: SPEC-016, SPEC-017, and the draft of SPEC-018 (not in the tree yet)

## Summary

The reviewers found no leak of a later month into training, no holdout access and no wrong count in the main path. Two serious defects of the choosing rule were found and fixed before use. The reviewers read the code and ran no test. The coordinator ran the checks below.

## What was checked

- Replay: train, tune and test months never overlap; rows come only from the train and dev ids; a replay run is refused by `eval run`, `eval compare`, `eval report`, `model promote` and `predict run`.
- Rule: integer or `Fraction` comparisons only; the same threshold and `decide` as `predict run`.
- Encoder: pooling, loss, schedule, label order, seeds, tokenization, strict safetensors loading, offline and hash-checked files, finite confidence, `lookup_first`.
- `lora` and `embedding_head` keep their behaviour.
- Tests, native Windows, in parts on `38eb614`: 353 passed and 1 failed (`test_req_008_22_worker_lost_detected`, with the machine busy). It passes in a rerun together with `tests/replay` at `43e85ff` (17 passed). On the GPU: 5 passed in the encoder files, peak 3.1 GB. `ruff`, `pyright`, `lint-imports` and `spec_check` are clean. The `slow` and `e2e` tests were not run.

## Findings

| ID | Severity | Finding | Status |
|---|---|---|---|
| F-30-01 | major | `choose` took its months from the results, so a failure shared by every entry moved the split between choosing and confirming months | fixed in `38eb614` |
| F-30-02 | major | Fewer usable months than asked for still gave a winner | fixed in `38eb614` (`too_few_months`) |
| F-30-03 | major | No test read the rows that a replay hands to training | fixed in `38eb614` |
| F-30-04 | major | The rule test missed most refusal cases | fixed in `38eb614` |
| F-30-05 | minor | Graphics memory of the parent process and a file held open by Windows could hurt the next month | fixed in `43e85ff` |
| F-30-06 | minor | The run id of a replay is printed only at the end, so a killed run must be found by its folder | open |
| F-30-07 | minor | Nothing in the core stops two processes from resuming one replay at the same time | open |
| F-30-08 | minor | The planner compares the point value with the target, the target check the lower bound | open |
| F-30-09 | minor | `improve diagnose` suggestions are checked against the request model only, and drop the run's own params | open |
| F-30-10 | minor | "Filed" in a replay does not call `run_default_checks`, which `predict run` does | open |
| F-30-11 | minor | The encoder does not choose an epoch on the dev rows (SPEC-017 section 1.4) | open, left out on purpose |
