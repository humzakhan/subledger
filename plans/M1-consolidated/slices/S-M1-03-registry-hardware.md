# S-M1-03 Model registry, hardware profile and model fetch

- Milestone: M1
- Status: ready
- Sensitive: no

Verified models, hardware detection on all three platforms and the only download path for weights.

## Builds

- REQ-010-01
- REQ-010-02
- REQ-010-03
- REQ-010-04
- REQ-010-05
- REQ-010-06
- REQ-010-07
- REQ-010-09
- REQ-010-10
- REQ-010-11
- REQ-010-12
- REQ-010-13
- REQ-010-14
- REQ-010-15
- REQ-010-16

## Owns

- `src/subledger/registry/**`
- `src/subledger/hardware/**`
- `src/subledger/api/features/hardware.py`
- `tests/registry/**`
- `tests/hardware/**`

## Reads

- plans/M1-consolidated/INPUT.md
- SPEC-010
- ADR-010
- ADR-021

## Depends

- S-M1-01

## Size

S. Budget: 45 agent minutes.

## Team

- Build: Sonnet 5.5
- Review: Claude Fable, one review at a time, never the author
- Gate: the check run on WSL, native Windows and the Mac smoke run (plan "Gate")

## Platform notes

Windows: RAM via `ctypes` `GlobalMemoryStatusEx`. macOS: unified memory. WSL: `nvidia-smi` is under `/usr/lib/wsl/lib`.

## Notes for the builder

- Verify each model's licence, revision, size and parameter count at the source on the day. Do not guess a value; a model that fails stays unverified.
- Tests stub the network; no test downloads weights.

## Owner overrides

- Coordinator sign-off, for S-M1-01 as owner since that slice is done: the follow-up fixes to `tools/licence_scan.py`, `tools/licence_allowlist.txt` and `tests/repo/test_licence.py` (PR #27, Fable F-02; PR #29, Fable F-03).

## Done when

- [ ] Every REQ above has its AC test, named as in the spec, and it passes.
- [ ] `uv run --no-sync pytest tests/registry tests/hardware -n auto` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
