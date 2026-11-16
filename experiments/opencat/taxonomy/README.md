# OpenCat taxonomy bank (draft v1)

These versioned YAML files are **not frozen**. Opus audits the 300-row CSV before
rule revisions, re-audit and any freeze. No episode or split is created here.
The approved parent plan is `planning/plans/2026-11-16-open-cat-line.md`.

Each category has a stable draft cat_id, display label and description. Guide23
uses the guide's existing labels as IDs, preserving public-map-1 compatibility.
U is an explicit map result outside each target taxonomy, never Other/Part V by
default. Part V / Other expenses requires an identified operating purpose.
Tax maps describe expense kinds, not legal eligibility, deduction limits or
financial advice. Payroll/benefits remain taxonomy facts but are excluded by
new map rules, alongside transfers, subsidies, capital outlay and debt service.
Delaware/DC guide23 retains the required historical map without corrections;
its known limitations and nonexpense assignments remain inherited exceptions.

`guide23-v1.yaml` is derived from `docs/category-guide.md`. `schedc-v1.yaml`
uses the fetched **2026** IRS Schedule C: separate mortgage, vehicle-loan and
other interest lines; Part V rolls to 27b; home use is line 30. Totals and net
profit are not expense categories. `evidence/manifest.json` records the IRS
publisher URL, bytes and SHA-256. IRS material is US government work.

`t2125-v1.yaml` labels and descriptions are our own wording. Category names and
line numbers are facts; no CRA prose is reproduced. Attempts to retrieve the CRA
form page and 2025 PDF timed out on this host. The line-list draft therefore
requires publisher verification at audit, especially the separation of ordinary
expenses, capital cost allowance and business use of home. This is a recorded
provenance gap, not a successful download or a claim of CRA text licensing.

Native category lists preserve exact observed label spellings, including blank
labels. Their numbered IDs are draft IDs; inserting labels before freeze can
change them. `*-counts.json` are label-only inventories used to author the maps.
Toronto is `sealed_unseen: true`, `training_allowed: false`; only distinct label
counts were projected from its sealed file. No Toronto vendor or other field
was deserialized, printed, sampled, or included in the audit CSV. Its report
contains coverage percentages only. The input line buffer is transient and is
never logged; the projection regex extracts only the permitted native label.

NSI is pinned in `evidence/manifest.json`. The archive contains source brand JSON
and the BSD-3 license (also saved separately). No OSM place data is used.
NSI attribution: Name Suggestion Index contributors, osmlab/name-suggestion-index.
Retain `evidence/nsi-LICENSE.md` when distributing the derived alias index.
No Wikidata P452 cache was fetched.
