# S-M3-24 Monthly replay diagnostics

- Milestone: M3
- Status: in build
- Sensitive: yes (splits)

## Builds

REQ-016-33, REQ-016-34, REQ-016-35, REQ-016-36, REQ-016-37, REQ-016-38.

## Owns

| Owner | Paths |
|---|---|
| Integration builder | SPEC-016 section 1.10 and its requirements, this slice, `tools/replay_diagnostics.py`, `src/subledger/storage/project.py` (visible open), `src/subledger/replay/diagnostic_types.py`, `src/subledger/replay/diagnostics.py`, `src/subledger/replay/diagnostic_merchant.py`, `src/subledger/replay/diagnostic_filing.py`, `tests/replay/test_diagnostics.py` |
| Label diagnostics builder | `src/subledger/replay/diagnostic_labels.py`, `tests/replay/test_diagnostic_labels.py` |
| Neighbour diagnostics builder | `src/subledger/replay/diagnostic_neighbours.py`, `src/subledger/replay/diagnostic_embeddings.py`, `tests/replay/test_diagnostic_neighbours.py`, `tests/replay/test_diagnostic_embeddings.py` |

## Reads

[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md),
[ADR-017](../../../docs/adr/ADR-017-isolation-tiers.md) and
[ADR-030](../../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md).

## Depends

[S-M3-23](S-M3-23-replay-category-rerank.md). The owner authorized building diagnostics
against the unmerged rerank replay commits in this branch.

## Size

Budget: 40 agent minutes. Stop and report at 60 minutes.

## Team

Three builders with the ownership above. An independent reviewer checks the methods.

## Done when

- [ ] The six requirements pass their acceptance tests on synthetic fixtures.
- [ ] The local tool reads the saved replay and emits only pooled aggregate diagnostics.
- [ ] The full check runs and the hand-back identifies any failures or skips.
