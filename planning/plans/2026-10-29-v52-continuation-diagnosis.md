# Continuation diagnosis

- Status: done
- Written: 2026-10-29 by Codex
- Executor: Codex, Windows CPU
- Related: ../../reports/2026-10-29-v52-pilot.md

## 1. Problem
Saved pilot-2 continuation scores regressed on 24 matched fictional items.
## 2. First principles
Compare outputs, training targets, and prompt assembly without inference.
## 3. Decisions
Use saved files only; distinguish observed failure from causal inference.
## 4. Scope and constraints
No GPU, inference, Together calls, private data, tests, merge or force push. About 30 minutes, stop at 45.
## 5. Expected outcomes (pre-registered, do not edit after start)
Account for all 24 continuation items, compare both training files and prompt bytes; causal certainty is not assumed. Missing evidence will be reported.
## 6. Procedure
1. Inspect saved outputs and classify errors.
2. Measure training shapes, lengths, token mix and prompt equality.
3. Write report, review diff, commit and push branch.
## 7. Acceptance gates
Report evidence, confidence, smallest fix and cat_full recommendation; no unsupported causal claims.
## 8. Deliverables
planning/reports/2026-10-29-v52-continuation-diagnosis.md
## 9. Results
All 24 matched continuation outputs audited. 6 missing wrappers; 9 outputs recover descriptions at wrong indices; 14 recover none. Both selected training sets measured; pilot-2 source trace shows unchanged user and target records for 700/700 continuation and 700/700 full extraction. Report contains hashes and token/length tables. Read-only local CPU analysis; no inference or tests.
## 10. Expected vs actual
| Metric | Expected | Actual | Verdict |
|---|---|---|---|
| Matched items | 24 | 24 | Met |
| Training and prompt comparison | Both pilots | Both, with byte comparisons | Met |
| Causal identification | Uncertain allowed | Confounded; medium-low causal confidence | Reported |
| Publication | Branch push only | Branch commit and push; no merge | Met |
## 11. Deviations and follow-ups
User authorizes local CPU analysis, overriding obsolete OVH restriction. Branch-only publication overrides main instruction.
