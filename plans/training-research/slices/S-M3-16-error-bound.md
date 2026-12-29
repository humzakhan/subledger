# S-M3-16 Error bound in the decision file

- Milestone: M3
- Status: waits for its dependencies
- Sensitive: yes (changes a file the scorer reads)

Each accept threshold gets an honest upper estimate of its error. The threshold itself does not change.

## Builds

REQ-009-50 to REQ-009-52.

## Owns

- `src/subledger/backends/threshold.py`, `tests/backends/test_error_bound.py`, `tests/cli/test_error_bound_output.py`
- The places that build a `Decision`: `src/subledger/pipelines/builtin/fit.py` and any other that `rg 'Decision\('` finds
- `src/subledger/api/{models,run,pipelines}.py`: only the field that returns the bound
- Expected lists in `tests/cli/**`, `tests/surfaces/**` and `tests/core/**` that a new command, tool or block changes

## Reads

SPEC-009 section 1.4 (accept threshold and error bound).

## Depends

S-M3-06 (both stages), S-M3-15.

## Size

S. Budget: 30 agent minutes.

## Team

- Build: Sonnet
- Review: Claude Fable, never the author
- Gate: the coordinator runs the full check after the merge

## Rules for this build

- ADR-026, ADR-030 and ADR-031 must be accepted before this slice starts.
- Work in your own worktree and branch, from the commit the coordinator names. Edit only the paths under "Owns". Small Conventional Commits,
  scope = the slice ID, author = the configured git user, no AI attribution.
- Synthetic data only. No holdout, no real rows, no paid job, no push. No model download without the owner's word.
- An unclear requirement goes in the hand-back note. Do not weaken a test or edit a spec.

## Notes for the builder

- On the pipelines branch the scorer hash covers `threshold.py`. This slice changes the hash. Merge it next to S-M3-21, before the next real evaluation.
- Solve the bound by bisection on the exact binomial sum. Do not add `scipy` as a runtime import.
- Build the three fields inside one helper, so no caller can forget them.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `uv run --no-sync pytest tests/backends tests/cli -n 6 -m "not gpu"` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
