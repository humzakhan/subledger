# S-M3-03 Background runs, cancel and GPU Classify blocks

- Milestone: M3
- Status: waits for its dependencies
- Sensitive: no

## Builds

REQ-015-30 to REQ-015-34.

## Owns

- `src/subledger/jobs/**`, `src/subledger/pipelines/driver.py`, `src/subledger/pipelines/builtin/train.py`
- `src/subledger/api/pipelines.py`, `src/subledger/api/features/pipelines.py`, `src/subledger/api/schemas.py`, `src/subledger/api/models.py`
- `tests/jobs/**`, `tests/pipelines/test_driver.py`, `tests/pipelines/test_classify_blocks.py`, and expected lists in `tests/cli/**` and `tests/surfaces/**`

## Reads

SPEC-015 sections 1.5 to 1.8, SPEC-008, SPEC-009.

## Depends

S-M3-02. It edits `builtin/train.py` after S-M3-07 has merged.

## Size

L. Budget: 50 agent minutes.

## Rules for this build

- The owner authorised this build on 2026-12-28. ADR-026 to ADR-028 are proposed; build against them as written.
- You work in your own worktree and branch. Edit only the paths under "Owns". Commit there in small Conventional Commits,
  scope = the slice ID, author = the configured git user, no AI attribution or co-author line. Never push, stash or rebase.
- Synthetic data only. Do not read `F:/projects/finance-models-data`. Do not use drive D: or WSL. No cloud job and no spending.
- Do not weaken a test, a check or the scorer. An unclear requirement goes in the hand-back note.

## Notes for the builder

- `pipelines` may not import the scorer. `api` starts the driver and passes in the function that measures the dev rows.
- Poll for a condition in tests. A fixed sleep makes a timing test fail under load.
- The AC-015-33 test uses a fake backend on CPU. A separate `gpu` test runs the real one.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `pytest tests/pipelines tests/jobs tests/cli tests/surfaces -n 6 -m "not gpu"` passes.
- [ ] `ruff check`, `ruff format --check`, `pyright`, `lint-imports` and `spec_check` pass.
