# ADR-021 Consolidated M1: recipes, intake and GPU training on Windows and macOS

- Status: accepted
- Date: 2026-12-23
- Deciders: project owner
- Serves: OUT-01, OUT-05, OUT-07
- Related: ADR-005, ADR-010, ADR-015, ADR-017, ADR-019, SPEC-004, SPEC-009, SPEC-010, SPEC-014, `plans/M1-consolidated/INPUT.md`
- Amends: the M1 and M5 scope in `plans/roadmap.md`; ADR-015 (process control on Windows moves from M5 to M1); the candidate list of ADR-010 (Qwen3.5-9B)

## Context

On 2026-12-23 the owner replaced the earlier M1 with one consolidated M1
(`plans/M1-consolidated/INPUT.md`, decisions 1 to 10). The owner drops in
already-categorised transactions, an outside coding agent drives the CLI and the MCP
server, small models train on the local GPU, the sealed holdout scores them and the
owner promotes at a terminal.

Qwen3.5-9B has 9.65 billion total parameters. That is above the cap of ADR-010.

## Options considered

| Option | For | Against |
|---|---|---|
| A. Keep M1 to M5 as the roadmap has them | Smaller milestones | The owner needs training on Windows and macOS now |
| B. One consolidated M1 with CUDA and MLX backends, recipes and intake | One usable product on the owner's machines | A large milestone built in one run |

## Decision

Take option B.

1. M1 is the scope of `plans/M1-consolidated/INPUT.md`. A requirement is in this M1
   only when its tag names an `S-M1-nn` slice. Other `[M1]` requirements keep their
   triggers and are not built now.
2. Training on Windows (NVIDIA, CUDA) and macOS (Apple silicon, MLX) moves from M5 to
   M1. Linux CUDA comes with the CUDA backend. The desktop app (M4) and release
   packaging (M7) stay out.
3. Two new local backends: `local-cuda` (embedding head; LoRA on Qwen3.5 0.8B and 2B;
   4B as 4-bit QLoRA; 12 GB of video memory) and `local-mlx` (LoRA on Qwen3.5 0.8B and
   2B with `mlx-lm`; embeddings with `torch` on MPS). `mlx-embeddings` is not used: it
   is GPL-3.0.
4. Qwen3.5-9B is dropped from every ladder and from the registry candidates. The 9B
   cap of ADR-010 is unchanged.
5. Four Classify recipes: transaction categorisation, sales tax code, business or
   personal, capitalise or expense, each with a synthetic data generator. The other
   recipes come later. In this build a custom recipe is limited to the implemented
   shape (Classify); the other shapes follow when they are built. A new shape needs
   its own ADR.
6. Recipe intake: the agent lists the recipes this machine can train, asks what the
   owner trains for, profiles the data, drafts `task.yaml`, and the owner approves it
   before the holdout is split and locked.
7. Cloud backends (Together, Tinker, RunPod, Fal) are out of this M1.
8. Never cut: engineering roles never read the holdout or the scorer; promotion is
   human only and not in MCP; every backend passes the privacy check including the
   `local_only` refusal; money is integer minor units with float-rejection tests on
   every new input path; each recipe states a metric tolerance and lineage records
   library versions, GPU and seeds.

## Consequences

- The job runner must work on Windows: `spawn`, not `fork`, and Windows process control.
- Hardware detection covers Windows now (SPEC-010).
- ADR-022 (CUDA licences), ADR-023 (Windows console) and ADR-024 (T2) follow from this.
- M5 keeps CPU-only presets, measured memory and the desktop on Windows.
