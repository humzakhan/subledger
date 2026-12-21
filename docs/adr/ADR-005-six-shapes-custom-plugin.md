# ADR-005 Six shapes plus a custom-shape plugin

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner (`plans/planning-brief.md`, section 5)
- Serves: OUT-02
- Related: ADR-006, RISK-07

## Context

OUT-02 says a new accounting task needs no new core code. That requires a small,
fixed set of task types, each with a known data build, training method, metric
and ladder of models. Too few types force every task to be a special case. Too
many make the core a pile of one-offs. Most accounting model tasks reduce to a
small set of input and output forms.

## Options considered

| Option | For | Against |
|---|---|---|
| A. Six shapes (Extract, Classify, Match, Detect, Transform, Explain) with recipes, plus a declared custom-shape plugin | Covers the planned presets. Each shape has a testable contract and metric. The escape hatch contains oddities | Six may not be the right six (RISK-07). A plugin is a way to dodge the rules |
| B. One generic "prompt to text" task | Maximum flexibility | No metric, no checks, no ladder. Everything is bespoke. Hard to prove quality |
| C. A bespoke module per task | Best fit per task | Violates OUT-02. Cost grows with every task |
| D. Plugin system only, no built-in shapes | Open | No defaults. Presets need the engineer agent. The planner has nothing to plan with |

## Decision

Adopt **six shapes**. Each is a recipe family:

| Shape | Input to output |
|---|---|
| Extract | document to structured JSON |
| Classify | item to label |
| Match | pair to score (rerankers live here) |
| Detect | items to flags with reasons |
| Transform | facts to entries that must balance |
| Explain | numbers to grounded text |

A **recipe** defines a shape's data build, training method, metric defaults and
model ladder. A **custom-shape plugin** is a declared escape hatch: a package
that supplies the same pieces for a shape the six do not cover (input and output
schemas, data build, metric, checks, ladder).

Rules for the plugin path:

- A custom shape declares its metric and at least one deterministic check, or it
  states plainly that it has none (as Explain does for quality).
- It is flagged `unvetted` in the registry and in reports until a reviewer
  clears it. Unvetted shapes cannot ship in an official preset.
- The core contains no logic specific to any one custom shape.

## Consequences

- The task spec's `shape` field has a fixed vocabulary plus a plugin reference.
- The planner and scorer work from shape metadata, not task names.
- RISK-07 is tracked. The early-warning signal is the share of drafted tasks that
  need a plugin (see OUT-02's counter-metric). If it is high, revisit this ADR.
- Explain has no deterministic proof of quality. Its gate says so, and combines a
  model judge with human spot checks. Checks can still prove that every number in
  the text matches the input facts.
- Presets in M1 and M3 cover Extract, Classify, Match and Detect. Transform and
  Explain recipes are specified but have no preset until later.
