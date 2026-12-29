# S-M3-01 A composed Classify run through the locked scorer

- Milestone: M3
- Status: ready
- Sensitive: yes (artifact binding, holdout boundary)

## Builds

REQ-015-01 to REQ-015-08.

## Owns

- `src/subledger/pipelines/**`, `tests/pipelines/**`
- `src/subledger/api/pipelines.py`, `src/subledger/api/features/pipelines.py`, `src/subledger/api/catalog.py`
- `src/subledger/api/run.py` (move or export shared helpers only, no change in behaviour), `src/subledger/api/models.py`, `src/subledger/api/schemas.py`
- `src/subledger/backends/base.py`, `src/subledger/core/errors.py`, `src/subledger/core/exitcodes.py`
- `src/subledger/surfaces/**` only where a new tool must be registered
- `pyproject.toml` (the `pipelines` layer between `planner` and `jobs`, a forbidden contract, the `chain` predictor entry point)
- `tests/cli/**`, `tests/surfaces/**`, `tests/core/**`: only expected lists that a new command, tool or error code changes

## Reads

SPEC-015, ADR-026, ADR-028, SPEC-009 section 1, `plans/match-and-pipelines/PLAN.md` sections 3.2 to 3.4.

## Depends

S-M3-00 (this document set).

## Size

L. Budget: 60 agent minutes.

## Rules for this build

- The owner authorised this build on 2026-12-28. ADR-026 to ADR-028 are proposed; build against them as written.
- You work in your own worktree and branch. Edit only the paths under "Owns". Commit there in small Conventional Commits,
  scope = the slice ID, author = the configured git user, no AI attribution or co-author line. Never push, stash or rebase.
- Run `uv sync --locked --extra train --extra mcp` once, then `uv run --no-sync`. Install or download nothing else.
- Synthetic data only. Do not read `F:/projects/finance-models-data`. Do not use drive D: or WSL.
- Do not weaken a test, a check or the scorer. An unclear requirement goes in the hand-back note.

## Notes for the builder

- Nothing under `src/subledger/scoring/` may change. If it seems necessary, stop and report: that is Stop A of the plan.
- The scorer needs `artifacts/{majority,keyword_rules,payee_lookup,chain}`, each with `decision.json`, plus `inputs/train.parquet`
  and `dev_metrics.json` (`scoring/evaluator.py`, `api/evaluation.py`).
- Reuse `run_job`, `_job`, `_task_params`, `dev_metrics`, `select_rows` and `materialize`. Pass the job runner and the opened data into
  `pipelines` from `api`. The threshold comes from `backends.threshold.select_threshold` and the task's gate.
- The entry point changes `pyproject.toml`. If the installed metadata does not show it, run
  `uv pip install --no-deps --no-build-isolation --offline -e .` and nothing else. Report it.
- For promotion after tampering, use the `provenance="real"` fixture pattern in `tests/scoring/conftest.py` and `tests/scoring/test_champion_predict.py`.

## Done when

- [ ] Every AC test of SPEC-015 exists under its given name and passes.
- [ ] `git diff --stat -- src/subledger/scoring` is empty.
- [ ] `pytest tests/pipelines tests/cli tests/surfaces tests/core tests/backends tests/scoring -n 6 -m "not gpu"` passes.
- [ ] `ruff check`, `ruff format --check`, `pyright` and `lint-imports` pass for the owned paths.
