# R-16 Real-data loop: JSON Lines, date split, lookup-first, run batch, eval compare

- Review: R-16
- Scope: `git diff origin/main..21961a6` on branch `feat/real-data-loop` (base `8ffbb50`), 40 files, then the fix commits `git diff 21961a6..44d4d4b04aa4`, 8 files, and `git diff 44d4d4b04aa4..b0d2407`, 4 test files. Covers REQ-003-28, REQ-006-33, REQ-006-34, REQ-007-47, REQ-007-48, REQ-009-40, REQ-013-46, REQ-013-47 and `docs/exercises/replace-a-model-runbook.md`. Scorer files touched: `src/subledger/scoring/evaluator.py`, `compare.py`, `metrics.py`, `models.py`, plus `src/subledger/storage/protected.py`.
- Reviewer: Fable reviewer (independent)
- Author(s) of the work: the build session
- Date: 2026-12-28
- Verdict: approve
- Serves: SPEC-003, SPEC-006, SPEC-007, SPEC-009, SPEC-013, S-M1-04, S-M1-05, S-M1-09, S-M1-11

## Summary

I read the whole diff against the changed spec text and found no holdout leak, no free holdout look and no blocker or major defect. A holdout comparison charges one evaluation before `holdout_read`, requires the recorded report from the current scorer, and writes totals only. `eval run` behaves as before, and `spec_hash` is unchanged for all six task files in the repo. The first pass recorded six findings, four minor and two nit. Commit `44d4d4b04aa4` fixes all six; I checked each fix against the code. That commit added three behaviours without a test (F-16-07); commit `b0d2407` adds the three assertions and puts `eval compare` and `run batch` into the holdout-leak scan of `tests/cli/test_holdout_isolation.py`. All seven findings are closed. Approved at `b0d240758b7fd91a2e6b8e7c7c5b8c50e0f33fd8`. I did not run the full checks myself: the coordinator reports the whole suite at `44d4d4b04aa4` on native Windows gave 334 passed and 1 failure (that leak scan, which lacked the two new commands and passes at `b0d2407`), and that `ruff`, `pyright`, `spec_check` and `lint-imports` are clean.

## What was checked

- **Holdout order.** `holdout_evidence` (`src/subledger/scoring/evaluator.py:391-431`) checks the recorded report, reads train payee keys, calls `charge_quota`, then `holdout_read` and `holdout_read_predictions`. The report check and a quota refusal read no holdout row. Untyped errors after the read are replaced by `E_INTERNAL` with no chained cause.
- **Quota rows.** A comparison inserts a `holdout_evals` row with `report_id=''`. `recorded_report_id` filters `report_id != ''` (`src/subledger/scoring/quota.py:26-34`), so a later `eval run` still returns the stored report.
- **What an agent can reach.** `compare_eval` refuses when `SUBLEDGER_AGENT` is set, before any file is opened (`src/subledger/api/evaluation.py`). `eval.compare` is in `EXCLUDED_OPERATIONS`. `comparison_<split>.json` holds counts, rates and intervals only: no row, row id or class name.
- **Wasted evaluation.** An unreadable file, a missing column or a bad accepted value fails before the charge. A file that leaves holdout rows unanswered fails after it and spends the evaluation; REQ-007-48 and runbook section 5 both say so.
- **`ready_run` extraction.** Compared line by line with `eval_run` on `origin/main`: same checks, same order, same messages. The only move is `_Shape.model_validate`, now before the stored-report lookup, which cannot fail for a spec whose hash matches the frozen one.
- **Win rule and metrics.** `_beats` (`src/subledger/scoring/compare.py:113-116`) uses integer cross-multiplication on filed-row counts: strictly more filed rows and accuracy among them not lower. Repeat/new grouping matches `_score`, and `by_payee` is None exactly when `increment` returns no `by_novelty`.
- **`spec_hash`.** Computed at `21961a6` for the four presets, `tasks/examples/classify-expense` and the test fixture with branch code and with `origin/main` code: identical (for example `ts_875da0ec5631ca8e` for `presets/business-or-personal`). The fix commit does not touch the serialiser.
- **Date split.** Holdout is `date >= holdout_from`, dev is `dev_from <= date < holdout_from`, train is the rest. The cutoffs are frozen and reused by a later import, and the usable-partition check still runs. `test_req_006_34_split_by_date` pins both boundaries (read, not run).
- **Lookup-first.** Build and predict apply the same rule. The binding chain holds: receipt, then the `lookup_first` manifest, then `members.json`, then each member's manifest hash, then the member's files through `load_predictor`. The member rung pattern blocks path traversal. A baseline rung is refused before a run exists.
- **Money.** A JSON number with a fraction or exponent in a money column raises `E_MONEY_FLOAT`; an integer is parsed as text by `parse_amount`. No float reaches a money field.
- **Tests run.** At `21961a6`: `uv run --no-sync pytest -q tests/scoring/test_compare.py tests/taskspec/test_loader.py` gave `12 passed in 48.28s`, plus two scratch probes of the loader split cases and `read_jsonl_bytes`. At `44d4d4b04aa4`: `uv run --no-sync pytest -q tests/scoring/test_compare.py` gave `2 passed in 26.01s`.
- **Runbook.** Every command, flag, mapping key, batch key and result field matches the code (`ImportMapping`, `MoneySource`, `_Entry`, `c_milli`, the `eval compare` options, `BatchRun.served`). The dates and the two-evaluation statement are correct. The commands were read against the code, not executed.
- **Fix commit.** Each of the six fixes was read against the code (see the resolutions below). The two other test edits only add the new names to fixed lists: `task_batch` in `tests/surfaces/test_mcp_server.py`, and `eval compare` and `run batch` as commands outside the guard allowlist in `tests/isolation/test_guard.py`. The guard itself is unchanged, so `subledger-guard` allows neither command.

Not checked:

- `tests/cli/test_real_data_loop.py`, `tests/data/test_import.py`, `tests/data/test_split.py`, `tests/surfaces/test_mcp_server.py`, `tests/isolation/test_guard.py` and the full suite were read only; a full run was already going in the checkout.
- `ruff`, `pyright`, `spec_check` and `lint-imports` were not run by the reviewer; the results in the summary are the coordinator's.
- Commit `b0d2407` (4 test files, no source change) was read only. Its leak-scan addition runs `eval compare --split holdout` with the sentinel in the answers file and requires exit 0 for both new commands.
- Owned paths: no slice file was read, so the diff was not checked against an Owns list.
- Promotion and champion `predict run` of a `lookup_first` run: read only, and no test in the diff covers it.
- `lookup_first` on a torch or MLX rung.
- `eval compare` after `data correct` or a later import. Row ids are content ids, so a comparison file then needs the corrected and added rows; not exercised.
- Whether a missing percent with no dates reported a different issue code on `origin/main` (it is `bad_split` now).
- Upgrade effect: `scorer_hash` covers every `scoring/*.py`, so after this merge each existing run has no report from the current scorer and its next `eval run` charges a new evaluation. This is how the hash is meant to work, but the owner should know before upgrading a project with a small quota.

## Findings

### F-16-01 The REQ-007-48 test does not pin "charge before read"

- Severity: minor
- Claim: `test_req_007_48_comparison_guards` would still pass if `holdout_evidence` read the holdout before charging, so the main holdout guard of the new path has no regression test.
- Evidence: at `21961a6`, `tests/scoring/test_compare.py:49-74` checks the number of evaluations and the final `E_HOLDOUT_QUOTA`. Neither changes if `store.holdout_read` moves above `charge_quota` at `src/subledger/scoring/evaluator.py:404-406`. The code order was correct.
- Fix: the builder adds to that test a refused case (no report, and quota used up) that asserts `holdout_read` was not called, and pins the charge count at each read.
- Status: fixed
- Resolution: commit `44d4d4b04aa4`. The test wraps `ProtectedStore.holdout_read` and records the number of charged evaluations at each read. It asserts no read when the report is missing, `[1, 2]` after `eval run` and the comparison, and no further read when the quota refuses. A read before the charge would record `1` instead of `2`, so the test now fails on a swapped order. Run: `2 passed`.

### F-16-02 `run batch` stops on an untyped error and loses the run id of a failed run

- Severity: minor
- Claim: An exception that is neither `OpFailure` nor `SubledgerError` ends the whole batch with no result, and a run that fails after its directory exists is reported with `run_id: null`.
- Evidence: at `21961a6`, `src/subledger/api/batch.py:93-96` caught only those two types, while `start_run` treats any other exception as `E_INTERNAL` (`src/subledger/api/run.py:326-328`, `_code` at 345-348). REQ-013-46 said "going on after a failure" and "its state, run id or error code".
- Fix: the builder catches `Exception` in the loop as `E_INTERNAL`, never passing its text on, and either carries the run id out of a failed `start_run` or narrows REQ-013-46.
- Status: fixed
- Resolution: commit `44d4d4b04aa4`. `run_batch` now catches `Exception` and keeps only `E_INTERNAL` (`src/subledger/api/batch.py:99-100`). REQ-013-46 now says a failed item has an error code and no run id. The new catch has no test: see F-16-07.

### F-16-03 SPEC-007 and SPEC-013 contract text does not match the code

- Severity: minor
- Claim: The contract sections were not updated for three things the code now does.
- Evidence: at `21961a6`, SPEC-007 line 75 said `versus: Literal["payee_lookup"]`; `Comparison`, `ComparedRows` and `ComparedModel` were in no contract block; SPEC-013 section 1.4 said "four rungs" for `RunStartResult.rungs`.
- Fix: the builder updates the three places in the same pull request.
- Status: fixed
- Resolution: commit `44d4d4b04aa4`. SPEC-007 section 1 now has `versus: Literal["payee_lookup", "reference"]` and the three comparison models, with fields that match `src/subledger/scoring/compare.py:49-82`. SPEC-013 section 1.4 now names `lookup_first` as the fifth rung.

### F-16-04 Explicit null dates beside valid percents are refused as `bad_split`

- Severity: nit
- Claim: A split with `train/dev/holdout` and `dev_from: null, holdout_from: null` reported `bad_split`, though REQ-003-28 allows "both dates or neither".
- Evidence: at `21961a6`, `src/subledger/taskspec/loader.py:291-292` tested key presence, not value. Probe output: `ERR {'method': 'time', 'time_field': 'date', 'train': 70, 'dev': 15, 'holdout': 15, 'dev_from': None, 'holdout_from': None} [('/split', 'bad_split')]`.
- Fix: the builder treats two null dates as absent.
- Status: fixed
- Resolution: commit `44d4d4b04aa4`. `dated` is now true only when one of the two values is not null (`src/subledger/taskspec/loader.py:292`). One date with one null is still `bad_split` through `_dates_fit`. Read, not run; no test covers it: see F-16-07.

### F-16-05 The boundary check in the REQ-007-48 test misses attribute access

- Severity: nit
- Claim: The test found `from ... import holdout_evidence` but not `evaluator.holdout_evidence(...)` through a module import.
- Evidence: at `21961a6`, `tests/scoring/test_compare.py:76-82` matched `ast.alias` for `holdout_evidence` and `ast.Attribute` only for `holdout_read_predictions`.
- Fix: the builder matches `ast.Attribute` and `ast.Name` for `holdout_evidence` too.
- Status: fixed
- Resolution: commit `44d4d4b04aa4`. Both names are now matched as attribute, name and alias. Run: `2 passed`.

### F-16-06 `--accepted-column` refuses `True` and `False`

- Severity: minor
- Claim: A CSV comparison file with `True`/`False` in the accepted column, the usual spelling in a pandas export, failed with `E_VALIDATION`.
- Evidence: at `21961a6`, `src/subledger/api/evaluation.py:87-93` accepted a JSON boolean or exactly `"true"`/`"false"`.
- Fix: the builder adds a sentence to the runbook, or accepts any case and updates REQ-013-47.
- Status: fixed
- Resolution: commit `44d4d4b04aa4`. `_accepted` lower-cases a text value before the check (`src/subledger/api/evaluation.py:87-94`); a value that is neither a boolean nor that text is still refused before any charge. REQ-013-47 now says "in any letter case". No test covers it: see F-16-07.

### F-16-07 Three behaviours added by the fix commit have no test

- Severity: minor
- Claim: The `E_INTERNAL` catch in `run batch`, the any-case accepted value and the null-date rule are in the code and two of them in the REQ text, but no test would fail if any of them were removed.
- Evidence: `git diff 21961a6..44d4d4b04aa4 --stat` changes no test under `tests/cli/` or `tests/taskspec/`. `tests/cli/test_real_data_loop.py` has no `E_INTERNAL` assertion and writes only lower-case `"false"` and `"maybe"` in the accepted column. `test_req_003_28_split_by_date` has no case with both dates null. REQ-013-46 now names `E_INTERNAL` and REQ-013-47 "any letter case".
- Fix: the builder adds one assertion to each of the three existing AC tests (`test_req_013_46_run_batch`, `test_req_013_47_eval_compare`, `test_req_003_28_split_by_date`). No new test function is needed.
- Status: fixed
- Resolution: commit `b0d2407`, tests only. `test_req_013_46_run_batch` replaces `start_run` with a function that raises `RuntimeError` and asserts `E_INTERNAL` for both items and that the error text is not printed. `test_req_013_47_eval_compare` answers the holdout comparison with `True` and asserts reference coverage 1.0. `test_req_003_28_split_by_date` loads a percent split with both dates null. Each assertion fails without the code it covers. Read, not run by the reviewer; the coordinator reports the three tests pass.

## Severity scale

| Severity | Meaning |
|---|---|
| blocker | Breaks a hard constraint, an outcome or a contract. Do not merge. |
| major | A requirement is unmet or a test is missing or wrong. Fix before merge. |
| minor | Real but small. Fix soon. May merge with a recorded plan. |
| nit | Style or wording. Optional. |

## Sign-off

- Reviewer confirms all findings are closed (no `open`): yes
- Date closed: 2026-12-28
