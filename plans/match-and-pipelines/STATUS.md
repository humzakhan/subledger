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
| S-M3-05 | Match task and import | merged; review [R-24](../../reviews/R-24-s-m3-05.md) | `7e435cf` | 322 passed on its branch |
| S-M3-06 | Match scorer | merged; reviews [R-17](../../reviews/R-17-s-m3-06-stage-a.md), [R-19](../../reviews/R-19-s-m3-06-stage-b.md) | `2de044a` | 403 passed, 13 skipped, with slow and e2e |
| S-M3-08 | Reranker trainer (CUDA) | merged; review [R-20](../../reviews/R-20-s-m3-08.md) | `40c1145` | 406 passed, 15 skipped, with slow and e2e. GPU: score gap 0.000004, overfit 6/12 to 12/12, 2,398 MB |
| S-M3-02 | Discovery, errors, reuse | merged; review [R-22](../../reviews/R-22-s-m3-02.md) | `d9cb18c` | 431 passed, 15 skipped at `4a54aba`, with slow and e2e |
| S-M3-03 | Background runs, GPU Classify | merged; review [R-26](../../reviews/R-26-s-m3-03.md) | `64e0a2a` | 457 passed, 15 skipped, 1 failed at `6582470` (guard list, fixed at `21cdba1`); affected tests again at `daa083d` and `7bb1ecf`. GPU: both real pipeline cases passed |
| S-M3-07 | Match rule, features, reranker blocks | merged; review [R-21](../../reviews/R-21-s-m3-07.md) | `bf806d4` | 415 passed, 15 skipped at `2404480`, whose code equals the merge. GPU pipeline at `15d9dc6`: 391 s, unit precision 27/28, unit recall 27/34, synthetic |
| S-M3-13 | Scorer hooks for chains | merged with the join; reviews [R-23](../../reviews/R-23-s-m3-13.md), [R-25](../../reviews/R-25-join.md) | `eba316e` | 410 passed, 15 skipped at `40a58e6`; scoring and chain tests again at `f415b5f` |
| S-M3-04 | Plugin blocks | merged; review [R-28](../../reviews/R-28-s-m3-04.md) | `53740fc`, then the merge of `d44b818` | 105 passed at `d36dacd` in five test files; 62 passed in the plugin and chain files on the last merge |
| S-M3-10 | Two-task chains | merged; review [R-27](../../reviews/R-27-s-m3-10.md) | `18f9b25` | 244 passed, 1 skipped in six test folders at `2f19388`; 31 passed in the three changed files at `e6e4935` |
| S-M3-09 | Reranker trainer (MLX) | waits for 08 and Mac access | | |
| S-M3-11 | Agent session, GPU smoke | merged; review [R-29](../../reviews/R-29-s-m3-11.md) | `feac600` | 11 passed at `0f4ddf4`; the reviewer ran 9 of them again |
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
  finished at `636a458`, with review R-30, and both `main` and that commit are merged here. Both branches had a review R-16. The one
  here is now R-24. S-M3-13 and S-M3-02 are joined with them on the same branch.
  The pipeline blocks of SPEC-017 are not built.

- S-M3-10 found that MCP `predict` fails on a Match task that is not `local_only`: it expects a label on each item. The fault is on
  this branch since S-M3-07. REQ-015-55 covers it.
- The example task `match-transfers` now allows 3,072 MB. Its own reranker example needs 2,273 MB, and V10 now refuses less.
- The review of the join with `main` and the accuracy loop found that the loop's target check names classes of a `local_only` task.
  `5ed9800` removes them on the join branch. No name may show without the owner's word and an ADR.
- The join (`ad4cd25`, merged as `eba316e`): 505 passed, 18 skipped, not GPU. A timeout and three import errors of the first run passed again
  alone. Review R-25 approved it. The pipeline blocks of SPEC-017 stay open work: if they make joined models, step reuse must cover siblings.
- The first GPU run on the join, at `5ed9800`, gave 28 passed and 1 skipped (the 4B weights are not in the cache). It is repeated on the finished branch.
- The affected tests on `18f9b25`: 412 passed, 1 skipped, 1 failed. The failing test expected that a chain can hold the new
  `chain-unvetted` predictor. The test was wrong and is corrected with the merge of `d44b818`.
- The live agent session (S-M3-11) built and scored a Match pipeline on its first try. The pipeline failed the gate. Review R-29.
- **Final full run at `de16d57`, not GPU:** 691 tests in seven parts: 671 passed, 18 skipped, 2 failed. Both failures were tests that still
  described the scorer before F-28-12: one patched the old lookup, one listed the scorer files without `backends/installed.py`. Both are
  corrected in the commit that adds this line, and pass. No code changed.
- **Final GPU round at `d8be554`:** 41 passed, 1 skipped (the 4B weights are not in the cache). The source at `de16d57` differs only in `block show`.

## Follow-ups, not built

- Hold an MCP server to its starting project. Today a tool accepts the path of any project (R-29 F-29-02).
- More refusal cases for an agent: a file outside the project, repeated scoring, a change to the scorer (R-29 F-29-04).
- Tools that list tasks, datasets and source files. `data_profile`, `task_plan` and `improve_diagnose` refuse a Match task.
- Split `api/pipelines.py`, and the MCP half of the slow test `test_req_018_05_local_only_output_names_no_class`.
- Later imports into a Match task, and the pipeline blocks of SPEC-017.

## Open for the owner

- Nothing. The owner accepted ADR-026 to ADR-031 on 2026-12-29.
