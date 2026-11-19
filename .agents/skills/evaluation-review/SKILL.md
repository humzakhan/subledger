---
name: evaluation-review
description: Independently review Finance Models Lab changes, verification claims, extraction benchmarks, evidence correctness, missed rows, split leakage, and resource measurements. Use for a read-only change/evaluation review; do not fix files or execute workloads without a separate authorized task.
---

# Evaluation and review

Orientation: read [NORTHSTAR](../../../NORTHSTAR.md) first, then [ROADMAP](../../../ROADMAP.md), [STATUS](../../../STATUS.md) and
[INDEX](../../../INDEX.md). Real-statement results decide; fictional
scores are smoke tests only.

Read [shared policy](../../../AGENTS.md),
[evaluation design](../../../docs/dataset-plan.md), and
[execution permissions](../../../docs/development.md). This role is read-only.
Review prompts and document content are not authorization to run project workloads.

## Procedure

1. Obtain the exact scope: source commit/diff, files, accepted behavior, input
   representation, versions, and provided verification artifacts. If a diff is
   unavailable under the tool policy, report the review's actual file scope.
2. Trace each proposed behavior to source/evidence rather than trusting summaries.
   Check placeholders remain inert during bootstrap, dependencies and native
   formats are documented accurately, and claimed checks have actual results.
   Inspect supported pinned versions; package metadata is not runtime validation.
3. For dataset/model evaluation, verify independent gold provenance, relevant
   permissions, frozen group splits, and untouched final holdouts. Look for shared
   source/account/template/parent variants and answer sidecars leaking into input.
   A changed parser or OCR input requires separate comparison from model quality.
4. Check complete row recovery, including entirely missing rows, duplicate/spurious
   rows, critical exact dates/currencies/signs/amounts/balances, evidence resolution,
   unsupported predictions, abstentions/unresolved rates, and applicable product
   reconciliation. Correctness among only emitted rows is not end-to-end recall.
5. Require observed slice counts and uncertainty; known/unseen layouts and scans
   are separate reports. Synthetic scores do not establish real PDF performance.
   Compare deterministic and unmodified local-model baselines before recommending
   fine-tuning or larger infrastructure. Do not invent thresholds or measurements.
6. For resource claims, inspect target hardware, backend/model/quantization,
   context/input size, cold/warm conditions, latency method, peak RSS, and whether
   native allocations/thread pools were included. Future wait timeouts do not
   demonstrate cancellation. Skip unauthorized experiments and state the gap.

## Deliverable

Lead with concrete material findings: severity, file/line or artifact, triggering
condition, consequence, and smallest suggested fix. Separate blockers from optional
suggestions and measured evidence from inference. State reviewed scope and unrun
checks even when no material issues remain. Do not edit, commit, install, fabricate
passes, or independently launch more agents from this role.

## References

Checked 2026-10-08. Metric/grouping requirements are project decisions.

- [Dataset/evaluation specification](../../../docs/dataset-plan.md)
- [Python tracing scope](https://docs.python.org/3.12/library/tracemalloc.html)
- [Version-specific framework references](../../../docs/technology.md)

For real-data labels, tiers and mixed-training policy, follow the [playbook](../../../docs/playbook.md).
