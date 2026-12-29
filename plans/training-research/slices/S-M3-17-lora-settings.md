# S-M3-17 LoRA settings

- Milestone: M3
- Status: waits for its dependencies
- Sensitive: no

LoRA keeps its best epoch and can warm up. Without a fair search over settings, a weak LoRA result says little about LoRA.

## Builds

REQ-017-10 to REQ-017-12.

## Owns

- `src/subledger/backends/torch_common/{lora,params,method,worker}.py`, `tests/backends/test_lora_settings.py`
- `src/subledger/pipelines/builtin/train.py`: only the config of `train.lora@1`
- Expected lists in `tests/cli/**`, `tests/surfaces/**` and `tests/core/**` that a new command, tool or block changes

## Reads

SPEC-017 section 1.3, REQ-009-34 to REQ-009-36.

## Depends

S-M3-03, S-M3-08. It can run beside S-M3-14, not beside S-M3-15.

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

- `TrainJob` in `method.py` has no dev rows today. Add them.
- Measure dev with the same scoring code that prediction uses.
- Keep the learning-rate function free of `torch`, so it is tested without a GPU.
- Seeds come from the pipeline and from `replay run --seeds`. Do not add a seed list.
- The Mac trainer stays as it is.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `uv run --no-sync pytest tests/backends -n 6 -m "not gpu"` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
