# Build status: Match and composable pipelines

**Goal.** The owner supplies transactions and a goal. A coding agent picks blocks, writes a pipeline file, checks it,
runs it and scores it, through the CLI or MCP. It works for classifiers, matchers and trained rerankers. No pipeline
can read the holdout, call the scorer, loosen privacy or promote a model.

Started 2026-12-28. Branch: `docs/match-pipelines-plan`. The coordinator updates this file at every merge.
Detail: [PLAN.md](PLAN.md). A slice is done only after its tests pass, another agent has reviewed it and it is merged here.

| Slice | Work | State | Commit | Evidence |
| --- | --- | --- | --- | --- |
| S-M3-00 | Specs, ADRs, slice files | drafted; ADRs await the owner | `7a422b9` | `spec_check` passes |
| S-M3-01 | Pipeline engine, Classify | building | | |
| S-M3-05 | Match task and import | building | | |
| S-M3-06 | Match scorer | next | | |
| S-M3-08 | Reranker trainer (CUDA) | next | | |
| S-M3-02 | Discovery, errors, reuse | waits for 01 | | |
| S-M3-03 | Background runs, GPU Classify | waits for 02 | | |
| S-M3-07 | Match rule and features | waits for 02, 06 | | |
| S-M3-13 | Scorer hooks for chains | waits for 06 | | |
| S-M3-04 | Plugin blocks | waits for 02, 13 | | |
| S-M3-10 | Two-task chains | waits for 03, 07, 13 | | |
| S-M3-09 | Reranker trainer (MLX) | waits for 08 and Mac access | | |
| S-M3-11 | Agent session, GPU smoke | waits for 04, 08, 10 | | |
| S-M3-12 | Real evaluation | waits for owner labels | | |

## Decisions during the build

- 2026-12-28: the owner authorised the build, as many Claude agents as needed, and conventional commits in this repo.
- Baseline before any code: 316 passed, 13 skipped on native Windows (`-m "not gpu and not slow and not e2e"`).
- Nothing is pushed or merged to `main` without the owner's word.

## Open for the owner

- Accept ADR-026, ADR-027 and ADR-028.
