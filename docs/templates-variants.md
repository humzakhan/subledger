# Templates and scan variants

Authored and source-reviewed only. **No code here has been executed** (no render,
PDF, Pillow, pdfium or tests), per the account restriction.

## Layout selection

- `layouts.layout_for(family_id, *, layout_name=None)` returns one of three
  packaged definitions: `ledger`, `banded`, `compact`. An explicit `layout_name`
  must match exactly, else `unknown_layout`. Without it, `fam-a/b/c` map as before.
- There is no mutable registry. Generic header and fact labels are unchanged, so
  the existing extractor and `align.py` still apply.
- `print_statement(truth, family_id=None, *, layout_name=None)` and
  `render_pdf(truth, out, *, family_id, layout_name=None, template_options=None)`.

## Native variation (`TemplateOptions`)

Allowlisted presets only: `margin_x` (narrow/standard/wide), `font_scale`
(small/base/large), `density` (tight/normal/loose), `header_repeat` (bool).
Top and bottom page margins are fixed, so alignment's body zone is stable.
Header repeat off gives multipage tables whose later pages have no header row;
`align.py` currently reports that as "table header not found" for those pages, so
use it only where that outcome is intended (or leave `header_repeat` true).
`template_options_from_profile(geometry)` snaps numeric profile values
(`margin_x_pt`, `font_scale`, `row_density`, `header_repeats`) to the nearest
preset. No HTML, CSS, fonts or images are accepted from a profile.

Bounds: at most 40 pages and 8 MiB of markup per render (400 rows fit). Text is
escaped by Jinja autoescape; the fetcher serves only hash-checked packaged fonts.

## Scan variants

`variants.scan_pdf(source, target, *, preset, seed, limits) -> dict`, presets
`clean-scan`, `compressed-scan`, `rotated-scan`, `cropped-scan`. Each page is
re-rasterized (pypdfium2), transformed (Pillow), JPEG-encoded and written by a
small streaming PDF writer to a new `target`. One bitmap is alive at a time.

- Per-page parameters derive from `sha256(version:seed:page)`; the result records
  angle, crop, pixel size, DPI, JPEG quality, noise, source/output hashes,
  `transforms_version` and library versions. No document text.
- Bounds: `limits.max_pages`, `limits.max_page_pixels` (worst-case estimated
  before rendering), 120M total pixels, bytes <= min(`max_pdf_bytes`,
  `max_worker_output_bytes`). Failures delete the partial target.
- Cropping may cut visible fields; those stay unresolved at alignment. Output is
  not claimed bit-reproducible across Pillow/pdfium versions.
