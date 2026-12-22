# R-GATE-fable M0 final gate (Fable)

- Review: R-GATE-fable
- Scope: `origin/int/M0-C` at `97805aedcb7fd8c195a1e1e5881299232fb8744e` (main `6d44bdc` plus integration C),
  treated as the whole M0 build. Integration C diff: `git diff 6d44bdc..97805ae` (9 files).
- Reviewer: independent gate reviewer, Claude Fable 5.2 (medium effort). Not an author of any M0 slice.
- Author(s) of the work: M0 builders; integration C and the fixture by the coordinator.
- Date: 2026-12-22
- Verdict: approve with required fixes
- Serves: SPEC-004 (REQ-004-23), SPEC-013 (REQ-013-39), ADR-004, ADR-008, the M0 exit

## Summary

The M0 build holds its hard constraints, and all 116 M0 requirements have an AC line and a test with the right
name. REQ-013-39 is built as specified and leaks no input value. One required fix: the session-log validator
counts a `--help` call as a completed flow step, so it accepts a log in which a command never ran. The recorded
fixture itself is honest and clean. Approved at `97805ae` once F-GF-01 is fixed and confirmed from the diff.

## What was checked

- Integration C diff, line by line: both spec changes, `api/catalog.py`, `api/meta.py`, `api/predict.py`,
  `tools/agent_session/harness.py`, both tests, and the fixture.
- The fixture `tests/e2e/fixtures/agent_session.jsonl` (11 lines): synthetic only, no absolute or home path, no
  `..`, `seq` 1 to 11, IDs consistent (`ds_id` out at 7 and in at 8; `run_id` out at 8 and in at 9, 10, 11;
  `report_id` out at 9), carve has `--provenance synthetic`, exit codes 0, 0, 6, 4 for the flow. It holds no
  exit-2 line.
- The path regexes, with the standard library `re` only (no project code run).
- Money: `core/money.py` uses `StrictInt`; every `float` found in `src/` is a metric, a probability or a model
  weight. The predict validator is strict, so a float is not integer money.
- No `pickle`, `joblib`, `marshal`, `np.save` or `allow_pickle` in `src/` or `tools/`.
- `sklearn` is imported only through `importlib` inside `backends/local_cpu/train.py`.
- No AGPL: `tools/banned_deps.txt`, `tools/licence_scan.py`, and the doctor check are present. `pyproject.toml`
  and `uv.lock` hold no `pymupdf` or `fitz`.
- MCP (`surfaces/mcp_manifest.py`, `mcp_calls.py`): eight tools. `model.promote`, `approval.issue` and
  `ledger.show` are excluded. Unknown arguments are refused before the operation. The report resource is refused
  for a `local_only` task. The server sets `SUBLEDGER_AGENT=1`, so a real carve is refused.
- `holdout_read` has one caller, `scoring/evaluator.py:345`.
- Tracebacks: written only by `ProtectedStore.write_traceback`; surfaces disable logging and return fixed text.
- Import layers in `pyproject.toml`: `subledger.surfaces` is the top layer, and the `cli_surface`,
  `core_is_pure`, `sklearn_only_in_backends` and `testing_is_test_only` contracts are present.
- AC coverage: a read-only script matched every M0 REQ in `docs/spec/` to its AC line and to a test with the
  `test_req_<spec>_<req>_` prefix at the named path. Result: 116 M0 REQs, 0 missing, 0 misnamed, 118 tests, 0
  tests that no AC names.

Not checked:

- No install, test, lint, type check or build was run (shared-host policy). Every "passes" claim is the builders'.
- `lint-imports` was not run, so the layer contracts were read, not proven.
- Transitive licences were not scanned.
- Holdout labels, per-row holdout output and scorer state were not read.
- Slices already approved in R-04 to R-09 were not reviewed again line by line.

## Findings

### F-GF-01 A `--help` call counts as a completed flow step and as a recovery

- Severity: major
- Claim: `validate_log` accepts a log in which a flow command was only asked for help and never ran, so it proves
  less than REQ-004-23 states ("MUST complete project init, carve, run, eval, predict").
- Evidence: `tools/agent_session/harness.py:180-186` pops a flow step for any agent line whose command path
  matches and whose exit code is expected. `subledger eval run --help` exits 0 and has that path. The fixture
  shows it: line 3 (`project init --help`, exit 0) is the line that pops `project init`, not line 4.
  `_recovered` (`harness.py:104-114`) has the same gap: an exit-2 `predict run` followed by
  `predict run --help` is a "recovery", and that help line then pops `predict run`. A log with no successful
  eval or predict validates.
- Fix (builder, `tools/agent_session/harness.py`): treat an agent line with `--help` in `argv` as neither a flow
  step nor a recovery. Add `"--help" not in line.argv` to the pop condition at line 181, and
  `"--help" not in following.argv` in `_recovered`. Coordinator adds one clause to SPEC-004 section 1.7 ("a
  `--help` line is not a flow step"). The fixture still validates: lines 4, 7, 8, 9, 10 and 11 are the real steps.
- Status: open

### F-GF-02 The absolute-path check misses a path after a comma, a space or a URL scheme

- Severity: minor
- Claim: confirmed. `_ABSOLUTE_RE` finds an absolute path only at the start of a string, after `=`, or after a
  quote.
- Evidence: `tools/agent_session/harness.py:73`. Run with `re` alone: `a.csv,/home/u/b.csv`, `file:///home/u/x`,
  `--file=file:///home/u/x`, `x /etc/passwd`, `C:/Users/u`, `@/etc/x` and `\\srv\share` all pass the check. The
  recorder does not save the log from this: `_relative` (`harness.py:219-221`) rewrites the work directory only
  when it is followed by a separator, or stands alone at the start or after `=`, so `a.csv,<work>` is logged as
  typed. The recorded fixture is clean under both the old and the new pattern.
- Fix (builder, one line): widen the lead-in and the drive form, and add the UNC form:
  `(^|[=,:;\s"'@])\s*(/|~|[A-Za-z]:[\\/])|\\\\`. This catches every case above. It also rejects free text that
  holds ` /` (for example a description `C / D`), which is the safe side. Fold it into the F-GF-01 commit; no new
  test is needed beyond the inline invalid log that exists.
- Status: open

### F-GF-03 The retry rule says `E_VALIDATION` but accepts any of 22 exit-2 error codes

- Severity: minor
- Claim: SPEC-004 section 1.7 names "2 (`E_VALIDATION`)", but the log holds exit codes only, and exit 2 is shared
  by 22 codes (`E_USAGE`, `E_PROJECT_EXISTS`, `E_HOLDOUT_LOCKED`, `E_DATASET_NOT_FOUND` and others).
- Evidence: `src/subledger/core/exitcodes.py:28-51`; `harness.py:106`.
- Assessment: the rule is narrow enough for M0 once F-GF-01 is fixed. It allows one retry, on the same command
  path, on the very next agent line, and that line must exit as the flow expects. Two failures in a row are
  still rejected, and the ID, path and synthetic-carve checks still run on the refused line. Every exit-2 code
  is a refusal before work. The recorded fixture does not use the rule; only the inline log does.
- Fix (coordinator spec): reword to "2 (a usage-class refusal, for example `E_VALIDATION`)" in SPEC-004 section
  1.7 and in the `_recovered` docstring. Do not add an `error_code` field to the log in M0.
- Status: open

### F-GF-04 `S-M0-INT-C` is a slice ID with no slice file

- Severity: minor
- Claim: REQ-013-39 is tagged `[M0 · S-M0-INT-C]`, but no such slice exists and the plan does not name it, so
  the ID does not resolve and the integration has no recorded Owns list.
- Evidence: `docs/spec/SPEC-013-surfaces-cli-mcp-local-api.md:329`; `plans/M0-foundation/slices/` holds 01, 03,
  04, 07, 09, 10, 13, 14, 15 only; `grep -rn "INT-C" plans` returns nothing. The ID also breaks the `S-Mx-nn`
  form of AGENTS section 4. `tools/spec_check` does not check slice IDs yet, so it does not catch this.
  Integration C changed `tools/agent_session/**` and `tests/e2e/test_agent_session.py`, which S-M0-14 owns.
- Fix (coordinator): add an integration C entry to `plans/M0-foundation/PLAN.md` closing steps that lists the
  paths it changed, or retag the REQ to a slice that exists.
- Status: open

### F-GF-05 The `schema` argument help omits three served names

- Severity: nit
- Claim: the help lists 14 type names; `schema` serves 17.
- Evidence: `src/subledger/api/catalog.py:243-245` omits `project-info`, `predict-summary` and `report-ref`,
  which `src/subledger/api/meta.py:61-63` serves. Older than integration C, which added `money` to the list.
- Fix (builder): add the three names to the help text.
- Status: open

### F-GF-06 The harness records `python -m subledger`, and the validator then rejects it

- Severity: nit
- Claim: the docstring says `python -m subledger` commands are recorded, but such a line can never validate.
- Evidence: `tools/agent_session/harness.py:17` and the wrapper at `:271-274`; `_agent_problems` (`:120-122`)
  returns "not a command of the commands table" for any line that does not start with `subledger`.
- Fix (builder): log that form with `argv` starting `subledger`, or say in the docstring that it makes the log
  invalid. The prompt already tells the agent to run `subledger`, so M0 is not affected.
- Status: open

## Severity scale

| Severity | Meaning |
|---|---|
| blocker | Breaks a hard constraint, an outcome or a contract. Do not merge. |
| major | A requirement is unmet or a test is missing or wrong. Fix before merge. |
| minor | Real but small. Fix soon. May merge with a recorded plan. |
| nit | Style or wording. Optional. |

## Lesson for the log

A validator that matches a command by its path must also say which flags make the line a no-op (`--help`).
Check a log validator against the recorded log line by line: here the fixture's own line 3 showed the gap.

## Sign-off

- Reviewer confirms all findings are closed (no `open`): no
- Date closed:
