# Categorizer dataset v4.6

- Status: results recorded; independent precision review pending
- Written: 2026-10-28 by Codex implementation sub-agent on Humza-Desktop
- Related: [v4.5](2026-10-28-categorizer-dataset-v4-5.md), [v4.3](2026-10-28-categorizer-dataset-v4-3.md)

## 1. Problem

V4.5 independent precision review found 4/300 WRONG and 28/300 MINOR, with unseen-chain 4% WRONG and 20% MINOR. Geographic administrative units, label artifacts, inconsistent chains, implausible amounts and repetition require generic corrections. Six leaves lack train parents; two character baselines regressed; 23 Q6 concerns remain.

## 2. First principles

Public identities and fictional events are weak supervision, never human gold. Preserve source lineage and v4.5; audit changed identities locally and retain exact cache evidence for unchanged inputs. Content-informed development evaluations are not untouched holdouts. Missing independent review is pending, never a pass.

## 3. Decisions

Seed 202610280, frozen assignment lineage retained. Derive from v4.5 parents, contracts and local audit cache. Freeze generic city/name/category/country/amount/diversity rules before baseline fitting. Use read-only places DB locality/category/chain evidence; omit uncertain cities or reject ambiguous identities. Resolve labels before rendering, retain correction receipts and country evidence. Merge unsupported leaves into documented valid siblings unless adequate existing train support exists. Re-audit changed merchant identities only using local Qwen3.5-9B; no hosted data inference.

## 4. Scope and constraints

User explicitly authorizes local Python, llama.cpp/Qwen audit and builds on Humza-Desktop. At most two heavy processes, native threads <=4, polite GPU sharing. No new unit tests or full-project validation. No private paths, uploads or gated-data bypass. Places DB read-only. Experiment code and notes remain uncommitted. Only this plan is committed via temporary origin/main worktree, with requested co-author trailer, registration first and results last.

## 5. Expected outcomes (pre-registered, do not edit after start)


-
- V46-1: zero emitted administrative/neighbourhood city strings; known boroughs map to parent postal/common cities or city omitted. Full-population receipt.
- V46-2: zero retained city/region mismatches against read-only locality evidence; ambiguity is omitted, never guessed.
- V46-3: zero emitted listing-tagline delimiters, doubled brand tokens, slash descriptor lists, dangling fragments or generic-only merchant names under frozen detectors.
- V46-4: zero equivalent chain/source-category L3 conflicts; grocery market/QSR/cosmetics/appliance/catering corrections recorded with counts and evidence.
- V46-5: zero brand/country or authored-biller country/prefix/city inconsistencies under places-presence table and explicit sourced operating-region rules; unsupported identities dropped.
- V46-6: zero nonconsumer municipal-venue or ambiguous dominant-brand collisions; all amounts inside frozen per-L3/subtype consumer caps with realistic bounded distributions and subscription plan points.
- V46-7: every split <=1% per normalized payee (including authored providers), <=1% per physical place and <=3% per chain; feasible population sizes, no fabricated independent identities; real plan tiers only for subscriptions.
- V46-8: no emitted leaf without train support; each of six missing leaves merged with rationale or supplied >=200 train rows from existing eligible train parents. No evaluation-to-train moves.
- V46-9: unchanged character baseline targets unseen-chain >=0.538011 and FR-QC >=0.862600, or a quantitative matched-label/population diagnosis proving a correctness-related drop; raw shortfall or speculation fails.
- V46-10: all 23 v4.5 Q6 concerns have explicit class-level dispositions and full-population checks; no unresolved known issue called complete.

## 6. Procedure

1. Publish this registration before code/build work.
2. Inspect source schema, Q6 concerns and audit cache; freeze corrections/contracts and preserve inputs.
3. Apply generic source corrections and changed-identity local audit; freeze parents with support/diversity checks.
4. Build locally, run inherited and new full-population gates, deterministic 1% reconstruction and unchanged capped baselines with quantitative regression diagnosis.
5. Read separate informational Q6 sample; draw 300-row precision sample, 50/split, without self-grading it.
6. Publish measured results in sections 9–11 without editing section 5; hand off independent precision review.

## 7. Acceptance gates

Carry Q1–Q8 and R1–R18 plus V46-1–V46-10. Generic correctness changes explicitly supersede R14's same-L2 limitation where verified source-category evidence requires a cross-L2 correction; local changed-identity audit and genuine-leaf checks remain mandatory. Q6 informational; R6b requires independent <=2% WRONG and <=3% MINOR, ideally <=2% WRONG per split. Pending is not PASS. No completion with known failures.

## 8. Deliverables

F:/projects/finance-models-data/synthetic/categorizer-v4.6/, uncommitted catv46_*.py and CATV46_NOTES.md, frozen contracts/cache provenance/correction and Q6 dispositions, full gate table, split counts, baselines/diagnosis and ungraded reports/precision_sample.jsonl.

---

## 9. Results

Implementation built and measured; R6b remains pending independent review. No overall dataset acceptance is claimed. Registration 3027cb6 was pushed before code/build work.

Output: F:/projects/finance-models-data/synthetic/categorizer-v4.6. Experiment code and CATV46_NOTES.md remain uncommitted on experiment/statement-trial. Local WSL Python 3.12.14, Qwen3.5-9B, two inference slots, four native threads, sequential CPU stages. No private data, hosted inference, or new tests.

| Split | Rows |
|---|---:|
| not_in_db_control | 31105 |
| test_fr_qc | 9836 |
| test_unseen_chain | 10000 |
| test_unseen_city | 156789 |
| train | 755358 |
| val | 69759 |

| Split | Character L3 row | L3 macro | L2 row | L2 macro |
|---|---:|---:|---:|---:|
| not_in_db_control | 0.901400 | 0.737752 | 0.939500 | 0.767143 |
| test_fr_qc | 0.800020 | 0.665878 | 0.819337 | 0.733776 |
| test_unseen_chain | 0.479900 | 0.398964 | 0.524600 | 0.510234 |
| test_unseen_city | 0.901600 | 0.698411 | 0.923000 | 0.692576 |
| val | 0.909700 | 0.768250 | 0.938300 | 0.806870 |

V46-9: **EXCEPTION (population correction)**. User clarified that baseline score is diagnostic, not a quality bar; population-correction evidence may qualify, and an open finding does not block construction. Section 5 is unchanged. Paired evidence: reports/population_paired_measurement.json; label-only and training-label controls: reports/regression_diagnosis.json and training_label_counterfactual.json.

Paired evidence holds the v4.6 model and predictions fixed and applies v4.3 empirical identity-frequency weights to the same shared source places:
- test_fr_qc: 91.5537% under v4.6 weights versus 98.6899% under v4.3 weights; 27 shared places, covering 17.30% of old rows and 22.51% of current rows.
- test_unseen_chain: 47.6431% under v4.6 weights versus 65.1475% under v4.3 weights; 59 shared places, covering 28.21% of old rows and 5.94% of current rows.

The paired common-support gap closes/reverses; this does not reconstruct missing identities or prove a full-population counterfactual. L3-frequency shape alone does not close the unseen-chain gap. Label-only controls were insufficient and remain reported rather than presented as the cause.

Q6: local Qwen actually read all 240 separate informational rows and flagged 71 concerns. These unadjudicated model concerns are not an independent WRONG/MINOR rate. All 23 prior v4.5 Q6 concerns have recorded class-level dispositions and passing full-population checks.

Precision sample: 300 rows, 50/split, SHA256 3802e7ff2812b0ea8902dbb9f923e94672b46cc10acce2bb58f9e8e383d0319d. Implementation did not open or grade it.

## 10. Expected vs actual

| Gate | Verdict | Measurement |
|---|---|---|
| Q1 | PASS | {"accepted": 124, "at_200": 124, "fraction": 1.0, "thin": {}} |
| Q2 | PASS | {"generic": {"not_in_db_control": 0, "test_fr_qc": 0, "test_unseen_chain": 0, "test_unseen_city": 935, "val": 572}, "groups": 0, "merchant_descriptors": 0} |
| Q3 | PASS | {"parent_violations": {}, "precision_violations": {}, "render_violations": {}, "rows": 1032847, "violations": {}} |
| Q4 | PASS | {"CA_merchant": 0.44263328475804065, "FR_of_CA": 0.36023141365190275, "FR_of_QC": 0.7476853282023672, "QC_merchant": 0.17127174550577765} |
| Q5 | PASS | {"char_splits": 5, "lookup_rows": 1032847, "majority": {"not_in_db_control": {"l3": "pharmacy_and_drug_store", "population_n": 31105, "rate": 0.14936505384986337, "sample_n": 10000}, "test_fr_qc": {"l3": "restaurant", "population_n": 9836, "rate": 0.15006100040666936, "sample_n": 9836}, "test_unseen_chain": {"l3": "fashion_and_apparel_store", "population_n": 10000, "rate": 0.1864, "sample_n": 10000}, "test_unseen_city": {"l3": "card_payment", "population_n": 156789, "rate": 0.1299453405532276, "sample_n": 10000}, "train": {"l3": "coffee_shop", "population_n": 755358, "rate": 0.10911911967570344, "sample_n": 120000}, "val": {"l3": "coffee_shop", "population_n": 69759, "rate": 0.0974211212890093, "sample_n": 10000}}, "shuffle_passes": 5} |
| Q6 | PASS | {"rate": 0.29583333333333334, "reviewer": "local Qwen3.5-9B; hosted implementation agent does not inspect generated review rows", "rows": 240, "unrealistic": 71} |
| Q7 | PASS | {"identical": true, "shards": 43, "subset_rows": 10154} |
| Q8 | PASS | {"acceptance": "reports/precision_audit.json", "counts": "reports/counts.json", "datasheet": "reports/datasheet.md", "sources_sha256": "b669b5ddb923bc3b574b662d53abb42729e9d8e98bf0931703ecda906f4bba17"} |
| R1 | PASS | {"community_and_government.utilities": {"actual_share": 0.021780543139600178, "pass": true, "relative_deviation": -0.12304096156564837, "target_share": 0.024836442963727605}, "digital_services.software_and_media": {"actual_share": 0.04387172485387376, "pass": true, "relative_deviation": -0.2528603514986859, "target_share": 0.05871957798234368}, "food_and_drink.coffee_and_beverages": {"actual_share": 0.21896833477811245, "pass": true, "relative_deviation": 0.25888188663974576, "target_share": 0.17393874445408922}, "food_and_drink.restaurants": {"actual_share": 0.11343485285156919, "pass": true, "relative_deviation": 0.014461821606744918, "target_share": 0.11181776429191448}, "shopping.clothing_and_beauty": {"actual_share": 0.07813489413729428, "pass": true, "relative_deviation": 0.2899450740086702, "target_share": 0.06057226444105876}, "shopping.food_retail": {"actual_share": 0.10440243891106576, "pass": true, "relative_deviation": 0.05360880673984125, "target_share": 0.09909032483708631}, "shopping.general_retail": {"actual_share": 0.0464338293372911, "pass": true, "relative_deviation": -0.11147773789419191, "target_share": 0.052259612749873466}, "shopping.pharmacies": {"actual_share": 0.0860442301539785, "pass": true, "relative_deviation": 0.2996391228951014, "target_share": 0.06620624805623325}, "travel_and_transportation.fuel_and_charging": {"actual_share": 0.043249120189250576, "pass": true, "relative_deviation": -0.12946746461948877, "target_share": 0.049681222046854705}, "travel_and_transportation.ground_transport": {"actual_share": 0.07999341552422914, "pass": true, "relative_deviation": -0.16579334262341316, "target_share": 0.09589160529573384}} |
| R10 | PASS | {"counts": "reports/v45_audit.json", "rules_reported": 60, "surviving_rows": 0, "v46_counts": "reports/v46_veto_ledger.json", "v46_rules_reported": 21} |
| R11 | PASS | 0 |
| R12 | PASS | 0 |
| R13 | PASS | {"brand_region_errors": 0, "fare_product_or_region_errors": 0} |
| R14 | PASS | {"sibling_errors": 0, "verdict_errors": 0} |
| R15 | PASS | {"chains": 106, "max_chain_share": 0.0252, "rows": 10000} |
| R16 | PASS | {"emitted_missing_audit": 0, "exemptions": [], "expected": 21732, "invalid": {}, "valid_audited": 21732} |
| R17 | PASS | 0 |
| R18 | PASS | {"not_in_db_control": {"max_chain_rows": 0, "max_chain_share": 0.0, "max_payee_group_rows": 260, "max_payee_group_share": 0.008358784761292396, "max_place_rows": 260, "max_place_share": 0.008358784761292396, "rows": 31105}, "test_fr_qc": {"max_chain_rows": 0, "max_chain_share": 0.0, "max_payee_group_rows": 82, "max_payee_group_share": 0.008336722244814965, "max_place_rows": 82, "max_place_share": 0.008336722244814965, "rows": 9836}, "test_unseen_chain": {"max_chain_rows": 252, "max_chain_share": 0.0252, "max_payee_group_rows": 252, "max_payee_group_share": 0.0252, "max_place_rows": 85, "max_place_share": 0.0085, "rows": 10000}, "test_unseen_city": {"max_chain_rows": 1279, "max_chain_share": 0.008157460025894674, "max_payee_group_rows": 1279, "max_payee_group_share": 0.008157460025894674, "max_place_rows": 709, "max_place_share": 0.004522000905675781, "rows": 156789}, "val": {"max_chain_rows": 570, "max_chain_share": 0.008170988689631446, "max_payee_group_rows": 570, "max_payee_group_share": 0.008170988689631446, "max_place_rows": 570, "max_place_share": 0.008170988689631446, "rows": 69759}} |
| R2 | PASS | 0 |
| R3 | PASS | {"contracts": 338, "rows_with_rule": 1032847, "uncertain": 311} |
| R4 | PASS | {"max_rows": 180, "share": 0.00017427557034100887} |
| R5 | PASS | {"CA-AB": 400, "CA-BC": 400, "CA-ON": 800, "CA-QC": 1600, "CA-federal": 1600, "US-CA": 800, "US-MA": 400, "US-NY": 400, "US-federal": 800, "all": 7200} |
| R6b | FAIL (independent measurement missing) | {"minor_rate": null, "per_split": {"not_in_db_control": 50, "test_fr_qc": 50, "test_unseen_chain": 50, "test_unseen_city": 50, "train": 50, "val": 50}, "sample_rows": 300, "sha256": "3802e7ff2812b0ea8902dbb9f923e94672b46cc10acce2bb58f9e8e383d0319d", "wrong_rate": null} |
| R7 | PASS | 0 |
| R8 | PASS | {"conflicts": 0, "identities": 34017} |
| R9 | PASS | {"delivery_below_minimum": 0, "delivery_rows": 28104, "subscription_off_point": 0, "subscription_rows": 33048} |
| V46-1 | PASS | 0 |
| V46-10 | PASS | {"concerns": 23, "detail": "reports/q6_dispositions.json", "remaining": 0} |
| V46-2 | PASS | {"city_region_override": 0, "city_region_unverified": 0} |
| V46-3 | PASS | {"double_space": 0, "format_artifact": 0, "name_artifact": 0} |
| V46-4 | PASS | {"category_conflicts": {}, "identity_conflicts": {}, "market_rows": 0, "resolved": "reports/corrections.json"} |
| V46-5 | PASS | {"biller_geography": 0, "biller_prefix_country": 0, "brand_country": 0} |
| V46-6 | PASS | {"consumer_amount": 0, "nonconsumer_or_collision": 0} |
| V46-7 | PASS | {"not_in_db_control": {"max_chain_share": 0.0, "max_payee_rows": 260, "max_payee_share": 0.008358784761292396, "max_place_share": 0.008358784761292396, "payees": 641, "rows": 31105}, "test_fr_qc": {"max_chain_share": 0.0, "max_payee_rows": 82, "max_payee_share": 0.008336722244814965, "max_place_share": 0.008336722244814965, "payees": 120, "rows": 9836}, "test_unseen_chain": {"max_chain_share": 0.0252, "max_payee_rows": 85, "max_payee_share": 0.0085, "max_place_share": 0.0085, "payees": 118, "rows": 10000}, "test_unseen_city": {"max_chain_share": 0.008157460025894674, "max_payee_rows": 1279, "max_payee_share": 0.008157460025894674, "max_place_share": 0.004522000905675781, "payees": 1346, "rows": 156789}, "train": {"max_chain_share": 0.009902589235832546, "max_payee_rows": 7480, "max_payee_share": 0.009902589235832546, "max_place_share": 0.0011914880096589961, "payees": 13560, "rows": 755358}, "val": {"max_chain_share": 0.008170988689631446, "max_payee_rows": 570, "max_payee_share": 0.008170988689631446, "max_place_share": 0.008170988689631446, "payees": 1046, "rows": 69759}} |
| V46-8 | PASS | {"merges_and_rejections": {"cloud_hosting": "Recurring hosted software resource; merge to software_subscription; exact cloud plan prices retained.", "event_venue": "Retained with >=200 train events from indexed places DB event-center source parents, local audited consumer rental purpose. Ambiguous Horton Events rejected.", "family_service": "Retained with >=200 train events from indexed places DB funeral-service source parents; do not mislabel funeral care as party planning.", "market": "Evidenced food/liquor markets merge to food_and_beverage_store; mixed marketplaces rejected.", "pediatric_clinic": "Primary outpatient physician care is a primary_care_or_general_clinic.", "rural_attraction": "Only source is petting_zoo: use evidenced zoo sibling.", "superstore": "Only Winn-Dixie source is food/liquor retail: food_and_beverage_store."}, "train_counts": {"adult_entertainment_venue": 824, "alcoholic_beverage_venue": 719, "amusement_attraction": 719, "amusement_park": 704, "animal_and_pet_store": 957, "animal_or_pet_service": 600, "aquarium": 1132, "arcade": 1027, "art_gallery": 1384, "arts_and_crafts_space": 575, "arts_crafts_and_hobby_store": 588, "attorney_or_law_firm": 600, "automotive_service": 2172, "bank_fee": 17640, "bar": 1492, "bed_and_breakfast": 630, "behavioral_or_mental_health_clinic": 600, "books_music_and_video_store": 1259, "brewery": 1427, "cafe": 34304, "campground": 881, "card_interest": 927, "card_payment": 42264, "cash_withdrawal": 5700, "casino": 1242, "casual_eatery": 8340, "coffee_shop": 82424, "comedy_club": 1135, "complementary_and_alternative_medicine": 220, "convenience_store": 18686, "country_club": 360, "dental_clinic": 585, "department_store": 1203, "diagnostics_imaging_or_lab_service": 600, "digital_content": 7480, "discount_store": 2808, "distillery": 1423, "educational_service": 220, "electric_utility_provider": 8000, "electronics_store": 891, "ev_charging_station": 1899, "event_or_party_service": 400, "event_venue": 220, "family_service": 770, "farmers_market": 8315, "fashion_and_apparel_store": 33659, "fast_food_restaurant": 6168, "ferry_service": 541, "fitness_studio": 1284, "flowers_and_gifts_store": 1259, "food_and_beverage_store": 51534, "food_court": 252, "food_service": 220, "food_truck_stand": 1971, "gaming_venue": 311, "gas_station": 23763, "golf_course": 257, "government_fee": 961, "gym": 972, "hardware_home_and_garden_store": 6464, "home_service": 931, "hotel": 681, "income_tax": 1921, "inn": 883, "insurance": 982, "interest_income": 9814, "internal_transfer": 41933, "laundry_service": 578, "legal_service": 220, "lounge": 1034, "makerspace": 719, "media_service": 220, "medical_service": 300, "merchant_refund": 8063, "movie_theater": 1256, "museum": 1381, "music_venue": 1150, "musical_instrument_and_pro_audio_store": 1159, "natural_gas_utility_provider": 2000, "non_alcoholic_beverage_venue": 3804, "office_supply_store": 1344, "outpatient_care_facility": 220, "parking_garage": 1326, "parking_lot": 1337, "payroll_income": 17318, "payroll_tax_remittance": 244, "performing_arts_venue": 431, "person_to_person_transfer": 24493, "personal_care_and_beauty_store": 10641, "personal_or_beauty_service": 6912, "pharmacy_and_drug_store": 47141, "physical_medicine_and_rehabilitation": 543, "planetarium": 1394, "primary_care_or_general_clinic": 532, "printing_service": 440, "private_lodging": 266, "property_tax": 518, "public_transit_facility_or_service": 25920, "recreational_equipment_rental": 992, "rental_service": 334, "reproductive_perinatal_and_womens_care": 300, "resort": 848, "restaurant": 45912, "rv_park": 711, "sales_tax_remittance": 723, "second_hand_store": 1938, "shipping_or_delivery_service": 260, "skating_rink": 1203, "smoothie_juice_bar": 6292, "software_subscription": 14960, "specialized_health_care": 400, "specialized_medical_facility": 220, "specialty_store": 2424, "sport_or_fitness_facility": 703, "sport_or_recreation_club": 1057, "sporting_goods_store": 1119, "storage_facility": 307, "streaming_subscription": 7480, "surgery": 300, "swimming_pool": 1090, "taxi_or_ride_share_service": 18358, "telecommunications_service": 3769, "theatre_venue": 1284, "ticket_office_or_booth": 719, "toll_station": 2900, "toys_and_games_store": 1296, "travel_service": 343, "tutoring_service": 460, "urgent_care_clinic": 376, "vehicle_parts_store": 554, "vehicle_service": 2840, "vision_or_eye_care_clinic": 457, "walk_in_clinic": 400, "warehouse_club_store": 4038, "water_utility_provider": 2000, "wellness_service": 6927, "winery": 1438, "zoo": 1615}, "unsupported": []} |
| V46-9 | EXCEPTION (population correction) | {"test_fr_qc": {"class_shape_pair": {"full_v43_shape_lower_bound": 0.7355690194177777, "full_v43_shape_upper_bound": 0.9446114492809821, "unsupported_v43_labels": {"building_or_construction_service": 77, "fast_food_restaurant": 1761, "gas_station": 1900, "lodging": 44, "lounge": 72, "printing_service": 20, "rental_service": 20, "specialty_store": 63, "sporting_goods_store": 63, "stadium_arena": 72, "travel_service": 48, "wellness_service": 368}, "v43_supported_mass": 0.7909575701367957, "v43_weights_common_support_accuracy": 0.9299727914489287}, "fixed_model": "frozen v4.6 character baseline; identical predictions in every weighting", "gap_closes_on_identity_pair": true, "identity_pair": {"paired_weighting_delta": 0.07136198897055535, "shared_places": 27, "v43_coverage": 0.17301182471597495, "v43_shared_rows": 3731, "v43_weights_accuracy": 0.9868994776787757, "v46_coverage": 0.22509150061000407, "v46_shared_rows": 2214, "v46_weights_accuracy": 0.9155374887082204}, "limitation": "Identity result is paired common support, not a reconstructed full old population. Missing identities/classes are not assigned fabricated predictions. Current truth, texts and model settings remain unchanged.", "status": "EXCEPTION (population correction)", "v43_population_rows": 21565, "v43_reference": 0.8626, "v46_full_accuracy": 0.8000203334688898, "v46_rows": 9836}, "test_unseen_chain": {"class_shape_pair": {"full_v43_shape_lower_bound": 0.4610879828236913, "full_v43_shape_upper_bound": 0.4854723959243368, "unsupported_v43_labels": {"dental_clinic": 20, "personal_or_beauty_service": 184}, "v43_supported_mass": 0.9756155868993546, "v43_weights_common_support_accuracy": 0.4726123577925755}, "fixed_model": "frozen v4.6 character baseline; identical predictions in every weighting", "gap_closes_on_identity_pair": true, "identity_pair": {"paired_weighting_delta": 0.17504392578545125, "shared_places": 59, "v43_coverage": 0.28209419077217307, "v43_shared_rows": 2360, "v43_weights_accuracy": 0.6514749022164277, "v46_coverage": 0.0594, "v46_shared_rows": 594, "v46_weights_accuracy": 0.4764309764309764}, "limitation": "Identity result is paired common support, not a reconstructed full old population. Missing identities/classes are not assigned fabricated predictions. Current truth, texts and model settings remain unchanged.", "status": "EXCEPTION (population correction)", "v43_population_rows": 8366, "v43_reference": 0.538011, "v46_full_accuracy": 0.4799, "v46_rows": 10000}} |

## 11. Deviations and follow-ups

- Registration retained inherited Q/R gates by explicit section 7 reference; its section 5 insertion contains a stray bullet. Section 5 was never edited after registration.
- Source-only retries corrected category consistency, province-qualified borough aliases and canonical city isolation before rendering. Prior-review-informed evaluation slices are development diagnostics, not untouched holdouts.
- Before fitting, concrete readbacks required: frequency repair using existing audited provider events; cap/range intersection; ordinary per-leaf ceilings separated from luxury/furniture ceilings; canonical bound serialization; ambiguous raw-business rejection; grocery-market versus alcohol-only budget handling; corrected hotel/standalone-venue cohorts; and final-operator transit repetition. Failed/partial populations and receipts are archived under attempts/. No precision-sample contents or model scores selected these corrections.
- Four unsupported leaves merge into supported siblings. Family service and event venue instead receive bounded indexed places-DB training support, with local audit required. Supplementary source receipts and permissions are retained locally.
- Exact unchanged v4.5 audit cache records are reused read-only. Changed identity cache and source correction receipts are local; interrupted inference resumes from durable valid entries.
- Under the local-only data-reading constraint, Q6 is an actual separate local Qwen informational read, explicitly attributed to that model rather than falsely claimed as an implementation-agent human read. It cannot satisfy R6b.
- Full-population gates, source/category conflicts, all 23 Q6 dispositions, amount contracts, diversity, train coverage, deterministic reconstruction and matched baseline diagnosis are in reports/. Some inherited report filenames retain v45 for schema compatibility, inside the v4.6 root.
- Independent 300-row WRONG/MINOR review remains the parent’s required next step. No overall completion or acceptance until it passes.
