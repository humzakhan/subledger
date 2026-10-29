# Categorizer dataset v4.5

- Status: results recorded; R6b FAIL pending independent measurement
- Written: 2026-10-28 by Codex implementation sub-agent on Humza-Desktop
- Related: [v4.3](2026-10-28-categorizer-dataset-v4-3.md), [v4.4](2026-10-28-categorizer-dataset-v4-4.md)

## 1. Problem

V4.4 independent review regressed to 13/300 WRONG (4.3%) and 19 MINOR (6.3%). Handwritten listing/category lexicons introduce long-tail sibling mistakes. Q6 record was missing.

## 2. First principles

Public business identities and fictional transactions are weak supervision, not reviewed gold. Model decisions are fallible. Preserve public provenance, original names, frozen identity lineage and explicit failure reporting. No untouched-holdout claim after prior content-informed reviews.

## 3. Decisions

Seed 202610279; start from v4.3 frozen parents and policy, never v4.4 explicit_l3_contract. Port operating-region checks, universal nonconsumer veto, whole-chain holdout diversity, listing stripping and region-correct fare products. Audit every distinct merchant identity after rules and before rendering using local Qwen3.5-9B Q4_K_M, fallback local Qwen3.5-4B only if unavailable. No exemptions initially. JSON fields consumer_payable, l3 (allowed same-L2 siblings or DROP), clean_name (null or original token-subsequence), typical_ticket (low/med/high). Temperature zero, bounded <=4 slots, identity/prompt/model-hashed cache. Reject invalid responses and drop nonpayable/DROP. Measure 500 identities first and extrapolate job duration. Per-L3/brand-tier Decimal ticket ranges with recorded typical-ticket scaling. Freeze before rendering and scoring.

## 4. Scope and constraints

User authorizes local WSL builds, diagnostics, capped baselines and local inference on this Windows PC. At most two heavy processes; one local llama.cpp server with <=4 slots; native threads <=4. Share GPU with sibling v3.2 OCR work. No new tests/full-project validation, private reads, hosted inference or uploads except Git pushes. Places DB read-only. Preserve v4.3/v4.4 and all unrelated changes. Experiment code/notes uncommitted; publish registration then measured results through temporary origin/main worktree with requested co-author trailer.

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
- R6b: independent review of 300 fixed-seed merchant rows, exactly 50 per split, reports/precision_sample.jsonl including descriptor, amount, currency, L3, acceptance path and provenance. Implementation agent does not judge it; parent supplies reviewer. Target <=2% WRONG and <=3% MINOR; pending is not PASS.
- R7: zero intersection/address-pattern merchant names; zero utility/telecom/insurance bill rows outside sourced authored list.
- R8: zero brand/chain identities assigned more than one L3 across all acceptance paths.
- R9: 100% subscription rows match recorded provider/plan/currency/tax price point; zero delivery rows below recorded platform minimum.
- R10: every veto rule reports dropped/relabelled counts, including zeros; zero surviving rows match applicable veto patterns.

- R11: zero universal non-consumer veto matches, including brand paths.
- R12: zero listing-artifact matches, including OPEN/CLOSED, Pickup and Delivery, cuisine lists after spaced hyphen, tilde taglines, on <App> App and franchisee-plus-city NOFRILLS fragments.
- R13: every brand identity within recorded operating regions, using inherited NSI locationSet evidence.
- R14: sibling changes only within frozen proposed L2; uncertain/out-of-L2 identities DROP. This replaces the failed v4.4 explicit_l3_contract with per-identity local audit.
- R15: test_unseen_chain >=40 chains, <=5% each, whole identity components disjoint.
- R16: 100% non-exempt distinct identities have schema-valid local LLM JSON; invalid responses never accepted. No exemptions without review evidence.
- R17: zero L1/L2 names as L3; every L3 a genuine taxonomy leaf.
- R18: evaluation splits <=1% per place_id and <=3% per chain, measured on emitted rows.

## 6. Procedure

1. Push registration before implementation/build.
2. Inspect and hash local model, curate public frozen parents, measure 500-identity throughput.
3. Complete cached audit, enforce valid leaves, whole identity splits, repetition and amount contracts; freeze parents/contracts.
4. Render, run bounded dataset diagnostics, unchanged lookup/character/shuffle baselines and independent 1% rerender.
5. Actually read separate informational Q6 sample; draw R6b without judging it.
6. Publish measured gates, comparisons, limitations and append-only notebook results, keeping section 5 unchanged.

## 7. Acceptance gates

Carry Q1-Q8 and R1-R15, with R16-R18 above. Q6 informational only. Missing measurement FAIL. R6b awaits parent's independent review (<=2% WRONG, <=3% MINOR), so no overall acceptance until measured.

## 8. Deliverables

F:/projects/finance-models-data/synthetic/categorizer-v4.5/, uncommitted catv45_*.py and CATV45_NOTES.md, model/prompt/cache receipts, gate table, split rows, v4.3 comparison and precision_sample.jsonl (300 merchant events, 50/split, with amount/path).

---

## 9. Results

**Not accepted: independent R6b WRONG/MINOR measurements are missing (FAIL).** The implementation agent did not read or judge precision_sample.jsonl. The parent owns that review.

Registration `256c3ea` pushed before implementation/build. Seed 202610279, assignment lineage 202610274. Output `F:/projects/finance-models-data/synthetic/categorizer-v4.5/`. Local WSL Python 3.12.14. One local Qwen server (four slots) during audit; after releasing it, at most two independent CPU measurements at once, alongside the sibling v3.2 build. No new unit tests, full-project validation, private data, hosted inference or places DB scan/mutation. Experiment scripts and CATV45_NOTES.md remain uncommitted. V4.3/v4.4 preservation: `{"v43_frozen": true, "v43_merchant": true, "v43_nonmerchant": true, "v44_frozen": true}`.

Built 1,226,396 rows from 27,483 retained physical source parents and 427,302 nonmerchant recipe parents. Repeated events are not independent merchants.

| Split | Rows |
|---|---:|
| not_in_db_control | 39004 |
| test_fr_qc | 10000 |
| test_unseen_chain | 10000 |
| test_unseen_city | 198628 |
| train | 863505 |
| val | 105259 |

### Local merchant audit

Qwen3.5-9B Q4_K_M, SHA256 `ef6f244d63abcba4f8d30b7cbd9369e9e798fc33cf21109889373f59af329c93`, prompt `catv45-merchant-audit-1`, temperature zero. No exemptions. 28,491/28,491 distinct post-rule input identities have valid JSON. Every emitted merchant event references a valid, payable, applied verdict. Same-L2 siblings only; non-payable/DROP removed; clean names accepted only as original token subsequences. The taxonomy supplies labels and source aliases rather than separate prose descriptions; those exact YAML fields are in every sibling prompt. Inherited 338 bookkeeping rules remain; 324 active leaves exclude 14 ancestor entries.

First 500: 277.695s, 1.8005/s. Prefix pilot 500: 184.863s, 2.7047/s. Final ordinary/compact pilot 500: 177.435s, 2.8179/s. Final resumed phase: 24,202 newly queried, 4,289 already cached, 8775.308s, 2.7580/s. Earlier pilots/paused phases are separately recorded in audit/. Their completed decisions were retained. These are operational throughput measurements under a shared local workload, not paired model-quality comparisons.

Per-identity verdict/action counts: `{"consumer_payable:False": 1429, "consumer_payable:True": 27062, "decision:drop": 1429, "decision:keep_proposal": 25424, "decision:sibling_relabel": 1638, "l3:DROP": 1148, "name:null": 1067, "name:rejected_invention": 248, "name:unsafe_delimiter_rejected": 7, "name:valid_token_subsequence": 27169, "typical_ticket:high": 3383, "typical_ticket:low": 7563, "typical_ticket:med": 17545}`. Full per-L3 counts: reports/v45_new_gates.json. Source exclusions/relabels and identity conflicts: reports/llm_audit.json. Per-leaf/tier Decimal ticket intervals and typical-ticket scaling: contracts/tickets.json; floor effects: `{"collapsed_interval_rows": 16150, "delivery_at_floor_rows": 16196}`. Exact provider prices and region-correct fare/pass/reload contracts remain separate.

### Baselines

Full-population train-only lookup; unchanged capped character TF-IDF/logistic and shuffled-label control (120k train, 10k/evaluation, char 3-5, 20k features, liblinear one-vs-rest, four native threads, no search or saved model). Macro values average recalls over observed truth classes. Populations differ; this is synthetic development evidence, not matched real-bank accuracy or untouched holdouts.

| Split | Model | v4.3 L3 row / macro; L2 row / macro | v4.5 L3 row / macro; L2 row / macro |
|---|---|---|---|
| train | lookup | 0.882607 / 0.864706; 0.882607 / 0.877746 | 0.875583 / 0.857574; 0.875583 / 0.874600 |
| val | lookup | 0.179219 / 0.093987; 0.179930 / 0.130961 | 0.229501 / 0.104740; 0.229539 / 0.136665 |
| val | char_logistic | 0.756800 / 0.658873; 0.815400 / 0.706768 | 0.828600 / 0.707110; 0.878900 / 0.719291 |
| test_unseen_city | lookup | 0.338723 / 0.087294; 0.338766 / 0.125195 | 0.398136 / 0.095696; 0.398182 / 0.130526 |
| test_unseen_city | char_logistic | 0.799900 / 0.687323; 0.827800 / 0.693669 | 0.839700 / 0.729385; 0.856500 / 0.747219 |
| test_unseen_chain | lookup | 0.000000 / 0.000000; 0.000000 / 0.000000 | 0.000000 / 0.000000; 0.000000 / 0.000000 |
| test_unseen_chain | char_logistic | 0.538011 / 0.426114; 0.552235 / 0.470245 | 0.470900 / 0.326047; 0.494100 / 0.369211 |
| not_in_db_control | lookup | 0.005841 / 0.000836; 0.005960 / 0.001096 | 0.005025 / 0.000855; 0.005025 / 0.001012 |
| not_in_db_control | char_logistic | 0.820700 / 0.651050; 0.904400 / 0.709682 | 0.870700 / 0.705707; 0.922200 / 0.765205 |
| test_fr_qc | lookup | 0.008764 / 0.002618; 0.008764 / 0.004145 | 0.003000 / 0.003061; 0.003000 / 0.004591 |
| test_fr_qc | char_logistic | 0.862600 / 0.646595; 0.866800 / 0.665291 | 0.784100 / 0.723567; 0.815900 / 0.727468 |

### Reviews and deterministic reconstruction

Q6 informational self-review: all 240 separate rows actually read, 23 flagged (9.5833%); complete records in reports/self_review.json. Q6 cannot satisfy R6b. No generation policy changes follow this final read.

Independent precision sample: `F:/projects/finance-models-data/synthetic/categorizer-v4.5/reports/precision_sample.jsonl`, 300 merchant events, 50/split, with amount/currency/path/provenance; SHA256 `a453e2d6e9267b9aa92a8e5c7e08bbdc463894b32202a3f7ded01b77ba159eb9`. WRONG and MINOR remain unmeasured. Target <=2% WRONG and <=3% MINOR.

Independent deterministic 1% reconstruction: 12,081 rows, 51 shard hashes, identical=True. Audit caches are frozen evidence; this does not claim bitwise LLM/GPU reproducibility.

## 10. Expected vs actual

| Gate | Measured result | Verdict |
|---|---|---|
| Q1 | {"accepted": 133, "at_200": 127, "fraction": 0.9548872180451128, "thin": {"cloud_hosting": {"accepted_sources": 2947, "train_rows": 0}, "event_venue": {"accepted_sources": 1, "train_rows": 0}, "family_service": {"accepted_sources": 1, "train_rows": 0}, "pediatric_clinic": {"accepted_sources": 1, "train_rows": 0}, "rural_attraction": {"accepted_sources": 1, "train_rows": 0}, "superstore": {"accepted_sources": 1, "train_rows": 0}}} | PASS |
| Q2 | {"generic": {"not_in_db_control": 0, "test_fr_qc": 0, "test_unseen_chain": 0, "test_unseen_city": 935, "val": 572}, "groups": 0, "merchant_descriptors": 0} | PASS |
| Q3 | {"parent_violations": {}, "precision_violations": {}, "render_violations": {}, "rows": 1226396, "violations": {}} | PASS |
| Q4 | {"CA_merchant": 0.47642955647270535, "FR_of_CA": 0.3665841896236525, "FR_of_QC": 0.7402091167568559, "QC_merchant": 0.19101882882364277} | PASS |
| Q5 | {"char_splits": 5, "lookup_rows": 1226396, "majority": {"not_in_db_control": {"l3": "coffee_shop", "population_n": 39004, "rate": 0.13342221310634805, "sample_n": 10000}, "test_fr_qc": {"l3": "restaurant", "population_n": 10000, "rate": 0.1983, "sample_n": 10000}, "test_unseen_chain": {"l3": "fashion_and_apparel_store", "population_n": 10000, "rate": 0.1736, "sample_n": 10000}, "test_unseen_city": {"l3": "card_payment", "population_n": 198628, "rate": 0.10257365527518779, "sample_n": 10000}, "train": {"l3": "coffee_shop", "population_n": 863505, "rate": 0.11195187057399783, "sample_n": 120000}, "val": {"l3": "coffee_shop", "population_n": 105259, "rate": 0.12848307508146573, "sample_n": 10000}}, "shuffle_passes": 5} | PASS |
| Q6 | {"rate": 0.09583333333333334, "rows": 240, "unrealistic": 23} | PASS |
| Q7 | {"identical": true, "shards": 51, "subset_rows": 12081} | PASS |
| Q8 | {"acceptance": "reports/precision_audit.json", "counts": "reports/counts.json", "datasheet": "reports/datasheet.md", "sources_sha256": "5cf91e8b6559b800e82888067bd01379a3932fa2257e373d405ff83c2afd7358"} | PASS |
| R1 | {"community_and_government.utilities": {"actual_share": 0.02323528044983503, "pass": true, "relative_deviation": -0.06446827012350331, "target_share": 0.024836442963727605}, "digital_services.software_and_media": {"actual_share": 0.057787198627851075, "pass": true, "relative_deviation": -0.015878509119615303, "target_share": 0.05871957798234368}, "food_and_drink.coffee_and_beverages": {"actual_share": 0.21148329805795302, "pass": true, "relative_deviation": 0.21584928488301003, "target_share": 0.17393874445408922}, "food_and_drink.restaurants": {"actual_share": 0.12614222526393165, "pass": true, "relative_deviation": 0.12810541386448526, "target_share": 0.11181776429191448}, "shopping.clothing_and_beauty": {"actual_share": 0.06596073660063623, "pass": true, "relative_deviation": 0.08895939765997762, "target_share": 0.06057226444105876}, "shopping.food_retail": {"actual_share": 0.10076929901271181, "pass": true, "relative_deviation": 0.01694387598775049, "target_share": 0.09909032483708631}, "shopping.general_retail": {"actual_share": 0.04705038676180458, "pass": true, "relative_deviation": -0.09967976634272901, "target_share": 0.052259612749873466}, "shopping.pharmacies": {"actual_share": 0.0837917020476619, "pass": true, "relative_deviation": 0.26561622970225085, "target_share": 0.06620624805623325}, "travel_and_transportation.fuel_and_charging": {"actual_share": 0.04382913197216836, "pass": true, "relative_deviation": -0.11779279642451623, "target_share": 0.049681222046854705}, "travel_and_transportation.ground_transport": {"actual_share": 0.08103620901613373, "pass": true, "relative_deviation": -0.15491863165482977, "target_share": 0.09589160529573384}} | PASS |
| R10 | {"counts": "reports/v45_audit.json", "rules_reported": 60, "surviving_rows": 0} | PASS |
| R11 | 0 | PASS |
| R12 | 0 | PASS |
| R13 | {"brand_region_errors": 0, "fare_product_or_region_errors": 0} | PASS |
| R14 | {"sibling_errors": 0, "verdict_errors": 0} | PASS |
| R15 | {"chains": 49, "max_chain_share": 0.03, "rows": 10000} | PASS |
| R16 | {"emitted_missing_audit": 0, "exemptions": [], "expected": 28491, "invalid": {}, "valid_audited": 28491} | PASS |
| R17 | 0 | PASS |
| R18 | {"not_in_db_control": {"max_chain_rows": 0, "max_chain_share": 0.0, "max_payee_group_rows": 1092, "max_payee_group_share": 0.02799712849964106, "max_place_rows": 351, "max_place_share": 0.00899907701774177, "rows": 39004}, "test_fr_qc": {"max_chain_rows": 300, "max_chain_share": 0.03, "max_payee_group_rows": 300, "max_payee_group_share": 0.03, "max_place_rows": 99, "max_place_share": 0.0099, "rows": 10000}, "test_unseen_chain": {"max_chain_rows": 300, "max_chain_share": 0.03, "max_payee_group_rows": 300, "max_payee_group_share": 0.03, "max_place_rows": 90, "max_place_share": 0.009, "rows": 10000}, "test_unseen_city": {"max_chain_rows": 5561, "max_chain_share": 0.027997059830436797, "max_payee_group_rows": 5561, "max_payee_group_share": 0.027997059830436797, "max_place_rows": 894, "max_place_share": 0.004500876009424653, "rows": 198628}, "val": {"max_chain_rows": 2947, "max_chain_share": 0.027997605905433265, "max_payee_group_rows": 2947, "max_payee_group_share": 0.027997605905433265, "max_place_rows": 900, "max_place_share": 0.008550337738340665, "rows": 105259}} | PASS |
| R2 | 0 | PASS |
| R3 | {"contracts": 338, "rows_with_rule": 1226396, "uncertain": 311} | PASS |
| R4 | {"max_rows": 226, "share": 0.0001842797921715335} | PASS |
| R5 | {"CA-AB": 400, "CA-BC": 400, "CA-ON": 800, "CA-QC": 1600, "CA-federal": 1600, "US-CA": 800, "US-MA": 400, "US-NY": 400, "US-federal": 800, "all": 7200} | PASS |
| R6b | {"minor_rate": null, "per_split": {"not_in_db_control": 50, "test_fr_qc": 50, "test_unseen_chain": 50, "test_unseen_city": 50, "train": 50, "val": 50}, "sample_rows": 300, "sha256": "a453e2d6e9267b9aa92a8e5c7e08bbdc463894b32202a3f7ded01b77ba159eb9", "wrong_rate": null} | FAIL (independent measurement missing) |
| R7 | 0 | PASS |
| R8 | {"conflicts": 0, "identities": 37175} | PASS |
| R9 | {"delivery_below_minimum": 0, "delivery_rows": 37430, "subscription_off_point": 0, "subscription_rows": 54715} | PASS |

## 11. Deviations and follow-ups

- V4.3 is the frozen parent/policy basis. V4.4 explicit_l3_contract was not reused. Operating regions, nonconsumer scope, listing cleanup, whole-chain diversity and fare products were retained as separate, reviewable pieces.
- Ordinary, prefix-cached, bundled-MTP and compact-output execution layouts were measured before selecting ordinary compact decoding for comparable speed with lower GPU memory use. All completed decisions use the same main model, audit instructions and output-value schema; request hashes/layout/decoder provenance are recorded. No hosted inference or exemptions.
- Scope/leaf guards, direct-provider ownership protection and authored leaf/tier amount intervals were frozen before the first emitted row or baseline. Repetition allocation was revised after structural readback as disclosed below. All initial post-rule identities remained audited. No precision-sample-content tuning.
- Source preflight attempt 1 had 60 held chains, zero nonleaf parents and general-retail frequency 31.76% below the unchanged target (limit 30%). It stopped before any rendered row or score. The inherited capacity policy restored bounded events only on already-audited train parents: `{"changes": [{"added_train_events": 11016, "before_rows": 33545, "before_total": 936410, "l2": "shopping.general_retail", "requested": 11016, "restoration_goal_share": "0.047033651474886124350", "target_share": "0.0522596127498734715", "unfilled": 0}], "coverage_floor": {"changes": [{"added_train_events": 199, "before_train_rows": 21, "l3": "animal_attraction", "unfilled": 0}, {"added_train_events": 20, "before_train_rows": 200, "l3": "complementary_and_alternative_medicine", "unfilled": 0}, {"added_train_events": 20, "before_train_rows": 200, "l3": "educational_service", "unfilled": 0}, {"added_train_events": 20, "before_train_rows": 200, "l3": "food_service", "unfilled": 0}, {"added_train_events": 184, "before_train_rows": 36, "l3": "legal_service", "unfilled": 0}, {"added_train_events": 20, "before_train_rows": 200, "l3": "media_service", "unfilled": 0}, {"added_train_events": 100, "before_train_rows": 120, "l3": "nightlife_venue", "unfilled": 0}, {"added_train_events": 20, "before_train_rows": 200, "l3": "outpatient_care_facility", "unfilled": 0}, {"added_train_events": 20, "before_train_rows": 200, "l3": "specialized_medical_facility", "unfilled": 0}], "no_surviving_train_parent": ["cloud_hosting", "event_venue", "family_service", "pediatric_clinic", "rural_attraction", "superstore"], "reason": "Inherited 200-row coverage floor plus margin for train-only descriptor exclusions.", "target_train_rows": 220}, "max_combined_chain_events": 2000, "max_train_events_per_place": 900, "policy": "Only already-audited train parents; inherited target weights/labels/identity splits/evaluation budgets unchanged."}`. Labels, identity partitions, evaluation budgets and target weights stayed fixed. The failed source attempt is archived in attempts/preflight-1/; final source preflight is separately recorded.
- A second source-only coverage forecast had 124/133 accepted L3s at 200 train rows (93.23%). The inherited train-floor policy restored only existing audited train parents, with a 220-row buffer for descriptor exclusions. Six leaves have no surviving train parent and remain explicit shortfalls; evaluation identities were not moved to fill them. Both source attempts precede all rendered rows, baselines and review draws.
- First full readback found 25 listing-pattern matches from five model name edits that reintroduced a vertical-bar delimiter, plus one missing zero-count veto-ledger entry. The edits were rejected in favor of the already-cleaned source display and the ledger was made explicit. The first render/receipts are archived in attempts/render-1/. No baseline fit had run; the independent precision draw was not read or judged. An earlier partial informational Q6 read did not choose these mechanical corrections. Final Q6 was read against the final build.
- A later structural check found that missing chain IDs let a repeated normalized payee escape the chain cap (7/105 French rows). R18 was strengthened to include conservative normalized-payee fallback groups. A fixed 10,000-event French physical quota uses only already-audited parents, exact 1% place/3% group bounds and ten designs per retained source. No identity was moved between splits or added from outside the frozen pool. Counts remain repeated fictional events, not 10,000 independent merchants. Earlier baseline work was not used to select these constraints; final population baselines were rerun.
- Aggregation of the next build exposed Q2: extra chain holdouts shared 235 city groups with train. That population, completed baselines and informational read are archived in attempts/render-3/. Shared-city held branches were dropped, then complete audited evaluation identity components outside training cities were assigned to the chain slice. A source-only retry stopped at the bounded allocator's convergence limit: its conservative 0.9%/2.8% margins were infeasible for the sparse chain support. The same capacity-checked exact 1%/3% physical quota used for French is applied to held chains, with 10,000 fictional events and no fabricated identities. No training identity/city, merchant label/name or ticket interval was selected from scores or Q6 flags. Source city-overlap preflight and the pipeline's pre-baseline leakage stop are now explicit. Final measurements and Q6 were repeated after this structural correction. Full partition accounting: reports/chain_city_isolation.json and reports/chain_quota.json.
- Evaluations are content-informed development diagnostics because prior v4.3/v4.4 reviews informed this revision. No untouched-holdout claim. Source scarcity, drops and class-floor effects remain visible in local reports.
- R6b is FAIL until the parent independently measures WRONG and MINOR. Q6 flags remain informational; model/schema validity is not human gold. Any other failing gate is listed above without relaxation. No new tests or full-project validation were run.
