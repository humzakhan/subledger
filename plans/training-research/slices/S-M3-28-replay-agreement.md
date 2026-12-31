# S-M3-28 Replay challenger agreement

- Milestone: M3
- Status: in build
- Sensitive: yes (splits, privacy)

## Builds

REQ-016-50, REQ-016-51, REQ-016-52, REQ-016-53. The owner approved this as the next
experiment: the reference files a model answer only when a second local model agrees.

## Owns

- This slice, SPEC-016 section 1.14 with its requirements, acceptance tests and Q-016-2
- `src/subledger/replay/agreement.py`, `src/subledger/api/replay_agreement.py`
- In `src/subledger/api/{replay,batch}.py` and `src/subledger/api/features/replay.py`, the two
  entry keys, `--keep-heads` and their wiring
- `tests/replay/test_agreement.py`
- The new option names in the legacy settings check of `tests/replay/test_experiment.py` and in the
  `replay_run` row of `tests/surfaces/test_mcp_manifest.py`
- The warning code `head_not_kept` in `src/subledger/core/errors.py` and SPEC-002 section 1.3
- `reviews/R-35-s-m3-28.md`, the record of the independent review

## Reads

[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) sections 1.4 and 1.14,
[ADR-030](../../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md).

## Depends

[S-M3-27](S-M3-27-replay-deferred-diagnostics.md), merged.

## Size

Budget: 45 agent minutes. Stop and report at 68 minutes.

## Team

One builder. The coordinator arranges independent review and the run on real data.

## Done when

- [ ] Four acceptance tests pass with synthetic data.
- [ ] Entries without the new keys keep their config, hashes and resume.
- [ ] The full check runs and the hand-back identifies failures or skips.
