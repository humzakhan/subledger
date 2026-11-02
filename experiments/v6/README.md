# v6 descriptor generator

Run from the repository root:

```powershell
uv run --quiet --extra lab-train --with duckdb python experiments/v6/gen.py --n 5000 --seed 612 --targets experiments/v6/targets.default.json --out F:/projects/finance-models-data/v6/smoke
```

Defaults are entirely fictional. `--targets`, `--lexicon`, `--map`, and
`--overture` accept explicit paths; the generator never discovers private inputs.
It overwrites its three output files. Keep the output directory dedicated to a run.
No model accuracy or human-reviewed gold is implied by the labels.

The prior is a design translation of household spending emphasis and sole
proprietor expense headings, not an empirical transaction-frequency estimate.
Sources reviewed in the supplied R5/SYNTHESIS notes: Statistics Canada Survey of
Household Spending 2023 (shelter, food, transportation); CRA T2125 expense headings
(insurance, interest, professional fees, office and vehicle costs). Numerical
weights, Quebec's 1.5 multiplier and Zipf exponent are generator assumptions.

Names come unchanged from Overture primary names or lexicon brands; descriptor
folding/clipping is recorded separately from `name_truth`. Brand groups unify
locations, including cross-province chains. NB/NS chains take regional precedence;
remaining groups use seeded SHA-256 buckets (5% merchant, 5% profile, 90% train).
Thus 5% is an expected merchant proportion, not an exact row percentage. The
profile bucket uses cardB and credit-card accounts exclusively. Whole chains
are removed from train if any of their Canadian locations is in NB/NS.

The fixed reservoir retains at most 12,000 places per category. A second projected
pass identifies regional chains even outside the reservoir. DuckDB uses one
thread and a 512 MiB engine limit. Python retains the bounded pools and train
rows for fingerprinting; `--n` is capped at 2 million. At the normal 200,000 rows,
the retained row set is materially smaller. Peak working set is the Windows OS
process high-water mark, including native allocations, excluding uv startup.

Known approximations: supplied quantiles and prefix shapes are diagnostic targets,
not exact histogram constraints. Tail and processor controls are stochastic;
processor/category compatibility restrictions can lower their realised shares.
Account-specific shape settings override global ones when supplied. Descriptor
length follows field bounds rather than arbitrary padding to quantiles. All-caps,
digit and French flags emerge from names/templates rather than forced gibberish.
Repeat sizes are drawn with row-share-to-group weighting; limited merchant pools
and final partial groups change realised bins. Region weighting is applied to
merchant selection, not a simulated person's residence. No person/month ledger is
invented; statement-month quantiles are empty without supplied month evidence.
Income, transfers, card settlement, housing, government, fees and cash use only
templates; no CRA refunds are generated as Income. Insurance/utilities mix PAD
templates with public merchants. Phone variants use fictional 555 numbers.

`fingerprint(rows)` accepts any iterable with `raw_description` and `category`;
amounts are optional. Tail shares use optional `render_fields`; absent evidence
currently reports zero. The output has the targets schema. Receipt shape deltas
and class weights use train shapes and whole-run category allocation respectively.
Input map/lexicon/targets have SHA-256; large Overture has size/mtime only.
Determinism assumes identical input bytes and DuckDB version/order. Runtime and
OS memory telemetry in receipts naturally differ between repeated runs.
