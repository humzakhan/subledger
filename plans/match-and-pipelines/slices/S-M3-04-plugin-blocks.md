# S-M3-04 Plugin blocks and conformance

- Milestone: M3
- Status: waits for its dependencies
- Sensitive: yes (what may reach the scorer)

## Builds

REQ-015-40 to REQ-015-44.

## Owns

- `src/subledger/pipelines/{registry,plugins,conformance,types,chain,discovery,reuse,limits}.py`, `src/subledger/pipelines/builtin/chain.py`
- `src/subledger/api/pipelines.py`, `src/subledger/pipelines/{checker,executor,reports,rules}.py`, `src/subledger/core/errors.py`
- `src/subledger/backends/{base,builtin_predictors,installed,registry}.py` (the guard for plugin predictors)
- `src/subledger/testing/fake_block.py`, and the `chain-unvetted` entry point in `pyproject.toml`
- `tests/pipelines/test_{plugins,conformance,chain,discovery}.py`, `tests/scoring/test_plugin_predictor.py`

## Reads

SPEC-015 sections 1.2, 1.6 and 1.9, SPEC-007 section 1.2b, ADR-028.

## Depends

S-M3-02, S-M3-13.

## Size

M. Budget: 45 agent minutes.

## Rules for this build

- The owner authorised this build on 2026-12-28. ADR-026 to ADR-028 are proposed; build against them as written.
- You work in your own worktree and branch. Edit only the paths under "Owns". Commit there in small Conventional Commits,
  scope = the slice ID, author = the configured git user, no AI attribution or co-author line. Never push, stash or rebase.
- Synthetic data only. Do not read `F:/projects/finance-models-data`. Do not use drive D: or WSL. No cloud job and no spending.
- Do not weaken a test, a check or the scorer. An unclear requirement goes in the hand-back note.

## Notes for the builder

- The scorer does not change. The refusal comes from the predictor name, so keep `chain-unvetted` off the built-in list.
- Test with a real installed package: write a small distribution into a temporary folder on `sys.path` with its `entry_points.txt`.
- `code_hash` of S-M3-02 reads one file. Extend it for plugins only, and leave the keys of built-in blocks as they are.
- `source` comes from where the block was found, never from the descriptor that the plugin wrote.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `pytest tests/pipelines tests/scoring -n 6 -m "not gpu"` passes.
- [ ] `ruff check`, `ruff format --check`, `pyright`, `lint-imports` and `spec_check` pass.
