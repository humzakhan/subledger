# S-M3-14 Replay past months

- Milestone: M3
- Status: built with the accuracy loop. Review and open findings: [R-30](../../../reviews/R-30-accuracy-loop.md)
- Sensitive: yes (splits, holdout boundary)

Train a pipeline on past months and count its results on the next one. Also give each train row a prediction from a model that never saw its payee.

## Builds

REQ-016-01 to REQ-016-11.

## Owns

- `src/subledger/replay/**`, `tests/replay/**`
- `src/subledger/api/replay.py`, `src/subledger/api/features/replay.py`, `src/subledger/api/{catalog,schemas,models}.py`
- `src/subledger/api/pipelines.py`: only to share the part that runs a checked pipeline on given rows, with no change in behaviour
- `src/subledger/api/{context,evaluation,predict,model}.py`: only the refusal of a replay's run record
- `pyproject.toml`: the `subledger.replay` layer below `planner`, and a forbidden contract like `pipelines_read_no_holdout`
- Expected lists in `tests/cli/**`, `tests/surfaces/**` and `tests/core/**` that a new command, tool or block changes

## Reads

SPEC-016 sections 1.1 to 1.5 and 1.7, ADR-030, SPEC-015 sections 1.1 to 1.4.

## Depends

Step 0 of the build plan. S-M3-01, S-M3-02, S-M3-03 and S-M3-07, which own the same files.

## Size

L. Budget: 80 agent minutes.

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

- `RunSetup` already takes the rows and the trainer from its caller. Give it the rows of one window. Do not write a second executor.
- `run_job` and the `jobs` table need a run. Create one run record with `purpose` `"replay"` and use the job runner as it is.
- Put the refusal in one helper in `api/context.py`. `_RunConfig` in the scorer fills in a default `serving_rung`, so also write a `serving_rung` that
  names no artifact. Then the scorer cannot serve a replay even without the helper. Do not edit `scoring/`.
- The trainer fetches into `artifacts/<method>` and renames. Clear or separate the folders between windows.
- The trainer reads the train and dev files, not its ports. Write those files for each window.
- Plan every window and check the task before the first training.
- Step reuse from S-M3-02 needs equal input hashes, so it helps only when a window repeats. Do not depend on it.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `uv run --no-sync pytest tests/replay tests/pipelines -n 6 -m "not gpu"` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
