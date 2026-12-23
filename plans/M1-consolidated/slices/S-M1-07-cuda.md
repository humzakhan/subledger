# S-M1-07 CUDA backend: embedding head and LoRA

- Milestone: M1
- Status: ready
- Sensitive: yes (privacy, offline weights)

`local-cuda` for Linux and Windows.

## Builds

- REQ-009-32
- REQ-009-33
- REQ-009-34
- REQ-009-35
- REQ-009-36

## Owns

- `src/subledger/backends/local_cuda/**`
- `src/subledger/backends/torch_common/**`
- `tests/backends/test_local_cuda.py`
- `tests/backends/test_torch_common.py`

## Reads

- plans/M1-consolidated/INPUT.md
- SPEC-009
- SPEC-010
- ADR-022

## Depends

- S-M1-03, S-M1-11

## Size

M. Budget: 60 agent minutes.

## Team

- Build: Sonnet 5.5
- Review: Claude Fable, one review at a time, never the author
- Gate: the check run on WSL, native Windows and the Mac smoke run (plan "Gate")

## Platform notes

Windows: `spawn` safe entry points; check `bitsandbytes` 4-bit on Windows and report if it fails.

## Notes for the builder

- CPU tests use a tiny random model; real weights run only under `-m gpu`.
- Smoke on the RTX 3080 Ti (12 GB): `pytest -m gpu`, one at a time; record peak memory.
- Document text is data: it goes in the model input field, never as an instruction.

## Owner overrides

- `docs/spec/SPEC-009-training-backends-and-conformance.md` REQ-009-34 and AC-009-34: coordinator edits 8805f55 (memory cap, `insufficient_vram`, device queueing) and a9e9155 (the bf16 rule for `lora`, and `test_req_009_34_lora_needs_bf16`). These are coordinator spec edits, not builder edits (#31 F-14).

## Done when

- [ ] Every REQ above has its AC test, named as in the spec, and it passes.
- [ ] `uv run --no-sync pytest tests/backends/test_local_cuda.py tests/backends/test_torch_common.py -n auto` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
