# S-M3-35 Evidence confidence for the dedicated reranker

- Milestone: M3
- Status: reviewed
- Sensitive: yes (replay evidence and privacy)
- Independent review: [R-42](../../../reviews/R-42-s-m3-35.md)

## Builds

REQ-016-73, REQ-016-74 and REQ-016-75.

## Owns

- This slice and its contract, requirements and acceptance lines in SPEC-016
- `src/subledger/backends/rerank_confidence.py`
- `src/subledger/backends/dedicated_rerank.py` (in-memory input position
  stamping, alignment and row count checks only)
- `src/subledger/replay/confidence.py`
- `src/subledger/api/batch.py`, `src/subledger/api/replay.py`,
  `src/subledger/api/replay_dedicated_rerank.py` and
  `src/subledger/api/replay_rerank_confidence.py`
- `src/subledger/api/features/replay.py` (the option in the operation help only)
- `tests/replay/test_rerank_confidence.py`
- `tests/replay/test_experiment.py` (the new key in the legacy key list only)

## Reads

[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) sections 1.2, 1.4,
1.15, 1.18, 1.19 and 5, and [ADR-030](../../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md).

## Depends

[S-M3-34](S-M3-34-prediction-evidence.md), merged.

## Size

Budget: 45 agent minutes.

## Team

One builder. The coordinator arranges independent review.

## Not in scope

The reporting-tier fix, which is a later slice. No real data run.

## Done when

- [x] The synthetic acceptance tests pass offline.
- [x] The Windows offline locked all-extras sync and full check run with CUDA hidden.
- [x] R-42 has the local implementation commit for independent review.
