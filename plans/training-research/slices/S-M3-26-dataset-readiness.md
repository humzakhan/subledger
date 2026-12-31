# S-M3-26 Dataset readiness report

- Milestone: M3
- Status: in build
- Sensitive: yes (splits, privacy)

## Builds

REQ-016-43, REQ-016-44, REQ-016-45, REQ-016-46. This is priority P1 of the
[improvement advisor plan](../improvement-advisor-plan.md), accepted for build by the coordinator.

## Owns

- This slice, SPEC-016 section 1.12 with its requirements and acceptance tests, and the SPEC-013 section 1.12 row
- `src/subledger/replay/{readiness,windows}.py`
- `src/subledger/api/{readiness,context,meta,schemas}.py` and `src/subledger/api/features/data.py`
- The excluded list in `src/subledger/surfaces/mcp_manifest.py` and its row in SPEC-013 section 1.9
- `tests/replay/test_readiness.py`, the command table of `tests/cli/test_command_registry.py` and the new
  command's rows in
  `tests/cli/test_holdout_isolation.py` and `tests/surfaces/test_mcp_manifest.py`, and the count of refused commands in `tests/isolation/test_guard.py`

## Reads

[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) sections 1.1, 1.2, 1.10 and 1.12,
[ADR-030](../../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md), and
[ADR-017](../../../docs/adr/ADR-017-isolation-tiers.md).

## Depends

[S-M3-25](S-M3-25-replay-category-evidence-and-history.md), merged in `6de8fb8`.

## Size

Budget: 35 agent minutes. Stop and report at 52 minutes.

## Team

One builder. The coordinator arranges independent review and any run on real data.

## Done when

- [ ] Four acceptance tests pass with synthetic data.
- [ ] `data readiness` runs from the command line and writes nothing.
- [ ] The full check runs and the hand-back identifies failures or skips.
