# S-M3-08 Reranker training on CUDA

- Milestone: M3
- Status: ready
- Sensitive: yes (model licence, prompt parity)

## Builds

REQ-009-41 to REQ-009-44, REQ-010-18.

## Owns

- `src/subledger/backends/torch_common/**`, `src/subledger/backends/local_cuda/**`, `src/subledger/backends/pairs.py`
- `src/subledger/registry/**`, `tests/registry/**`
- `tests/backends/test_reranker.py`, `tests/backends/test_reranker_gpu.py`, `tests/backends/test_torch_common.py`, `tests/backends/test_local_cuda.py`

## Reads

SPEC-009 sections 1.1, 1.3 and 1.6, SPEC-010, `plans/match-and-pipelines/research-reranker-training.md`.

## Depends

S-M3-00. The pipeline block that calls this trainer, and the code that builds pairs from cases, belong to S-M3-07.

## Size

L. Budget: 75 agent minutes, without the download.

## Rules for this build

- The owner authorised this build on 2026-12-28. ADR-026 to ADR-028 are proposed; build against them as written.
- You work in your own worktree and branch. Edit only the paths under "Owns". Commit there in small Conventional Commits,
  scope = the slice ID, author = the configured git user, no AI attribution or co-author line. Never push, stash or rebase.
- Synthetic data only. Do not read `F:/projects/finance-models-data`. Do not use drive D: or WSL. No cloud job and no spending.
- Do not weaken a test, a check or the scorer. An unclear requirement goes in the hand-back note.

## Notes for the builder

- Run `uv sync --locked --extra train --extra mcp --extra cuda` once. Download weights only with `subledger model fetch`,
  and only `qwen3-reranker-0.6b` (about 1.2 GB). `UV_CACHE_DIR` and `HF_HOME` are on G:.
- The registry comes first: read the model page and its licence file, and pin the commit. Then write the parity test. Then the trainer.
- Reuse the LoRA loader, adapter saving, length groups and worker. The classify `lora` method must not change its output.
- `memory_mb` follows the rule of the other entries: weights only, computed from the parameter count.
- The GPU is an RTX 3080 Ti with 12 GB, and other programs use some of it. Another agent may use it too: the device lock handles jobs,
  so do not kill other processes. Record peak memory and time of the overfit test.
- `tests/backends/test_reranker.py` runs without torch. Mark GPU tests as the existing ones are marked.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes, the GPU tests on this machine.
- [ ] The existing CUDA `lora` smoke test passes, or its need for another model's weights is reported.
- [ ] `pytest tests/backends tests/registry -n 6 -m "not gpu"` passes.
- [ ] `ruff check`, `ruff format --check`, `pyright`, `lint-imports` and `spec_check` pass.
