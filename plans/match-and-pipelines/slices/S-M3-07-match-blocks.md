# S-M3-07 Match rule, feature and reranker blocks

- Milestone: M3
- Status: waits for its dependencies
- Sensitive: yes (money, labels in training pairs)

## Builds

REQ-015-20 to REQ-015-24.

## Owns

- `src/subledger/pipelines/builtin/{pairs,pair_rows,score,assign,train,fit}.py`, and in the other pipeline files only what registers them, the three
  new types, and the Match path of `fit.threshold@1` and `chain.freeze@1`
- `src/subledger/backends/local_cpu/**` (new methods `pair_logreg`, `no_link`, `exact_rule`), `src/subledger/api/predict.py`, `src/subledger/api/models.py`
- `tests/pipelines/test_match_blocks.py`, `tests/pipelines/test_match_run.py`, `tests/pipelines/test_rerank_block.py`, `tests/backends/test_local_cpu.py`
- `tasks/examples/match-transfers/**` (example pipeline files)
- The Match path of `pipeline.run`: a new module `src/subledger/api/pipeline_shapes.py` for what depends on the shape (recipe, labels,
  comparators, dev metrics), and only the calls to it in `src/subledger/api/pipelines.py` and `src/subledger/api/run.py`

## Reads

SPEC-015 sections 1.2 to 1.4 and 1.7, SPEC-007 section 1.2a, SPEC-004 section 1.4a, SPEC-009 section 1.6.

## Depends

S-M3-01, S-M3-05, S-M3-06. The GPU half of REQ-015-24 needs S-M3-08; its CPU test uses a fake backend.

## Size

L. Budget: 75 agent minutes.

## Rules for this build

- The owner authorised this build on 2026-12-28. ADR-026 to ADR-028 are proposed; build against them as written.
- You work in your own worktree and branch. Edit only the paths under "Owns". Commit there in small Conventional Commits,
  scope = the slice ID, author = the configured git user, no AI attribution or co-author line. Never push, stash or rebase.
- Synthetic data only. Do not read `F:/projects/finance-models-data`. Do not use drive D: or WSL. No cloud job and no spending.
- Do not weaken a test, a check or the scorer. An unclear requirement goes in the hand-back note.

## Notes for the builder

- S-M3-02 works at the same time on the checker, the executor and discovery. Keep your edits there small and separate.
- `pipeline.run` handles only Classify today: `require_recipe` refuses Match, and it uses `labels_json`, the Classify comparators and
  `dev_metrics`. Use `match_dev_metrics` of `subledger.scoring.match_rows`. `run.start` must still refuse Match.
- `subledger.shapes.match`, `subledger.backends.links` and `subledger.backends.pairs` hold the shared rules. Do not write a second copy.
- Synthetic ties may be easier than real ones. Every result here is smoke only.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `pytest tests/pipelines tests/backends tests/scoring tests/cli -n 6 -m "not gpu"` passes.
- [ ] `ruff check`, `ruff format --check`, `pyright`, `lint-imports` and `spec_check` pass.
