# Presets

This directory holds the packaged tasks. They let you start training without
writing a task spec. See the [preset contract](../docs/spec/SPEC-014-presets-model-packs-desktop.md).

## Built presets

Four Classify recipes, each in `<id>/preset.yaml` and `<id>/task.yaml`:
`transaction-categorisation`, `sales-tax-code`, `business-or-personal` and
`capitalise-or-expense`. Train these presets from labelled rows. The packages
contain task specs and ship no starter model.

Run `uv run --locked --no-dev subledger preset list` to see the presets and what
your machine can train. The [synthetic quickstart](../docs/exercises/synthetic-quickstart.md)
shows how to install a preset into a project with `task new --recipe` and generate
matching data. The synthetic tax and capitalisation labels are fictional and
provide no tax or accounting advice.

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

Planned work includes statement, invoice and receipt extraction, bank
reconciliation, duplicate payment detection, vendor cleanup and jurisdiction-specific
sales tax coverage. Transfer matching is available as an
[example task](../tasks/examples/match-transfers/). See the
[roadmap](../plans/roadmap.md) for milestone criteria.

## Rules

- A starter model's score on synthetic data is a smoke test (`evidence: smoke`). A preset is "done" only
  when it meets its gate on a real holdout (OUT-01).
- Training inputs are built from the same input path as production (RISK-01).
- Adding a preset needs no core change (OUT-02). If it does, write a finding.
- A starter model's base model must allow redistribution of derived adapters
  ([ADR-011](../docs/adr/ADR-011-apache-2-no-agpl.md)).
- Preset names, descriptions and metadata are data and are never placed in an agent's
  instructions.
