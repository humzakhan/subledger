# S-M3-19 Small encoder

- Milestone: M3
- Status: built with the accuracy loop. Review and open findings: [R-30](../../../reviews/R-30-accuracy-loop.md)
- Sensitive: no

A small encoder is trained as a whole on the owner's labels. It is the candidate with the most support in the papers for short text.

## Builds

REQ-017-20 to REQ-017-23.

## Owns

- `src/subledger/backends/torch_common/{encoder,params,backend,worker}.py`, `src/subledger/backends/local_cuda/__init__.py`
- `src/subledger/registry/models.yaml`, `src/subledger/shapes/classify.py` (the ladder), `src/subledger/pipelines/builtin/train.py`
- `tests/backends/test_encoder.py`, `tests/backends/test_encoder_gpu.py`, `tests/registry/test_encoders.py`, `tests/pipelines/test_encoder_block.py`
- Expected lists in `tests/cli/**`, `tests/surfaces/**` and `tests/core/**` that a new command, tool or block changes

## Reads

SPEC-017 section 1.4, SPEC-010 (verified entries), REQ-004-25.

## Depends

S-M3-15, S-M3-17, and the owner's permission to download (Q-017-2).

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

- Reuse the learning-rate function and the best-epoch code of S-M3-17.
- Record the licence, revision, size and file hashes in the registry before the first job.
- One GPU job at a time on the machine. Synthetic rows only.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `uv run --no-sync pytest tests/backends tests/registry tests/shapes tests/pipelines -n 6 -m "not gpu"` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
