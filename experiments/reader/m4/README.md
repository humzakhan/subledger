# M4 statement layouts and admission smoke

The training renderer accepts a `Statement` with one to four account sections and writes one new PDF in a caller-owned staging directory. It returns input, layout, source, font and PDF hashes with byte and page counts. `Transaction.effect` is the signed balance effect. A chequing withdrawal is negative and a card charge is positive. Use `Decimal` from strings for effects, openings and original FX amounts. FX original and posted values keep separate currencies. An absent posting date is printed as an empty field when its column exists. Page ordering uses posting date when present and transaction date otherwise. The renderer prints fictional account suffixes and no synthetic row labels, seed identifiers or truth references.

| Family | Role | Structure |
| --- | --- | --- |
| `f01` | `seen_shared` | Signed ledger with opening and closing around the account register |
| `f02` | `seen_shared` | Banded register using separate debit and credit columns |
| `f03` | `seen_shared` | Compact amount-first register with short dates |
| `f04` | `seen_shared` | Dual-date detail table with transaction and posting columns |
| `f10` | `train_only` | Parallel registers. The earlier chronological segment occupies the left register. |
| `f11` | `train_only` | Label and value slips for individual transactions |
| `f12` | `train_only` | Transposed blocks. Fields are rows and each transaction occupies a column. |
| `f13` | `train_only` | Dedicated reverse-order sheets for each account |
| `f14` | `train_only` | Transaction register followed by a date-keyed closing-balance appendix |
| `f16` | `train_only` | Combined activity across accounts with account and currency repeated on each transaction |
| `f17` | `train_only` | Successive debit and credit registers within each account, with dates on individual rows |
| `f18` | `train_only` | Three transaction tiles across, filled in posting order by row count |
| `f19` | `dev_only` | A full-width description line over the numeric/date line for each transaction |
| `f20` | `dev_only` | Facing numeric and narrative registers aligned by row position |
| `f21` | `dev_only` | Consecutive account tables share sheets and keep their own headings and continuation |
| `f22` | `dev_only` | Delimited inline transactions in a continuously wrapping register |

The shared layout descriptors match the M3 public registry's shapes, column positions and font IDs. The `shared_design_sha256` uses M3's canonical JSON representation. The `layout_sha256` additionally pins the M4 renderer and template, which have independent wording and pagination. The recipe assigns separate train, dev, pilot and smoke seed namespaces. These keys stay out of the PDFs. The smoke fixtures and their derivatives are excluded from the corpus.

Phase A `f09` activity-day blocks and `f15` date-cell calendars are retired.
`f17` partitions by product-aware debit or credit and preserves chronology
within each register. `f18` assigns one tile per transaction. The `f14` appendix
contains closing balances only, separate from the primary transaction table.

## Smoke run

From a local environment with the frozen core dependencies and working WeasyPrint native libraries, run the smoke script with `src` importable. Use a new scratch directory outside the checkout.

```sh
PYTHONPATH=src python experiments/reader/m4/smoke.py --out /path/to/new-m4-smoke-directory
```

The command checks the recipe pins and renders its 12 distinct statements twice
with independent workers and Python hash seeds. It uses the shared native
intake with its 10-page cap. Each render worker has a 120-second deadline.
Completed fixture receipts stay in scratch if a later fixture fails. The
renderer caps truth at 400 rows, planned and rendered pages at 12, HTML at
1 MiB and PDFs at 8 MiB. Dense or long shapes can reach those caps sooner.
WeasyPrint 70.0 sets a fixed producer. The template supplies a fixed creation
date and the renderer embeds whole verified fonts to avoid the fontTools
subsetting timestamp path. The compared bytes are specific to the local
renderer and native libraries.

The scratch request records the planned layout descriptors, exact PDF and
raw intake hashes, and normalized content fingerprints. Its file entries are
relative to the scratch `first/` directory. This lets the custodian recompute
hashes if their checker uses a different descriptor projection. The tracked
M3 source contains the statement fingerprint and canonical serialization.
The private overlap checker is identified by its SHA-256 in the tracked
receipt. [Admission request](../../../reports/m4/admission-request.json)

The default command fails before rendering if the working exclusion file
differs from the requested frozen pin. To reproduce the historical-pin smoke,
export the exact exclusion blob from `9b0694e` to scratch and pass its path
using `--exclusions`. Coordinate the active exclusion revision with the
custodian before any pilot.

The historical Phase A run rendered 12 statements with 103 transactions
across 15 pages. It included the two retired layouts. Its receipts remain an
exclusion and provenance record. [Phase A receipts](../../../reports/m4/phase-a-smoke.jsonl)

## Phase B handoff

1. Pin M3's `schemas/reader/intake-v1.json`, `rows-v1.json` and `tools-v1.json` and the final `configs/reader/m3-exclusions-v1.json`. It must contain reusable f01–f04 hashes, all reserved family relatives and ancestor identities, reserved vocabulary, noise and question-template hashes and seed namespaces, and the M3 and bench-v1 evaluation content hashes and fingerprints. Use the frozen rows-v1 → bench-json-1 adapter and its legacy result receipt. Confirm M3's page separator, extractor options, window/continuation contracts, prompts and tokenizer/chat template.
2. The [frozen recipe](../../../configs/reader/m4-data-v1.yaml) assigns 12 train and four dev families, group allocations and independent M4-only degradation presets. The M3 custodian checks the request against the active exclusions. Before generating any pilot groups, close the training truth, vocabulary, prompt and fixture pins and permissions, and the offline OCR bundle's exact permissions and hash inventory. Materialize the group allocations before augmentation.
3. Build the 160-statement, 80-ledger-episode pilot using shared native/OCR intake, evidence-gated rows-v1 labels and code-executed tool targets. Pin all new question, reading and routing fixtures and prompts. Exercise unknown handling and the eight EN/FR × CAD/USD × card/chequing cells. Review 64 stratified input/target pairs with zero unresolved material defects before scale. Check actual parent, ledger, derivative and content hashes and fingerprints against the frozen exclusions and attach the custodian's overlap receipt.
4. Scale only after the pilot and all admission gates close. Use one renderer and one OCR worker with the plan's page, pixel, deadline, staging and job caps. Keep train/dev inputs and targets hash-linked with immutable split manifests and separate truth/evidence. Record failures and actual count/token mix, slice quotas and permissions in `reports/m4/data-report.md`.
