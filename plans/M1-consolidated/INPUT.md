# M1 consolidated: owner decisions and scope (input for the M1 plan)

Written by the coordinator on 2026-12-23 from the owner-approved plan
(Claude Doc "Subledger: consolidated build plan after M0"). This file is the
input; `PLAN.md` and `slices/` in this folder are derived from it.

## Goal

The owner drops in already-categorised transactions. An outside coding agent
(Claude Code) works through the CLI and MCP. It first asks what the owner is
training for (a default recipe or a custom one), plans, trains small models
(rules, TF-IDF, embedding plus head, small Qwen LoRA, all at most 9B params)
on a local GPU, and scores them on a sealed holdout. The owner promotes the
best model at the terminal and batch-predicts with it.

## Owner decisions (2026-12-23)

1. M1 is replaced by the consolidated M1 (this folder). It is built in one
   overnight run, into `int/M1-A`. The owner merges into `main`. The desktop
   app (M4) and release packaging (M7) are out. These decisions pre-approve
   the spec changes listed below.
2. Checks run in WSL Ubuntu on a fresh ext4 clone (`uv sync --frozen
   --all-extras && uv run --no-sync python -m tools.check`), plus a native
   Windows run and a small Mac smoke run.
3. NVIDIA's proprietary CUDA wheels are allowed only for the optional `cuda`
   extra, as an explicit licence-allowlist exception (new ADR). The core and
   other extras stay Apache-2-compatible. `mlx-embeddings` (GPL-3.0) is not
   used.
4. Reviews: Claude Fable reviews (one at a time). Authors never review their
   own work.
5. The owner's transactions are already categorised. The labelling loop is
   lower priority (Tier B).
6. Training must work on **Windows (NVIDIA, CUDA)** and **macOS (Apple
   silicon, MLX)** in this build. Linux CUDA comes for free.
7. Default recipes in this build are the four Classify recipes:
   transaction categorisation (exists), sales tax code, business or personal,
   and capitalise or expense. Each comes with synthetic data generators. The
   other ten recipes (Extract, Match, Detect, Transform, Explain) come later.
8. Custom recipes are built on the six existing shapes. A new shape needs its
   own ADR and is out of scope.
9. Cloud backends (Together, Tinker, RunPod, Fal) are out of this build.
10. Qwen3.5-9B is dropped. It has 9.65B params, which is over the 9B cap
    (ADR-010).

## Recipe intake (the agent's flow)

1. `subledger preset list` (MCP `preset_list`) shows the recipes this machine
   can train.
2. The agent asks what the owner is training for. The owner picks a recipe or
   describes a custom one.
3. Model family is auto (the planner climbs the ladder and stops at the
   cheapest rung that passes the gate) or pinned (classic, embedding+head,
   encoder fine-tune, reranker, Qwen LoRA).
4. `subledger data profile` reports rows, fields, label coverage and class
   balance.
5. The agent drafts `task.yaml` from the recipe template. The owner approves
   it before the holdout is split and locked.
6. Train, score, promote (promotion is human-only, at the console).

## Scope of the build

- **Job runner.** Detached background jobs with progress, cancel and
  dead-worker recovery. Spawn, not fork, so it works on Windows.
- **Backend plug-ins.** A fake backend and a conformance suite.
- **Model registry and hardware detection.** Windows (nvidia-smi, RAM via the
  Win32 API), macOS arm64 (MLX, unified memory) and Linux. SPEC-010 currently
  defers Windows to M5; this build brings it forward.
- **Checks library.** Schema, label and money checks.
- **Promotion at the console.** Receipt and champion model. Human-only and
  never exposed over MCP. On Windows there is no `/dev/tty`: use the console
  (`CONIN$`/`CONOUT$`) with the same guarantees.
- **Data import and profile.** Later imports never leak into the holdout.
- **T2 isolation on Windows and macOS.**
  - Windows: the agent runs inside WSL as a separate Linux user with interop
    disabled. Note that `wsl.exe -u root` from Windows bypasses this, so the
    holdout lock must not rely on the Windows user alone.
  - macOS: a separate user account.
  - Each platform gets a test that proves the agent cannot read the holdout
    or the scorer.
- **CUDA backend** (Windows and Linux). An embedding-head rung
  (Qwen3-Embedding-0.6B plus a classifier) and LoRA: Qwen3.5 0.8B and 2B,
  and 4B as 4-bit QLoRA, on 12 GB VRAM.
- **MLX backend** (macOS). Qwen3.5 0.8B/2B LoRA via mlx-lm. Embeddings use
  torch MPS, not mlx-embeddings.
- **Planner.** Picks the next rung and stops when results plateau.
- **Batch predict** with the champion. Failing outputs go to review.
- **CLI and MCP tools:** `task new`, `data profile`, `task plan`,
  `eval report`, `job_*`, `submit_correction`, `preset list`, and recipe
  intake.
- **Three new Classify recipe packages** with synthetic generators.
- **A `gpu` pytest marker.** Real smoke runs on the RTX 3080 Ti (12 GB) and
  on the Mac mini.

## Protections kept (never cut)

- Engineering roles never read the holdout or scorer.
- Promotion stays human-only, out of MCP.
- Every backend passes the privacy check, including a `local_only` refusal
  test.
- Money is integer minor units, with float-rejection tests on every new
  input path.
- Reproducibility: each recipe states a metric tolerance and records
  versions, GPU and seeds in its lineage.

## Cut order if the night runs short

1. The extra recipes.
2. The Mac agent session (the Mac smoke run stays).

Protections are never cut.
