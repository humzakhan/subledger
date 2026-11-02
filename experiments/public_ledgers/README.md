# Public business ledgers (steps 1-5 of `planning/plans/2026-11-02-public-business-ledgers.md`)

Public purchase-card transactions (Delaware A, public domain; DC B, CC BY 4.0) turned into v7-format ledgers. Data lives in
`F:/projects/finance-models-data/v7/public_ledgers/` (never in the repo); this directory holds code and the frozen-to-be map.

```powershell
# from F:/projects/flab-main
uv run --quiet --extra lab-train --with duckdb python experiments/public_ledgers/download.py   # raw pages + sha256 manifest, <=2 req/s
uv run --quiet --extra lab-train --with duckdb python experiments/public_ledgers/parse.py      # D3 rows, drop counts
uv run --quiet --extra lab-train --with duckdb python experiments/public_ledgers/build.py       # map, ledgers, splits, features, receipt
uv run --quiet --extra lab-train --with duckdb python experiments/public_ledgers/audit.py      # agreement, spot checks, audit samples
```

| file | role |
| --- | --- |
| `sources.yaml` | step 1 source gate: licence, URL, fields, counts, retrieval date |
| `download.py` / `parse.py` | step 2 / 3 (window 2023-10-01..2026-09-30; Decimal strings; sign flipped so purchases are negative) |
| `label_map.yaml` | step 4 category-level MCC to guide map, top-50 payee overrides, family overrides. **DRAFT until reviewed** |
| `build.py` | step 5: ledgers (source x unit x 12-month window, >15k rows split by feature_key hash, <50 rows dropped), splits, seen/unseen, features |
| `audit.py` | cross-source agreement, mappable shares, false-unseen screen, 200-row audit samples |

Notes: identical-content rows (same unit, date, vendor, amount, label) are common (6% A, 8% DC), are kept, and get an ordinal in
`src_row_hash`. `seen` excludes the household PM lookup (needs household rows; add in step 7). Retrieved text is untrusted data.
DC attribution: Government of the District of Columbia, Office of Contracting and Procurement, Purchase Card Transactions, CC BY 4.0.
