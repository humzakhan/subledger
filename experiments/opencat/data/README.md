# Provisional E-dev v0

Run from the repository root using the existing uv environment:

```powershell
uv run --no-sync python -m experiments.opencat.data.build_edev
```

Reads only the Delaware parsed JSONL, source-A metadata from ledgers.jsonl, and repository definitions. Mixed row shards and DC parsed data are never opened. Reuses public-map-1 LabelMap/payee_group and the existing ledger subdivision feature_key. No existing public builder main is invoked.

Seed 20261116: full SHA256 of UTF-8 `20261116:{domain}:{key}`, interpreted as an integer modulo 100. Domain `agency`: <70 train pool, 70–84 select, 85–99 calib. Domain `vendor`: <80 train, 80–99 dev. Keys are unmodified unit strings and existing payee_group (canon_key of first 50 descriptor characters, uppercase fallback). Vendor identity is provisional.

S2 MUST read reserved.json and exclude every listed agency OR vendor from training (including context examples). Training membership requires BOTH train-pool agency AND train vendor. No training artifacts are built here. Reserved agencies/vendors include all parsed rows, even unmappable ones.

Rows are hash-ranked, capped at 60 per existing ledger, then globally at 6000 per set. Native candidates use all Delaware labels from the same existing ledger first, including labels of unmappable rows, and globally frequent Delaware labels as fallback. K4 selects approximately one third by hash, skips insufficient history, and takes the four most recent strictly earlier mapped rows from the same dev ledger (dev vendors only). All examples are therefore excluded from training. Renamed twins use three handwritten label alternatives per category and three description wrappers. Category IDs remain canonical names.

Outputs are outside the repository under `F:/projects/finance-models-data/opencat/edev-v0`. Each set includes its reserved list and input/code hashes in its frozen inventory. freeze(sealed=False) and verify() run once. Existing output refuses overwrite. Reports remain outside the frozen sets. Manifest timestamps mean rebuilding identical episodes at another time would produce different manifest hashes.
