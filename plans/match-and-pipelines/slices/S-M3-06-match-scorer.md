# S-M3-06 Match scorer

- Milestone: M3
- Status: ready (stage A); stage B waits for S-M3-01 and S-M3-05
- Sensitive: yes (scorer, holdout)

## Builds

REQ-007-49 to REQ-007-51, REQ-007-56 and REQ-007-57.

## Owns

- `src/subledger/scoring/**`, `tests/scoring/**`
- `src/subledger/backends/links.py`, `tests/backends/test_links.py`
- Stage B only: `WARNING_CODES` in `src/subledger/core/errors.py`, for `rule_is_candidate`

## Reads

SPEC-007 sections 1.1 to 1.5, ADR-027, SPEC-004 section 1.4a, SPEC-009 REQ-009-31.

## Depends

Stage A: S-M3-00. Stage B: S-M3-01 (`output_kind`) and S-M3-05 (`match_units`, the case row).

## Size

L. Budget: 60 agent minutes.

## Rules for this build

- The owner authorised this build on 2026-12-28. ADR-026 to ADR-028 are proposed; build against them as written.
- You work in your own worktree and branch. Edit only the paths under "Owns". Commit there in small Conventional Commits,
  scope = the slice ID, author = the configured git user, no AI attribution or co-author line. Never push, stash or rebase.
- Synthetic data only. Do not read `F:/projects/finance-models-data`. Do not use drive D: or WSL. No cloud job and no spending.
- Do not weaken a test, a check or the scorer. An unclear requirement goes in the hand-back note.

## Notes for the builder

- **Stage A** needs no other slice: `backends/links.py`, `scoring/match_metrics.py` as pure functions that take the units as an
  argument, the version 4 report models, the version 3 reader, `n_prior_evaluations`, and the Classify regression test.
- **Stage B** joins them in `evaluator.py`: a Match path beside the Classify path, chosen by the task's shape, with the
  comparators of that shape. The coordinator tells you when to merge the plan branch and start it.
- Stage B also widens `scorer_hash` (REQ-007-29) and adds `match_dev_metrics`. S-M3-07 writes the `no_link` and `exact_rule`
  artifacts; until then the tests of stage B use small fixture artifacts.
- Only `scoring/evaluator.py` reads the holdout. Keep the order of its steps: checks, charge, read, score, files.
- Capture Classify report numbers before you change anything, so the regression test compares against real version 3 output.
- `scorer_hash` changes. A run scored earlier needs a new evaluation before promotion; that is expected.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `pytest tests/scoring tests/backends/test_links.py tests/pipelines tests/cli tests/surfaces -n 6 -m "not gpu"` passes.
- [ ] `ruff check`, `ruff format --check`, `pyright`, `lint-imports` and `spec_check` pass.
