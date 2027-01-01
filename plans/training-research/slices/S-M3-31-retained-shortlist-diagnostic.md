# S-M3-31 Retained shortlist diagnostic

- Milestone: M3
- Status: in build
- Sensitive: yes (replay lineage, privacy)
- Independent review reserved: R-38

## Builds

REQ-016-62 and REQ-016-63.

## Owns

- This slice and its contract, requirements and acceptance lines in SPEC-016
- `tools/replay_shortlist.py`
- `tests/replay/test_shortlist.py`
- Builder responses in [R-38](../../../reviews/R-38-s-m3-31.md)

## Reads

[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) sections 1.2 and 1.14–1.16,
[ADR-010](../../../docs/adr/ADR-010-9b-parameter-cap-qwen35.md),
[ADR-026](../../../docs/adr/ADR-026-composable-pipelines.md) and
[ADR-030](../../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md).

## Depends

[S-M3-30](S-M3-30-frozen-encoder-benchmark.md), merged.

## Size

Budget: 45 agent minutes.

## Team

One builder. The coordinator arranges independent review and owner-operated validation.

## Done when

- [ ] The synthetic acceptance tests pass offline.
- [ ] The Windows full check runs and the hand-back names any failures or skips.
