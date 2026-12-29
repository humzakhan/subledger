# Build status: Match and composable pipelines

**Goal.** The owner supplies transactions and a goal. A coding agent picks blocks, writes a pipeline file, checks it,
runs it and scores it, through the CLI or MCP. It works for classifiers, matchers and trained rerankers. No pipeline
can read the holdout, call the scorer, loosen privacy or promote a model.

Started 2026-12-28. Branch: `docs/match-pipelines-plan`. The coordinator updates this file at every merge.
Detail: [PLAN.md](PLAN.md). A slice is done only after its tests pass, another agent has reviewed it and it is merged here.

| Slice | Work | State | Commit | Evidence |
| --- | --- | --- | --- | --- |
| S-M3-00 | Specs, ADRs, slice files | drafted; ADRs await the owner | `7a422b9` | `spec_check` passes |
| S-M3-01 | Pipeline engine, Classify | merged; review [R-18](../../reviews/R-18-s-m3-01.md) | `ed3a260` | 402 passed, 13 skipped, with slow and e2e |
| S-M3-05 | Match task and import | merged; review [R-16](../../reviews/R-16-s-m3-05.md) | `7e435cf` | 322 passed on its branch |
| S-M3-06 | Match scorer | merged; reviews [R-17](../../reviews/R-17-s-m3-06-stage-a.md), [R-19](../../reviews/R-19-s-m3-06-stage-b.md) | `2de044a` | 403 passed, 13 skipped, with slow and e2e |
| S-M3-08 | Reranker trainer (CUDA) | merged; review [R-20](../../reviews/R-20-s-m3-08.md) | `40c1145` | 406 passed, 15 skipped, with slow and e2e. GPU: score gap 0.000004, overfit 6/12 to 12/12, 2,398 MB |
| S-M3-02 | Discovery, errors, reuse | reviewed: 3 major, 6 minor; fixes in progress | `90f8b3b` on its branch | 411 passed, 13 skipped, 2 failed under load; both pass alone |
| S-M3-03 | Background runs, GPU Classify | stage A in progress; stage B waits for 02 | | |
| S-M3-07 | Match rule, features, reranker blocks | merged; review [R-21](../../reviews/R-21-s-m3-07.md) | `bf806d4` | 415 passed, 15 skipped at `2404480`, whose code equals the merge. GPU pipeline at `15d9dc6`: 391 s, unit precision 27/28, unit recall 27/34, synthetic |
| S-M3-13 | Scorer hooks for chains | reviewed: 1 major, 4 minor; fixes in progress | `8ebc3b9` on its branch | 407 passed, 13 skipped after re-runs of parts |
| S-M3-04 | Plugin blocks | waits for 02, 13 | | |
| S-M3-10 | Two-task chains | stage A built; stage B waits for 02, 13 | `def564d` on its branch | 155 passed in four test folders |
| S-M3-09 | Reranker trainer (MLX) | waits for 08 and Mac access | | |
| S-M3-11 | Agent session, GPU smoke | waits for 04, 08, 10 | | |
| S-M3-12 | Real evaluation | waits for owner labels | | |

## Decisions during the build

- 2026-12-28: the owner authorised the build, as many Claude agents as needed, and conventional commits in this repo.
- Baseline before any code: 316 passed, 13 skipped on native Windows (`-m "not gpu and not slow and not e2e"`).
- Nothing is pushed or merged to `main` without the owner's word.

- `test_req_008_22_worker_lost_detected` failed at times under load. The test had two races on Windows: it read the heartbeat
  while another thread replaced it, and it expected a dead process's lock to be free at once. The job code already handles the
  first. After both fixes it passed 48 of 48 times, 12 at a time. The coordinator wrote this fix, so another agent must review it.
- After a merge that adds an entry point, run `uv sync --reinstall-package subledger`. Without it, 12 pipeline tests failed on
  `ed3a260` because the `chain` predictor was unknown. They passed after the sync.
- S-M3-08 starts before S-M3-07. It builds the trainer only. Pair building from cases and the reranker blocks move to S-M3-07.
- S-M3-06 has two stages, so its pure metrics are built while S-M3-01 and S-M3-05 run.
- S-M3-05 found that a later import could put early records of a sealed holdout case into train. A Match task therefore takes one
  import only. Later imports need record keys in the protected store, which no slice builds yet.
- `scorer_hash` now also covers the accept rule and the unit rules, so a change to either needs a new evaluation before promotion.
- The isolation guard now lets the agent user run `pipeline check` and `pipeline run`. Both open the file through the same
  checked reader as `predict run --file`.

- `main` moved to `8873cab` (real-data loop). It conflicts here in 8 files, among them the scorer. It is merged here after S-M3-13, by one
  agent, and reviewed by another. `eval compare` reads the holdout too, so it must refuse a Match run and apply the checks of S-M3-13.
- The accuracy-loop build (`build/accuracy-loop`, SPEC-016 to SPEC-018, ADR-030 and ADR-031) merges first, and this branch takes it in. It is
  finished at `636a458`, with review R-30. One agent merges `main` and then that commit.
  Both branches have a review R-16. The one here is renumbered at that merge.

- S-M3-10 found that MCP `predict` fails on a Match task that is not `local_only`: it expects a label on each item. The fault is on
  this branch since S-M3-07. REQ-015-55 covers it.

## Open for the owner

- Accept ADR-026, ADR-027 and ADR-028.
