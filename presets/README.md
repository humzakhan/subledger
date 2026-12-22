# Presets

This directory will hold presets. Nothing is built yet. A preset is a packaged
common task, so that an accountant can train a useful model without writing a task
spec. Contract: SPEC-014. Outcomes: OUT-02, OUT-07.

## What a preset contains

| Part | Description |
|---|---|
| Task spec | `task.yaml` for the task: shape, schemas, checks, metric and gate thresholds, limits, privacy class, teacher, budget |
| Checks | The deterministic checks the task needs (for example balance reconciliation) |
| Recipe | Data build, training method, metric defaults and model ladder, or a reference to a shape's default recipe |
| Starter model (optional) | A model trained by the project on synthetic or public data. Optional, labelled `smoke`, never a requirement. The user's own history is the main label source. When present: its score, lineage and licences |
| Importers | Readers for the common input formats |
| Review layout hints | How the review screen shows an item for this task |
| Fixtures | Synthetic data for tests. Never real client data |

A preset contains no real client data and no code beyond declared importers and
checks (declarative where possible).

## Planned presets

| Milestone | Preset | Shape |
|---|---|---|
| M1 | Statement to transactions | Extract |
| M1 | Transaction categorisation | Classify |
| M3 | Bank reconciliation | Match |
| M3 | Invoice and receipt extraction | Extract |
| M3 | Sales tax code (GST, QST, HST, US) | Classify |
| M3 | Duplicate payments | Detect |
| M3 | Vendor cleanup | Match |

The brief's milestone table says "four more presets" while its section 10 lists five.
The roadmap uses the five ([plans/roadmap.md](../plans/roadmap.md)).

## Rules

- A starter model's score on synthetic data is a smoke test (`evidence: smoke`). A preset is "done" only
  when it meets its gate on a real holdout (OUT-01).
- Training inputs are built from the same input path as production (RISK-01).
- Adding a preset needs no core change (OUT-02). If it does, write a finding.
- A starter model's base model must allow redistribution of derived adapters
  ([ADR-011](../docs/adr/ADR-011-apache-2-no-agpl.md)).
- Preset names, descriptions and metadata are data and are never placed in an agent's
  instructions.
