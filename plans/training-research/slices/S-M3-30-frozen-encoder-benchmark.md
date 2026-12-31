# S-M3-30 Frozen encoder benchmark

- Milestone: M3
- Status: in build
- Sensitive: yes (replay lineage, privacy)
- Independent review reserved: R-37

## Builds

REQ-009-53, REQ-010-19, REQ-016-60, REQ-016-61.

## Owns

- This slice and its contracts and acceptance tests in SPEC-009, SPEC-010 and SPEC-016
- The Qwen3-Embedding-4B entry in `src/subledger/registry/models.yaml`
- The benchmark preparation and identity wiring in `src/subledger/api/{run,batch,replay}.py` and the benchmark fit check in `src/subledger/planner/plan.py`
- The embedding dtype and revision settings in `src/subledger/backends/torch_common/{params,embedding,worker}.py`
- `tests/registry/test_models_yaml.py`, `tests/replay/test_embedding_benchmark.py`, `tests/backends/test_embedding_precision.py`

## Reads

[SPEC-009](../../../docs/spec/SPEC-009-training-backends-and-conformance.md),
[SPEC-010](../../../docs/spec/SPEC-010-model-registry-and-hardware-profile.md),
[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) section 1.15,
[ADR-010](../../../docs/adr/ADR-010-9b-parameter-cap-qwen35.md),
[ADR-021](../../../docs/adr/ADR-021-consolidated-m1.md),
[ADR-026](../../../docs/adr/ADR-026-composable-pipelines.md),
[ADR-030](../../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md).

## Depends

[S-M3-28](S-M3-28-replay-agreement.md), merged.

## Size

Budget: 45 agent minutes.

## Team

One builder. The coordinator arranges independent review and owner-operated validation.

## Done when

- [x] The acceptance tests pass with synthetic fixtures and no downloads.
- [x] The replay checks and legacy hash and resume tests pass.
- [x] The full check runs and the hand-back names any failures or skips.
