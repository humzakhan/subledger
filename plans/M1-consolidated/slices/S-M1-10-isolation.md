# S-M1-10 T2 isolation

- Milestone: M1
- Status: ready
- Sensitive: yes (isolation, holdout, promotion)

The guard, the WSL and macOS setup and the proof tests.

## Builds

- REQ-001-34
- REQ-001-35
- REQ-001-36
- REQ-001-38
- REQ-001-45
- REQ-001-46
- REQ-001-47

## Owns

- `tools/isolation/**`
- `tests/isolation/**`

## Reads

- plans/M1-consolidated/INPUT.md
- ADR-024
- SPEC-001
- SPEC-007 (REQ-007-43)
- SPEC-013

## Depends

- S-M1-01, S-M1-05, S-M1-09

## Size

M. Budget: 50 agent minutes.

## Team

- Build: Sonnet 5.5
- Review: Claude Fable, one review at a time, never the author
- Gate: the check run on WSL, native Windows and the Mac smoke run (plan "Gate")

## Platform notes

WSL: interop off and automount off. macOS: `sysadminctl` user plus `sudoers.d` rule.

## Notes for the builder

- The setup script prints its plan and changes nothing without `--apply`. The builder never applies it on the owner's machine; the owner does.
- Path confinement is in `core/inputs.py` (S-M1-01). Use it; do not copy it.

## Done when

- [ ] Every REQ above has its AC test, named as in the spec, and it passes.
- [ ] `uv run --no-sync pytest tests/isolation -n auto` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
