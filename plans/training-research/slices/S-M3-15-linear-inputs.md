# S-M3-15 More inputs for the linear model, and lookup first as blocks

- Milestone: M3
- Status: built with the accuracy loop. Review and open findings: [R-30](../../../reviews/R-30-accuracy-loop.md)
- Sensitive: no

The linear model can use character pieces, accents, the direction and size of the amount, and the weekday. The lookup-first rule becomes a block, so a replay can use today's best setup as its reference.

## Builds

REQ-017-01 to REQ-017-05.

## Owns

- `src/subledger/backends/local_cpu/{featurizer,train,params,predictor,worker}.py`
- `src/subledger/pipelines/builtin/{train,apply}.py`, and `src/subledger/pipelines/{types,executor,chain}.py` only as the notes say
- `src/subledger/api/{pipelines,run}.py`: the trainer callback, and the check of `money_field` and `date_field`
- `tests/backends/test_linear_inputs.py`, `tests/pipelines/test_lookup_first_block.py`
- Expected lists in `tests/cli/**`, `tests/surfaces/**` and `tests/core/**` that a new command, tool or block changes

## Reads

SPEC-017 sections 1.1 and 1.2, SPEC-009 section 1.4, REQ-009-40.

## Depends

S-M3-14, which owns `api/pipelines.py` before it. Not at the same time as S-M3-17, which edits `builtin/train.py`.

## Size

M. Budget: 55 agent minutes.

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

- An apply function gets a `Predictor`. `apply.lookup_first@1` also needs the lookup's stored threshold. Pass the member's decision in one place that both the executor and the chain use.
- Today every job is fetched into `artifacts/<method>` and renamed. `train.payee_lookup@1` would then remove the comparator of the same name. Fetch
  each job into its own step folder.
- `JobSpec` does not carry the input schema, so `api` checks that the two fields exist and have the right type.
- `TrainJob` takes integer params only. `money_field` and `date_field` are text, so widen that type.
- Keep the default path of the featurizer byte for byte. Write REQ-017-01's test first, from an artifact made by the old code.
- Read money with `core.money.Money`. Never turn an amount into a float.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `uv run --no-sync pytest tests/backends tests/pipelines -n 6 -m "not gpu"` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
