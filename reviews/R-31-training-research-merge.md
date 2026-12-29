# R-31 Training research documents, merged into the pipelines branch

- Review: R-31
- Scope: the merge of `docs/training-research-plan` (three commits, documents only) into `docs/match-pipelines-plan`.
- Reviewer: one independent Fable reviewer, who wrote none of it. The coordinator wrote this file from the report.
- Date: 2026-12-29
- Verdict: approve after fixes. The fixes are in the merge commit.
- Serves: SPEC-007 section 1.7, SPEC-009 section 1.4, ADR-030, ADR-031

## Summary

No ID clash, no lost line in the conflict resolution and no weakened gate, check or privacy rule. The bound table of SPEC-009 was recomputed and is right.
A pattern scan of the new files found no private data. The findings are stale status text.

## Findings

| ID | Finding | State |
|---|---|---|
| F-31-01 | `README.md` and `docs/research/README.md` said that nothing is built | fixed |
| F-31-02 | Stale status in `BUILD-PLAN.md`, `RECOMMENDATIONS.md` and slices S-M3-14, 15, 19 and 20 | fixed |
| F-31-03 | SPEC-007 section 1.2 and the report type did not point to section 1.7, and Q-007-4 was still open | fixed |
| F-31-04 | `SIMULATION.md` stated a result from made-up data as a general one | fixed |
| F-31-05 | REQ-007-60 to 64 and REQ-009-50 to 52 are listed before lower numbers | rejected: order carries no meaning and `spec_check` passes |

## Not checked

The 150 sources and their counts, the notes of the library beyond a pattern scan, the bodies of SPEC-016 and SPEC-017,
and whether S-M3-17 is built. The reviewer ran no test and no `spec_check`; the coordinator ran both. The reviewer confirmed the fixes and the rejection.
