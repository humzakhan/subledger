# S-M1-06 Four Classify recipes, generators and preset list

- Milestone: M1
- Status: ready
- Sensitive: no

The recipe packages, their synthetic generators, the Classify ladder for this M1 and `preset list`.

## Builds

- REQ-003-23
- REQ-003-24
- REQ-004-25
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

- S-M1-01, S-M1-03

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

## Done when

- [ ] Every REQ above has its AC test, named as in the spec, and it passes.
- [ ] `uv run --no-sync pytest tests/presets tests/shapes tests/taskspec -n auto` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
