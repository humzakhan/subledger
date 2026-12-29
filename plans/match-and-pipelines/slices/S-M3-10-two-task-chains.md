# S-M3-10 Chains over two tasks

- Milestone: M3
- Status: waits for its dependencies
- Sensitive: yes (privacy, holdout dates)

## Builds

REQ-015-50 to REQ-015-55.

## Owns

- `src/subledger/pipelines/builtin/tasks.py`, `src/subledger/pipelines/{checker,rules,chain,executor,registry,types}.py`
- `src/subledger/core/privacy.py`, `src/subledger/jobs/service.py`
- `src/subledger/api/{pipelines,pipeline_upstream,predict,evaluation,model}.py`, `src/subledger/surfaces/mcp_calls.py`
- `tests/pipelines/test_tasks.py`, `tests/core/test_privacy.py`, `tests/jobs/test_service.py`, `tests/surfaces/**`

## Reads

SPEC-015 section 1.10, SPEC-007 section 1.2b, SPEC-013, ADR-028, `plans/match-and-pipelines/PLAN.md` section 3.8.

## Depends

S-M3-03, S-M3-07, S-M3-13. If S-M3-04 runs at the same time, agree on `registry.py`, `types.py` and `chain.py` at the merge.

## Size

L. Budget: 60 agent minutes.

## Rules for this build

- The owner authorised this build on 2026-12-28. ADR-026 to ADR-028 are proposed; build against them as written.
- You work in your own worktree and branch. Edit only the paths under "Owns". Commit there in small Conventional Commits,
  scope = the slice ID, author = the configured git user, no AI attribution or co-author line. Never push, stash or rebase.
- Synthetic data only. Do not read `F:/projects/finance-models-data`. Do not use drive D: or WSL. No cloud job and no spending.
- Do not weaken a test, a check or the scorer. An unclear requirement goes in the hand-back note.

## Notes for the builder

- `api` reads the upstream cut-off from the frozen split and passes the answer in. `pipelines` may not open the protected store.
- Copy the nested `members/` folder too. The scorer walks members at every depth.
- The frozen spec, not the current `task.yaml`, says what each task's class and split are.
- List every place that reads `privacy_class` before you start. A missed surface prints more than the stricter class allows.
- The first holdout date of a task is a fact about its holdout. Use it for the check and never return it.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `pytest tests/pipelines tests/core tests/jobs tests/surfaces tests/cli -n 6 -m "not gpu"` passes.
- [ ] `ruff check`, `ruff format --check`, `pyright`, `lint-imports` and `spec_check` pass.
