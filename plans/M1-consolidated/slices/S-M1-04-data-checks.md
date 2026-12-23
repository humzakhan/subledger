# S-M1-04 Data profile, later import, corrections and checks

- Milestone: M1
- Status: ready
- Sensitive: yes (holdout exclusion, privacy, money)

Aggregate-only profiling, imports after the lock that reveal no membership, corrections that keep their source row's split, and the three Classify checks.

## Builds

- REQ-005-01
- REQ-005-03
- REQ-005-05
- REQ-005-06
- REQ-005-07
- REQ-005-08
- REQ-005-09
- REQ-005-10
- REQ-005-16
- REQ-005-17
- REQ-005-18
- REQ-005-19
- REQ-005-21
- REQ-005-22
- REQ-006-05
- REQ-006-06
- REQ-006-07
- REQ-006-09
- REQ-006-12
- REQ-006-14
- REQ-006-15
- REQ-006-20
- REQ-006-22
- REQ-006-26
- REQ-006-27
- REQ-006-28

## Owns

- `src/subledger/data/**`
- `src/subledger/checks/**`
- `src/subledger/api/data.py`
- `src/subledger/api/features/data.py`
- `tests/data/**`
- `tests/checks/**`

## Reads

- plans/M1-consolidated/INPUT.md
- SPEC-005
- SPEC-006

## Depends

- S-M1-01

## Size

M. Budget: 55 agent minutes.

## Team

- Build: Sonnet 5.5
- Review: Claude Fable, one review at a time, never the author
- Gate: the check run on WSL, native Windows and the Mac smoke run (plan "Gate")

## Platform notes

No platform code. CSV fixtures must read the same with CRLF input.

## Notes for the builder

- Use `subledger-python`. Never open the protected store; call the `ProtectedStore` methods from S-M1-01.
- REQ-006-15 and REQ-006-26 each need the neighbouring-holdouts test.
- `data correct` takes a `row_id` and decides from the visible rows only (REQ-006-26).
- Route every caller-named path, input and output, through `core.inputs.open_caller_file` or
  `core.inputs.open_caller_output` (REQ-001-37), passing `store=project.protected().root` whenever a project is open.

## Owner overrides

- Coordinator sign-off, for S-M1-01 as owner since that slice is done: a docstring-only edit to `src/subledger/storage/parquet.py` (PR #26, Fable F-02).

## Done when

- [ ] Every REQ above has its AC test, named as in the spec, and it passes.
- [ ] `uv run --no-sync pytest tests/data tests/checks -n auto` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
