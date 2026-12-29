# S-M3-13 Scorer hooks for chains

- Milestone: M3
- Status: reviewed, fixes in progress
- Sensitive: yes (scorer, holdout, promotion)

## Builds

REQ-007-52 to REQ-007-55.

## Owns

- `src/subledger/scoring/**`, `tests/scoring/**`
- The `upstream` field of `ArtifactMember` in `src/subledger/backends/base.py`
- One shared list of built-in predictors, moved from `src/subledger/pipelines/chain.py` to `src/subledger/backends/builtin_predictors.py`, with its use in `backends/registry.py`
- `src/subledger/data/{holdout,split}.py` and `tests/data/**`, only to store `first_record` at the carve

## Reads

SPEC-007 sections 1.2a and 1.2b, ADR-028, `plans/match-and-pipelines/PLAN.md` sections 3.4 and 3.8.

## Depends

S-M3-01, S-M3-06 (both stages).

## Size

M. Budget: 45 agent minutes.

## Rules for this build

- The owner authorised this build on 2026-12-28. ADR-026 to ADR-028 are proposed; build against them as written.
- You work in your own worktree and branch. Edit only the paths under "Owns". Commit there in small Conventional Commits,
  scope = the slice ID, author = the configured git user, no AI attribution or co-author line. Never push, stash or rebase.
- Synthetic data only. Do not read `F:/projects/finance-models-data`. Do not use drive D: or WSL. No cloud job and no spending.
- Do not weaken a test, a check or the scorer. An unclear requirement goes in the hand-back note.

## Notes for the builder

- No block sets `upstream` yet. S-M3-10 does. Use fixture chains here.
- The holdout is read in `evaluator.py` only. The date check uses the smallest record date and returns nothing else.
- For Match, use the date of the earliest record in a case, not the case date, which is the latest.
- Find where an upstream run keeps its row dates before you design the check. If it does not keep them, stop and report it.
- Every refusal test asserts that the quota is unchanged.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `pytest tests/scoring tests/pipelines tests/backends -n 6 -m "not gpu"` passes.
- [ ] `ruff check`, `ruff format --check`, `pyright`, `lint-imports` and `spec_check` pass.
