# S-M3-33 Aggregate replay export

- Milestone: M3
- Status: in build
- Sensitive: yes (replay lineage and privacy)
- Independent review reserved: R-40

## Builds

REQ-016-67, REQ-016-68 and REQ-016-69.

## Owns

- This slice and its contract, requirements and acceptance lines in SPEC-016
- The replay export documentation link in `README.md`
- `tools/replay_export.py`
- `tests/replay/test_export.py`

## Reads

[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) sections 1.4 and 1.17,
[ADR-017](../../../docs/adr/ADR-017-isolation-tiers.md) and
[ADR-030](../../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md).

## Depends

[S-M3-32](S-M3-32-dedicated-reranker.md), merged.

## Size

Budget: 45 agent minutes.

## Team

One builder. The coordinator arranges independent review.

## Done when

- [ ] The synthetic acceptance tests pass offline.
- [ ] The Windows offline locked all-extras sync and full check run.
- [ ] R-40 has the implementation commit for independent review.
