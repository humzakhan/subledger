# S-M1-02 Job runner

- Milestone: M1
- Status: ready
- Sensitive: yes (privacy check, event content)

Detached local jobs with progress, cancel and lost-worker recovery.

## Builds

- REQ-008-01
- REQ-008-03
- REQ-008-14
- REQ-008-15
- REQ-008-16
- REQ-008-17
- REQ-008-18
- REQ-008-19
- REQ-008-20
- REQ-008-22
- REQ-008-23
- REQ-008-25
- REQ-008-26
- REQ-008-27
- REQ-008-28
- REQ-008-29
- REQ-008-31
- REQ-008-32
- REQ-008-33

## Owns

- `src/subledger/jobs/**`
- `src/subledger/api/features/jobs.py`
- `tests/jobs/**`

## Reads

- plans/M1-consolidated/INPUT.md
- SPEC-008
- SPEC-009 1.1 to 1.5
- ADR-015

## Depends

- S-M1-01, S-M1-11

## Size

M. Budget: 55 agent minutes.

## Team

- Build: Sonnet 5.5
- Review: Claude Fable, one review at a time, never the author
- Gate: the check run on WSL, native Windows and the Mac smoke run (plan "Gate")

## Platform notes

Windows: `CREATE_NEW_PROCESS_GROUP` plus detached, tree kill, `msvcrt` locking. macOS and Linux: new session and process group. Never `fork`.

## Notes for the builder

- No ledger: quote 0 (REQ-008-31).
- Events hold counts and IDs only, never row text.
- Use `FakeBackend` and the process-control helper `backends/proc.py` from S-M1-11.

## Owner overrides

- The coordinator granted this slice edits to `src/subledger/testing/fake_backend.py` and `tests/backends/test_fake_backend.py`, both owned by S-M1-11. The fake backend now writes a `dev_predictions.parquet` with no rows, so a fake job passes the REQ-008-27 check (PR #22, Fable F-15).

## Done when

- [ ] Every REQ above has its AC test, named as in the spec, and it passes.
- [ ] `uv run --no-sync pytest tests/jobs -n auto` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
