# S-M1-05 Console promotion, receipt, champion and serving-rung evaluation

- Milestone: M1
- Status: ready
- Sensitive: yes (scorer, holdout, promotion)

The human-only promotion on `/dev/tty` or the Windows console, the evaluation receipt, any rung as candidate, and champion prediction.

## Builds

- REQ-007-17
- REQ-007-19
- REQ-007-20
- REQ-007-21
- REQ-007-23
- REQ-007-24
- REQ-007-35
- REQ-007-39
- REQ-007-41
- REQ-007-42
- REQ-007-43
- REQ-007-44
- REQ-007-45

## Owns

- `src/subledger/scoring/**`
- `src/subledger/api/evaluation.py`
- `src/subledger/api/model.py`
- `src/subledger/api/predict.py`
- `src/subledger/api/features/promotion.py`
- `tests/scoring/**`

## Reads

- plans/M1-consolidated/INPUT.md
- SPEC-007
- ADR-017
- ADR-023

## Depends

- S-M1-01

## Size

M. Budget: 60 agent minutes.

## Team

- Build: Sonnet 5.5
- Review: Claude Fable, one review at a time, never the author
- Gate: the check run on WSL, native Windows and the Mac smoke run (plan "Gate")

## Platform notes

Windows: `CONIN$`/`CONOUT$`; test by injecting the opener. macOS: `/dev/tty`.

## Notes for the builder

- This is the scorer slice: an engineering agent works on synthetic fixtures only and never reads a real protected store.
- The `tty` parameter stays a private test seam. No MCP tool.
- Route every caller-named path, input and output, through `core.inputs.open_caller_file` or
  `core.inputs.open_caller_output` (REQ-001-37), passing `store=project.protected().root` whenever a project is open.
- Call `checks.run_default_checks` for predict outputs; stub it in tests until S-M1-04 merges.

## Done when

- [ ] Every REQ above has its AC test, named as in the spec, and it passes.
- [ ] `uv run --no-sync pytest tests/scoring -n auto` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
