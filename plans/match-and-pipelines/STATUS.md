# Build status: Match and composable pipelines

**Goal.** The owner supplies transactions and a goal. A coding agent picks blocks, writes a pipeline file, checks it,
runs it and scores it, through the CLI or MCP. It works for classifiers, matchers and trained rerankers. No pipeline
can read the holdout, call the scorer, loosen privacy or promote a model.

Started 2026-12-28. Branch: `docs/match-pipelines-plan`. The coordinator updates this file at every merge.
Detail: [PLAN.md](PLAN.md). A slice is done only after its tests pass, another agent has reviewed it and it is merged here.

| Slice | Work | State | Commit | Evidence |
| --- | --- | --- | --- | --- |
| S-M3-00 | Specs, ADRs, slice files | drafted; ADRs await the owner | `7a422b9` | `spec_check` passes |
| S-M3-01 | Pipeline engine, Classify | built, in review | `48c196e` on its branch | 340 passed, 1 failed (guard allowlist) |
| S-M3-05 | Match task and import | built, in review | `d604bc4` on its branch | 321 passed, 1 failed (a ladder list to update) |
| S-M3-06 | Match scorer | stage A reviewed, fixes in progress; stage B waits for 01, 05 | `57269a1` on its branch | 321 passed |
| S-M3-08 | Reranker trainer (CUDA) | built, in review | `01fc7c9` on its branch | full check passes; parity gap 0.000004; peak 2,398 MB; 60 s for 12 pairs |
| S-M3-02 | Discovery, errors, reuse | waits for 01 | | |
| S-M3-03 | Background runs, GPU Classify | waits for 02 | | |
| S-M3-07 | Match rule, features, reranker blocks | waits for 02, 06 | | |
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

- S-M3-08 starts before S-M3-07. It builds the trainer only. Pair building from cases and the reranker blocks move to S-M3-07.
- S-M3-06 has two stages, so its pure metrics are built while S-M3-01 and S-M3-05 run.
- S-M3-05 found that a later import could put early records of a sealed holdout case into train. A Match task therefore takes one
  import only. Later imports need record keys in the protected store, which no slice builds yet.
- `scorer_hash` now also covers the accept rule and the unit rules, so a change to either needs a new evaluation before promotion.
- The isolation guard now lets the agent user run `pipeline check` and `pipeline run`. Both open the file through the same
  checked reader as `predict run --file`.

## Open for the owner

- Accept ADR-026, ADR-027 and ADR-028.
