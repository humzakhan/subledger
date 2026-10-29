# Places reference database and taxonomy v2

- Status: failed
- Written: 2026-10-27 by Codex implementation sub-agent
- Executor: Codex on Humza-Desktop
- Related: [model strategy](../../docs/models.md); categorizer-patch-1/2/3 and LLM-fallback plans in this directory

## 1. Problem

The existing public brand lookup covers about 38% of probe brands; character and
embedding models cannot reliably infer unseen merchant identity. The current
coarse categorizer categories also mix personal budgeting and business tax use.

## 2. First principles

Public place identity, locality and category provide external knowledge. A
descriptor may omit locality, truncate a name or identify several branches;
uncertainty must cause abstention. Rendered public descriptors measure controlled
robustness, not real statement accuracy. Fine leaves permit parent-level backoff.

## 3. Decisions

User Decision 2026-10-27: download open place data and normalize it locally for
both runtime lookup and categorizer data generation; support maximum categories
through one fine hierarchical taxonomy and multiple views. Use latest official
FSQ OS Places and Overture places, CA/US only, record-level licenses, provenance,
closed filtering and name/location/category deduplication. Stop any gated source.
Use SQLite FTS5, bounded fuzzy candidates and a separately identified chain layer.
Budget and CRA T2125/T776 views are contracts, never inferred deductibility.
Reject world downloads, bypassing login/terms, private data and test tuning.

## 4. Scope and constraints

This is authorized local WSL Python/DuckDB work on Humza-Desktop; the OVH execution
restriction does not apply. At most two heavy processes. Public reference output:
`F:/projects/finance-models-data/reference/places/`; code stays uncommitted in
`experiments/statement-trial/`. Never access `private/**` or Documents/Statements.
No unit tests or project-wide validation. Two explicitly authorized commits to
main through a temporary worktree; preserve existing experiment edits.

## 5. Expected outcomes (pre-registered, do not edit after start)

- T1: sources.json records each source's URL, release/version, SHA-256 of the fetched files, license, row counts before and after filtering, and attribution/NOTICE text.
- T2: the place DB contains CA+US open places only, with closed places removed and dedup applied. Report the counts for each.
- T3: taxonomy mapping covers ≥95% of retained places at L3, with the rest marked "unmapped" plus counts. Every L3 maps to L2 and L1. The budget view and bookkeeping view are complete for every L3; "needs_context" is allowed only where the tax treatment truly depends on the client.
- T4: descriptor→place lookup on held-out rendered descriptors: top-1 correct place ≥.80; precision ≥.95 when abstention is allowed, at coverage ≥.70; L1 category accuracy on matched rows ≥.97.
- T5: not-in-DB control. Remove 10% of places (held-out cities and businesses) from the index; ≥.90 of their descriptors must abstain or match only a same-L3 place. Report the false-match rate.
- T6: query latency p95 ≤20 ms on this PC. Report the DB size on disk.

## 6. Procedure

1. Commit and push this registration and the models decision before sourcing.
2. Inventory dependencies; snapshot official access/license/category/MCC/CRA
   documentation. Resolve latest releases; stop gated sources without substitutes.
3. DuckDB remote predicate filtering on bbox and country, preserving source fields
   and per-record licensing. Hash local filtered downloads and record remote URLs,
   filters and counts honestly (global counts may be unavailable without scanning).
4. Author 12–18 L1, 50–80 L2 and 200–350 L3 nodes, source mappings, applicable
   MCCs, budget and contextual bookkeeping views, nonmerchant leaves and v3.1
   split/merge crosswalk. Unknown source categories stay unmapped.
5. Build SQLite plus provenance, disagreement and chain tables. Deduplicate exact
   normalized names within 100 m and compatible categories; retain disagreements.
6. Freeze deterministic city and normalized-business group split assignments
   before rendering. Calibration and test groups are disjoint in both city and
   business. Reference entries stay searchable for T4; T5 removes a deterministic
   10% by city/business groups, reporting actual fraction and any group overshoot.
   Sample up to 2,000 places per VAL/TEST/control and render six deterministic
   variants: prefix, store number, 22/25-character truncation, city/region, accents.
7. Choose threshold and margin on VAL only for precision >=.95 and maximal
   coverage. One VAL-only fix round at most; freeze code/threshold/sample hashes
   before a single final test/control evaluation. Report top-1, precision,
   coverage, L1 accuracy, control false matches and query latency including parsing.
8. Fill sections 9–11, notes, index and models status; review concrete diffs and
   publish results and taxonomy in the second main commit.

## 7. Acceptance gates

T1–T6 are hard targets; any miss or unmeasured gate is FAIL. Source gating is a
reported deviation, not authorization to bypass access. No post-test fixes, no
moving targets. Ambiguous chain identity is never a correct exact-place hit.

## 8. Deliverables

This plan and README index; models decision/status; `docs/taxonomy/taxonomy_v2.yaml`
and `.md` on main. Local sources.json, immutable raw slices, places_v1.sqlite,
source/category mappings, splits, rendered descriptors, VAL/final metrics,
hashes, dependency inventory, places_lookup.py and PLACES_NOTES.md. No private data.

---

## 9. Results (filled after execution)

**Overall FAIL** against the registered conjunction. T1 FAIL; T2 PASS; T3 PASS; T4 PASS; T5 PASS; T6 PASS.

Registration `4af4c2b477474d31e34818eb2a302feb33f0c740` was pushed before acquisition/build/evaluation. Output root:
`F:/projects/finance-models-data/reference/places/`. Code and PLACES_NOTES.md remain uncommitted
in the original experiment checkout. No private roots were accessed; no unit tests, project-wide
validation, model training, PDF rendering, OCR or bank statement processing ran. Public MCC PDFs
were parsed as text references only. This is an explicitly
authorized local public-reference lookup experiment on Humza-Desktop, not OVH execution.

### Sources and normalization

Overture **2026-10-21.0**, latest per live STAC catalog; 88,418,121 world rows from footer metadata,
20,083,362 CA/US rows materialized into a 2,475,504,026-byte filtered parquet, not world objects.
Remote URLs/ETags, query predicates, fetched-file SHA-256, source/version fields, license records
and attribution/NOTICE text are in sources.json. Remote ETags are not SHA-256.
Per-record `sources[].license` unions are retained, with full source records in SQLite provenance;
the source theme includes CDLA-Permissive-2.0, Apache-2.0 and CC0-1.0 contributions.
Direct FSQ OS Places requires a Places Portal account/token: stopped without login, terms acceptance,
legacy-bucket access or substitute download. Public official FSQ category metadata was available.
FSQ-derived records already distributed by Overture carry their original licenses and NOTICE;
they are not claimed as a direct latest FSQ release.

13,019,865 places; {'US': 12991427, 'CA': 28438}; removed closed 638,623, unknown 6,404,510, invalid 49; dedup removed 20,315.
CA/US raw status counts before open-only filtering: [['US', 'permanently_closed', 638054], ['US', 'temporarily_closed', 168], ['CA', 'permanently_closed', 291], ['CA', 'temporarily_closed', 110], ['US', None, 4795340], ['CA', None, 1609170], ['US', 'open', 13011787], ['CA', 'open', 28442]].
L3 disagreement pairs: 8,689; additional dedup-member original-category disagreements: 4,441; dedup candidate overflows: 0.
Canonical names must agree after normalization, lie within 100 m, and have compatible mapped
categories. Mapped-L3 disagreements remain separate and flagged; differing original category
labels within a compatible L3 merge with a disagreement flag. Direct cross-source FSQ/Overture matching
could not run because FSQ was gated; this run deduplicates Overture rows with upstream provenance.
Unknown operating status is excluded, producing a severe Canada coverage gap; absent evidence is
not interpreted as open. Counts are an acquired slice, not all CA/US businesses.

Catpatch3 chain layer: 3,551 brands, 8,425 alias rows; NSI snapshot
`c4d1e8aa2ecfff47a41bba346cfbfe69ba1f770d` (BSD-3-Clause) and Wikidata structured data (CC0-1.0).
Chain hits are coarse legacy category knowledge; they are never exact physical-place hits.

### Taxonomy and views

[Taxonomy contract](../../docs/taxonomy/taxonomy_v2.md): 15 L1 / 71 L2 / 338 L3.
2302 Overture primary categories have pinned mappings. FSQ metadata mapping:
{'exact_label': 450, 'ancestor_backoff': 828, 'explicit_insurance': 1}; all 1279 source category IDs recorded.
Official Overture September 2026 CSVs were the latest category downloads linked by the October docs.
Broad basic categories are explicit unspecified-detail leaves; mapping coverage is not fine-category
accuracy. Source labels are not human-reviewed transaction gold. Unknown labels stay unmapped.
Visa October 2026 and IRS Rev. Proc. 2004-43 were downloaded and hashed. Mastercard April 2024
booklet was readable through official web retrieval, while local download returned HTTP 403.
MCCs are compatible examples, not observed merchant assignments. All 23 current v3.1 categories
have crosswalk entries; merchant classes split by evidence, with parent rollup merges and no forced
conversion for `other`. Budget and CRA T2125/T776 views are present for every leaf; context flags
identify business purpose, allocation, current/capital status and invoice contents. T776 excludes
board/lodging; meals have a usual T2125 50% flag with exceptions. No tax arithmetic or filing decisions.

### Frozen evaluation

City and business groups were assigned before rendering. VAL and TEST have zero assigned group
overlap; reference entries stay in the T4 index. Six correlated variants per sampled source place:
processor, store number, 22/25-character truncation, accent loss and uppercase. Five include available
city/region suffixes; uppercase omits location. These are controlled rendered public names, not real
statement descriptors or a test of merchant label truth. Grouping uses source brand Wikidata IDs
when present, otherwise normalized source brand/name. An additional normalized-name fold guard
keeps identical normalized names apart even when some rows omit brand IDs. Its intersection with
source-brand folds restricts cohort eligibility and can underweight chains. Unobserved real-world
alias links remain a limit. Reported accuracy applies to these explicit sampled cohorts.
VAL threshold 0.85, margin 0.001; metrics {'n': 12000, 'top1_correct': 10683, 'top1_accuracy': 0.89025, 'covered': 10003, 'precision': 0.9987003898830351, 'coverage': 0.8335833333333333, 'l1_accuracy_matched': 0.9998000599820054, 'p95_ms': 11.521841, 'mean_ms': 3.1922223613333336, 'same_l3_or_abstain': 0.9996666666666667, 'false_match_rate': 0.0003333333333333333}.
Validation-only fix rounds used: 1. Code, DB, taxonomy, split and calibration hashes froze before final inference.
The initial full F: VAL run was interrupted after at least 4,000 descriptors because of slow lookup
throughput; it produced no calibration threshold. One VAL-only storage/cancellation fix followed.
On the same 128 VAL descriptors: direct F: {'n': 128, 'mean_ms': 57.712252921875, 'p95_ms': 178.486973}; native WSL {'n': 128, 'mean_ms': 3.6911261484375, 'p95_ms': 10.313805}.
The native replica and canonical F: file have identical full-file SHA-256 hashes; diagnostic predictions
are identical. Reads now use the verified replica through an explicit cache manifest checked against
both file identities. Scoring, labels, descriptor splits and targets did not change. Full final VAL
calibration then ran before a single TEST/control evaluation. No further fix rounds were used.
Final TEST/control predictions were scored once. No final error rows were inspected or used for tuning.
The control index excludes held-out IDs with a SQL predicate before candidate LIMIT/scoring, while
retaining immutable truth/provenance and FTS postings in the reference DB. It uses no BM25 corpus
statistics for scoring; locality vocabulary remains public metadata, including held-out cities.
warm single-query SQLite on verified byte-identical native WSL replica of canonical F: DB; includes descriptor parsing and SQL/scoring, excludes database/locality load; 12,000 TEST queries, no concurrency; direct F: baseline measured separately on 128 VAL rows.

top1 0.899917; precision 0.999103; coverage 0.836083; L1 0.999900.
same-L3 or abstain 0.990750; cross-L3 false-match rate 0.009250; accepted match rate 0.030667; removed 1,301,988 (10.000012%).
p95 TEST 12.322 / control 13.094 ms on verified native WSL replica; canonical DB 22,513,672,192 bytes (20.967 GiB), plus same-size native cache.

A bounded 60,000-row public categorizer reference export is also generated using separate training
city/business groups, preserving source licenses and label origins. No categorizer model was trained.

The export covers all 258 eligible observed L3 place classes; 80 contract leaves have no exported rows (including transaction-only and excluded reference-destination classes).
Every unrepresented leaf and excluded reference-only class is listed in reports/generation.json.

### Artifacts and resources

Acquisition: 121.434 s. Final build: 956.659 s (publication copy/hash time excluded).
DuckDB: four threads, 6 GB memory limit, 40 GB spill limit. At most two heavy processes;
build/latency phases ran alone, while the descriptor sampler and reference exporter ran concurrently.
The initial NTFS SQLite writer was interrupted for throughput and preserved under attempts/initial-ntfs.
Final SQLite was built on WSL local storage, then copied to F: with matching SHA-256 before publication.
The final view-contract metadata stamp on F: checked exact source-to-L3 mapping equality and updated
the contract reference before calibration. Final hashes include that stamp. The VAL storage fix
upgraded WSL staging to an identical stamped snapshot, verified by full SHA-256 equality.
Large F: artifacts are hashed once with Windows Get-FileHash after their last write; subsequent stages
reuse that digest only under unchanged size/mtime/ctime/inode/device metadata, recorded in reports/checksums.json.
This is an immutable-artifact workflow assumption, not protection against adversarial metadata-preserving mutation.
Installed into the authorized venv with uv pip (pip module absent): DuckDB 2.0.0, RapidFuzz 3.14.6,
pypdf 6.21.3. PyArrow 26.0.0 and PyYAML 6.0.3 were already present. Package inventories are local.

| Artifact under output root | SHA-256 |
|---|---|
| `sources.json` | `61622a3d65aef0aae6f45d7f8387c607cf12abefe6adc77f8a7950eab1b3b312` |
| `raw/overture/2026-10-21.0/ca_us.parquet` | `ca0b6596daf5f2c53f3322c3e1d16de3f401c82f5a8acd55521fa45f30157e42` |
| `places_v1.sqlite` | `b1a260f10a92b4ceaa0f31f094f73d0e76b1b07e40155aeca4c115410f816599` |
| `places_v1.lookup.json` | `908fd8b6db0b838084c1a981ad96582bb8386caf7998204b5b5daa140f8c70bb` |
| `places_v1.cache.json` | `efd05023e67a83d2b5b8a68ba54c17bf885b5fe3b741df3a93b420d9950ea40b` |
| `taxonomy_v2.yaml` | `f3925922026b8577bc0a7f3fe8befb66cda9f5db706d85a06402c4bcdfe12835` |
| `reports/build.json` | `98034444a58b7cf91025ec693f56d09aa2307e52cf03fc4fa175ca9819219270` |
| `reports/taxonomy.json` | `7b7c91657b2908acb18d281f60b818996b6de008bcbad4a5c9c02ee727e148ed` |
| `reports/dependency_changes.json` | `ee5d965ecb93633da61ba66fa9d5d5c1940f2c77eb3b35a81cbccac442458a7b` |
| `reports/generation.json` | `e12802b0e0e7a2dfb40f0eae1ef39afc5e794d3630f81b942763f2b906d3924a` |
| `evaluation/splits.json` | `6499ecc4e12226925460d16b1a4811da98e1a1381c27f6d6901d4cf9c1928321` |
| `evaluation/storage_fix.json` | `21c42bc2d9d3df9b1c3636cf2288cedfa036175f70c9ff09ed566dc4a4dade4a` |
| `evaluation/validation.json` | `2e9ffa8193cfbfb070a46ebb9b0907e1b552a6872a3f54eaff3ff9ace24ce381` |
| `evaluation/frozen_final.json` | `99766c15221edb3822320920e102fdf1c1be3b20b3191890b725f0aef32e63ca` |
| `evaluation/results.json` | `f2b63d7b81e5dc0ae0b88a94785d9048ae3e2dd69aff67149bf2fb7895837a4a` |
| `categorizer_reference_train.jsonl` | `824f6124e26a646bcc7ca7df9a5b2c4f9d82d7340784e082ee510a32406bd116` |

## 10. Expected vs actual

| Target | Expected | Actual | Verdict |
|---|---|---|---|
| T1 | all requested source provenance, releases, SHA-256, licenses, counts and NOTICE | Overture and chain provenance recorded; direct latest FSQ gated and not fetched (FAIL) | FAIL |
| T2 | CA/US open only; closed removed; dedup applied | 13,019,865 places; {'US': 12991427, 'CA': 28438}; removed closed 638,623, unknown 6,404,510, invalid 49; dedup removed 20,315 | PASS |
| T3 | >=95% L3 mapping; all leaves have parents and both views | L3 98.807238%; unmapped 155,296; hierarchy/views 15/71/338 | PASS |
| T4 | top1 >=.80; precision >=.95 at coverage >=.70; matched L1 >=.97 | top1 0.899917; precision 0.999103; coverage 0.836083; L1 0.999900 | PASS |
| T5 | >=.90 same-L3 or abstain after removing 10% | same-L3 or abstain 0.990750; cross-L3 false-match rate 0.009250; accepted match rate 0.030667; removed 1,301,988 (10.000012%) | PASS |
| T6 | p95 <=20 ms; disk size reported | p95 TEST 12.322 / control 13.094 ms on verified native WSL replica; canonical DB 22,513,672,192 bytes (20.967 GiB), plus same-size native cache | PASS |

T1 fails because the direct latest FSQ source could not be acquired without a gated login/token.
Any other failing row remains a failed registered gate; no target was revised.

## 11. Deviations and follow-ups

- Direct FSQ source stopped at its documented gate; no alternate route was used. Direct cross-source dedup is therefore unmeasured.
- Unknown-status places excluded; this sacrifices most Canadian source coverage to preserve the open-only contract.
- Public Overture category CSV snapshot is September 2026; October places use its mapped labels or explicitly remain unmapped.
- Local Mastercard download returned 403; CRA direct downloads timed out. Their official pages were read through web retrieval; no gated access was bypassed.
- Group-based control removal may overshoot exactly 10% by the indivisible final group; the actual fraction is reported.
- The slow initial SQLite attempt was preserved, then rebuilt on WSL storage from the same materialized source/prepared rows. Native staging also remains local.
- A completed native build was recovered from committed SQLite metadata after interrupting only its slow DrvFS publication copy. Windows-native copying/hash verification replaced that transport; no row construction reran.
- The control removes places from the searchable candidate set rather than deleting immutable truth records or physical FTS postings; its predicate precedes LIMIT and scoring.
- One VAL-only fix uses a byte-identical native WSL replica to avoid measured DrvFS query overhead. T6 is measured on that replica, not direct F: I/O; its additional disk cost equals the canonical DB size. The 128-row direct-F: diagnostic is reported separately.
- Future work requires source permissions/access decisions and new preregistration. These public rendered metrics do not establish private-statement accuracy or tax suitability.

## §12 Canada coverage fix

Executed on Humza-Desktop in the authorized WSL venv on 2026-10-27. This addendum supersedes the Canada coverage and current-snapshot metrics in §§9–11. Section 5 is unchanged. Code stays uncommitted; only this addendum is published. No private roots, unit tests, project-wide checks, OCR or model workloads were used. At most two heavy processes ran; latency inference ran alone.

### Root cause and independent remote audit

The defect was the `operating_status='open'` allowlist in `places_build.py`, not country/bbox acquisition. Overture made operating status optional and reset it to blank; its June 2026 status refresh was focused on the US. A missing status means no current status signal, not closed and not proven open. See [Overture’s status explanation](https://overturemaps.org/blog/2026/keeping-overture-places-fresh-with-combined-signals/) and [the status schema](https://docs.overturemaps.org/schema/reference/places/types/operating_status/).

DuckDB 2.0.0 directly queried all remote parquet URLs from the pinned 2026-10-21.0 listing. `addresses[1].country='CA'` without a bbox returned **1,638,013** rows. Independently applying `bbox.xmin BETWEEN -141.1 AND -52.5 AND bbox.ymin BETWEEN 41.6 AND 83.2` returned **5,631,923** rows of all countries; adding the CA country predicate returned **1,638,013**. The original local CA/US parquet also contains **1,638,013 CA rows**: open 28,442; permanent closure 291; temporary closure 110; unknown 1,609,170. Thus acquisition/country/bbox filtering lost zero first-address Canadian rows. Bbox alone includes US border regions and is not a country classifier. A redundant worldwide any-address-list scan was stopped without producing a count; only the completed first-address and bbox queries above are claimed.

Completed SQL and raw region/status counts are in `reports/canada_fix/remote_country_first.json`, `remote_ca_bbox.json`, `remote_country_ca_bbox.json` and `raw_ca.json`. Resources: four DuckDB threads, 6 GB memory; only projected count columns were scanned remotely, no world place file was materialized.

### Population policy and minimal rebuild

**Canada now retains open plus unknown-status places, with known temporary/permanent closures excluded. Unknown remains SQL NULL in the new `operating_status` column. It is never relabelled open.** The legacy `closed=0` field now means no known closure; consumers requiring confirmed-open places must explicitly filter `operating_status='open'`. This restores reference coverage but does not establish active-business truth. Consequently the original **T2 open-only gate is FAIL** for this expanded snapshot; §5 was not relaxed.

Reused the original immutable downloaded slice and unchanged category mappings/taxonomy; rebuilt only the Canadian shard, including its normalization, 100 m compatible-category dedup and dedup-member license/alias/disagreement merge. Replaced the Canadian partition in the existing native DB; US source identities, names, categories and provenance remain unchanged. US unknown-status rows remain excluded in this incremental repair; a future full builder run now has the same open-or-unknown rule for either country. Rebuilt shared FTS/localities and deterministic city/business control membership for the new population. Preserved the previous evaluation and reports under `attempts/pre-canada-evaluation/` and `reports/canada_fix/before_*`.

Province aliases below combine exact normalized province names/codes (QC/Québec/Quebec/PQ, ON/Ontario, etc.); missing and malformed region labels are reported separately, without guessing from postal codes or geography. Normalize counts apply name/geometry/nonempty-key checks after status eligibility; mapping does not discard unmapped rows.

| Province | Remote / fetched CA | Known closed removed | Old open filter | Old retained | New status eligible | New normalized | New dedup retained | L3 mapped |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ON | 597,317 | 153 | 10,208 | 10,208 | 597,164 | 597,164 | 595,191 | 573,700 |
| QC | 324,763 | 89 | 6,355 | 6,354 | 324,674 | 324,673 | 323,475 | 310,033 |
| BC | 238,112 | 44 | 3,592 | 3,590 | 238,068 | 238,068 | 237,230 | 229,268 |
| AB | 185,063 | 48 | 3,625 | 3,625 | 185,015 | 185,015 | 184,299 | 177,189 |
| missing | 92,444 | 11 | 1,111 | 1,111 | 92,433 | 92,433 | 92,356 | 91,389 |
| SK | 46,152 | 11 | 810 | 810 | 46,141 | 46,141 | 45,971 | 44,375 |
| MB | 45,478 | 15 | 782 | 781 | 45,463 | 45,463 | 45,323 | 43,962 |
| NS | 44,256 | 11 | 833 | 833 | 44,245 | 44,245 | 44,085 | 42,866 |
| NB | 33,242 | 6 | 603 | 603 | 33,236 | 33,236 | 33,132 | 32,100 |
| NL | 17,883 | 8 | 312 | 312 | 17,875 | 17,875 | 17,824 | 17,398 |
| PE | 8,482 | 2 | 129 | 129 | 8,480 | 8,480 | 8,461 | 8,238 |
| YT | 2,405 | 1 | 34 | 34 | 2,404 | 2,404 | 2,393 | 2,316 |
| NT | 1,810 | 2 | 32 | 32 | 1,808 | 1,808 | 1,800 | 1,740 |
| NU | 499 | 0 | 8 | 8 | 499 | 499 | 493 | 479 |
| unresolved | 107 | 0 | 8 | 8 | 107 | 107 | 107 | 101 |
| **Total** | 1,638,013 | 401 | 28,442 | 28,438 | 1,637,612 | 1,637,611 | 1,632,140 | 1,575,154 |

CA: **28,438 → 1,632,140** retained; net added **1,603,702**. New CA pipeline: 1,638,013 fetched, 401 known closures removed, 1 invalid/empty name or geometry removed, 1,637,611 prepared, 5,471 dedup members merged, 1,632,140 retained; 56,986 unmapped retained. Canada L3 coverage **96.508510%**. Mapping is source-category assignment, not human-reviewed category accuracy.

Current DB: **14,623,567** places; US **12,991,427** unchanged. Combined L3 coverage **98.563394%** (210,083 unmapped). Taxonomy structural audit: 15 L1 / 71 L2 / 338 L3, 0 missing/inconsistent parents or budget/bookkeeping views. Source-member audit: 1,637,611 CA provenance members; 0 missing, non-CA or known-closed members. Country/closure invariant violations: 0. Control removes 1,462,357 places (10.000002%) by complete city/business groups, before candidate LIMIT and scoring.

### T3–T6 rerun and geographic cohorts

Retained the original VAL-selected threshold **0.85**, margin **0.001**; original threshold valid on new VAL: **True**. VAL exact-place precision was checked separately for global, CA, QC and QC-accent cohorts before final inference. If it had failed .95, only the original fixed VAL grid could have selected a replacement. No final errors were used to tune code, scoring or thresholds.

Reused the original deterministic city/business/name folds and seeds. For each population, sampled up to 2,000 places for global and CA; 1,000 QC; 500 QC-accent, for each VAL/TEST/control cohort, then rendered the same six variants. Split and code/DB/taxonomy hashes froze before final inference. Across all geographic cohorts, VAL and TEST have zero assigned city-group/business-group/normalized-name overlap. City groups still use the original normalized source region and city strings; province aliases are combined for reporting only, so geographic aliases can remain different assigned city groups. This is a split limitation, not a claim of independently resolved municipal boundaries. Cohorts overlap within a split and must not be pooled. T4 source entries remain searchable; T5 controls remove approximately 10% of the full new DB. These are rendered public place names, not real-statement accuracy.

QC uses the province aliases above. QC-accent requires a combining mark after Unicode NFD in the source primary name; this is an accented-name/French robustness proxy, not a verified French-language label. The accent-loss variant strips diacritics through the existing normalizer.

| Cohort | VAL n | VAL precision | T4 TEST n | Top-1 | Accepted precision | Coverage | Matched L1 | T5 control n | Same-L3 or abstain | Cross-L3 false-match | T4/T5 p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Global | 12,000 | 99.899850% | 12,000 | 89.741667% | 99.930597% | 84.050000% | 99.990085% | 12,000 | 99.116667% | 0.883333% | 14.086 / 15.447 |
| Canada | 12,000 | 99.924520% | 12,000 | 88.425000% | 99.916344% | 79.691667% | 99.958172% | 12,000 | 98.641667% | 1.358333% | 7.470 / 7.221 |
| Quebec | 6,000 | 99.919028% | 6,000 | 91.650000% | 99.959604% | 82.516667% | 99.979802% | 6,000 | 99.183333% | 0.816667% | 2.348 / 2.429 |
| Quebec accented names | 1,980 | 99.816289% | 2,514 | 92.879873% | 99.949975% | 79.514718% | 100.000000% | 3,000 | 99.000000% | 1.000000% | 1.693 / 1.799 |

| Accent-loss variant | TEST n | Top-1 | Precision | Coverage | T5 n | Same-L3 or abstain | Cross-L3 false-match |
|---|---:|---:|---:|---:|---:|---:|---:|
| ca | 2000 | 92.900000% | 100.000000% | 84.950000% | 2000 | 99.100000% | 0.900000% |
| qc | 1000 | 95.300000% | 100.000000% | 87.200000% | 1000 | 99.700000% | 0.300000% |
| qc_accent | 419 | 96.658711% | 100.000000% | 86.396181% | 500 | 99.200000% | 0.800000% |

| Original gate | Current verdict | Evidence |
|---|---|---|
| T2 | **FAIL** | Known closures removed and dedup applied, but restored unknown-status CA rows cannot satisfy confirmed-open-only. |
| T3 | PASS | 98.563394% mapped; all parents/views audited. |
| T4 | PASS | Global TEST metrics above; geographic slices reported separately. |
| T5 | PASS | 99.116667% same-L3 or abstain. |
| T6 | PASS | Global TEST/control p95 14.086/15.447 ms. |

Latency: sequential warm SQLite queries on the single verified byte-identical native WSL cache, including descriptor parsing, candidate SQL and scoring; excludes DB/locality initialization. No concurrent heavy work ran during inference. The direct-F: latency limitation from §9 remains; these measurements do not claim <=20 ms on DrvFS.

### Disk, publication and artifacts

Canonical DB **25,474,658,304 bytes (23.725 GiB)**; one native cache of the same size; combined **47.450 GiB**. Full native and Windows publication SHA-256 matched: `8f644081aac9b1cd75eecd1735e4ff0ba0a758aee6578e6c358a92b9a9a6c83a`. Cache manifest was rebound to both final file identities. Initial free space: F: 681.56 GiB; native WSL about 872 GiB. Final free space: F: **692.949 GiB**, native WSL **868.450 GiB**. The temporary Canada SQLite shard was removed after successful publication; abandoned incomplete prior SQLite copies were also removed. No second native cache is retained.

Current build report is `reports/build.json`; province/stage audit is `reports/canada_fix/stages.json`; shard report is `reports/canada_fix/shard_build.json`. Current `evaluation/` has splits, all four VAL/TEST/control cohorts, predictions, validation calibration, freeze and results. `reports/canada_fix/artifacts.json` binds these files and code hashes. Original raw parquet/taxonomy/mappings are unchanged. The pre-fix categorizer training export remains tied to its old source snapshot and was not regenerated or represented as a current-snapshot export.

### Foursquare OS Places access, current and older

The [official HF dataset](https://huggingface.co/datasets/foursquare/fsq-os-places) advertises release **2026-10-15**, Apache-2.0, and its public API reports `gated: auto`. The user needs an HF account, must submit organization/title/country/use and accept the dataset conditions (including the organization name/logo marketing permission), then use a read token belonging to that authorized account for programmatic downloads. A token alone does not replace acceptance. This is automatic gated acceptance per current API metadata, not a claim that a separate manual approval is required. No account was created, terms accepted or token requested in this task.

The alternative [official Places Portal route](https://docs.foursquare.com/data-products/docs/access-fsq-os-places) requires portal signup and a generated portal access token for its Iceberg catalog. HF acceptance/token and portal signup/token are alternative delivery routes, not a requirement to complete both. The original latest-direct-FSQ acquisition remains unperformed; T1 remains failed.

An older **2024-11-19** release exists publicly via the [do-me/foursquare_places_100M HF mirror](https://huggingface.co/datasets/do-me/foursquare_places_100M); its card identifies that source date, declares **Apache-2.0**, and public HF API metadata reports `gated: false`. This is a third-party legacy mirror, not the official latest release; only metadata/card were inspected. Independently, [Overture publicly redistributes FSQ-derived records under Apache-2.0 with FSQ NOTICE](https://docs.overturemaps.org/attribution/#places), transformed to the Overture schema (attribution page records change date 2026-03-18). Those integrated records are already represented in the Overture source provenance and are not equivalent to a complete latest direct FSQ release. No mirror/old-version/legacy-bucket route was used to fetch gated current files.
