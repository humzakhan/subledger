# S-M3-25 Replay category evidence and historical pooling

- Milestone: M3
- Status: in build
- Sensitive: yes (splits)

## Builds

REQ-016-39, REQ-016-40, REQ-016-41, REQ-016-42.

## Owns

- This slice and SPEC-016 section 1.11, its requirements and acceptance tests, and the duplicate AC-016-35 correction
- `src/subledger/api/{batch,replay,replay_experiment}.py`
- `src/subledger/backends/{category_evidence,rerank}.py` and `src/subledger/backends/torch_common/{embedding,method}.py`
- `src/subledger/replay/{confidence,experiment}.py`
- `tests/replay/test_experiment.py`

## Reads

[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) sections 1.1, 1.2 and 1.8 through 1.11,
[ADR-030](../../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md), and
[ADR-017](../../../docs/adr/ADR-017-isolation-tiers.md).

## Depends

[S-M3-23](S-M3-23-replay-category-rerank.md) and [S-M3-24](S-M3-24-monthly-replay-diagnostics.md),
merged in `5ce7c6a`.

## Size

Budget: 45 agent minutes. Stop and report at 65 minutes.

## Team

One builder. The coordinator arranges independent review and runs any real-data replay.

## Done when

- [ ] Four acceptance tests pass with synthetic data, including an aligned eight-window replay.
- [ ] The aggregate comparison can be regenerated from replay checkpoints and the selected visible rows.
- [ ] The full check runs and the hand-back identifies failures or skips.
