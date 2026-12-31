# S-M3-27 Deferred predictions of the category evidence replay

- Milestone: M3
- Status: in build
- Sensitive: yes (splits, privacy)

## Builds

REQ-016-47, REQ-016-48, REQ-016-49. This is the deferred-row part of priority P2 of the
[improvement advisor plan](../improvement-advisor-plan.md), approved for build by the owner.

## Owns

- This slice, SPEC-016 section 1.13 with its requirements and acceptance tests
- `tools/replay_diagnostics.py`
- `src/subledger/replay/{diagnostic_deferred,diagnostic_disclosure,diagnostic_filing,diagnostic_sidecar,diagnostic_types}.py`
- `reviews/R-34-s-m3-27.md`, the record of the independent review
- `tests/replay/test_diagnostic_deferred.py`, and in `tests/replay/test_experiment.py` only the
  shared synthetic replay setup

## Reads

[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) sections 1.10 and 1.11,
[ADR-030](../../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md), and
[ADR-017](../../../docs/adr/ADR-017-isolation-tiers.md).

## Depends

[S-M3-24](S-M3-24-monthly-replay-diagnostics.md) and
[S-M3-25](S-M3-25-replay-category-evidence-and-history.md), both merged.

## Size

Budget: 45 agent minutes. Stop and report at 68 minutes.

## Team

One builder. The coordinator arranges independent review and the run on real data.

## Done when

- [ ] Three acceptance tests pass with synthetic data.
- [ ] The local tool reads a saved replay of the reference and the combined recipe and emits aggregates only.
- [ ] The full check runs and the hand-back identifies failures or skips.
