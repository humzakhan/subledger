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

## Owner overrides

- 2026-12-23: the slice may also edit `pyproject.toml`, for the packaging entry that ships
  `presets/**` in the wheel, and nothing else in that file.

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

## Done when

- [ ] Every REQ above has its AC test, named as in the spec, and it passes.
- [ ] `uv run --no-sync pytest tests/presets tests/shapes tests/taskspec -n auto` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
