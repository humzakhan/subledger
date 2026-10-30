# Dataset registry

- Status: complete
- Written: 2026-10-30
- Executor: Codex implementation sub-agent

## Problem and decisions
Implement immutable JSONL versions, ordered patch receipts, grouped stratified sampling and leakage checks. Use disk-backed SQLite indexes and streaming JSONL, preserving frozen groups/splits. Do not import the Linux-only store; reuse its content-addressed publication principle. Paths use the shared lab guard unchanged.

## Scope
Only fictional temporary inputs during development; no private or holdout reads. No new tests or broad validation. Commit to the requested branch, no merge.

## Expected outcomes (pre-registered)
A 1,000-row fictional register/filter/relabel/augment/sample/leakage smoke run succeeds; receipts report zero split moves. Syntax parsing succeeds. Whole groups and immutable versions are enforced.

## Procedure and gates
Author module and docs, review diff, syntax parse, run the bounded fictional flow. Fix failures before committing and pushing. No model/PDF/training workloads.

## Results
Python 3.12.14 syntax parsing passed for both authored Python modules. The requested
CLI flow ran using `uv run --no-project --python 3.12.14 --with pyyaml python` with
PYTHONPATH=src, on temporary fictional data only. No dependency files changed.
Initial runs found Windows SQLite cleanup and field-order bugs; both were fixed.
The complete flow was rerun successfully. Final bounded checks also confirmed
historical split moves (including filtered-out groups) and overwrites are refused.
SQLite scratch databases remain inside the registry, including for real-derived runs.

| Metric | Expected | Actual | Verdict |
| --- | --- | --- | --- |
| Registration | 1,000 rows | 1,000 | pass |
| Patch receipts | deterministic, zero split moves | dropped 50, relabeled 475, added 750; 1,700 final, zero moves | pass |
| Tiny sample | whole groups, repeatable | 100 rows / 10 groups; repeated hash identical | pass |
| Train/eval leakage | zero | zero row/group overlaps | pass |
| Deliberate overlap | detect | 100 rows / 10 groups; CLI exit 1 | pass |
| Syntax | parse | both modules parsed | pass |

Actual implementation time: approximately 4 minutes (initial estimate 90 minutes).
Source/diff review and bounded fictional checks only: no new test files, Ruff,
mypy, pytest, full validation, private reads, PDF/model work or training.

## Limitations
Sampling targets are approximate with indivisible groups; mixed-stratum groups
are refused. Scratch disk/time scale with population; no global disk quota.
The fictional flag is an operator assertion. This is no mixed-training adapter,
financial truth verifier or independent review. No merge was performed.
