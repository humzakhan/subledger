# S-M3-36 Replay isolation tier and replay-only export

- Milestone: M3
- Status: reviewed
- Sensitive: yes (replay evidence and reporting)
- Independent review: [R-43](../../../reviews/R-43-s-m3-36.md)

## Builds

REQ-016-76 and REQ-016-77.

## Owns

- This slice and its contract, requirements and acceptance lines in SPEC-016
- `src/subledger/api/replay.py` (the tier of the local summaries and captured evidence only)
- `src/subledger/api/replay_prediction_evidence.py`
- `tools/replay_export.py`
- `tests/replay/test_isolation_tier.py`
- `tests/replay/test_export.py`
- `tests/replay/test_prediction_evidence.py` (the tier argument of the capture record only)

## Reads

[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) sections 1.4, 1.17,
1.18 and 1.19, and [ADR-017](../../../docs/adr/ADR-017-isolation-tiers.md).

## Depends

[S-M3-35](S-M3-35-rerank-confidence.md), merged.

## Size

Budget: 45 agent minutes.

## Team

One builder. The coordinator arranges independent review.

## Not in scope

The scoring report of REQ-007-29, the scorer, gates and the protected store. No new replay
option, algorithm or check. No real data run.

## Done when

- [x] The synthetic acceptance tests pass offline.
- [x] The Windows offline locked all-extras sync and full check run with CUDA hidden.
- [x] R-43 has the local implementation commit for independent review.
