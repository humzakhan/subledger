# Local merchant review tool

- Status: complete
- Written: 2026-10-30 by Codex
- Executor: implementation sub-agent
- Related: src/finlab/lab/review/README.md

## 1. Problem
The category queue needs a local user review interface.
## 2. First principles
Only explicit human decisions approve labels; merchant grouping reduces effort.
## 3. Decisions
Use stdlib HTTP, loopback, session tokens and byte-preserving CSV edits.
## 4. Scope and constraints
Never inspect private data or holdout queues. Import shared paths unchanged.
## 5. Expected outcomes (pre-registered, do not edit after start)
One fictional HTTP decision updates only selected review fields; original backup
and unchanged CSV bytes survive. Holdout paths are refused. No suites or new tests.
## 6. Procedure
1. Implement bounded queue loading, grouped UI and atomic saves.
2. Check syntax and exercise fictional fixture with urllib.
3. Review diff, document results, commit and push branch without merging.
## 7. Acceptance gates
Fix failures before publication; no real-data validation claims.
## 8. Deliverables
Review package, README, skill/index links and branch commit.
## 9. Results (filled after execution)
Python 3.12.14 AST parsing passed. Temporary fictional_step4 roots exercised HTTP GET/POST, one selected row, apply_review import (updated=1), exact untouched token preservation, backup identity, stale writes, holdout refusal, multiline quoted CSV, group decisions and stats CLI. No private input or holdout queue read. No Ruff/mypy/pytest or new test files.
## 10. Expected vs actual
| Metric | Expected | Actual | Verdict |
| --- | --- | --- | --- |
| Explicit fictional save | Selected fields only | Confirmed by CSV/token checks | Pass |
| Backup | Original bytes | Exact match; one per session | Pass |
| Guards | Refuse holdout/stale writes | Both refused | Pass |
| Application contract | apply_review accepts | One update imported | Pass |
## 11. Deviations and follow-ups
No real-data or browser visual validation. Estimated M / 60–90 minutes; actual about 7 minutes. Published on the requested branch, not main; no merge.
