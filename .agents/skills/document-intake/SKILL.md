---
name: document-intake
description: Design, implement, or review native PDF and local OCR intake with page geometry, word/cell evidence, reading order, uncertainty, and bounded resources. Use for document classification or adapters in finlab/intake; do not use to label model predictions as gold.
---

# Document intake

Orientation: read [NORTHSTAR](../../../NORTHSTAR.md) first, then [ROADMAP](../../../ROADMAP.md), [STATUS](../../../STATUS.md) and
[INDEX](../../../INDEX.md). Real-statement results decide; fictional
scores are smoke tests only.

Read [shared policy](../../../AGENTS.md) and the evidence layer in
[architecture](../../../docs/architecture.md). Access only authorized nonprivate
development artifacts here. Private intake belongs to the isolated local runtime.

## Procedure

1. Preserve original bytes and their hash. Classify at page level: selectable
   text, scanned image, mixed, rotated, encrypted, malformed, or unsupported.
   Text presence alone does not prove usable reading order or complete evidence.
2. Start with pdfplumber native words/cells and geometry. Preserve raw lexemes,
   page boundaries, dimensions, and reading order. Record all Unicode/text
   transformations; keep raw text separately. Do not flatten columns blindly.
3. Define the canonical coordinate convention explicitly: page indexing, origin,
   units, rotation/crop transforms, and bounding boxes. Backend page numbering
   can differ. Stable evidence IDs must resolve within that artifact and tie back
   to its input/backend/options/version hash. Never infer boxes from plain text.
4. For measured scan/layout failures, compare the optional local Docling adapter.
   Declare OCR backend, language set, model/artifact hashes, options, and coordinate
   conversion. Prefetch approved weights separately; disable remote services and
   enforce network denial during private processing. Installed packages alone
   neither provide weights nor establish offline behavior.
5. Close each processed pdfplumber page cache and PDF/file resources. Bound file
   bytes, pages, raster dimensions/pixels, workers, native threads, RSS, and wall
   time. Run risky decoding/rendering in restricted worker processes with explicit
   termination/recovery; a future wait timeout does not kill a hung decoder.
6. Check wrapped rows, repeated headers, OCR/native disagreement, amount-column
   merges, accents, and missing text against visible fictional reference pages.
   Preserve disagreement and missing evidence as unresolved. Do not repair OCR
   silently or equate table recognition with a verified financial interpretation.

## Deliverable

An adapter design or scoped change plus evidence-field mapping, resource bounds,
failure states, and exact verification status. Separate native-intake quality from
OCR quality and later extraction-model quality. No gold labels, scores, or private
content in logs. During bootstrap, provide specifications/placeholders only.

## References

Checked 2026-10-08; compare current examples with the pinned backend.

- [pdfplumber page objects and cache closing](https://github.com/jsvine/pdfplumber)
- [Docling offline options and resource limits](https://docling-project.github.io/docling/usage/advanced_options/)
- [Shared technology notes](../../../docs/technology.md)
