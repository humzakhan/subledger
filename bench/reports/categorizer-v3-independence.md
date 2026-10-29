# V3 RAG: independence gate blocked

2026-10-29, Humza-Desktop. No v3 trained or cat-1k predictions scored.
Branch: feat/categorizer-v3-rag. Public and fictional inputs only.

The proposed NSI and Wikidata sources are already part of gold construction.
They cannot serve as an independent knowledge source for this experiment.
No independent replacement has been established; this is not a claim that no
other independent public source exists. Implementation stops at the blocking
gate rather than presenting a source-linked lookup as model improvement.

## Provenance finding

- Physical names and initial categories originate in Overture 2026-10-21.0
  CA/US places, including upstream FSQ contributions. Official Overture category
  CSVs (2026-09-23.0) and authored taxonomy mappings supply initial L3 proposals.
  `places_categories.py` downloads category metadata, not an independent brand set.
- `catv4_prepare.py:brands_contract` consumes the catpatch3 NSI/Wikidata catalog,
  merges aliases/QIDs and creates `chain_map.json` from explicit NSI tags.
  Its parent selection marks matching category evidence as
  `explicit_NSI_tag_agrees_source_category`.
- V4.5 inherits v4.3 parents and contracts. `catv45_prepare.py` uses
  `catv45_regions.py` to select localized NSI record names, replacing display
  names, and restricts operating regions. Thus NSI is a direct **name source**,
  even where a final category differs from its tags.
- Final merchant labels are also subject to authored scope rules and local
  Qwen3.5-9B keep/drop/same-L2 sibling decisions. The v4.5 notes report 1,638
  sibling relabels and missing independent R6b precision review. These are
  fictional/model-audited labels, not independently verified human gold.
- Nonmerchant names/categories come from fictional recipes and provider/biller
  contracts. Cat-1k samples 250 rows from each of four v4.5 evaluation slices;
  it does not independently relabel those rows. See `local_categorizer.py` for
  hash-checked benchmark binding and declared train exclusions.

NSI snapshot recorded by the places plan:
`c4d1e8aa2ecfff47a41bba346cfbfe69ba1f770d`, BSD-3-Clause;
Wikidata structured data CC0-1.0. Existing catalog SHA256:
`ce447d66a50ccb8fa72b918da70397b2e33f6758bde60661d45dd6059d1828cd`.
Sources: `planning/plans/2026-10-27-places-reference-taxonomy.md`,
`experiments/statement-trial/catpatch3_catalog.py`, and v4.5 `sources.json`.
No fresh download or new license determination was made.

## Name coverage of rejected source

The bounded standard-library audit reads names, not gold labels. Normalization
casefolds, removes accents and retains ASCII alphanumeric tokens. Exact equality
and maximum SequenceMatcher ratio >= .90 are reported; fuzzy includes exact.
No fuzzy threshold or taxonomy mapping was selected from benchmark labels.
Coverage is name presence, not category correctness or retrieval performance.

| Unit | Exact | Fuzzy >= .90 |
|---|---:|---:|
| 250 unseen-chain rows | 240 (96.0%) | 244 (97.6%) |
| 55 distinct rendered merchant names | 50 (90.91%) | 51 (92.73%) |

Catalog: 3,551 brands, 7,523 distinct normalized aliases. Multiple names can
belong to one chain; distinct names are not independent brand counts.
Audit: `F:/projects/finance-models-data/public/categorizer-v3-independence-20261029/audit.json`.
It preserves per-name matches and input hashes; raw catalog remains at its
existing reference path and was not repackaged as a new independent gazetteer.
Audit SHA256: `9d80dee2e26b5250304c2cdc45684b037fa02e94aec9b77fe1974f038c88005e`.
Reproduce with Python 3.12.14 and `categorizer_rag_independence.py`.

## Outcome and gaps

| Model | Cat-1k L3 | Clustered 95% CI | Unseen chain | CPU rows/s |
|---|---:|---|---:|---:|
| V1 | .7450 | [.6905, .7948] | .5360 | 58.79 |
| V2 | .7530 | [.7039, .7992] | .5440 | 18.70 |
| V3 | unrun | unrun | unrun | unrun |

V1/V2 figures are inherited from their reports, not remeasured. The >=.79
target is unproven. All requested VAL ablations (no gazetteer, augmentation or
hierarchical loss), v3 confidence cascade, retrieval-inclusive CPU throughput
and model artifact hashes are unavailable because the independence gate failed.
No mapping/model/normalizer was shipped. No new tests or full suites ran.
Only the name-coverage audit executed, in one CPU process. No private inputs
were accessed. No child review was delegated from this implementation child;
the requested co-author trailer does not assert independent Claude review.

Next work needs a genuinely independent licensed name/category source with
documented lineage, or a separately labeled benchmark independent of NSI,
Wikidata and Overture. Reusing the existing catalog would answer a different,
source-linked lookup experiment and requires an explicit change to the contract.
