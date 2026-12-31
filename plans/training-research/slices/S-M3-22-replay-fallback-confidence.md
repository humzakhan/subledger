# S-M3-22 Replay fallback confidence

- Milestone: M3
- Status: in build
- Sensitive: yes (splits)

Compare a lookup-first frozen embedding head with the same candidate using an
optional model-route correctness score. Evaluate on visible rows in monthly replay.

## Builds

- REQ-016-25
- REQ-016-26
- REQ-016-27
- REQ-016-28

## Owns

- `docs/spec/SPEC-016-replay-and-label-review.md` section 1.8 and its requirements
- `src/subledger/api/{batch,replay,replay_confidence}.py` and `src/subledger/api/features/replay.py`
- `src/subledger/replay/confidence.py`
- `src/subledger/backends/{confidence,lookup_first}.py` and `src/subledger/backends/torch_common/{embedding,method}.py`
- `tests/replay/test_confidence.py`

## Reads

[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) sections 1.1, 1.2 and 1.8,
[ADR-030](../../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md) and
[ADR-026](../../../docs/adr/ADR-026-composable-pipelines.md).

## Depends

[S-M3-14](S-M3-14-replay.md) and the frozen embedding head of
[SPEC-009](../../../docs/spec/SPEC-009-training-backends-and-conformance.md).

## Size

Budget: 35 agent minutes. Stop and report at 52 minutes.

## Team

One builder. An independent reviewer checks the patch.

## Done when

- [ ] The four acceptance tests in SPEC-016 pass with synthetic rows.
- [ ] The paired replay uses the normal CLI and can resume.
- [ ] The full check runs and the hand-back identifies any failures or skips.
