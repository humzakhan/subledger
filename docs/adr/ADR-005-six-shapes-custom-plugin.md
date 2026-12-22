# ADR-005 Six shapes plus a custom-shape plugin

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner (`plans/planning-brief.md`, section 5)
- Serves: OUT-02
- Related: ADR-006, ADR-016, ADR-019, RISK-07, R-01 (F-01-07)
- Amended: 2026-12-21 by `plans/planning-brief.md` section 14, D8 (see Amendment below)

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

## Amendment (D8, 2026-12-21)

R-01 (F-01-07) found that six shapes were frozen before a second shape was built,
and that storage, split and scoring assumed one row in and one label out, which
Extract, Match and Detect do not satisfy. The decision above is amended as
follows. The rest of the ADR stands.

1. **A shape is defined by its scoring contract**, not by its name. The contract
   states the unit of evaluation (a record, a document of records, a candidate
   set), the alignment rule between predictions and labels, and the per-field
   comparator.
2. **Build order.** Classify is built first (M0). Extract follows (M1). Match,
   Detect, Transform and Explain stay as roadmap names, with no recipe, until a
   preset needs them. The task-spec loader validates every shape name but
   implements Classify only. It returns `E_SHAPE_NOT_IMPLEMENTED` for the others.
3. **The set closes at M3.** At the M3 review the shape set is fixed. Before then,
   adding or changing a shape is allowed through a spec change. After it, a new
   shape needs a new ADR.
4. **No plugin hook in M0.** The custom-shape plugin arrives with the first task
   that does not fit the built shapes. When it does, plugin metric code stays out
   of the scorer process's trusted path (ADR-006, ADR-017).
5. The ladders in `docs/architecture/overview.md` are candidates for shapes not
   yet built, not commitments.
