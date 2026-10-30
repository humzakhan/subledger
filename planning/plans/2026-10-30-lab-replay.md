# Chronological categorizer replay

- Status: done
- Written: 2026-10-30 by Codex
- Executor: implementation sub-agent
- Related: src/finlab/lab/evaluate/README.md

## 1. Problem
Component accuracy does not measure repeated user questions or silent errors.

## 2. First principles
Only reviewed work labels may simulate user answers. Automatic errors never teach memory.

## 3. Decisions
Replay cycles in ascending cycle/date order with immediate merchant memory. Bootstrap observed cycle totals, conditional on the realized history.

## 4. Scope and constraints
New replay module and documentation. Shared paths unchanged. Fictional verification only; no private files, holdout, new tests or suites.

## 5. Expected outcomes (pre-registered, do not edit after start)
Five default stacks; ask_everything asks once per reviewed row; memory reuses immediate answers; thresholds reject low confidence; reports contain aggregates only. Syntax and fictional exercise succeed, otherwise fix before handoff. No real performance expectation.

## 6. Procedure
1. Reuse evaluation loaders, adapters, error shapes and bootstrap.
2. Implement replay CLI/API and document semantics.
3. Run syntax and fictional comparisons; inspect diff; commit and push branch.

## 7. Acceptance gates
No identifiers/descriptors in output. Work guards before reads. No silent-error learning. No real-data claims.

## 8. Deliverables
Replay module, pointers, fictional verification record, branch commit.

## 9. Results (filled after execution)
Python 3.12.14 AST parsing passed. Streamed fictional exercise (no test files)
used fictional_step4.tx under the designated synthetic fixture root:
`F:/projects/finance-models-data/synthetic/real-extract-step4-dev/replay-t41f51u0`
(local, not in repo). 18 reviewed / 19 all rows, three statement cycles. Questions:
memory+rules 3; model .5/.7/.9: 0/1/2; ask_everything 18. Silent errors:
0/6/6/0/0 respectively. Callable and CLI aggregates matched. Immediate memory,
cumulative curve, no-model fallback, persistent remembered errors and content-free
reports checked. Holdout filename and split were refused without file access.
NaN threshold refused. No private inputs, inference, new tests or suites used.
CLI report SHA256: 800b2f1ce500ab7ba90fb7e66aced333c6b9ae9aad06850fd2fda692cba533cc.
Source review covered replay code and documentation; no independent review or
real-data performance claimed. Bootstrap is conditional on realized history.

## 10. Expected vs actual
| Metric | Expected | Actual | Verdict |
| --- | --- | --- | --- |
| Default stacks | 5 | 5 | met |
| Ask upper bound | reviewed rows | 18/18 | met |
| Immediate memory | reuse within cycle | 3 total baseline questions, zero repeats | met |
| Silent-error learning | none | two subsequent remembered errors persisted | met |
| Reports and guards | aggregates/work only | CLI/API agreement and guard checks passed | met |
| Verification | syntax + fictional only | completed; no suites | met |

## 11. Deviations and follow-ups
Branch only, per user instruction; no merge to main.

Implementation elapsed time: approximately 3 minutes (estimate: 60–90 minutes).
