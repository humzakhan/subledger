# S-M3-02 Discovery, repairable errors, plan and reuse

- Milestone: M3
- Status: reviewed, fixes in progress
- Sensitive: no

## Builds

REQ-015-09 to REQ-015-15.

## Owns

- `src/subledger/pipelines/**` except `builtin/pairs.py`, `builtin/score.py`, `builtin/assign.py`, `builtin/train.py` and `builtin/fit.py`
- `src/subledger/api/pipelines.py`, `src/subledger/api/features/pipelines.py`, `src/subledger/api/catalog.py`, `src/subledger/api/schemas.py`
- `src/subledger/core/errors.py`, `src/subledger/core/exitcodes.py`
- `tests/pipelines/test_{checker,discovery,reuse,executor}.py`, and expected lists in `tests/cli/**`, `tests/surfaces/**`, `tests/core/**`
- `tools/isolation/guard.py` and its test, only to allow the read-only commands `block list`, `block show` and `pipeline show`, and
  the `--plan-hash` flag. The review checked this change and approved it.

## Reads

SPEC-015 sections 1.1 to 1.6, ADR-026, `plans/match-and-pipelines/PLAN.md` sections 3.3 and 3.5.

## Depends

S-M3-01.

## Size

L. Budget: 60 agent minutes.

## Rules for this build

- The owner authorised this build on 2026-12-28. ADR-026 to ADR-028 are proposed; build against them as written.
- You work in your own worktree and branch. Edit only the paths under "Owns". Commit there in small Conventional Commits,
  scope = the slice ID, author = the configured git user, no AI attribution or co-author line. Never push, stash or rebase.
- Synthetic data only. Do not read `F:/projects/finance-models-data`. Do not use drive D: or WSL. No cloud job and no spending.
- Do not weaken a test, a check or the scorer. An unclear requirement goes in the hand-back note.

## Notes for the builder

- S-M3-07 works at the same time and adds blocks. Keep the way a block is registered unless you must change it, and say so if you do.
- S-M3-07 also moves what depends on the shape out of `api/pipelines.py`. Do not restructure `run` there beyond what reuse needs.
- Wrong reuse gives a wrong result with no error. Test the step key one field at a time.
- V6 needs the row IDs that each model was fitted on, carried forward through every step.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `pytest tests/pipelines tests/cli tests/surfaces tests/core -n 6 -m "not gpu"` passes.
- [ ] `ruff check`, `ruff format --check`, `pyright`, `lint-imports` and `spec_check` pass.
