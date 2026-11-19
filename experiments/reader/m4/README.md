# M4 Phase A statement layouts

The training renderer accepts a `Statement` with one to four account sections and writes one new PDF in a caller-owned staging directory. It returns input, layout, source, font and PDF hashes with byte and page counts. `Transaction.effect` is the signed balance effect. A chequing withdrawal is negative and a card charge is positive. Use `Decimal` from strings for effects, openings and original FX amounts. FX original and posted values keep separate currencies. An absent posting date is printed as an empty field when its column exists. Page ordering uses posting date when present and transaction date otherwise. The renderer prints fictional account suffixes and no synthetic row labels, seed identifiers or truth references.

| Family | Role | Structure |
| --- | --- | --- |
| `f01` | `seen_shared` | Signed ledger with opening and closing around the account register |
| `f02` | `seen_shared` | Banded register using separate debit and credit columns |
| `f03` | `seen_shared` | Compact amount-first register with short dates |
| `f04` | `seen_shared` | Dual-date detail table with transaction and posting columns |
| `f09` | `train_only` | Activity-day blocks with their own headings and repeated column labels |
| `f10` | `train_only` | Parallel registers. The earlier chronological segment occupies the left register. |
| `f11` | `train_only` | Label and value slips for individual transactions |
| `f12` | `train_only` | Transposed blocks. Fields are rows and each transaction occupies a column. |
| `f13` | `train_only` | Dedicated reverse-order sheets for each account |
| `f14` | `train_only` | Transaction register followed by a date-keyed closing-balance appendix |
| `f15` | `train_only` | Week and weekday grids containing transactions in their activity-date cells |
| `f16` | `train_only` | Combined activity across accounts with account and currency repeated on each transaction |

The shared layout descriptors match the M3 public registry's shapes, column positions and font IDs. The `shared_design_sha256` uses M3's canonical JSON representation. The `layout_sha256` additionally pins the M4 implementation, which has independent wording and pagination. M3 owns the reusable design inventory and checks structural relatives before M4 uses these designs in a corpus. The only seed keys here are the M4 train prefix `m4-reader-train-v1` and the disjoint smoke prefix `m4-reader-phase-a-smoke-v1`. These are provenance keys that stay out of the PDFs. The smoke fixtures and their derivatives are excluded from the corpus.

## Smoke run

From a local environment with the frozen core dependencies and working WeasyPrint native libraries, run the smoke script with `src` importable. Use a new scratch directory outside the checkout.

```sh
PYTHONPATH=src python experiments/reader/m4/smoke.py --out /path/to/new-m4-smoke-directory
```

The command runs one renderer subprocess at a time under a 120-second deadline and reopens each PDF to check its page count, extractable page headings and account suffixes. A failure leaves a receipt in the scratch directory and stops the run. The single-document renderer caps truth at 400 rows, planned and rendered pages at 12, HTML at 1 MiB and PDFs at 8 MiB. Dense or long shapes can hit the 12-page limit at fewer than 400 rows. The caller remains responsible for the worker deadline and staging resource bounds. Source hashes use LF-normalized text. PDFs record the actual render bytes.

On Windows Desktop, WSL Ubuntu ran the smoke with Python 3.12.14, uv 0.12.11, WeasyPrint 70.0 and pdfplumber 0.11.10. The frozen dependencies were available offline. The final run rendered 12 statements with 103 transactions across 15 pages. Every page had extractable native text and stayed within the expected page bounds. The local pdfium preview covered all 15 pages. The run exercised all eight language × currency × product combinations, account continuations, two-account layouts and FX lines. The receipts are committed with the audit. [Smoke receipts](../../../reports/m4/phase-a-smoke.jsonl)

## Phase B handoff

1. Pin M3's `schemas/reader/intake-v1.json`, `rows-v1.json` and `tools-v1.json` and the final `configs/reader/m3-exclusions-v1.json`. It must contain reusable f01–f04 hashes, all reserved family relatives and ancestor identities, reserved vocabulary, noise and question-template hashes and seed namespaces, and the M3 and bench-v1 evaluation content hashes and fingerprints. Use the frozen rows-v1 → bench-json-1 adapter and its legacy result receipt. Confirm M3's page separator, extractor options, window/continuation contracts, prompts and tokenizer/chat template.
2. Freeze a Phase B recipe and group manifest before making variants. Add four separate M4 dev layout families. Finish fresh truth, vocabulary, M4-only OCR presets and the offline OCR model/dictionary licence and hash inventory. Have the M3 custodian check the proposed layout hashes and structural relatives. The approved plan locates the recipe at `configs/reader/m4-data-v1.yaml`.
3. Build the 160-statement, 80-ledger-episode pilot using shared native/OCR intake, evidence-gated rows-v1 labels and code-executed tool targets. Pin all new question, reading and routing fixtures and prompts. Exercise unknown handling and the eight EN/FR × CAD/USD × card/chequing cells. Review 64 stratified input/target pairs with zero unresolved material defects before scale. Check actual parent, ledger, derivative and content hashes and fingerprints against the frozen exclusions and attach the custodian's overlap receipt.
4. Scale only after the pilot and all admission gates close. Use one renderer and one OCR worker with the plan's page, pixel, deadline, staging and job caps. Keep train/dev inputs and targets hash-linked with immutable split manifests and separate truth/evidence. Record failures and actual count/token mix, slice quotas and permissions in `reports/m4/data-report.md`.
