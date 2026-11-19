---
name: release-gate
description: Gate a frozen candidate against current and GOAL bars on real-dev, then request one user-operated holdout confirmation and update benchmark records. Do not use for tuning.
---

# release-gate

Orientation: read [NORTHSTAR](../../../NORTHSTAR.md) first (Tickmark Open v0). This skill serves the **private real-data line**: anything trained on real rows stays local and never enters released weights (D-009, D-014). "GOAL bars" below means the [archived goal](../../../docs/archive/goal-2026-10-30.md).

Read [playbook](../../../docs/playbook.md), especially its shared skill execution
guard, and root AGENTS.md. Apply aggregates-only output and the holdout guard
before invoking anything. Refuse holdout paths/mixed roots without the explicit
release-gate `--allow-holdout` request; that flag exists only on the gate CLI. Never open private files or review_holdout.csv in agent
context. Missing enforcement means stop, not bypass. Commands are source-inspected
WSL Python interfaces, not evidence of successful execution. No spend is authorized.

## Inputs and outputs

Require frozen candidate/current/baseline hashes, real-dev report, confirmed GOAL
bars, fictional smoke results and local holdout receipt store. Output aggregate
pass/fail evidence and updates to STATUS.md, docs/benchmarks.md and notebook.
Use real-eval for work scoring. Reject missing labels, CIs or slices as insufficient
evidence. Require baseline margin and absolute bars plus no smoke regression.

## Guarded gate commands

See [gate contract](../../../src/finlab/lab/train/README.md#release-gate) for report
schemas and provenance requirements.

```powershell
python -m finlab.lab.gate $CANDIDATE_MANIFEST --current $CURRENT_MANIFEST --smoke-candidate $SMOKE --smoke-current $CURRENT_SMOKE
```

Optional replay: supply both `--replay-candidate $REPLAY` and
`--replay-current $CURRENT_REPLAY`. Missing evidence blocks. The gate re-scores
both artifacts on identical real-dev inputs, requires GOAL bars and paired gains,
and checks frozen fictional smoke and replay for regressions. Fictional-only
manifests cannot pass. It prints a STATUS row suggestion; it edits no scoreboard.

Only after dev passes, the user-operated local process may add:
`--allow-holdout --holdout-root $FROZEN_HOLDOUT_EXPORT`. This is a separate
holdout-only export in harness format, never the mixed original root. The gate
creates lab_root()/holdout-receipts/<candidate_sha>.json using O_EXCL **before**
reading any holdout input. Existing, failed or partial receipts all refuse rerun.
Output is aggregate only. No agent invocation on real holdout is permitted.
Never remove a receipt to retry or tune on a failed confirmation.
