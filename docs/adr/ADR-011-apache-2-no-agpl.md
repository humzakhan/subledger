# ADR-011 Apache-2.0, no AGPL dependencies

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner (`plans/planning-brief.md`, section 3 constraint 6)
- Serves: OUT-07, OUT-08
- Related: ADR-001, RISK-11

## Context

The project is meant to be released openly (M7), embedded in a desktop app and
extended by third-party backends and presets. Licensing must not block that.
AGPL's network clause makes it a problem for a product that bundles libraries into
an app and could be offered as a service. PyMuPDF is AGPL (or commercial) and is a
common PDF library choice.

## Options considered

| Option | For | Against |
|---|---|---|
| A. Apache-2.0, ban AGPL dependencies, record each model's licence | Permissive, with a patent grant. Safe for bundling. Encourages community presets and backends | Cannot use some capable libraries (PyMuPDF) |
| B. MIT | Simple | No patent grant |
| C. AGPL | Strong copyleft | Blocks adopters and embedding |
| D. Allow AGPL dependencies in optional extras | More tools | Contaminates distribution paths. Hard to police |

## Decision

- The project is licensed **Apache-2.0**.
- **No AGPL dependency**, direct or transitive, including optional extras and
  desktop bundles.
- **PyMuPDF is banned.** Use **pypdfium2** and **pdfplumber** for PDF work.
- GPL-family dependencies are denied by the scan. An exception needs its own ADR before use.
- A CI **dependency licence scan** reads the licence metadata of every locked package and fails on AGPL or GPL, and on an unknown licence that is not on a reviewed allowlist. It replaces a list of package names (D12). New dependencies are checked when added.
- The **model registry records each model's licence**. Base models with licences
  that bar redistribution of derived adapters or commercial use cannot be used in
  project-distributed starter models (optional, `smoke`-labelled) or official presets. A user may still use
  such a model locally on their own task, after the registry shows the licence.

## Consequences

- PDF extraction quality depends on pypdfium2, pdfplumber and OCR rungs rather
  than PyMuPDF. If this proves insufficient, the answer is a new ADR, not an
  exception.
- Model licences are a first-class registry field and a gate for presets and model
  packs (RISK-11).
- Contributors sign off on Apache-2.0 by contributing. A contribution policy is
  written before the M7 release.
- A `NOTICE` file and a third-party licence report are generated at release.
