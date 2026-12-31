# S-M3-23 Replay category rerank

- Milestone: M3
- Status: in build
- Sensitive: yes (splits)

Compare a lookup-first frozen embedding head with the same candidate that reorders the base's
top five categories with evidence from earlier labelled rows. Evaluate on visible rows in monthly replay.

## Builds

- REQ-016-29
- REQ-016-30
- REQ-016-31
- REQ-016-32

## Owns

- `docs/spec/SPEC-016-replay-and-label-review.md` section 1.9 and its requirements
- `src/subledger/api/{batch,replay,replay_confidence,replay_rerank}.py` and `src/subledger/api/features/replay.py`
- `src/subledger/backends/{rerank,confidence}.py` and `src/subledger/backends/torch_common/embedding.py`
- `tests/replay/test_rerank.py`

## Reads

[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) sections 1.1, 1.2, 1.8 and 1.9,
[ADR-030](../../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md) and
[ADR-026](../../../docs/adr/ADR-026-composable-pipelines.md).

## Depends

[S-M3-22](S-M3-22-replay-fallback-confidence.md). The owner approved this experiment before
S-M3-22 was merged, so this branch carries its commit.

## Size

Budget: 40 agent minutes. Stop and report at 60 minutes.

## Team

One builder. An independent reviewer checks the patch.

## Done when

- [ ] The four acceptance tests in SPEC-016 pass with synthetic rows.
- [ ] A synthetic paired replay changes at least one model-routed label and keeps lookup answers.
- [ ] The full check runs and the hand-back identifies any failures or skips.
