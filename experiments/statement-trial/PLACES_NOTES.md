# Places reference handoff

Registration: 4af4c2b477474d31e34818eb2a302feb33f0c740.
Results: 2a7b98a9d4a50d071254d202db5ffc897a05beab. Both pushed to main; origin/main was confirmed at the results SHA.
Output root: F:/projects/finance-models-data/reference/places/.

| Target | Expected | Actual | Verdict |
|---|---|---|---|
| T1 | all requested source provenance, releases, SHA-256, licenses, counts and NOTICE | Overture and chain provenance recorded; direct latest FSQ gated and not fetched (FAIL) | FAIL |
| T2 | CA/US open only; closed removed; dedup applied | 13,019,865 places; {'US': 12991427, 'CA': 28438}; removed closed 638,623, unknown 6,404,510, invalid 49; dedup removed 20,315 | PASS |
| T3 | >=95% L3 mapping; all leaves have parents and both views | L3 98.807238%; unmapped 155,296; hierarchy/views 15/71/338 | PASS |
| T4 | top1 >=.80; precision >=.95 at coverage >=.70; matched L1 >=.97 | top1 0.899917; precision 0.999103; coverage 0.836083; L1 0.999900 | PASS |
| T5 | >=.90 same-L3 or abstain after removing 10% | same-L3 or abstain 0.990750; cross-L3 false-match rate 0.009250; accepted match rate 0.030667; removed 1,301,988 (10.000012%) | PASS |
| T6 | p95 <=20 ms; disk size reported | p95 TEST 12.322 / control 13.094 ms on verified native WSL replica; canonical DB 22,513,672,192 bytes (20.967 GiB), plus same-size native cache | PASS |

Source versions/licenses: Overture 2026-10-21.0 (record-level CDLA-Permissive-2.0 / Apache-2.0 / CC0-1.0); direct FSQ gated; catpatch3 NSI BSD-3-Clause + Wikidata CC0-1.0.
Taxonomy 15/71/338; VAL threshold 0.85, margin 0.001.
Lookup: places_lookup.py DATABASE DESCRIPTOR. Default lookup reads adjacent places_v1.lookup.json calibration.
places_v1.cache.json binds a byte-identical native WSL replica; T6 uses it and requires the extra same-size disk copy. Direct F: diagnostic p95 was 178.486973 ms on 128 VAL rows.
If either file identity changes, cache loading fails closed. Reverify/rebind the cache, or explicitly remove the cache sidecar to use direct F: reads; the latter has no <=20 ms claim.
Chain layer is available as PlacesLookup.chain(), separately from exact place identity.
Raw, SQLite, generated categorizer reference and evaluation files stay outside the code repository.
All places_*.py files remain uncommitted. No private files, full-project checks or unit tests were used.
Construction fixes: DuckDB 2.0 relation view binding/lambda syntax; tax context corrections; native SQLite staging after measured NTFS throughput.
No changes were made based on final errors. Full report and deviations are in the preregistered plan.

Artifact SHA-256 values:

- sources.json: `61622a3d65aef0aae6f45d7f8387c607cf12abefe6adc77f8a7950eab1b3b312`
- raw/overture/2026-10-21.0/ca_us.parquet: `ca0b6596daf5f2c53f3322c3e1d16de3f401c82f5a8acd55521fa45f30157e42`
- places_v1.sqlite: `b1a260f10a92b4ceaa0f31f094f73d0e76b1b07e40155aeca4c115410f816599`
- places_v1.lookup.json: `908fd8b6db0b838084c1a981ad96582bb8386caf7998204b5b5daa140f8c70bb`
- places_v1.cache.json: `efd05023e67a83d2b5b8a68ba54c17bf885b5fe3b741df3a93b420d9950ea40b`
- taxonomy_v2.yaml: `f3925922026b8577bc0a7f3fe8befb66cda9f5db706d85a06402c4bcdfe12835`
- reports/build.json: `98034444a58b7cf91025ec693f56d09aa2307e52cf03fc4fa175ca9819219270`
- reports/taxonomy.json: `7b7c91657b2908acb18d281f60b818996b6de008bcbad4a5c9c02ee727e148ed`
- reports/dependency_changes.json: `ee5d965ecb93633da61ba66fa9d5d5c1940f2c77eb3b35a81cbccac442458a7b`
- reports/generation.json: `e12802b0e0e7a2dfb40f0eae1ef39afc5e794d3630f81b942763f2b906d3924a`
- evaluation/splits.json: `6499ecc4e12226925460d16b1a4811da98e1a1381c27f6d6901d4cf9c1928321`
- evaluation/storage_fix.json: `21c42bc2d9d3df9b1c3636cf2288cedfa036175f70c9ff09ed566dc4a4dade4a`
- evaluation/validation.json: `2e9ffa8193cfbfb070a46ebb9b0907e1b552a6872a3f54eaff3ff9ace24ce381`
- evaluation/frozen_final.json: `99766c15221edb3822320920e102fdf1c1be3b20b3191890b725f0aef32e63ca`
- evaluation/results.json: `f2b63d7b81e5dc0ae0b88a94785d9048ae3e2dd69aff67149bf2fb7895837a4a`
- categorizer_reference_train.jsonl: `824f6124e26a646bcc7ca7df9a5b2c4f9d82d7340784e082ee510a32406bd116`

## Canada coverage fix (2026-10-27)

Supersedes the Canada counts and current DB/evaluation receipts above. CA 28,438 → 1,632,140; US unchanged. Canada unknown statuses are retained as NULL, never claimed open; known closures excluded. Original T2 open-only gate therefore fails. See plan §12 Canada coverage fix and reports/canada_fix/stages.json.
Current evaluation/ holds geographic rerun cohorts; original receipts are under attempts/pre-canada-evaluation/. One verified native cache remains. Pre-fix categorizer export was not regenerated. Code remains uncommitted.
Publication: 39643b36cdbda39aee2c9c493b0a38af5162830b pushed to main; only the plan addendum committed, original section 5 unchanged. Temporary publication worktree removed.
