# S-M3-34 Classify prediction evidence

- Milestone: M3
- Status: in build
- Sensitive: yes (replay evidence and privacy)
- Independent review reserved: R-41

## Builds

REQ-016-70, REQ-016-71 and REQ-016-72.

## Owns

- This slice and its contract, requirements and acceptance lines in SPEC-016
- `src/subledger/backends/prediction_evidence.py`
- `src/subledger/backends/dedicated_rerank.py`
- `src/subledger/api/replay.py` and `src/subledger/api/replay_dedicated_rerank.py`
- `src/subledger/api/replay_prediction_evidence.py`
- `tools/replay_prediction_evidence.py`
- `tests/replay/test_prediction_evidence.py`

## Reads

[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) sections 1.2, 1.4,
1.13, 1.15 through 1.18 and 5, [ADR-017](../../../docs/adr/ADR-017-isolation-tiers.md)
and [ADR-030](../../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md).

## Depends

[S-M3-32](S-M3-32-dedicated-reranker.md) and
[S-M3-33](S-M3-33-aggregate-replay-export.md), merged.

## Size

Budget: 45 agent minutes.

## Team

One builder. The coordinator arranges independent review.

## Done when

- [ ] The synthetic acceptance tests pass offline.
- [ ] The Windows offline locked all-extras sync and full check run with CUDA hidden.
- [x] R-41 has the local implementation commit for independent review.
