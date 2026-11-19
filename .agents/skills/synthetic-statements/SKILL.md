---
name: synthetic-statements
description: Design or review fictional statement truth records, HTML/CSS templates, PDF rendering, scan variants, and alignment to parser-produced evidence. Use for synthetic dataset design; preserve split isolation and never copy private financial content.
---

# Synthetic statements

Orientation: read [NORTHSTAR](../../../NORTHSTAR.md) first, then [ROADMAP](../../../ROADMAP.md), [STATUS](../../../STATUS.md) and
[INDEX](../../../INDEX.md). Real-statement results decide; fictional
scores are smoke tests only.

Read [shared policy](../../../AGENTS.md) and synthetic/split rules in
[dataset plan](../../../docs/dataset-plan.md). The bootstrap has no generator;
rendering workloads remain subject to execution permission.

## Procedure

1. Define fictional numeric truth in code before layout generation: accounts,
   product semantics, currencies/precision, dates, transactions, fees and balances.
   Use exact Decimal strings and seeded record generation. Arithmetic belongs
   to code, with checks independent of rendered/extracted outputs.
2. Assign correlation/split groups before making variants. Keep parent records
   and related template families/derivatives together. Freeze template design
   before final-holdout content inspection. Holdout-informed changes must be
   recorded as contamination and cannot preserve an unseen-layout claim.
3. Build reviewed HTML/CSS templates with semantic tables, explicit print/page
   styles, local licensed fonts/assets, and escaped text (including templates
   constructed from strings). Do not use raw untrusted HTML/CSS as templates or
   fetch arbitrary URLs/files. Restrict WeasyPrint assets to an allowlisted local
   root with path/symlink checks, deny network access, and bound worker resources.
4. Vary EN/FR accents, number/date conventions, ordinary/U+00A0/U+202F spaces,
   currency precision, multiple account sections, columns, repeated headers,
   wrapped descriptions, fonts, page breaks, and actual PDF text reading order.
   Include mixed text/image pages. Cosmetic raster noise alone is insufficient
   to simulate native-PDF reading-order and table-structure failures.
5. Produce actual PDFs and pass them through the same intake adapter as real
   documents. Align truth to evidence extracted from rendered output; never
   invent bounding boxes or substitute manually authored text for PDF evidence.
   Keep answer sidecars, parent IDs, and generator-only fields out of model input.
6. Scan derivatives may add rotation, compression, noise, and cropping under
   bounded dimensions. If information disappears, visible-input targets mark it
   unresolved; retain full source truth separately for end-to-end loss accounting.
7. Record seed, generator/template/backend versions, fonts/assets, options, parent
   links, hashes, and transformation parameters. Distinguish repeatable record
   generation from renderer/OCR/model bitwise reproducibility.

## Deliverable

A fictional truth/template/variant specification or later scoped generator change
with provenance, permissions, split controls, evidence alignment, and limitations.
Never claim synthetic coverage proves real-bank accuracy or represents authentic
bank-issued statements. Private customer content is not a generation prompt.

## References

Checked 2026-10-08. Compare renderer APIs/support with the locked version.

- [Jinja autoescaping](https://jinja.palletsprojects.com/en/stable/api/#autoescaping)
- [WeasyPrint fetchers and security](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#security)
- [W3C paged media](https://www.w3.org/TR/css-page-3/)
- [Technology notes](../../../docs/technology.md)
