# v7 ledger simulator (fictional; public Overture + lexicon inputs only)

Plan: `planning/plans/2026-11-02-v7-ledger-dataset.md` (D2-D11, D16, section 7 G3). Spec: `schema.md`, `archetypes/*.yaml`.

```powershell
# from F:/projects/flab-main
uv run --quiet --extra lab-train --with duckdb --with psutil python experiments/v7/export.py `
    --ledgers 20 --seed 7 --out F:/projects/finance-models-data/v7/smoke20 --workers 4 [--targets FILE]
uv run --quiet --extra lab-train --with duckdb --with psutil python experiments/v7/check.py BUILD_A [BUILD_B]
```

| file | role |
| --- | --- |
| `pools.py` | Overture per-province cache (DuckDB, `v7/cache/`), lexicon, fictional person names, canonical payee group key + frozen split side (`v7-split-1`, 12% test groups) |
| `tpl.py` | T01-T52 + `G:` pools, EN/FR, chqA/chqB/chqC dialects; merchants go through `v6/gen.py render()` unchanged |
| `simulate.py` | one ledger: calendar, sales/processor/payroll/tax/loan/LOC/card flows, laws L01-L14, pairs, decoys, truth mapping, dropout copy |
| `pairing.py` | bounded matcher candidates (<=5 per row, bands cross/reversal/refund/payout_fee/chargeback) and candidate recall |
| `ledger_features.py` | truth-blind per-ledger features (7 observable columns only; rail/channel prefixes stripped before `payee_key`) |
| `export.py` | multiprocessing over ledgers, deterministic order, 250k-record JSONL shards, `ledgers.jsonl`, `receipt.json` (+ RSS via psutil) |
| `check.py` | G3 integrity + shortcut probe + v5 exact-rule probe; writes `check_report.json` |

Conventions: Decimal strings everywhere; chequing/savings negative = out; card/LOC negative = charge/draw. `category` is
`null` and `guide_mappable=false` for unmappable rows (schema rule 17). Pair columns: `pair_group_id`, `pair_type`,
`pair_legs` (2), `pair_delta` (sum of all generated legs), plus `reversal_of`, `refund_of`, `decoy_of`. Dropout copies have
ledger id `<parent>d`, same split, `parent_row_id`, and keep truth (legs on dropped rows vanish).

## Known simplifications

- Pair groups are 1:1 (two legs); n:m ambiguity only arises from several payments per card cycle and equal-amount decoys.
  Chargeback/payout_fee candidates come from loose amount/lag bands (at most 2 of the 5 slots per row), so their candidate
  recall is low (see receipt). Payout-fee pairs exist only where the archetype has a per-batch fee debit.
- Overture pools are capped per (province, taxonomy key) (1500 core / 400 personal-mix) before filters; lexicon brands are
  not province-filtered (as in v6). EXCLUDE keys without a slot `guide` are unmappable.
- Sales tax: GST/HST/QST at constant rates; no BC/MB/SK PST, no accelerated payroll filers, no reassessments. Instalments
  are smooth estimates from average revenue x margin. One-off shocks are only oversized random purchases.
- Hidden (un-imported) cards/savings exist for 30% of non-drawn accounts so some pair groups are naturally one-sided.
- `--targets` consumes `rows_per_account_month` only (YAML density x target/default); `pair_rate` is not used.
- FX appears only as the descriptor tail (CAD amounts); no USD accounts. Holiday calendar is an approximation.
- Staff e-transfers/cheques use fictional names built from part lists, not real people.
- Peak RSS in the receipt sums resident sets of the parent and workers (shared pages counted per process).
- Not assessable here: synthetic-vs-real shortcut gap, absence of test groups from PM synthetic tiers, fidelity KS vs real targets.
