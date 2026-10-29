# Pilot render — 2026-10-25

Local WSL/Python 3.12.14; at most two workers plus coordinator. No commit/push or private-directory access.
Rendered all 3,963 truths: **3,414 clean PDFs, 2,526 capture PDFs, 4,285 CSVs, 652 package PDFs**; 549 truths are CSV-only.
Zero render failures or unrenderable truths. Original truths and world files were not edited by this worker.
Text round trips: **zero misses in every family**; CSV: **4,285/4,285 exact**, independently parsed across all 12 assigned dialects.
Captures: scan 640, photo 618, fax 684, rotated 584; all dimensions, page counts and clean-source links pass. Assignments yield 74.0% of PDFs, exceeding the plan's approximate 30%.

| Gate 5 family | Statements exact | Rows exact | Field mismatches |
| --- | ---: | ---: | ---: |
| amex_cc | 239/239 | 1,671/1,671 | 0 |
| tangerine_cc | 279/280 | 3,554/3,555 | 1 |
| tangerine_chq | 290/290 | 6,434/6,434 | 0 |

**Gate 5 FAIL:** `h00031-a2-s027`, one CAD 105.00 balance-transfer row: the unchanged parser classifies it as purchases instead of cash_advances. Its component checks fail; all 809 statement balance reconciliations pass, with zero unassigned words.
Determinism: **20/20** random clean PDFs have identical extracted text across two additional renders; byte identity was not required.
Render: **1,061.23 s**, sampled tree peak **714,112 KiB**. Verification plus nine receipt corrections/rechecks: **401.45 s**, tree peak **281,104 KiB**, worker high-water **103,848 KiB**. Docs occupy **683,757,837 bytes** (~652.1 MiB).
Nine zero-value payment receipt labels were corrected and rechecked; **no PDF bytes changed**. The full pass plus bounded correction is recorded in `reports/receipt_corrections.json`.
Every output has a hashed sidecar; document receipts commit staged artifacts atomically. Fonts are local/allowlisted, fetching is denied, pages/pixels and pending work are bounded.
Authoritative output reports: `synthetic/v3-pilot/reports/render_verify.json`, `render.json`, and `render_summary.md`; JSON includes all family/split counts. A concurrent `world_truth.py` alias edit was preserved and recorded against the frozen render provenance.
Deferred: capture OCR, human text judging, retained nonstatement rendering, unprinted fields, model/holdout gates. No Amex-header CSV was assigned; no Amex CSV transfer claim is made.

## R7 published rerender
All 3,963 statements rendered and verified: 3,414 clean PDFs, 1,204 captures (30.38% of all statements; seeded statement draw), 4,285 exact CSVs and 652 packages. All native text round trips and 809/809 Gate 5 statements pass; deterministic rerender sample 20/20. Zero final failures. Narrow descriptors preserve every character using bounded horizontal condensation; whitespace-normalized multiline descriptors retain their content.

## Honest descriptor candidate (unpublished)
All 3,963 statements render and verify, including 4,285 CSVs, 809 real-like statements and 20 deterministic rerenders. PAIEMENT and ONLINE CARD PAYMENT zero-value labels are recognized without altering truth or PDFs. Six capture-only simulated OCR transcripts are materialized by capture_ocr_edges.py (one O/0, l/1, S/5 or dropped-space edit each); ledger/image truth is untouched. Candidate reports hold full provenance. Publication withheld for actual Gate 4 failures.
