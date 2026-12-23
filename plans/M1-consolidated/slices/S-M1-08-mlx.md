# S-M1-08 MLX backend: LoRA with mlx-lm, embeddings on MPS

- Milestone: M1
- Status: ready
- Sensitive: yes (privacy, offline weights)

`local-mlx` for Apple silicon, reusing the embedding head of `torch_common`.

## Builds

- REQ-009-25
- REQ-009-37
- REQ-009-38

## Owns

- `src/subledger/backends/local_mlx/**`
- `tests/backends/test_local_mlx.py`

## Reads

- plans/M1-consolidated/INPUT.md
- SPEC-009
- ADR-021

## Depends

- S-M1-02, S-M1-03, S-M1-07

## Size

S. Budget: 45 agent minutes.

## Team

- Build: Sonnet 5.5
- Review: Claude Fable, one review at a time, never the author
- Gate: the check run on WSL, native Windows and the Mac smoke run (plan "Gate")

## Platform notes

macOS only; tests skip elsewhere with a reason, and import must not fail on Windows or Linux.

## Notes for the builder

- Never import `mlx_embeddings` (GPL-3.0).
- Real runs are `-m gpu` on the Mac mini.

## Done when

- [ ] Every REQ above has its AC test, named as in the spec, and it passes.
- [ ] `uv run --no-sync pytest tests/backends/test_local_mlx.py -n auto` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
