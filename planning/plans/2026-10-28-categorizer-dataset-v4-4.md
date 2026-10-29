# Categorizer dataset v4.4

- Status: results recorded; R6b FAIL pending independent review
- Written: 2026-10-28 by Codex implementation sub-agent
- Executor: Codex on Humza-Desktop
- Related: [v4.3](2026-10-28-categorizer-dataset-v4-3.md)

## 1. Problem

Independent v4.3 review found 4/300 WRONG and 15 MINOR. Remaining flaws include
corporate/wholesale places, listing artifacts, geography-blind brands, inconsistent
sibling labels, implausible transport/grocery amounts and concentrated held-out chains.

## 2. First principles

Public identities plus fictional events are weak supervision, not gold. Apply
vetoes before every acceptance path. Keep whole identity groups disjoint, record
evidence, prefer supported specific siblings, and drop contradictory sources.

## 3. Decisions

Seed 202610278. Reuse v4.3 frozen public parents/contracts in new catv44 scripts.
Use explicit brand regions with public URLs and/or NSI locationSet. Canonical
brand display excludes listing branch fragments. Bound fares/tickets by subtype.
Reassign additional complete chain components into test_unseen_chain using only
source metadata, exclude conflicting held-out-city components, cap each chain.
Record all changes, before/after pattern counts and frozen input/code hashes.

## 4. Scope and constraints

Local Windows/WSL execution explicitly authorized. One heavy process in this
workstream, native threads <=4, alongside another child's LLM build. No new tests,
full-project validation, private data, gated reads, PDF/OCR, services or dependency
changes. Places DB read-only. V4.3 untouched. Scripts/notes stay uncommitted.
Only plan/results and append-only notebook entries published via temporary main
worktree; preserve unrelated edits. Evaluation slices are development diagnostics:
prior review content informs this revision, so no untouched holdout claim.

## 5. Expected outcomes (pre-registered, do not edit after start)


- Q1: >=95% of accepted-source L3s reach 200 train rows; list retained/thin/absent and literal v4.1 denominator, including evaluation-only sources. Recover arts_and_crafts_space, planetarium and stadium_arena where supported, otherwise explain.
- Q2: zero train/evaluation place, chain, business, normalized-name, held-out-city and household overlap; zero merchant normalized-descriptor overlap. Report generic nonmerchant overlaps separately.
- Q3: zero encoding/export/Decimal/label-source/taxonomy/budget/bookkeeping errors; every amount within recorded bounds. Token-boundary truncation retains hyphenated tokens; no trademark junk or fused name/locality.
- Q4: CA >=40%, QC >=15% physical merchants; French >=50% QC and >=15% CA merchants.
- Q5: full-population lookup and capped character TF-IDF/logistic L1/L2/L3; row and macro L3 and L2 accuracy, v4.3 comparison, majority rates; shuffled-label L3 <=2x population majority per split. Inherit 120k train/10k evaluation caps, char 3-5, 20k features, liblinear one-vs-rest, no search.
- Q6: separate informational self-review of 40 fixed-seed rows per split, actually read; every unrealistic row/reason recorded. Cannot satisfy R6b.
- Q7: independent deterministic 1% rerender, identical shard SHA-256s.
- Q8: datasheet/sources with URLs, retrieval dates, licenses/attribution, split/L1/L3/region/language/client counts, assumptions/floor effects/limitations; acceptance counts by path and L3.
- R1: all actual top-10 merchant L2 shares within +/-30% relative of unchanged inherited frequency targets; ground_transport must PASS; verify fuel weight and disclose source shortfalls.
- R2: zero denylisted categories and processor/L2 implausibilities; recurring/PAD only recurring-plausible leaves.
- R3: 100% rows carry per-L3 bookkeeping rule id; all 338 rules retained, uncertain leaves listed.
- R4: no store-number/terminal token exceeds 0.1% of all rows; top-20 non-name tokens before/after, structural words separated from identifiers.
- R5: >=5000 government/tax rows, CA federal/QC/three other provinces and US federal/three states, EN/FR bill/PAD and explicit taxonomy mapping.
- R6b: independent review of 300 fixed-seed merchant rows, exactly 50 per split, reports/precision_sample.jsonl including descriptor, amount, currency, L3, acceptance path and provenance. Implementation agent does not judge it; parent supplies reviewer. Target <=2% wrong and <=3% MINOR; pending is not PASS.
- R7: zero intersection/address-pattern merchant names; zero utility/telecom/insurance bill rows outside sourced authored list.
- R8: zero brand/chain identities assigned more than one L3 across all acceptance paths.
- R9: 100% subscription rows match recorded provider/plan/currency/tax price point; zero delivery rows below recorded platform minimum.
- R10: every veto rule reports dropped/relabelled counts, including zeros; zero surviving rows match applicable veto patterns.


- R11: zero emitted merchant names matching universal non-consumer veto (including brand paths).
- R12: zero listing-artifact pattern matches; report v4.3 before/v4.4 after counts.
- R13: zero brand rows outside recorded operating region; explicit authored table or NSI locationSet.
- R14: zero violations of explicit near-duplicate L3 disambiguation contract; generic evidence uses generic L3; contradictions dropped.
- R15: test_unseen_chain >=40 distinct chains, no chain >5% of the split; report count and cap, zero identity leakage.

## 6. Procedure

1. Publish registration before implementation/build.
2. Author source rules and disambiguation/region/amount contracts; read permitted public sources.
3. Freeze complete source/identity partitions before rendering and scoring.
4. Run bounded dataset diagnostics, full lookup, unchanged capped character/shuffle baselines and 1% rerender.
5. Draw 300 independent-review events without judging; read separate 240-row Q6 review.
6. Publish measured results and append-only notebooks; preserve section 5 bytes.

## 7. Acceptance gates

Carry Q1-Q8 and R1-R10 (R6b replaces R6), plus R11-R15. Missing measurement FAIL.
R6b pending independent parent review is not PASS. Do not silently relax failures.

## 8. Deliverables

F:/projects/finance-models-data/synthetic/categorizer-v4.4/, uncommitted catv44_*.py,
CATV44_NOTES.md, gate table, rows/split, v4.3 comparison, publication SHAs and
reports/precision_sample.jsonl (300 events including amounts).

---

## 9. Results (filled after execution)

2026-10-28 R6b result note: independent review 13/300 WRONG (4.3%), 19 MINOR (6.3%): FAIL; superseded by v4.5.

**Not accepted: R6b FAIL until independent parent review measures WRONG and MINOR rates.** The implementation agent did not read or judge the 300-row precision sample. Missing precision measurement is not a pass.

Registration `92b7d7f590e3b29f7e703fac0db2c2f103a9f3f2` pushed before implementation/build. Seed 202610278, output `F:/projects/finance-models-data/synthetic/categorizer-v4.4/`. V4.3 preserved by frozen-parent and shard-manifest hashes. Local WSL Python 3.12.14; one heavy child at a time, four native threads, alongside the sibling LLM build. No new unit tests, full-project validation, private data, PDF/OCR, service or dependency work. Places DB not mutated or rescanned. Builders and CATV44_NOTES.md remain uncommitted.

Built 1,335,881 rows, 868,184 physical merchant events from 29,780 source parents. Repeated fictional events are not independent merchants. Coverage: 143/145 accepted-source L3s at 200 train rows. Literal v4.1 coverage 138/172. Thin leaves are listed in precision_audit.json.

| Split | Rows |
|---|---:|
| not_in_db_control | 47031 |
| test_fr_qc | 21895 |
| test_unseen_chain | 11990 |
| test_unseen_city | 222457 |
| train | 907260 |
| val | 125248 |

Held-out-chain diversity: 60 actual chains; frozen cap 200 events/chain and <=20 source parents/chain. Actual maximum 200 rows, 1.6681% of merchant rows in the split (a conservative denominator compared with all split rows). Complete chain/business/name components selected by metadata hash; source scarcity and train coverage constrained selection. Zero identity leakage is measured separately. Shared non-held-out cities in a chain holdout are disclosed in readback_audit.json; the city isolation gate concerns test_unseen_city.

Listing-artifact patterns over merchant_name OR rendered descriptor: v4.3 1267 matching events across 1,465,422 rows read; v4.4 0 across 1,335,881 rows read. Same pattern and merchant-event definition; one match per event. Source-level comparison: 9 names/localities, 1289 planned source events before exclusions. Complete canonical NSI record displays replace branch fragments; complete source names are retained for nonchains, preserving evidence words. Unsupported locality abbreviations are omitted. No name truncation is applied in v4.4.

### Baselines

Full-population train-only lookup and unchanged capped character TF-IDF/logistic plus shuffled-label control: 120k train, 10k/evaluation split, char 3-5, 20k features, liblinear one-vs-rest, four native threads, no search and no saved model. Macro values average recalls over observed truth categories. Populations differ; these are synthetic development diagnostics, not matched real-bank performance or untouched holdouts.

| Split | Model | v4.3 L3 row / macro; L2 row / macro | v4.4 L3 row / macro; L2 row / macro |
|---|---|---|---|
| train | lookup | 0.882607 / 0.864706; 0.882607 / 0.877746 | 0.883881 / 0.880558; 0.883881 / 0.892158 |
| val | lookup | 0.179219 / 0.093987; 0.179930 / 0.130961 | 0.192706 / 0.097632; 0.192706 / 0.130746 |
| val | char_logistic | 0.756800 / 0.658873; 0.815400 / 0.706768 | 0.796200 / 0.668416; 0.822500 / 0.698964 |
| test_unseen_city | lookup | 0.338723 / 0.087294; 0.338766 / 0.125195 | 0.355475 / 0.088033; 0.355475 / 0.125240 |
| test_unseen_city | char_logistic | 0.799900 / 0.687323; 0.827800 / 0.693669 | 0.816700 / 0.744531; 0.826000 / 0.733740 |
| test_unseen_chain | lookup | 0.000000 / 0.000000; 0.000000 / 0.000000 | 0.000000 / 0.000000; 0.000000 / 0.000000 |
| test_unseen_chain | char_logistic | 0.538011 / 0.426114; 0.552235 / 0.470245 | 0.316700 / 0.301451; 0.441400 / 0.351050 |
| not_in_db_control | lookup | 0.005841 / 0.000836; 0.005960 / 0.001096 | 0.006358 / 0.000898; 0.006358 / 0.001129 |
| not_in_db_control | char_logistic | 0.820700 / 0.651050; 0.904400 / 0.709682 | 0.877900 / 0.735028; 0.913100 / 0.744607 |
| test_fr_qc | lookup | 0.008764 / 0.002618; 0.008764 / 0.004145 | 0.008632 / 0.002688; 0.008632 / 0.004145 |
| test_fr_qc | char_logistic | 0.862600 / 0.646595; 0.866800 / 0.665291 | 0.745900 / 0.666415; 0.803000 / 0.695167 |

Reproducibility: independently regenerated 13268 rows, 55 subset shard hashes, identical=True. Q6 FAIL: the final 240-row informational draw and rendered sample exist, but final authored judgment records are missing; flag count/rate are unmeasured. Development Q6 reviews do not substitute. No source/label/amount changes follow final sample materialization.

Independent sample: `F:/projects/finance-models-data/synthetic/categorizer-v4.4/reports/precision_sample.jsonl`, 300 merchant rows, 50/split, seed 202610345 plus split ordinal, SHA-256 `80aea62c0d1c6b5d4b57108c3ce188c48717e6b91f8667efcf1caa263f3ae858`. Includes amount/currency and provenance; implementation did not judge it.

## 10. Expected vs actual

2026-10-28 R6b result note: independent review 13/300 WRONG (4.3%), 19 MINOR (6.3%): FAIL; superseded by v4.5.

| Gate | Expected | Measured result | Verdict |
|---|---|---|---|
| Q1 | >=95% accepted-source L3 reach 200 train rows | {"accepted": 145, "at_200": 143, "fraction": 0.9862068965517241, "thin": {"event_venue": {"accepted_sources": 1, "train_rows": 0}, "family_service": {"accepted_sources": 1, "train_rows": 0}}} | PASS |
| Q2 | zero identity and merchant descriptor overlap | {"generic": {"not_in_db_control": 0, "test_fr_qc": 0, "test_unseen_chain": 0, "test_unseen_city": 935, "val": 572}, "groups": 0, "merchant_descriptors": 0} | PASS |
| Q3 | zero full-population integrity and per-L3 amount errors | {"parent_violations": {}, "precision_violations": {}, "render_violations": {}, "rows": 1335881, "violations": {}} | PASS |
| Q4 | CA40%, QC15%, French CA15%/QC50% | {"CA_merchant": 0.47793094551385423, "FR_of_CA": 0.3719187722325586, "FR_of_QC": 0.7594320191911604, "QC_merchant": 0.19013941745067867} | PASS |
| Q5 | full lookup; capped character/shuffle row/macro L3 and L2; shuffle<=2x majority | {"char_splits": 5, "lookup_rows": 1335881, "majority": {"not_in_db_control": {"l3": "coffee_shop", "population_n": 47031, "rate": 0.13903595500839872, "sample_n": 10000}, "test_fr_qc": {"l3": "food_and_beverage_store", "population_n": 21895, "rate": 0.18721169216716146, "sample_n": 10000}, "test_unseen_chain": {"l3": "fashion_and_apparel_store", "population_n": 11990, "rate": 0.20016680567139283, "sample_n": 10000}, "test_unseen_city": {"l3": "card_payment", "population_n": 222457, "rate": 0.09158623913835033, "sample_n": 10000}, "train": {"l3": "coffee_shop", "population_n": 907260, "rate": 0.0847044948526332, "sample_n": 120000}, "val": {"l3": "coffee_shop", "population_n": 125248, "rate": 0.0844484542667348, "sample_n": 10000}}, "shuffle_passes": 5} | PASS |
| Q6 | 240 actually read informational self-review rows | {"judgment_recorded": false, "rate": null, "rows": 240, "unrealistic": null} | FAIL |
| Q7 | independent deterministic 1% rerender identical | {"identical": true, "shards": 55, "subset_rows": 13268} | PASS |
| Q8 | datasheet, receipts, count dimensions, per-path/per-L3 acceptance, assumptions and limitations | {"acceptance": "reports/precision_audit.json", "counts": "reports/counts.json", "datasheet": "reports/datasheet.md", "sources_sha256": "73f1a39cae500d04c6bb5b83183a7555ddeb8908f07a661326eff4547d7e1785"} | PASS |
| R1 | top10 L2 shares within +/-30% inherited targets | {"community_and_government.utilities": {"actual_share": 0.020827002397945323, "pass": true, "relative_deviation": -0.1614337677757588, "target_share": 0.024836442963727605}, "digital_services.software_and_media": {"actual_share": 0.0692308493346246, "pass": true, "relative_deviation": 0.17900795123973046, "target_share": 0.05871957798234368}, "food_and_drink.coffee_and_beverages": {"actual_share": 0.18798073691614575, "pass": true, "relative_deviation": 0.08072952639808717, "target_share": 0.17393874445408922}, "food_and_drink.restaurants": {"actual_share": 0.12140059697762327, "pass": true, "relative_deviation": 0.08570044971290591, "target_share": 0.11181776429191448}, "shopping.clothing_and_beauty": {"actual_share": 0.0648798991973084, "pass": true, "relative_deviation": 0.07111563016504485, "target_share": 0.06057226444105876}, "shopping.food_retail": {"actual_share": 0.09995446459930267, "pass": true, "relative_deviation": 0.008720727918059445, "target_share": 0.09909032483708631}, "shopping.general_retail": {"actual_share": 0.05299620096542623, "pass": true, "relative_deviation": 0.014094789011894315, "target_share": 0.052259612749873466}, "shopping.pharmacies": {"actual_share": 0.07769134571782631, "pass": true, "relative_deviation": 0.17347452844387168, "target_share": 0.06620624805623325}, "travel_and_transportation.fuel_and_charging": {"actual_share": 0.04311094828181963, "pass": true, "relative_deviation": -0.13224863427953926, "target_share": 0.049681222046854705}, "travel_and_transportation.ground_transport": {"actual_share": 0.07565881962017228, "pass": true, "relative_deviation": -0.2109964226082438, "target_share": 0.09589160529573384}} | PASS |
| R10 | all veto rules counted; zero applicable surviving veto patterns | {"counts": "reports/v44_audit.json", "rules_reported": 69, "surviving_rows": 0} | PASS |
| R11 | zero universal non-consumer veto rows | 0 | PASS |
| R12 | zero listing-artifact rows | {"definition": "merchant_name OR rendered descriptor; all physical and explicit digital/transit/biller merchant events; one count per matching event", "pattern": "\\b(?:unofficial/permanently/temporarily closed/closed/coming soon/opening soon)\\b/\\/.*\\b(?:wic/store)\\b/\\b(?:superstore louie/boulevard ja/atn ma/n\\.? reading)\\b", "v43_matches_per_split": {"not_in_db_control": 231, "test_fr_qc": 294, "test_unseen_city": 661, "train": 81}, "v43_matching_rows": 1267, "v43_measurement_reused": {"basis": "same unchanged v4.3 manifest and listing pattern; previous full 1,465,422-row measurement", "path": "/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.4-display-null-attempt/reports/artifact_pattern_comparison.json", "sha256": "706af44604659a9adf90f79fd660a2071ecd94e315771f6dd1789e86f583bbcf"}, "v43_rows_read": 1465422, "v43_shard_manifest_sha256": "ed4f0426f3063ecb32bb5b9a19dd5e2e44ae93027c1dc4c045cad3f09d9963c0", "v44_matching_rows": 0, "v44_rows_read": 1335881, "v44_shard_manifest_sha256": "9716d383dc1717a537d9815f2bc59287e6d17a734b354ae3054e581e364e309a"} | PASS |
| R13 | zero brand rows outside operating region | 0 | PASS |
| R14 | zero L3 disambiguation contract violations | 0 | PASS |
| R15 | >=40 held-out chains, <=5% rows/chain | {"unseen_chain_count": 60, "per_chain_cap": 200, "unseen_chain_max_rows": 200, "unseen_chain_max_share": 0.016680567139282735, "unseen_rows": 11990} | PASS |
| R2 | zero denylist/processor/recurring violations | 0 | PASS |
| R3 | all rows with rule, all 338 contracts retained | {"contracts": 338, "rows_with_rule": 1335881, "uncertain": 311} | PASS |
| R4 | store/terminal maximum <=0.1% | {"max_rows": 180, "share": 0.00013474254069037586} | PASS |
| R5 | 5000 govt events; required jurisdictions | {"CA-AB": 400, "CA-BC": 400, "CA-ON": 800, "CA-QC": 1600, "CA-federal": 1600, "US-CA": 800, "US-MA": 400, "US-NY": 400, "US-federal": 800, "all": 7200} | PASS |
| R6b | <=2% WRONG and <=3% MINOR in independent 300 merchant row review | {"minor_rate": null, "per_split": {"not_in_db_control": 50, "test_fr_qc": 50, "test_unseen_chain": 50, "test_unseen_city": 50, "train": 50, "val": 50}, "sample_rows": 300, "sha256": "80aea62c0d1c6b5d4b57108c3ce188c48717e6b91f8667efcf1caa263f3ae858", "wrong_rate": null} | FAIL (independent review pending) |
| R7 | zero address/intersection names and unlisted billers | 0 | PASS |
| R8 | zero brand/chain identities with multiple L3 | {"conflicts": 0, "identities": 39802} | PASS |
| R9 | all subscriptions on recorded points; no below-floor delivery | {"delivery_below_minimum": 0, "delivery_rows": 41101, "subscription_off_point": 0, "subscription_rows": 73130} | PASS |

## 11. Deviations and follow-ups

2026-10-28 R6b result note: independent review 13/300 WRONG (4.3%), 19 MINOR (6.3%): FAIL; superseded by v4.5.

- The v4.3 independent review and parent spot-check informed these generalized rules. All evaluation slices are development diagnostics; no untouched-final-holdout claim. Registration section 5 remains identical.
- A complete development render and separate 240-row Q6 read found 19 plausibility flags before completed baseline fitting. These prompted generalized fixes: espresso/coffee bars; NSI supermarket/cosmetics category specificity and conflicting body-shop identities; unsupported optical retail and institutional admixture pharmacies; furniture generic-taxonomy fallback; leased-address fuel names; convenience/small-market ticket caps; duplicate OMNY tokens; explicit OC Transpo operator matching; branch-prefix identities and unclean source locality suffixes. The prior Q6 and its judgments are archived in categorizer-v4.4-development1 and linked by hash in development_review_receipt.json. This is a disclosed deviation from no-content-informed-tuning; section 5 is unchanged. The independent 300-row sample was never read or judged and baseline scores did not choose fixes.
- Final build reuses only hash-verified unchanged row bodies, regenerates every changed source parent in full, excludes removed operator recipes, rescoring all rows against the rebuilt train-only index. The 1% subset is independently reconstructed from the final frozen parents. Newly recognized complete Quebec branch families bind to one QC split and share the 2000-event chain cap. No new source facts or unchanged-row amounts are invented by reuse.
- A second complete 240-row development Q6 read flagged 10 further contract concerns before completed baseline fitting: corporate holdings/cardlock names, localized pharmacy banners, an instruction provider, conflicting fashion/convenience evidence, explicit fastfood wording, and arcade/dance specificity. The development2 archive retains that draw and its judgments. The final source pass applies NSI record displays instead of merged-family displays, and an official Loblaw-backed Quebec Pharmaprix/elsewhere Shoppers rule. Source-only changes, exclusions and hashes are in development_review_receipt.json.
- Q6 protocol deviation: the final 240-row draw is a curated informational anchor, not an unbiased precision estimate. It retains the prior fixed-seed development2 IDs where still present using final repaired row bodies; removed IDs receive deterministic smallest-hash replacements within the same split. This rule was frozen in q6_informational_review.json before final rendering. The rows and rendered sample exist, but final authored judgment records are missing, so Q6 is FAIL. Development Q6 reviews do not substitute. R6b remains a separate uniform 300-event reservoir that the implementation agent never read.
- Display validation caught an implementation bug after an earlier capped baseline run: a missing NSI ID looked up the cache null key, aliasing authored regional branch displays to an unrelated cached record. The complete affected attempt, including its superseded baselines and sample, is archived as categorizer-v4.4-display-null-attempt. Null IDs are now excluded from the record index; authored displays cannot consult an absent ID. Both source preflight and full readback bind each display to its explicit record or authored display contract. Final parents, shards, baselines and independent sample were regenerated; no baseline score selected the correction.
- Source-authoring attempts exposed combined restaurant/pub sibling inconsistencies and NSI country/subdivision GeoJSON exclusions. A first render was stopped before emitted rows; a second partial render was stopped after 5,000 source parents, before any completed metrics, baseline or review sample. Its partial data/subset is archived outside the release as categorizer-v4.4-source-attempt2. The final restart uses corrected frozen source parents and a clean index. No baseline outcome or independent sample drove these corrections.
- NSI include/exclude countries and subdivisions are applied before any acceptance path. ISO-named GeoJSON regions are treated as their full ISO subdivision; unresolved include sets cannot prove membership, unresolved exclusions reject the brand path. Public Maxi/Provigo Quebec and Real Canadian Superstore Canada overrides are recorded. License and attribution: licenses/NSI-LICENSE.md; inherited Overture/Wikidata/aggregate receipts remain in sources.json.
- Universal corporate/support-center/distribution/warehouse/office veto runs before brand, keyword and source-evidence acceptance. Positive membership-club names alone exempt warehouse/wholesale terms. Remaining vetoes and all drop/relabel/clean counts are recorded in selection.json/v44_audit.json.
- Explicit L3 rules canonicalize coffee/cafe, retail gas, restaurants/fast-casual, bar/lounge, automotive service/parts, superstore and grocery/market. Generic source-L2 evidence is explicitly marked as generic acceptance; office-equipment-only names are dropped. The inherited taxonomy has no bakery or furniture leaf: baked-goods sources use food_and_beverage_store plus a bakery subtype; furniture uses generic shopping, never hardware. Unsupported optical retail is excluded where the taxonomy cannot represent it without a false clinic/apparel claim. All 338 rules retained.
- Local taxis use authored conservative 8-55 totals; explicitly named chauffeur/limousine services retain 60-150. Corner grocery/small-market baskets cap at 65; convenience baskets at 45; supermarket/registered grocery brands at 150; baked-goods subtype at 35. Bounds are intersected with inherited L3 ranges and delivery floors; Decimal strings throughout. These are fictional plausibility bands, not observed customer spending.
- Public LRTA information confirms fare-free service through July 1 2027; no paid LRTA transaction is emitted. Unsupported physical transit facilities and unverified operator products are omitted. Retained transit recipes distinguish sourced single fares, named GO/CTA pass purchases and supported OMNY/Clipper stored-value loads. Reload amounts are authored credits, not claims of per-ride fares. Sources/date/products are in fare_products_v44.json and ticket_subtypes_v44.json.
- R6b remains FAIL because independent WRONG/MINOR measurements belong to the parent reviewer. Structural passes and the separate Q6 review are not independent precision or human gold. No production training or real-statement accuracy is claimed.

Registered section 5 normalized UTF-8 SHA-256: `09225b8268dbf4498c0c7c823ca20f08edebd88689b466e54a1d42061b2eea03`.
