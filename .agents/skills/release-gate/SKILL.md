---
name: release-gate
description: Gate a frozen candidate against current and GOAL bars on real-dev, then request one user-operated holdout confirmation and update benchmark records. Do not use for tuning.
---

# release-gate

Read [playbook](../../../docs/playbook.md), especially its shared skill execution
guard, and root AGENTS.md. Apply aggregates-only output and the holdout guard
before invoking anything. Refuse holdout paths/mixed roots without the explicit
release-gate `--allow-holdout` request; that future flag is not implemented by the
legacy commands below. Never open private files or review_holdout.csv in agent
context. Missing enforcement means stop, not bypass. Commands are source-inspected
WSL Python interfaces, not evidence of successful execution. No spend is authorized.

## Inputs and outputs

Require frozen candidate/current/baseline hashes, real-dev report, confirmed GOAL
bars, fictional smoke results and local holdout receipt store. Output aggregate
pass/fail evidence and updates to STATUS.md, docs/benchmarks.md and notebook.
Use real-eval for work scoring. Reject missing labels, CIs or slices as insufficient
evidence. Require baseline margin and absolute bars plus no smoke regression.

## Existing interfaces and missing pipeline

There is no release-gate CLI. Legacy extraction/validation accept --split holdout,
but have no --allow-holdout authorization or candidate release receipt interface;
do not invoke them as a release gate. Other label commands process both splits.

MISSING: candidate/current real-dev comparison against GOAL, machine-enforced
--allow-holdout gate with atomic once-per-candidate hash receipts (including
failures/partial attempts), local holdout scorer and aggregate publication review.
After the dev gate passes, only the user or this guarded local process may run
holdout once. Never inspect review_holdout.csv in agent context. An existing
candidate receipt refuses rerun. A failed holdout blocks release; do not tune on
it. Keep prior parser holdout receipts/history intact.

Until the gate exists, report readiness and missing evidence only. After a real
run, record exact population, hashes, CIs, bar status, smoke status and limitations;
never turn a plan or missing run into a scoreboard success.
