# S-M1-10 T2 isolation, end-to-end flow and GPU smoke runs

- Milestone: M1
- Status: ready
- Sensitive: yes (isolation, holdout, promotion)

The guard, the WSL and macOS setup, the proof tests, path confinement, the four-recipe end-to-end test and the real smoke runs.

## Builds

- REQ-001-34
- REQ-001-35
- REQ-001-36
- REQ-001-37
- REQ-001-38
- REQ-013-44

## Owns

- `tools/isolation/**`
- `src/subledger/core/inputs.py`
- `tests/isolation/**`
- `tests/e2e/**`
- `tools/agent_session/**`

## Reads

- plans/M1-consolidated/INPUT.md
- ADR-024
- SPEC-001
- SPEC-013

## Depends

- S-M1-01, S-M1-02, S-M1-03, S-M1-04, S-M1-05, S-M1-06, S-M1-07, S-M1-08, S-M1-09

## Size

M. Budget: 60 agent minutes.

## Team

- Build: Sonnet 5.5
- Review: Claude Fable, one review at a time, never the author
- Gate: the check run on WSL, native Windows and the Mac smoke run (plan "Gate")

## Platform notes

WSL: interop off and automount off. macOS: `sysadminctl` user plus `sudoers.d` rule.

## Notes for the builder

- The setup script prints its plan and changes nothing without `--apply`. The builder never applies it on the owner's machine; the owner does.
- Smoke: the four-recipe flow on the RTX 3080 Ti and on the Mac mini, results labelled smoke. Cut order if time is short: extra recipes, then the Mac agent session; the Mac smoke run stays.

## Done when

- [ ] Every REQ above has its AC test, named as in the spec, and it passes.
- [ ] `uv run --no-sync pytest tests/isolation tests/e2e -n auto` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
