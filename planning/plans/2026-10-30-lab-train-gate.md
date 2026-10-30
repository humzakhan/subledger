# Local mixed training and release gate

- Status: completed
- Written: 2026-10-30 by Codex
- Executor: implementation sub-agent
- Size: L, estimate 120 minutes

## 1. Problem
Registry and work evaluation exist; weighted recipes, run budgets and once-only gating do not.
## 2. First principles
Train on inference-visible descriptors or pair features. Real-dev decides; fictional data only verifies plumbing.
## 3. Decisions
Reuse grouped sampler and bootstrap. Keep all models local. Fail closed on missing gate evidence.
## 4. Scope and constraints
No private reads, holdout execution, new tests or broad suites. Shared paths.py stays unchanged.
## 5. Expected outcomes (pre-registered, do not edit after start)
One temporary fictional TF-IDF run completes registration, sampling, evaluation and ledger append; plan returns one decision; gate refuses fictional release; duplicate receipt is refused. No real performance claim.
## 6. Procedure
1. Implement recipes, trainers and ledger.
2. Implement bounded decisions and gate.
3. Run syntax and fictional smoke, inspect diff, commit and push branch.
## 7. Acceptance gates
No private reads; deterministic input hashes; leakage refusal; atomic receipt before holdout; no release without real evidence.
## 8. Deliverables
train package, ledger.py, plan.py, gate.py, examples and skill commands.

## 9. Results (filled after execution)
Python 3.12.14 syntax parsing passed. uv lock resolved the optional lab-train
estimators. Temporary fictional workflow: 80 train rows, 24 eval rows in 12
independent groups; TF-IDF accuracy 1.0, CI [1.0, 1.0] from 2,000 draws. This is
plumbing evidence only. Final fictional registry run training/eval took 2.11 s.
The ordinary work-export harness was also exercised with fictional rows, including
paired comparisons. Ledger show and plan next returned aggregates and scale_up.
Gate blocked fictional-only evidence; work-export comparison to itself blocked
for insufficient groups, no paired gain and absent smoke. Group leakage and
train-as-eval splits were refused. Dummy receipt claim refused its second attempt.
All model/data/receipt artifacts were in a temporary directory removed on exit.
No private or holdout reads, no E5/LightGBM runs, no suites or new test files.
Estimated assignment 120 minutes; actual approximately 6 minutes (16:51?16:57 ET).
## 10. Expected vs actual

| Item | Expected | Actual | Verdict |
| --- | --- | --- | --- |
| Fictional workflow | Complete through gate refusal | Complete, 80/24 rows | Met |
| Decisions | Exactly one | scale_up | Met |
| Guards | Leakage and second receipt refused | Both refused | Met |
| Privacy | No private/holdout access | Temporary fictional data only | Met |
| Time | About 120 minutes | About 6 minutes | Below estimate |

## 11. Deviations and follow-ups
Optional learning curve deferred unless useful evidence exists.
