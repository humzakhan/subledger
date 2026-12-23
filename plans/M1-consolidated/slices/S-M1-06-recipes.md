# S-M1-06 Four Classify recipes, generators and preset list

- Milestone: M1
- Status: ready
- Sensitive: no

The recipe packages, their synthetic generators, the Classify ladder for this M1 and `preset list`.

## Builds

- REQ-003-21
- REQ-003-23
- REQ-003-24
- REQ-004-25
- REQ-005-23
- REQ-014-01
- REQ-014-04
- REQ-014-15
- REQ-014-16
- REQ-014-17
- REQ-014-18

## Owns

- `presets/**`
- `src/subledger/presets/**`
- `src/subledger/shapes/**`
- `src/subledger/taskspec/**`
- `src/subledger/api/features/presets.py`
- `tools/synth_classify/**`
- `tests/presets/**`
- `tests/shapes/**`
- `tests/taskspec/**`

## Reads

- plans/M1-consolidated/INPUT.md
- SPEC-004
- SPEC-014
- SPEC-003 1.6

## Depends

- S-M1-01, S-M1-03, S-M1-04

## Size

M. Budget: 60 agent minutes.

## Team

- Build: Sonnet 5.5
- Review: Claude Fable, one review at a time, never the author
- Gate: the check run on WSL, native Windows and the Mac smoke run (plan "Gate")

## Platform notes

Paths in `preset.yaml` are POSIX. Files are LF.

## Notes for the builder

- Recipes use `tools/synth_classify` with one profile per recipe. Synthetic data only.
- The sales-tax code list is example data, not tax advice; say so in the recipe.
- A custom task has no recipe: its `metric_tolerance_bp` is 100 (REQ-014-18).
- Route every caller-named path, input and output, through `core.inputs.open_caller_file` or
  `core.inputs.open_caller_output` (REQ-001-37), passing `store=project.protected().root` whenever a project is open.

## Owner overrides

- The coordinator granted this slice an edit to `pyproject.toml`: a `[tool.hatch.build.targets.wheel.force-include]` entry that ships `presets/` in the wheel as `subledger/presets/packages`, so `preset list` works from an installed wheel (REQ-014-17; PR #25, Fable F-01).
- Coordinator approved, as shared-expectation entries or needed wiring (PR #25, Fable F-12): registering `preset list` in `src/subledger/api/schemas.py` and `src/subledger/api/run.py`, rows in `tests/cli/test_command_registry.py`, `tests/cli/test_holdout_isolation.py`, `tests/surfaces/test_mcp_manifest.py` and `tests/surfaces/test_mcp_server.py`, and the longer ladder assertion in `tests/registry/test_registry.py`.

## Done when

- [ ] Every REQ above has its AC test, named as in the spec, and it passes.
- [ ] `uv run --no-sync pytest tests/presets tests/shapes tests/taskspec -n auto` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
