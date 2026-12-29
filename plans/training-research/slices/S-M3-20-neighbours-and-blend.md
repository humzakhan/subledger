# S-M3-20 Neighbours and blend

- Milestone: M3
- Status: built with the accuracy loop. Review and open findings: [R-30](../../../reviews/R-30-accuracy-loop.md)
- Sensitive: no

One candidate copies the label of the most similar past rows. One block joins two models with a fixed weight.

## Builds

REQ-017-30 to REQ-017-32.

## Owns

- `src/subledger/backends/torch_common/{neighbours,params,backend,worker}.py`, `src/subledger/backends/local_cuda/__init__.py`
- `src/subledger/pipelines/builtin/{train,apply}.py`
- `tests/backends/test_neighbours.py`, `tests/pipelines/test_blend_block.py`
- Expected lists in `tests/cli/**`, `tests/surfaces/**` and `tests/core/**` that a new command, tool or block changes

## Reads

SPEC-017 section 1.5, REQ-009-33.

## Depends

S-M3-19, which owns the same files.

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

- Reuse the embedding code of `embedding_head`.
- Break ties by row ID before the vote, so the order of the train rows cannot matter.
- Do not learn the blend weight. A pipeline file sets it, and the replay compares files.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `uv run --no-sync pytest tests/backends tests/pipelines -n 6 -m "not gpu"` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
