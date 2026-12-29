# S-M3-18 Label review

- Milestone: M3
- Status: waits for its dependencies
- Sensitive: yes (shows rows to a person, changes labels)

A person checks a short list of rows that may be wrong, mixed with random rows. The counts say if the list was worth the time.

## Builds

REQ-016-20 to REQ-016-24.

## Owns

- `src/subledger/data/label_review.py`, `tests/data/test_label_review.py`
- `src/subledger/api/label_review.py`, `src/subledger/api/features/label_review.py`, `src/subledger/api/{catalog,schemas}.py`
- Expected lists in `tests/cli/**`, `tests/surfaces/**` and `tests/core/**` that a new command, tool or block changes

## Reads

SPEC-016 sections 1.6 and 1.7, SPEC-006 section 1.7 (`data.correct`).

## Depends

S-M3-14.

## Size

M. Budget: 45 agent minutes.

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

- Do not add `cleanlab`. It is Apache-2.0 today, but older versions were AGPL.
- `subledger.data` cannot import `subledger.replay`. `api` reads the predictions and passes them in.
- Running `data review-apply` twice must not queue a correction twice. `data.correct` appends on every call, so compare with the stored label first.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `uv run --no-sync pytest tests/data tests/replay -n 6 -m "not gpu"` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
