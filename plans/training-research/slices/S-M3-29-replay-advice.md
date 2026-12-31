# S-M3-29 Replay-aware improvement advice

- Milestone: M3
- Status: in build
- Sensitive: yes (privacy)

This is priority P3 of the [improvement advisor plan](../improvement-advisor-plan.md). It extends `improve diagnose` to a
replay run. P1 and P2 are only partly built, so the advice asks a person to look and does not name a cause.

## Builds

REQ-018-11, REQ-018-12, REQ-018-13, REQ-018-14. It also writes SPEC-018 for the existing code and adds the two missing tests
of REQ-018-06 and REQ-018-07.

## Owns

- This slice and [SPEC-018](../../../docs/spec/SPEC-018-improve-target-check.md)
- `src/subledger/improve/**`
- `src/subledger/api/improving.py`, `src/subledger/api/improving_replay.py`, `src/subledger/api/features/improve.py`
- `tests/improve/test_replay_advice.py`, `tests/improve/test_symptoms.py`, `tests/improve/conftest.py`
- The `improve_diagnose` row of `tests/surfaces/test_mcp_manifest.py`
- `docs/exercises/replay-advice.md`, the link to it in `docs/README.md`, and one line of `CHANGELOG.md`
- [R-36](../../../reviews/R-36-s-m3-29.md), the review record

## Reads

[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) sections 1.4 and 1.12,
[ADR-030](../../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md).

## Depends

[S-M3-28](S-M3-28-replay-agreement.md), merged.

## Size

Budget: 60 agent minutes. Stop and report at 90 minutes.

## Team

One builder. The coordinator arranges independent review.

## Done when

- [ ] The acceptance tests of SPEC-018 pass with synthetic data.
- [ ] The result of a normal run has the same fields as before.
- [ ] The full check runs and the hand-back identifies failures or skips.
