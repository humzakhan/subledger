# Categorizer dataset v4

- Status: done
- Written: 2026-10-27 by Codex implementation sub-agent
- Executor: Codex on Humza-Desktop
- Related: [places and taxonomy](2026-10-27-places-reference-taxonomy.md), including §12; [catpatch3](2026-10-27-categorizer-patch-3.md); [models](../../docs/models.md)

## 1. Problem

The categorizer needs a large, geographically weighted CA/US source-mapped dataset
under taxonomy v2. Earlier character models did not infer unseen brand identity;
synthetic accuracy is not real-statement accuracy. The Canada reference repair
restored unknown-status businesses without claiming they are confirmed open.

## 2. First principles

Descriptors contain public merchant names and fictional transaction context.
Source category mappings are weak supervision, not reviewed transaction gold.
Budget/bookkeeping views are taxonomy contracts, not deductibility decisions.
Freeze identity, city and household assignments before any descriptor augmentation.

## 3. Decisions

Seed 202610274. Aim for 1.8M rows: approximately 150,000 merchant parents with
10 bounded renderings each plus up to 300,000 unambiguously crosswalked existing
nonmerchant rows. This supplies category diversity without pretending millions
of transformations are independent businesses. Accept 1.5–2.5M actual rows;
report source scarcity rather than invent businesses or ambiguous labels.
Target merchant geography: 50% Canada, 20% Quebec, prioritizing QC/ON/BC/AB.
Balance available L3s with explicit per-place cap 10 and per-chain cap 2,000 rows.
QC render language target 70% FR; other Canada 10% FR. French describes generated
bank wrappers, not a verified language attribute of the public business name.
Reuse places_eval.rendered and existing normalization/PlacesLookup candidate logic.
Assign cities, business/chain identities and normalized business names independently
to compatible split partitions; exclude incompatible intersections. Canonicalize
province aliases. Missing-city records are excluded, not invented locations.
Train/val/test partitions: train, val, test_unseen_city, test_unseen_chain,
not_in_db_control, test_fr_qc. Every evaluation partition also has unseen cities
and businesses; unseen-chain specifically requires a sourced chain identity.
Train-visible SQLite includes selected train places/chains only, with evaluation
sources absent before candidate limits. Control sources are never searchable.
No public source acquisition, production training, PDF/OCR or private data.

## 4. Scope and constraints

Authorized local WSL venv on Humza-Desktop; OVH restriction does not apply.
At most two heavy processes; native threads bounded. Never open private roots or
Documents/Statements. Preserve existing checkout changes. Code/notes remain
uncommitted in experiments/statement-trial. Publish only plan/index and required
notebook entries via temporary worktree, rebasing concurrent main changes.
Amounts/date/client context are fictional; missing v3.1 exact amounts are generated
within their recorded amount bucket and explicitly marked as generated.

## 5. Expected outcomes (pre-registered, do not edit after start)

- Q1: ≥95% of L3s that have source places have ≥200 train rows. List missing/thin L3s and reasons.
- Q2: zero leakage: no place_id, chain_id or held-out city crosses train↔val/test. Exact normalized-descriptor overlap between train and test merchant rows = 0. Generic nonmerchant overlap is reported separately.
- Q3: 0 mojibake patterns; 100% valid Decimal amount strings; 100% rows with label_source; every l3 exists in taxonomy_v2 with consistent l2/l1/view fields; 0 private/real-v1/holdout references in the dataset export-guard scan.
- Q4: French rows ≥50% of QC merchant rows and ≥15% of all CA merchant rows. CA ≥40% and QC ≥15% of merchant rows.
- Q5: report lookup-pipeline accuracy per split/slice and char TF-IDF + logistic regression trained on train only, evaluated on val/test at L1/L2/L3. Shuffled-label L3 control accuracy ≤2× majority-class rate.
- Q6: reports/review_sample.md contains 30 fixed-seed random rows per split, including descriptor, l3, budget, bookkeeping, render_ops.
- Q7: same-seed build rerender on a deterministic 1% subset reproduces identical shard SHA-256s.
- Q8: reports/datasheet.md records sources, licenses/attribution (Overture CDLA/Apache/CC0, NSI BSD-3, Wikidata CC0), counts per split/L1/L3/region/language/client_type, known limitations, intended use.

## 6. Procedure

1. Commit/push registration before generation. Inventory current source schema,
   source and taxonomy hashes, packages and nonmerchant crosswalk evidence.
2. Sample a bounded L3/geographic reservoir; map chains only with unambiguous
   source evidence. Exclude ambiguous crosswalk rows with counts. Freeze parent
   and household manifest, rule/seed and SHA-256 before rendering.
3. Render generic processors/store/truncation/locality/accent/case/EN/FR profiles.
   Generate Decimal amounts from a recorded per-L3 range table and fictional dates.
   Record source lineage, mapping confidence, groups and every transform.
4. Build train-only lookup index; compute lookup_resolvable for every distinct
   descriptor through PlacesLookup (cache repeated queries). Write bounded shards.
5. Run integrity and VAL diagnostics. Use at most ONE fix round based only on
   VAL/integrity; record omissions/collisions. Then freeze hashes before final
   baseline scoring. Never tune on final test labels or error rows.
6. Train report-only character TF-IDF/logistic and shuffled-label sanity controls.
   Use bounded deterministic train/evaluation samples if full fitting exceeds
   resources; preregister caps of 120k train and 10k evaluation rows per split,
   reporting sample hashes, population and uncertainty. Lookup statistics cover
   the complete emitted population. Fixed settings, no model search.
7. Rerun deterministic 1% subset construction; compare shard bytes/hashes. Write
   quality JSON/Markdown, review sample, datasheet, file hashes and disk counts.
8. Fill §§9–11 and index; append notebook entries if present on latest main;
   commit/push results only, stop after dataset and report.

## 7. Acceptance gates

Q1–Q8 retain their stated targets. A missing/unmeasured target fails. Any final
failure is reported without target changes or further fixes. No new unit tests or
full-project validation. Only the requested dataset diagnostics and sanity fits.

## 8. Deliverables

F:/projects/finance-models-data/synthetic/categorizer-v4/: sharded JSONL, frozen
split manifest and hash, train-visible lookup index, range/crosswalk contracts,
source/version/hash receipts, reports/quality.json and .md, review_sample.md,
datasheet.md and checksums. Uncommitted catv4 helpers and CATV4_NOTES.md.
Registration and results commits carry the requested co-author trailer.

---

## 9. Results (filled after execution)

**Overall PASS: Q1 PASS; Q2 PASS; Q3 PASS; Q4 PASS; Q5 PASS; Q6 PASS; Q7 PASS; Q8 PASS.**

Registration `3313cbe` was pushed before generation. Local root:
`F:/projects/finance-models-data/synthetic/categorizer-v4/`. Code and CATV4_NOTES.md stay uncommitted in the original experiment checkout.

Generated 1,677,436 rows from 140,585 observed source places and 462 recognized chain components. Frozen selection: 140,689 merchant parents, 272,360 nonmerchant parents. Maximum repetition 10 rows/place and 2000 rows/chain.

| Split | Rows |
|---|---:|
| train | 1166338 |
| val | 174338 |
| test_unseen_city | 228860 |
| test_unseen_chain | 5250 |
| not_in_db_control | 83970 |
| test_fr_qc | 18680 |

Shares: `{"CA_merchant": 0.4995957514041945, "FR_of_CA": 0.351364018405345, "FR_of_QC": 0.7195401168670638, "QC_merchant": 0.20267088755341348}`. CA/QC denominators are merchant rows; French means generated-wrapper language.

L3 coverage: 275/285 source leaves have >=200 train rows (96.49122807%); 292/338 taxonomy leaves occur anywhere. Q1 independently counts all mapped source places, including locality/disagreement exclusions. Full counts are in reports/coverage.json. Thin/missing leaves:

- academy: 10; scarce_sources_after_disjoint_identity_city_partitions_and_caps.
- built_feature: 70; scarce_sources_after_disjoint_identity_city_partitions_and_caps.
- canyon: 0; scarce_sources_after_disjoint_identity_city_partitions_and_caps.
- class_venue: 90; scarce_sources_after_disjoint_identity_city_partitions_and_caps.
- dam: 20; scarce_sources_after_disjoint_identity_city_partitions_and_caps.
- public_facility: 0; scarce_sources_after_disjoint_identity_city_partitions_and_caps.
- religious_landmark: 30; scarce_sources_after_disjoint_identity_city_partitions_and_caps.
- religious_retreat_or_center: 0; scarce_sources_after_disjoint_identity_city_partitions_and_caps.
- toll_station: 50; scarce_sources_after_disjoint_identity_city_partitions_and_caps.
- utility_energy_infrastructure: 80; scarce_sources_after_disjoint_identity_city_partitions_and_caps.

Readback: 0 integrity violations; 70 shard hashes verified. Group overlaps: `{"not_in_db_control": {"business": 0, "chain": 0, "city": 0, "household": 0, "normalized_name": 0, "place": 0}, "test_fr_qc": {"business": 0, "chain": 0, "city": 0, "household": 0, "normalized_name": 0, "place": 0}, "test_unseen_chain": {"business": 0, "chain": 0, "city": 0, "household": 0, "normalized_name": 0, "place": 0}, "test_unseen_city": {"business": 0, "chain": 0, "city": 0, "household": 0, "normalized_name": 0, "place": 0}, "val": {"business": 0, "chain": 0, "city": 0, "household": 0, "normalized_name": 0, "place": 0}}`. Merchant descriptor overlaps: `{"not_in_db_control": 0, "test_fr_qc": 0, "test_unseen_chain": 0, "test_unseen_city": 0, "val": 0}`. Generic nonmerchant descriptor overlaps: `{"not_in_db_control": 0, "test_fr_qc": 0, "test_unseen_chain": 0, "test_unseen_city": 883, "val": 521}`.

The initial collision filter removed 1804 train variants matching 214 evaluation normalized descriptor keys. This exclusion changed train renderings only; all labels and frozen split assignments remained fixed. No final accuracy/error-driven changes.

That same pre-baseline round normalized 1154 source account aliases from line_of_credit to LOC and excluded 10 variants from one irrecoverably corrupted source locality. Initial readback and before/after hashes remain in initial_readback_audit.json and alias_fix.json; the frozen parent/split assignments were preserved. No locality spelling was invented.

| Split | Lookup L1 / L2 / L3 | Char L1 / L2 / L3 | Shuffle L3 / majority |
|---|---|---|---|
| train | 0.957627 / 0.955767 / 0.954817 | train fit only | n/a |
| val | 0.140113 / 0.137612 / 0.137497 | 0.628200 / 0.534200 / 0.470500 | 0.011500 / 0.035965 |
| test_unseen_city | 0.349423 / 0.344075 / 0.343988 | 0.732500 / 0.651400 / 0.605300 | 0.031300 / 0.089024 |
| test_unseen_chain | 0.000000 / 0.000000 / 0.000000 | 0.204571 / 0.185333 / 0.132571 | 0.000000 / 0.497143 |
| not_in_db_control | 0.000869 / 0.000655 / 0.000560 | 0.607400 / 0.485600 / 0.410800 | 0.000000 / 0.031916 |
| test_fr_qc | 0.000482 / 0.000375 / 0.000321 | 0.513900 / 0.370900 / 0.298400 | 0.000000 / 0.074411 |

Lookup covers the complete emitted population and CA/QC/language/chain/nonmerchant slices in reports/lookup.json. Character/shuffle fitting uses fixed-seed caps of 120,000 train and 10,000 per evaluation split; actual samples/populations and ID hashes are in reports/baselines.json. Descriptor text only; fixed char 3–5 TF-IDF/20k features and one-vs-rest liblinear logistic. No settings search or production artifact. Train times seconds: `{"char_logistic": 174.54244923591614, "label_shuffle": 152.12841486930847}`; peak process RSS 628,957,184 bytes; 0 recorded warnings.

Overture 2026-10-21.0 repaired Canada snapshot, record-level CDLA-Permissive-2.0 / Apache-2.0 / CC0-1.0; NSI snapshot c4d1e8aa2ecfff47a41bba346cfbfe69ba1f770d, BSD-3-Clause; Wikidata CC0-1.0. Sources, input hashes and original attribution/NOTICE/LICENSE text are local. Canada unknown operating status remains NULL. No new acquisition.
Reproducibility: 16640 hash-selected 1% rows, 70 identical subset shard SHA-256s after independent rerender from frozen parents and unchanged index. Review file has 30 fixed-seed rows per split; human gold review is not claimed.

Build wall 738.374s; integrity correction 161.944s; baseline fitting/scoring 334.254s (sampling excluded). Root size 2,546,345,787 bytes (2.371469 GiB), including index, provenance, reports and subset copies; native train-index replica is additional. At most two heavy processes, native threads capped at four. Packages were unchanged. No unit tests, full-project validation, PDF/OCR, production training or private data access ran.

| Artifact | SHA-256 |
|---|---|
| frozen_splits.json | `fb572fef7fd770514f5b503d28227381f0865dc09b20ccfac4c3b143e4f751db` |
| sources.json | `2347e45f65e939b779f73bc22d89c4033b3591e6edddd4ec70d7ec2b937ec205` |
| reports/shard_sha256.json | `2259041ebe0e3cb437cd080c8fc0e1f8f356cbc297de765437c9bbb7fb1af4fe` |
| train_visible.sqlite | `1a0a86e301cbb0c430fc1995f6468b9388e81393e8a093e38460c9ca1c4c0caf` |
| reports/quality.json | `979730fcba8ffbaab2ff2aae11216568486912b3dec9f556926d9c5d59330182` |
| reports/baselines.json | `8c5ac3181766de21f0b0ba1d7ee4038f001acc35083263f820b654d8ea386718` |
| reports/readback_audit.json | `8e7516f341777128def7dea56f88bc16977614df29ad55cc66e95bff9a38b72f` |
| reports/reproducibility.json | `d13e78d9a0663b1c8e30b613db3ce3e7bbe7b28943c3991140432a6cca9a9228` |
| reports/artifacts.json | `a9371399febec1b5c201b86e83230a4da8b5d621acde2d9a8faff7f135874f30` |

## 10. Expected vs actual

| Gate | Expected | Actual | Verdict |
|---|---|---|---|
| Q1 | >=95% source L3 at >=200 train rows | 275/285 = 96.49122807% | PASS |
| Q2 | zero train/evaluation group and merchant normalized-text overlap | {"not_in_db_control": 0, "test_fr_qc": 0, "test_unseen_chain": 0, "test_unseen_city": 0, "val": 0}; group counts above | PASS |
| Q3 | zero integrity violations, 100% Decimal/label/contract validity | 1677436 rows; 0 violations | PASS |
| Q4 | CA>=40%, QC>=15% merchants; FR>=50% QC and >=15% CA | {"CA_merchant": 0.4995957514041945, "FR_of_CA": 0.351364018405345, "FR_of_QC": 0.7195401168670638, "QC_merchant": 0.20267088755341348} | PASS |
| Q5 | report lookup and L1/L2/L3 sanity baselines; shuffle<=2x majority | L1/L2/L3 and shuffle/majority values above; full split/slice reports local | PASS |
| Q6 | 30 fixed-seed rows per split | 30 random rows per split, fixed seed | PASS |
| Q7 | same-seed 1% shard SHA-256 equality | 70 identical subset shard hashes | PASS |
| Q8 | datasheet with sources/licenses/counts/limitations/intended use | datasheet, full marginal/joint counts, sources/licenses written | PASS |

## 11. Deviations and follow-ups

- Actual size is source-constrained rather than exactly 1.8M, within the requested 1.5–2.5M band. Unseen-chain/FR-QC parent quotas are smaller than planned after complete identity/city intersections and caps. No split rules relaxed.
- A pre-freeze sampler authoring attempt was stopped to correct redundant hashing of identical identity keys and inclusion of reference destinations. It published no frozen manifest or descriptors. One later integrity-only collision fix; section 5 unchanged.
- The one consolidated pre-baseline integrity round also normalized legacy LOC aliases and excluded a ten-variant family with irrecoverable locality encoding damage. The split manifest hash remained unchanged. No correction followed final baseline scoring.
- The same integrity round narrowed a legacy character-only encoding detector: 503 valid-accent false positives were separated from actual damaged UTF-8 patterns. Valid French Â/Portuguese Ã remain unchanged. The initial sampler used the conservative legacy detector, which can exclude valid uppercase-accent source names; no resampling after split freeze. Builder integrity.json preserves the initial overbroad diagnostic; readback_audit.json supplies the final encoding result.
- Reference-destination leaves are retained for literal source-place coverage, without asserting a transaction occurred. Amount bands are broad authored fictional priors, not learned spending distributions.
- No government_taxes rows exist in v3.1 inputs; none were invented. Ambiguous legacy rows are excluded and counted. Exact source amounts/date/currency are absent: generated bucket-bounded amounts, CAD/date context are marked explicitly.
- Chain rows are sourced physical chain locations whose unambiguous NSI tags agree with the source L3. Uncertain coarse brands are not forced into fine leaves. Unrecorded identity aliases and unresolved municipal aliases remain limits.
- The train-visible index contains selected train places/aliases only. Every evaluation slice also has unseen cities/businesses. lookup_resolvable means accepted mapped category, not a known-correct prediction.
- Character/shuffle baselines use the preregistered bounded samples; lookup and integrity cover every row. No synthetic/public-name metric establishes real-statement accuracy, deductibility or reviewed gold. No final tuning or production model; stop here.
- Section 5 was compared as raw UTF-8 against pushed registration 3313cbe: identical, SHA-256 `0fc57c18d64dcdba8bbc60cd5a69130b0babea7d81d6a82e2d2dc678e3888f8d`. PowerShell's native Git-output decoding initially produced a false mismatch; raw Git bytes confirmed no edit.
