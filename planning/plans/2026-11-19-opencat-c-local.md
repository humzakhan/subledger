# Recipe C local hardware reproducibility

- Status: launched results pending
- Written: 2026-11-19 by Codex
- Executor: detached local Windows job
- Related: [scale report](../../reports/opencat/s3-data-scale.md)

## 1. Problem
Beam C adapter is unavailable locally; user requests a local adapter without cloud calls.

## 2. First principles
Reuse frozen public recipe C and evaluate identical E-dev-select episodes. Hardware reproducibility does not establish private-domain accuracy.

## 3. Decisions
Reuse scale_execute.py settings and pair ordering; 135,000 pairs, six-hour total deadline, 30-minute checkpoints, retain final adapter. No new data or hyperparameter search.

## 4. Scope and constraints
Local RTX 3080 Ti only; offline model loading, no spend/uploads/cloud calls. Read only frozen mix-pilot-v1, base model, E-dev-select v1 and Beam C predictions. Existing runs unchanged. No private, fresh, v7, public_ledgers or E-test access. No new tests or additional validation runs.

## 5. Expected outcomes (pre-registered, do not edit after start)
Exactly 135,000 trained pairs and a retained checkpoint. Approximately 3.5 hours training based on scale-job throughput (38,435 pairs/hour), plus scoring; hard total limit six hours. No expected accuracy direction: report local minus Beam C delta and CI90 for all top-1, k0 top-1, k0 R@3 and rename drop. No metric gate.

## 6. Procedure
1. Launch offline detached resumable training with 9 GiB allocator cap and approximately 85% duty pacing.
2. Score only frozen E-dev-select v1 (5,120 episodes, descriptions off).
3. Compare paired ledger-clustered bootstrap, 2,000 draws, seed 20261116; write metrics and report; commit explicit report/plan paths and push HEAD:main.

## 7. Acceptance gates
Operational completion requires exactly 135,000 pairs and full select coverage. Accuracy is observational, not a gate. Deadline or recovery exhaustion leaves incomplete state and retained artifacts.

## 8. Deliverables
Local runs/s3-c-local/checkpoint and metrics.json; reports/opencat/s3-c-local.md. Job state at runs/s3-c-local-job.json. Results appended after execution.

## 9. Results

Completed 135,000 pairs; see [report](../../reports/opencat/s3-c-local.md). Adapter retained locally.

## 10. Expected vs actual

| Expected | Actual | Outcome |
|---|---|---|
| 135,000 pairs | 135,000 | Complete |
| Four paired delta CI90s; no gate | See report | Measured |

## 11. Deviations and follow-ups

No additional validation runs. Hardware reproducibility only.
