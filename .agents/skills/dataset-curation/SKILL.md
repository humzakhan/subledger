---
name: dataset-curation
description: Plan or review financial statement annotation, gold provenance, duplicate/group handling, frozen train/dev/test splits, and permission-checked dataset releases. Use for curation and release decisions; model output alone is never verified gold.
---

# Dataset curation

Orientation: read [NORTHSTAR](../../../NORTHSTAR.md) first, then [ROADMAP](../../../ROADMAP.md), [STATUS](../../../STATUS.md) and
[INDEX](../../../INDEX.md). Real-statement results decide; fictional
scores are smoke tests only.

Read [shared policy](../../../AGENTS.md) and the current
[dataset plan](../../../docs/dataset-plan.md). Private gold and statements stay
off the hosted coding workspace. Bootstrap contains no working annotation tool.

## Procedure

1. Inventory permitted slices and provenance without claiming unseen coverage.
   Separate originals/evidence, predictions, normalized results, reviewed labels,
   and release examples. Track access/training/redistribution permissions with
   evidence; unknown fails the relevant training/release gate.
2. Specify the annotation rubric before inspecting model predictions. Annotate
   blind first, verify critical fields against the visible document, and adjudicate
   disagreements with evidence. A second pass by the same person is recorded as
   single-annotator review. Neither schema validity nor reconciliation is gold.
3. Represent missing/ambiguous values explicitly, retain legitimate repeated rows,
   and distinguish transaction rows from headers/totals. Record source evidence,
   reviewer identity, revisions, unresolved issues, and rubric/contract versions.
   Never fabricate spans or merge account sections for convenience.
4. Identify correlation groups using source/object/near-duplicate information,
   account and period relationships, template family, parent truth record, and
   every derivative. Use opaque IDs in code reviews; private mapping stays local.
   Deduplication decisions retain an audit trail and original provenance.
5. Assign and freeze split groups before augmentation. All parent records and
   related render/scan variants stay together; correlated template families also
   stay together. Stratify observed slices where possible and document scarcity.
   Choose unseen-layout holdouts from metadata; freeze synthetic design before
   content inspection. Later test-informed changes invalidate the affected holdout.
6. Keep local private benchmarks out of released-model training/public datasets
   by default. A redacted sample is not automatically anonymous or releasable.
   Release only verified, permissioned examples with immutable hashes, versions,
   license/provenance notes, frozen splits, annotation procedure, and known gaps.

## Deliverable

A concrete curation decision, annotation/split design, or release assessment with
permission gates, evidence, grouping rationale, unresolved cases, and provenance.
Use actual verified counts; proposed sample budgets are not dataset inventory.
Do not approve labels automatically or tune using final holdout outcomes.

## References

Checked 2026-10-08. Annotation, grouping, and release rules above are project
design decisions, not guarantees from a library.

- [Repository dataset specification](../../../docs/dataset-plan.md)
- [Artifact/version boundaries](../../../docs/architecture.md)
- [Pydantic validation limitations](https://docs.pydantic.dev/latest/concepts/strict_mode/)
- [SQLite consistent snapshot guidance](https://www.sqlite.org/backup.html)

For real-data labels, tiers and mixed-training policy, follow the [playbook](../../../docs/playbook.md).
