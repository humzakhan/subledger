# R-INT-A Subledger integration part A

- Review: R-INT-A (the ID and the `F-IA-nn` finding IDs were set by the coordinator's brief)
- Scope: `git diff 247e9d8..9dfc5f5` on `origin/slice/S-M0-INT-A`, five commits, 16 files
- Reviewer: slice reviewer, Claude Fable 5.2 (owner-explicit override). Not the author.
- Author(s) of the work: the S-M0-INT-A builder
- Date: 2026-12-22
- Verdict: approve with required fixes
- Serves: SPEC-001, SPEC-002, SPEC-013, Q-013-5

## Summary

Approved at `9dfc5f5502dc52262c59aaa9e38209fe3c7d3e6e`. No blocker and no major finding.

The five items do what the brief says. The traceback file is 0600, sits under the protected
store root and holds no holdout row text from the evaluator. Five minor findings and one nit
are recorded below; none blocks the merge.

One point needs a coordinator ruling (F-IA-01): the traceback file does hold exception text,
which for a `local_only` task can be a row value. SPEC-002 section 1.3 allows this inside the
protected store. The review brief asked for the opposite.

## What was checked

- All 16 changed files, read in full at `9dfc5f5`.
- SPEC-002 sections 1.3 and 1.4, SPEC-001 section 1.4 and 1.6, SPEC-013 section 1.5,
  REQ-001-15, 001-20, 001-21, 001-28, 002-08, 013-14, 013-35.
- The holdout path: `scoring/evaluator.py:345-353`, `api/registry.py:62-74` and `:109-145`.
- The store path: `storage/protected.py:329-337`, `storage/fsperm.py:17-23`, `core/fsio.py`.
- Every reference to the old test path `tests/cli/test_registry.py`: none is left.

Not checked:

- Nothing was run. This host forbids installs, tests and builds. The evidence is the builder's
  Linux Boat full check (9 jobs passed on `9dfc5f5` merged with main `0af54e3`), taken as given.
- Nothing was run on Windows by anyone. Item 5 is unproven there.
- No slice file exists for S-M0-INT-A, so "owned paths" was judged against the brief's five items.
  Every changed file belongs to one of them.
- Holdout labels, scorer state and protected store contents were not read.

## The three declared limits

| Limit | Judgement |
|---|---|
| No traceback when no project can be opened | Acceptable. There is no safe place for it, and stderr is forbidden (REQ-013-35). The spec should say so (F-IA-03). |
| The whole REQ-001-15 and REQ-001-21 tests skip on Windows | Not acceptable as written, but minor. Only one assert in each test is about mode bits (F-IA-04). Linux is unaffected. |
| Nothing was run on Windows | Acceptable for M0. The planning brief puts Windows in M5 (`plans/planning-brief.md:263`). Do not claim Windows support from this diff. |

## Focus points

| Point | Result |
|---|---|
| Holdout row text and `from None` (F-09-13) | Holds. `evaluator.py:347-353` still turns every error after the read into a `SubledgerError` with `from None`. `registry.py:70-74` records only non-`SubledgerError` exceptions, so that error never reaches `_log_traceback`. `traceback.format_exception` honours `__suppress_context__`, and prints no local variables. |
| Traceback file holds no `local_only` row value | Does not hold, by design. See F-IA-01. |
| Mode 0600 and path under the protected home | Holds. `protected.py:334-337`: fixed `logs/` under `self.root`, a random `err_<16 hex>` name with no caller input, `private_mkdir` (0700), `atomic_write_bytes(..., mode=0o600)`. No path is returned (REQ-001-28). The directory mode has no test (F-IA-02). |
| win32 skips do not weaken Linux | Holds. Every guard is `sys.platform != "win32"` or a `skipif` on `win32`; Linux runs the same code and asserts as before. |
| Every changed REQ has a correctly named test | Holds for REQ-002-08 and REQ-013-14. The traceback file has no REQ of its own (F-IA-02). |

## Findings

### F-IA-01 The traceback file holds exception text, which can be a `local_only` row value

- Severity: minor
- Owner: coordinator
- Claim: the review brief says the traceback file must not contain `local_only` row values, but
  the code writes the full exception message and the test requires it to be there.
- Evidence: `src/subledger/api/registry.py:122` writes `traceback.format_exception(error)`
  unfiltered. `tests/cli/test_redaction.py:96` asserts `_ERROR in text`, the sentinel planted as
  exception text. `protected.py:332` says "A traceback can hold row text, so this is the only
  place it is written". SPEC-002 line 73 says the traceback is written under protected `logs/`.
  A pydantic or DuckDB error message commonly quotes the input value. The file has the same
  0600 protection as `outputs/` and `holdout/`, and no method returns its path.
- Fix: coordinator rules which one is the contract. If the spec stands, no code change; add one
  line to SPEC-001 section 1.4 that `logs/` can hold row text and is never a hand-back file. If
  the brief stands, write the exception class name and frames only, and change the test.
- Status: open

### F-IA-02 The `logs/` directory mode has no test, and the file has no REQ

- Severity: minor
- Owner: builder (test), coordinator (REQ wording)
- Claim: nothing asserts that `logs/` is 0700, and REQ-001-20's test never calls `write_traceback`.
- Evidence: `tests/storage/test_protected.py:60-86` walks the store after calling every other
  writer, but not `write_traceback`. `tests/cli/test_redaction.py:97-98` checks the file mode
  only. Replacing `private_mkdir` with `mkdir` at `protected.py:335` would pass every test.
  The SPEC-001 edit adds a layout line and a method with no REQ or AC.
- Fix: add `store.write_traceback("x")` to `test_req_001_20_modes_0600_0700` and assert a
  `logs/` entry is in `modes`. REQ-001-20 then covers the file and the directory.
- Status: open

### F-IA-03 Three `E_INTERNAL` paths write no traceback, and the spec names none of them

- Severity: minor
- Owner: coordinator
- Claim: SPEC-002 line 73 says the traceback is written, without conditions, but three paths
  skip it. The builder declared one.
- Evidence: (a) no project can be opened: `registry.py:120-122` suppresses the error (declared).
  (b) an exception in the CLI layer outside `invoke`: `src/subledger/cli/main.py:114-116`
  builds `E_INTERNAL` and writes nothing. (c) an exception in `run_operation` outside the
  handler wrapper, for example in `_succeed`: `core/operation.py:150,156-157` returns
  `E_INTERNAL` while `_UNEXPECTED` is unset, so `registry.py:141` skips the log.
- Fix: add "best effort: only when the failing handler's project can be opened" to SPEC-002
  section 1.3 and SPEC-001 line 358. Covering (b) and (c) in code is optional for M0.
- Status: open

### F-IA-04 Two whole tests skip on Windows for one mode assert each

- Severity: minor
- Owner: builder
- Claim: the new `skipif` marks drop Windows coverage of layout, `project.toml` key rejection,
  write-once config and idempotency rules, none of which depend on mode bits.
- Evidence: `tests/storage/test_project.py:21` skips all of `test_req_001_15_init_creates_layout`
  for the one assert at line 35. `tests/storage/test_runs.py:14` skips all of
  `test_req_001_21_...` for the one assert `st_mode & 0o777 == 0o444`. The same diff already
  uses the narrow form at `tests/cli/test_redaction.py:97`. The skip in
  `tests/storage/test_protected.py:60` is right: that test is only about modes.
- Fix: remove the two markers and guard the single mode assert with
  `if sys.platform != "win32":`. No effect on Linux.
- Status: open

### F-IA-05 The best-effort log can still raise out of `invoke`

- Severity: minor
- Owner: builder
- Claim: `_log_traceback` suppresses three exception types only, so any other error replaces
  the envelope with an uncaught exception, and `on_unexpected` is never called.
- Evidence: `registry.py:120` is `contextlib.suppress(SubledgerError, OSError, ValueError)`.
  `registry.py:141-144` calls it before `on_unexpected` and before `return envelope`. I found
  no concrete trigger by reading: `Project.open` wraps SQLite errors as `SubledgerError`. The
  risk is a future change in `Project.open` or `read_binding`, not a present defect.
- Fix: suppress `Exception` (with the `BLE001` reason "logging must never replace the
  envelope"), or call `on_unexpected` first.
- Status: open

### F-IA-06 Traceback files are never removed and cannot be matched to a failure

- Severity: nit
- Owner: coordinator
- Claim: `logs/` grows by one file per `E_INTERNAL` with no cap, and the random file name
  appears in no output, so a person cannot tell which file belongs to which failed call.
- Evidence: `protected.py:337` uses `random_id('err')`; nothing reads or deletes `logs/`.
- Fix: record as an M1 open question (retention, and whether stderr may print the log ID, which
  is not row content).
- Status: open

## Items with no finding

- Item 1 (`OpFailure.warnings`): matches SPEC-002 lines 139-141. `test_req_002_08` fails if
  `operation.py:155` drops the argument. The registry workaround is fully removed.
- Item 2 (REQ-013-14): the step 2 case fails if `api/run.py:81-82` is deleted. The
  `failed.json` case proves a marker in a new run directory holding the code and nothing else.
- Item 4 (rename): three AC lines updated; no stale reference remains.
- Item 5 (`conftest.py`): the pip-vendored platformdirs on this host reads
  `WIN_PD_OVERRIDE_LOCAL_APPDATA`. Not checked against the locked 4.16.0, and not run.

## Lesson for the lessons log

When a spec sends sensitive text to a "safe" place, the review brief and the spec must say the
same thing about what that place may hold. Here they did not, and only the test showed which
one the code follows.

## Sign-off

- Reviewer confirms all findings are closed (no `open`): no (six open: five minor, one nit; none blocks the merge)
- Date closed:
