# S-M1-11 Fake backend and conformance suite

- Milestone: M1
- Status: ready
- Sensitive: yes (privacy capability, path confinement)

The fake backend, the conformance suite every backend must pass, and the detached `local-cpu` worker that passes it.

## Builds

- REQ-009-04
- REQ-009-05
- REQ-009-08
- REQ-009-09
- REQ-009-11
- REQ-009-17
- REQ-009-18
- REQ-009-20
- REQ-009-21
- REQ-009-22
- REQ-009-39

## Owns

- `src/subledger/backends/base.py`
- `src/subledger/backends/conformance.py`
- `src/subledger/backends/proc.py`
- `src/subledger/backends/local_cpu/**`
- `src/subledger/testing/fake_backend.py`
- `tests/backends/**`

## Owner overrides

- `src/subledger/api/run.py`: the wait for the job after `submit` (the call, its import and its timeout constant), because `submit` now returns while the job runs. S-M1-09 owns the file; S-M1-02 replaces the wait with the job runner.

## Reads

- plans/M1-consolidated/INPUT.md
- SPEC-009 1.1 to 1.5
- ADR-015

## Depends

- S-M1-01

## Size

S. Budget: 45 agent minutes.

## Team

- Build: Sonnet 5.5
- Review: Claude Fable, one review at a time, never the author
- Gate: the check run on WSL, native Windows and the Mac smoke run (plan "Gate")

## Platform notes

Windows: `CREATE_NEW_PROCESS_GROUP` plus detached, tree kill. macOS and Linux: new session and process group. Never `fork`.

## Notes for the builder

- Put process start and tree kill in `backends/proc.py`; S-M1-02 reuses it.
- The job runner is S-M1-02. Do not build it here.

## Done when

- [ ] Every REQ above has its AC test, named as in the spec, and it passes.
- [ ] `uv run --no-sync pytest tests/backends -n auto` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
