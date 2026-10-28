# Categorizer dataset v4.1

- Status: done
- Written: 2026-10-27 by Codex implementation sub-agent
- Executor: Codex on Humza-Desktop
- Related: [v4](2026-10-27-categorizer-dataset-v4.md)

## 1. Problem

V4 passed automatic checks but human row review found uniform category sampling,
nonpayable POIs, noisy categories, implausible processors, generic bookkeeping,
repeated store tokens and absent government payments. Repair realism in a new root.

## 2. First principles

Public names plus fictional context are weak supervision, not statement gold.
Spending aggregates are not transaction counts: divide allocated annual spending
by explicit authored ticket estimates, normalize, and disclose assumptions/floors.
Bookkeeping contracts describe conditional routing, never establish deductibility.
Preserve disjoint identities/cities/households and freeze before augmentation.

## 3. Decisions

Seed 202610275; lineage parent 202610274. Reuse v4 parent split assignments,
source receipts, taxonomy and renderer/baseline helpers. Filter eligible parents
through explicit payable category, confidence >=0.8 and keyword contradictions.
Reweight retained place render counts and/or bounded resampling of eligible source
parents without moving any group between splits. Up to 10 variants per place;
rare train leaves target 200 rows where sufficient eligible sources exist. Report
unreachable quotas rather than relax identity isolation. Record per-L3 spending
allocation/ticket/frequency/source/rationale, per-L2 processors, all 338 bookkeeping
rules and per-place seeded render identifiers. Add >=5,000 authored government
rows with disjoint fictional household groups and explicit jurisdiction evidence.
Target 1.5–2.5M rows where source caps permit; report actual size and constraints.
CA/QC merchant shares target 50%/20%; FR wrappers QC 70%, other CA 10%.

## 4. Scope and constraints

Windows-local WSL builds and requested diagnostics authorized; no new unit tests
or full-project checks. At most two heavy processes; four native threads each.
Read public StatCan SHS/BLS CE aggregate pages only; record retrieval/license/URLs.
Places SQLite is read-only. Never access private data or Documents/Statements.
V4 stays untouched. Code/notes uncommitted on experiment/statement-trial.
Publish this plan and later results/notebook appendices only through temporary
origin/main worktrees, with requested co-author trailer; no other publishing.

## 5. Expected outcomes (pre-registered, do not edit after start)

- Q1: >=95% of transactable L3s with eligible source places have >=200 train rows; list thin/missing and exclusions. Denylisted reference POIs are outside this adapted denominator; report literal v4 denominator too.
- Q2: zero train/evaluation place, chain, business, normalized-name, held-out-city and household overlap; zero merchant normalized-descriptor overlap. Report generic nonmerchant overlap separately.
- Q3: zero mojibake/export-guard/invalid Decimal/label-source/taxonomy-parent/budget/bookkeeping-rule inconsistencies; every L3 exists in taxonomy v2. Context remains fictional and explicit.
- Q4: CA >=40%, QC >=15% of merchants; French >=50% QC and >=15% CA merchants.
- Q5: full-population lookup and capped character TF-IDF/logistic L1/L2/L3 reports; per-row and macro-L3 accuracy; shuffled-label L3 <=2x population majority per split. Same v4 caps: 120k train, 10k per evaluation split; fixed char 3–5, 20k features, liblinear one-vs-rest, no search.
- Q6: 40 fixed-seed random rows per split with descriptor, L3, budget, bookkeeping, render operations, and actual agent review with every unrealistic row/reason recorded.
- Q7: independent deterministic 1% rerender yields identical shard SHA-256s.
- Q8: datasheet/sources with URLs, retrieval date, licenses/attribution, full split/L1/L3/region/language/client counts, assumptions/floor effects/limitations/intended use.
- R1: actual top-10 merchant L2 shares within +/-30% relative of contracts/l3_weights.csv frequency targets (global eligible merchant denominator; list source shortfalls).
- R2: zero denylisted-category rows and zero processor/L2 implausibilities.
- R3: 100% rows carry a per-L3 bookkeeping rule id, with all 338 taxonomy rules present; list uncertain leaves.
- R4: no individual store-number or terminal token exceeds 0.1% of all rows; report top-20 non-name tokens before/after, distinguishing structural words from identifiers.
- R5: >=5,000 government/tax rows covering CA federal, QC, >=3 other provinces, US federal and >=3 states, using EN/FR bill payment/PAD descriptors and explicit taxonomy mapping.
- R6: final self-review unrealistic rate <=5%; if initial rate >10%, perform ONE VAL/integrity-only fix and resample. No tuning from test error content; test-informed design changes invalidate unseen claims.

## 6. Procedure

1. Push registration before implementation/build. Inventory source, v4 contracts,
   code, taxonomy, source confidence and runtime versions without private access.
2. Read aggregate tables; author auditable weight/payability/contradiction/processor/
   bookkeeping/government contracts. Freeze filtered/reweighted parents before render.
3. Reuse v4 generation/index/shards with category-plausible transforms and varying
   deterministic identifiers; apply rules per row. Count dropped places per rule.
4. Measure leakage/integrity/weights/floor/geography/token statistics; at most one
   consolidated VAL/integrity fix. Freeze data/contracts before final baselines.
5. Generate and actually read 40-row/split sample, record all realism judgments;
   if >10% trigger the one permitted correction on VAL/integrity evidence only.
6. Rerender 1%; run bounded same-settings character/shuffle fits and full lookup;
   report v4 comparison including macro-L3 and changed majority rates.
7. Write reports, datasheet, hashes, §§9–11 and append notebook learnings; push
   only authorized documents from latest main, remove temporary worktree. Stop.

## 7. Acceptance gates

Q1–Q8 and R1–R6 above; missing measurements FAIL. Keep section 5 byte-identical
to registration. Failures remain visible; no threshold changes or final-test tuning.
Agent self-review is not independent human review. Tax rules remain experimental.

## 8. Deliverables

F:/projects/finance-models-data/synthetic/categorizer-v4.1/: bounded JSONL shards,
frozen split manifest, train index, contracts/l3_weights.csv, processor/payability/
contradiction/bookkeeping tables, source receipts, drop/floor/token reports,
review_sample.md, quality gate tables, baseline comparison, datasheet and hashes.
Uncommitted experiments/statement-trial/catv41_*.py and CATV41_NOTES.md.
Registration/results commits plus append-only notebook entries, no code commits.

---

## 9. Results (filled after execution)

**Overall FAIL.** Q1 PASS; Q2 PASS; Q3 PASS; Q4 PASS; Q5 PASS; Q6 PASS; Q7 PASS; Q8 PASS; R1 PASS; R2 PASS; R3 PASS; R4 PASS; R5 PASS; R6 FAIL.

Registration `f5a7046` pushed before implementation/build. Output: `F:/projects/finance-models-data/synthetic/categorizer-v4.1/`. Original experiment branch has no new commits; v4 payloads unchanged. Local Python 3.12.14; no new dependencies, unit tests, full-project checks, private data, PDF/OCR or production model. At most two heavy processes, four native threads each.

Emitted 1,661,413 rows. Physical merchant events 1,260,457 from 82,285 selected source places. Unique physical normalized descriptors: `{"not_in_db_control": 14083, "test_fr_qc": 2438, "test_unseen_chain": 712, "test_unseen_city": 27439, "train": 262124, "val": 28085}`. Event caps: 1000/place and 2000/chain. Repeated texts are frequency resampling, not independent businesses.

| Split | Rows |
|---|---:|
| train | 1143217 |
| val | 163866 |
| test_unseen_city | 239304 |
| test_unseen_chain | 11640 |
| not_in_db_control | 73354 |
| test_fr_qc | 30032 |

### Frequency targets and actuals

| L2 | Target share | Actual share | Relative deviation |
|---|---:|---:|---:|
| community_and_government.utilities | 2.483644% | 2.201147% | -11.3743% |
| digital_services.software_and_media | 5.871958% | 5.886233% | +0.2431% |
| food_and_drink.coffee_and_beverages | 17.393874% | 17.763330% | +2.1241% |
| food_and_drink.restaurants | 11.181776% | 11.887524% | +6.3116% |
| shopping.clothing_and_beauty | 6.057226% | 6.503588% | +7.3691% |
| shopping.food_retail | 9.909032% | 10.325889% | +4.2068% |
| shopping.general_retail | 5.225961% | 4.304759% | -17.6274% |
| shopping.pharmacies | 6.620625% | 6.847601% | +3.4283% |
| travel_and_transportation.fuel_and_charging | 4.968122% | 4.797933% | -3.4256% |
| travel_and_transportation.ground_transport | 9.589161% | 9.106892% | -5.0293% |

Floor effect: 16,870 additional requested train events in source-available strata; allocated and final emitted rows per L3 in `reports/floor_effect.csv`. Thin/missing eligible source leaves: `{}`. Literal v4 denominator retained for comparison: 172/285 source leaves at 200 train rows.

### Baseline comparison

All numbers are fractions. Lookup: complete population, abstentions incorrect. Character: same v4 caps/settings; macros average recalls of L3s observed in each evaluation sample/population. Train has no in-sample character score.

| Split | Rows v4.1 | Lookup v4 row / macro | Lookup v4.1 row / macro | Char v4 row / macro | Char v4.1 row / macro | Majority v4 / v4.1 |
|---|---:|---|---|---|---|---|
| train | 1143217 | 0.954817 / 0.950414 | 0.865117 / 0.857145 | n/a / n/a | n/a / n/a | 0.036236 / 0.091194 |
| val | 163866 | 0.137497 / 0.032353 | 0.147346 / 0.056261 | 0.470500 / 0.410545 | 0.595900 / 0.293509 | 0.035965 / 0.095529 |
| test_unseen_city | 239304 | 0.343988 / 0.032570 | 0.330588 / 0.054317 | 0.605300 / 0.442858 | 0.676000 / 0.300142 | 0.089024 / 0.085139 |
| test_unseen_chain | 11640 | 0.000000 / 0.000000 | 0.000000 / 0.000000 | 0.132571 / 0.243443 | 0.344500 / 0.277918 | 0.497143 / 0.224141 |
| not_in_db_control | 73354 | 0.000560 / 0.000817 | 0.005562 / 0.000777 | 0.410800 / 0.438638 | 0.580000 / 0.232655 | 0.031916 / 0.113818 |
| test_fr_qc | 30032 | 0.000321 / 0.000278 | 0.006993 / 0.001081 | 0.298400 / 0.327684 | 0.580600 / 0.194232 | 0.074411 / 0.131993 |

V4 row scores reproduced exactly with unchanged caps/configuration; new macro measurements saved under v4.1/comparison_v4, with no v4 writes. Character sample seed follows each dataset seed. Macro-L3 averages recalls of truth leaves present in the evaluation sample/population, including zero recalls. Different weighted majority rates and repeated descriptors change per-row denominators; no real-statement accuracy claim. Full L1/L2/L3, shuffle and sample hash reports are local.

### Source and review receipts

StatCan SHS 2023: https://www150.statcan.gc.ca/n1/daily-quotidien/250521/dq250521a-eng.htm (retrieved 2026-10-27, Statistics Canada Open Licence). BLS CE 2024 Table A/B: https://www.bls.gov/news.release/cesan.nr0.htm (retrieved 2026-10-27, U.S. government public domain). Spending shares are public aggregates; tickets, fine allocations and context priors are authored assumptions. Periods/populations differ and proxy buckets overlap; not measured L3 transaction counts. Inherited Overture/NSI/Wikidata licenses and hashes remain in sources.json.

Per-rule drops: `{"category_disagreement": 17446, "chain_cap": 5496, "chain_slice_independent": 47243, "contradiction:attraction_stable": 286, "contradiction:logistics_infrastructure": 298, "contradiction:parking_contractor": 29, "contradiction:parking_other": 144, "contradiction:payee_natural_feature": 627, "contradiction:retail_institution": 329, "contradiction:utilities_office": 178, "contradiction_any": 1890, "denylisted_category": 3593341, "encoding_or_export_guard": 2305, "fr_slice_non_qc": 26836, "incompatible_split_groups": 5528985, "low_or_missing_confidence": 2181040, "missing_locality_or_license": 36804, "outside_priority_provinces": 29105, "public_art_field_infrastructure_category": 18972, "val_selected:amusement_park_not_tour": 2, "val_selected:any": 2951, "val_selected:chauffeur_not_short_fare": 439, "val_selected:general_store_not_clinic": 1, "val_selected:groceries_not_alcohol_only": 1077, "val_selected:nature_or_civic_nonpayee": 36, "val_selected:retail_not_contracting": 22, "val_selected:sports_facility_not_retail": 1, "val_selected:telecom_billing_not_installer": 26, "val_selected:transit_infrastructure_or_charter": 634, "val_selected:transit_operator_positive": 1201, "val_selected:warehouse_club_not_supplier": 31}`. Contradiction rules can overlap; contradiction_any is unique. Confidence >=0.8; missing confidence excluded. Per-L2 processors narrow further for recognized chains/large stores. All 338 bookkeeping contracts have individual IDs; conditional CRA lines/default personal treatment and context/uncertainty notes, not tax advice or independent gold.

Self-review: all 240 sampled rows read by the implementation agent; 27 judged unrealistic. See reports/review_sample.md and self_review.json for every row ID/reason. Independent human review is not claimed. All 240 final rows actually read. Initial 40/240 (16.67%); final 27/240 (11.25%). The ONE user-required additional VAL/integrity pass is used; no further rules or data edits follow this final sample. R6 FAIL is retained. Some judgments identify unsupported fine labels rather than independently proven business facts; this is single-agent self-review, not human gold. Final/test-specific category mistakes are listed without using them to add rules. Remote provider identity isolation was completed as structural integrity work before this final resample.

| Artifact | SHA-256 |
|---|---|
| frozen_splits.json | `3dcddad472dfa4adcb4777a0fce678af3ade1f3054640a9a208b942f8eec0552` |
| sources.json | `34ba8f022084e381da9784cbb3ce5c92a267bd7c589240f4fbdcbcd5f5dc6656` |
| contracts/l3_weights.csv | `35663476c9c7822fd8a5d391bea0443ff6bc2ac09c211564b4132a9457af2394` |
| contracts/bookkeeping_rules.json | `5df5363ebd882464ffd06e62f82e40478f346e365a0e60ea0fd33c3ec0ca7e49` |
| reports/shard_sha256.json | `847331f4aeec8713ec6a3ed863a596fe1508ca5e95b3678de30f1201d2744145` |
| reports/quality.json | `d5de47863d079abf62878c31e40cc0be00bcca54f5396ec9f4f3776fe3a15e88` |
| reports/baselines.json | `618b2143fac661ef40d0897d30072af4c518051f3c5bccbeb45fe8ca67603a42` |
| reports/baseline_comparison.csv | `9747d63ba67a8e287fd001b9754f27733d346ea57a14205833f705dd6f44bbaf` |
| reports/readback_audit.json | `10d4b5254c8ffce4c2375151b7db7f06a54db7abfc1138ff1d0a51d5e1804855` |
| reports/reproducibility.json | `256d33f3f17491061853a9cd96d60b90e67752588410f8606e5cbd86522f0c84` |
| reports/self_review.json | `e877b6fcb591d7e7c41bd64ed7fe2c9f137ceb8e3593e8a93077bf82dd40e7ab` |

## 10. Expected vs actual

| Gate | Expected | Actual | Verdict |
|---|---|---|---|
| Q1 | >=95% eligible source L3 with >=200 train rows | 172/172 = 100.0000% | PASS |
| Q2 | zero train/eval groups and physical/remote merchant normalized descriptor overlap | Keyed train/eval group overlap 0; physical/remote merchant normalized overlap 0; generic financial overlaps reported separately | PASS |
| Q3 | zero amount/encoding/label/taxonomy/bookkeeping/export violations | 1661413 rows; 0 violations | PASS |
| Q4 | CA>=40%, QC>=15%; FR QC>=50%, FR CA>=15% | {"CA_merchant": 0.4799084776394593, "FR_of_CA": 0.37648618623781627, "FR_of_QC": 0.749924644624047, "QC_merchant": 0.19740538550700262} | PASS |
| Q5 | full lookup; capped char/shuffle L1/L2/L3 and row/macro reports; shuffle<=2x majority | Full-population lookup; char 120k train/10k eval caps, all row/macro L3 reported; shuffle passes 5/5 | PASS |
| Q6 | 40 fixed-seed rows/split actually read, all unrealistic rows listed | 240 rows actually read, 40 per split; every unrealistic row listed | PASS |
| Q7 | independent 1% rerender identical SHA-256s | 16942 subset rows; 70 identical shard hashes | PASS |
| Q8 | datasheet and receipts complete | Datasheet, marginal/joint counts, two aggregate sources with retrieval/licenses, inherited source attribution, floor/drop/token reports | PASS |
| R1 | top-10 target merchant L2 within +/-30% relative | Maximum absolute relative top-10 L2 deviation 17.6274% | PASS |
| R2 | both zero | {"denylisted_rows": 0, "implausible_processor_rows": 0} | PASS |
| R3 | 100% rows, 338 per-L3 contracts | 1661413/1661413 rows with rule; 338 contracts; 311 uncertain leaves listed | PASS |
| R4 | no store/terminal token >0.1% of all rows | Maximum 200/1661413 = 0.012038%; v4 STORE #714 140581 rows (8.380707%) | PASS |
| R5 | >=5000; CA federal/QC/3 other provinces; US federal/3 states | {"CA-AB": 400, "CA-BC": 800, "CA-ON": 800, "CA-QC": 2000, "CA-federal": 1600, "US-CA": 800, "US-MA": 400, "US-NY": 400, "US-federal": 800, "all": 8000} | PASS |
| R6 | <=5% final agent self-review unrealistic | 27/240 = 11.2500% judged unrealistic | FAIL |

## 11. Deviations and follow-ups

- Source-availability-only preparation added bounded repeated fictional events to the ten visible descriptor profiles (up to 1000 events/place, 2000/chain), rather than pretending additional independent POIs exist. Multiplicities were frozen before rendering or v4.1 scoring. Frequency/floor/source shortfalls are recorded.
- Added explicit remote digital subscription recipes because physical POIs do not represent online billing. These use whole provider-family and household groups; all derivatives of a provider stay together, and direct lookup knowledge is train-only. R1 includes physical plus remote merchant events; Q4 physical-place geography remains comparable to v4.
- One consolidated pre-baseline integrity correction: broadened denylist to public art/outdoor fields/park-and-ride, removed 640 selected parents, zeroed their weights and renormalized unchanged spending/ticket assumptions; no retained group moved splits. An interrupted partial attempt is retained outside the release root in native WSL staging. A cross-device metadata rename failed and resumed from its checkpoint using copy/move; no additional sampling/tuning pass. Train merchant normalized-text collisions are excluded and counted.
- The registered section 5 is byte-identical to registration. No targets changed. Bookkeeping contracts remain uncertain/context-dependent for many leaves; source labels, municipal/brand aliases and aggregate-to-frequency assumptions need independent human evidence. No real bank statement was opened.
- Final failures remain failures; no final-test error tuning. User review remains necessary before accepting realism or training a production model.

- Initial actual self-review judged 40/240 unrealistic (16.67%), so the user-required ONE additional VAL/integrity pass followed. Its rules were frozen and hashed before any test sample was read; no test-specific additions. It removes unsupported transit sites/charters, refuge/civic sites, clear supplier/retail/category contradictions, and corrects utility bank-format account types/processors. Explicit public-operator fare events backfill missing payable transit evidence; fictional amount bands are not verified current tariffs. Initial sample/all reasons and diagnostics remain under reports/initial; full initial population is in native staging. This extra pass follows the explicit R6 trigger; no final-sample-driven second pass.

- The same pre-final-resample integrity phase explicitly groups direct subscription/fare provider families, including AWS/Kindle under Amazon, and honors observed physical group splits. Compatible existing households remain; incompatible fictional households are replaced before augmentation. Unbound provider groups are deterministically stratified for train L3 coverage. Direct lookup knowledge is built from train parents only. Thus remote merchant recipes do not exploit the generic financial-descriptor overlap exception. The initial implementation generic-template treatment is replaced by this stricter identity contract before final resampling.
- Direct identity completion preserves the verified physical index, physical parent/amount/tax/processor contracts and physical prediction pipeline. Full-population lookup counters are updated by exact replacement of every affected direct prediction, checking every legacy financial prediction unchanged and rescoring physical-transit macro components; source full-pass counters and proof are archived. A fresh independent 1% rerender covers the entire final export. See direct_identity_completion.json; this is not a claim that every unchanged physical descriptor was queried a second time after metadata grouping.

Section 5 raw UTF-8 SHA-256: `69941ff97998fbdc628e16da5d35a82e44b37f2ec6da6e97eba786d780108841`.
