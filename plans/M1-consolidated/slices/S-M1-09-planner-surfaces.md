# S-M1-09 Planner, intake, run-start rungs, CLI and MCP tables

- Milestone: M1
- Status: ready
- Sensitive: yes (MCP exclusions, planner must not read holdout)

The planner, `task new`, `task plan`, `eval report`, rung selection and the M1 command and tool tables.

## Builds

- REQ-011-01
- REQ-011-02
- REQ-011-03
- REQ-011-04
- REQ-011-05
- REQ-011-15
- REQ-011-16
- REQ-013-12
- REQ-013-13
- REQ-013-17
- REQ-013-18
- REQ-013-22
- REQ-013-23
- REQ-013-24
- REQ-013-40
- REQ-013-41
- REQ-013-42
- REQ-013-43

## Owns

- `src/subledger/planner/**`
- `src/subledger/api/run.py`
- `src/subledger/api/features/planning.py`
- `src/subledger/cli/**`
- `src/subledger/surfaces/**`
- `tests/planner/**`
- `tests/cli/**`
- `tests/surfaces/**`
- `src/subledger/api/models.py`
- `src/subledger/api/schemas.py`
- `src/subledger/api/evaluation.py`
- `src/subledger/api/features/jobs.py`
- `pyproject.toml` (import-linter contracts only)

## Reads

- plans/M1-consolidated/INPUT.md
- SPEC-011
- SPEC-013 1.9, 1.11

## Depends

- S-M1-02, S-M1-03, S-M1-04, S-M1-05, S-M1-06

## Size

M. Budget: 60 agent minutes.

## Team

- Build: Sonnet 5.5
- Review: Claude Fable, one review at a time, never the author
- Gate: the check run on WSL, native Windows and the Mac smoke run (plan "Gate")

## Platform notes

`task_plan` runs on all platforms; the MCP server must start on native Windows.

## Notes for the builder

- `planner` imports nothing from `scoring` and reads no `report.json`; add that import-linter contract.
- A file outside "Owns" is not edited. Stop and report it.
- Route every caller-named path, input and output, through `core.inputs.open_caller_file` or
  `core.inputs.open_caller_output` (REQ-001-37), passing `store=project.protected().root` whenever a project is open.

## Owner overrides

- `tests/e2e/test_gate_flow.py` (outside Owns), coordinator-approved after Fable R-#32: the jobspec sentinel scan exempts only `params.labels_json` in `.subledger/jobs/<job_id>/jobspec.json`, and only when it equals exactly the task's declared labels.

## Done when

- [ ] Every REQ above has its AC test, named as in the spec, and it passes.
- [ ] `uv run --no-sync pytest tests/planner tests/cli tests/surfaces -n auto` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
