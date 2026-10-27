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
