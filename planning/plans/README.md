# Plans: expectations before, results after

Every non-trivial piece of work (dataset patch, rebuild, training run, evaluation
change) gets one plan file here, **before** the work starts.

## Convention

- File name: `YYYY-MM-DD-<short-slug>.md`, using the date the plan was written.
- Copy [`TEMPLATE.md`](TEMPLATE.md). Keep the section order.
- The plan is written so it can be handed to a coding agent as its prompt.
  It names paths, inputs, constraints, procedure, acceptance gates and outputs.
- **Expected outcomes are pre-registered.** Numbers and ranges are written before
  any run. Once work starts, never edit the "Expected outcomes" section. Record
  changes in "Deviations" instead.
- When the work ends, the executor fills in "Results" and "Expected vs actual",
  sets the status, and commits the plan file to `main`.
- A failed or abandoned plan is still committed with its results. Negative
  results are evidence.
- Results quote real artifacts by path and hash. Never paste private statement
  content, real descriptors or account details into a plan.

## Status values

`draft` → `ready` → `in-progress` → `done` | `failed` | `abandoned`

## Index

| Date | Plan | Status |
| --- | --- | --- |
| 2026-10-27 | [Categorizer patch 1: realistic merchant names, shared across splits](2026-10-27-categorizer-patch.md) | failed (Round 2) |
| 2026-10-27 | [Categorizer patch 2](2026-10-27-categorizer-patch-2.md) | failed |
| 2026-10-27 | [Categorizer patch 3](2026-10-27-categorizer-patch-3.md) | failed |
| 2026-10-27 | [Zero-shot local LLM categorizer fallback](2026-10-27-categorizer-llm-fallback.md) | failed |
| 2026-10-27 | [Places reference database and taxonomy v2](2026-10-27-places-reference-taxonomy.md) | failed |
| 2026-10-27 | [Categorizer dataset v4](2026-10-27-categorizer-dataset-v4.md) | done |
| 2026-10-31 | [v5 dataset: diagnose, merchant keys, maybe generate](2026-10-31-v5-dataset.md) | in-progress |
| 2026-11-14 | [rc3 r2: burden metric, replay, levers](2026-11-14-rc3.md) | abandoned (superseded) |
| 2026-11-14 | [rc3 v2: 80% silent at 95%, pilot first](2026-11-14-rc3-v2.md) | closed at checkpoint A |
| 2026-11-15 | [rc3 v3: precision and better suggestions](2026-11-15-rc3-v3.md) | done, gates missed |
| 2026-11-16 | [Open categorizer line v1](2026-11-16-open-cat-line.md) | approved |
