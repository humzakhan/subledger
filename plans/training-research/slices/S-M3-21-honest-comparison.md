# S-M3-21 Honest comparison

- Milestone: M3
- Status: waits for its dependencies
- Sensitive: yes (scorer, gate)

The scorer uses intervals that allow for repeat payees, and a comparison can say that it cannot tell.

## Builds

REQ-007-60 to REQ-007-64.

## Owns

- `src/subledger/scoring/**`, `tests/scoring/**`
- `WARNING_CODES` in `src/subledger/core/errors.py`, for `dev_outcome_optimistic`
- Expected lists in `tests/cli/**`, `tests/surfaces/**` and `tests/core/**` that a new command, tool or block changes

## Reads

SPEC-007 sections 1.2 and 1.7, ADR-031.

## Depends

Step 0 of the build plan (`scoring/compare.py` is on `main` only). S-M3-13, which owns the same files. Merge next to S-M3-16.

## Size

M. Budget: 60 agent minutes.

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

- This changes the scorer hash. After the merge, re-score the champion and the final candidate only.
- Keep the old interval code for reports of earlier versions.
- REQ-007-62 needs 1,000 comparisons of 1,000 resamples. Sum by payee first and keep the test under one minute.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `uv run --no-sync pytest tests/scoring -n 6 -m "not gpu"` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
