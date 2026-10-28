# Categorizer dataset v4.3

- Status: results recorded; R6b pending independent review
- Written: 2026-10-28 by Codex implementation sub-agent
- Executor: Codex on Humza-Desktop
- Related: [v4.2](2026-10-27-categorizer-dataset-v4-2.md), including independent R6b review

## 1. Problem

V4.2 failed R1 ground-transport frequency (5.64% against 9.59%). Independent
review exposed inconsistent chain L3s, sibling collapse, weak keyword overreach,
implausible merchant amounts and misleading name truncation. Three accepted
leaves have no train rows. All known flaws are in scope.

## 2. First principles

Public merchant names and fictional transactions are weak supervision, not gold.
Prefer supported specific labels and drop ambiguous candidates. Preserve whole
identity partitions, unchanged target weights, evidence and amount contracts.

## 3. Decisions

Seed 202610277; inherit assignment lineage 202610274. Reuse v4.2 implementation
in new uncommitted catv43 files. Refilter frozen v4.1 candidates without rescanning
the places DB. Add sourced public CA/US transit, taxi, parking and toll recipes.
Resolve chain L3 by brand evidence then majority before augmentation; refine
sibling L3s using names and alternate categories. Record veto/drop/relabel counts.
Use sourced provider/plan/currency subscription price points with explicit tax
scenarios; authored fictional delivery minima and merchant-specific ticket bands.
Truncate only at whitespace boundaries, preserve complete hyphenated tokens,
remove trademark junk and visibly separate locality. Recover thin leaves through
supported keyword/brand evidence; disclose scarcity. Freeze contracts before
rendering/scoring; no final-sample-content tuning. Source capacity allocation may
restore inherited frequency targets within <=1000/place and <=2000/chain caps.

## 4. Scope and constraints

User explicitly authorizes local Windows/WSL builds, dataset diagnostics and capped
baselines; OVH restriction does not apply on this PC. No new unit tests or full
project validation. At most two heavy processes, native threads <=4; another child
is building an unrelated dataset. No private paths/data, PDF/OCR, services, gated
sources or uploads beyond authorized Git pushes. Places DB read-only. V4.2 stays
untouched. Only this plan and append-only notebook results committed on temporary
origin/main worktrees; experiment branch and unrelated edits preserved.

## 5. Expected outcomes (pre-registered, do not edit after start)

- Q1: >=95% of accepted-source L3s reach 200 train rows; list retained/thin/absent and literal v4.1 denominator, including evaluation-only sources. Recover arts_and_crafts_space, planetarium and stadium_arena where supported, otherwise explain.
- Q2: zero train/evaluation place, chain, business, normalized-name, held-out-city and household overlap; zero merchant normalized-descriptor overlap. Report generic nonmerchant overlaps separately.
- Q3: zero encoding/export/Decimal/label-source/taxonomy/budget/bookkeeping errors; every amount within recorded bounds. Token-boundary truncation retains hyphenated tokens; no trademark junk or fused name/locality.
- Q4: CA >=40%, QC >=15% physical merchants; French >=50% QC and >=15% CA merchants.
- Q5: full-population lookup and capped character TF-IDF/logistic L1/L2/L3; row and macro L3 and L2 accuracy, v4.2 comparison, majority rates; shuffled-label L3 <=2x population majority per split. Inherit 120k train/10k evaluation caps, char 3-5, 20k features, liblinear one-vs-rest, no search.
- Q6: separate informational self-review of 40 fixed-seed rows per split, actually read; every unrealistic row/reason recorded. Cannot satisfy R6b.
- Q7: independent deterministic 1% rerender, identical shard SHA-256s.
- Q8: datasheet/sources with URLs, retrieval dates, licenses/attribution, split/L1/L3/region/language/client counts, assumptions/floor effects/limitations; acceptance counts by path and L3.
- R1: all actual top-10 merchant L2 shares within +/-30% relative of unchanged inherited frequency targets; ground_transport must PASS; verify fuel weight and disclose source shortfalls.
- R2: zero denylisted categories and processor/L2 implausibilities; recurring/PAD only recurring-plausible leaves.
- R3: 100% rows carry per-L3 bookkeeping rule id; all 338 rules retained, uncertain leaves listed.
- R4: no store-number/terminal token exceeds 0.1% of all rows; top-20 non-name tokens before/after, structural words separated from identifiers.
- R5: >=5000 government/tax rows, CA federal/QC/three other provinces and US federal/three states, EN/FR bill/PAD and explicit taxonomy mapping.
- R6b: independent review of 300 fixed-seed merchant rows, exactly 50 per split, reports/precision_sample.jsonl including descriptor, amount, currency, L3, acceptance path and provenance. Implementation agent does not judge it; parent supplies reviewer. Target <=3% wrong; pending is not PASS.
- R7: zero intersection/address-pattern merchant names; zero utility/telecom/insurance bill rows outside sourced authored list.
- R8: zero brand/chain identities assigned more than one L3 across all acceptance paths.
- R9: 100% subscription rows match recorded provider/plan/currency/tax price point; zero delivery rows below recorded platform minimum.
- R10: every veto rule reports dropped/relabelled counts, including zeros; zero surviving rows match applicable veto patterns.

## 6. Procedure

1. Publish registration before implementation/build.
2. Read public transport/provider and subscription-price pages; record URLs/date.
3. Author deterministic specificity, identity, veto, truncation and amount rules;
   freeze source selection and capacity allocation before emitted rows or scoring.
4. Build, run bounded dataset-only diagnostics, full lookup, capped character and
   shuffle baselines, and deterministic subset rerender.
5. Draw independent sample without reading/judging it; read separate self-review.
6. Report measured gates and limitations, publish sections 9-11 and append-only
   notebook entries; keep section 5 byte-identical and remove publication worktree.

## 7. Acceptance gates

All Q1-Q8 and R1-R10 required, excluding unused R6 (R6b replaces it). Missing
measurement FAIL. R6b remains pending independent parent review, so no overall
acceptance claim. Failures remain visible and are not silently relaxed.

## 8. Deliverables

F:/projects/finance-models-data/synthetic/categorizer-v4.3/ shards, contracts,
parents, split/source/hash receipts, diagnostics, v4.2/v4.3 baselines, self-review,
precision_sample.jsonl and datasheet. Uncommitted catv43_*.py/CATV43_NOTES.md.
Registration/results SHAs and any remaining flaw with reason.

---

## 9. Results (filled after execution)

**Not accepted: R6b pending independent review.** Q1 PASS; Q2 PASS; Q3 PASS; Q4 PASS; Q5 PASS; Q6 PASS; Q7 PASS; Q8 PASS; R1 PASS; R10 PASS; R2 PASS; R3 PASS; R4 PASS; R5 PASS; R6b pending independent review; R7 PASS; R8 PASS; R9 PASS.

Registration `457b5158f18679b5466f1baee09a5355778a831d` pushed before implementation/build. Output: `F:/projects/finance-models-data/synthetic/categorizer-v4.3/`. Seed 202610277; identity-assignment lineage 202610274. V4.2 untouched; experiment scripts and notes uncommitted. Python 3.12.14 in existing WSL venv, four native threads. Our heavy jobs ran serially alongside the sibling LLM build, keeping the two-heavy-process cap. No new tests, full-project validation, private data, PDF/OCR, services, dependency changes or production model.

Built 1,465,422 rows; physical merchant rows 985,725 from 32,125 accepted source parents. Explicit digital, sourced biller/transport and government/financial events are counted separately in local reports. Ten physical descriptor designs, max emitted 900/place and 2000/physical chain. New provider families share a 2000-event cap; inherited v4.2 digital/fare provider populations above that cap are preserved and receive no additions. Repeated events are not independent merchants.

| Split | Rows |
|---|---:|
| not_in_db_control | 50165 |
| test_fr_qc | 21565 |
| test_unseen_chain | 8366 |
| test_unseen_city | 233462 |
| train | 1016945 |
| val | 134919 |

| Acceptance path | Merchant rows |
|---|---:|
| authored_biller | 39703 |
| authored_subscription_provider | 2000 |
| authored_transport_provider | 48000 |
| brand_identity | 174168 |
| confirming_keyword | 669574 |
| high_confidence_same_l2 | 128721 |
| inherited_authored_provider | 110434 |
| specific_source_evidence | 13262 |

Accepted-source L3s at >=200 train rows: 147/150 (98.0000%); thin `{"event_venue": {"accepted_sources": 1, "train_rows": 0}, "family_service": {"accepted_sources": 1, "train_rows": 0}, "shopping": {"accepted_sources": 1, "train_rows": 0}}`. Literal v4.1 denominator: 142/172. Full retained/absent lists: `reports/precision_audit.json`. Formerly empty leaves now have train counts `{"arts_and_crafts_space": 1007, "planetarium": 1394, "stadium_arena": 1438}`.

### Baselines

Full-population train-only lookup; unchanged capped character TF-IDF/logistic and shuffled-label control: 120k train/10k per evaluation split, char 3-5, 20k features, liblinear one-vs-rest, no search and no saved model. Macro values average recalls over observed truth categories, including zero recall. These differing synthetic populations are not matched real-bank performance. All five evaluation slices are content-informed development diagnostics after a prior Q6 review; untouched-final-holdout status is invalidated.

| Split | Model | v4.2 L3 row / macro; L2 row / macro | v4.3 L3 row / macro; L2 row / macro |
|---|---|---|---|
| train | lookup | 0.869064 / 0.855961; 0.876318 / 0.868066 | 0.882607 / 0.864706; 0.882607 / 0.877746 |
| val | lookup | 0.177975 / 0.091183; 0.178012 / 0.130662 | 0.179219 / 0.093987; 0.179930 / 0.130961 |
| val | char_logistic | 0.747600 / 0.610548; 0.827600 / 0.700058 | 0.756800 / 0.658873; 0.815400 / 0.706768 |
| test_unseen_city | lookup | 0.356723 / 0.086621; 0.356769 / 0.122815 | 0.338723 / 0.087294; 0.338766 / 0.125195 |
| test_unseen_city | char_logistic | 0.804200 / 0.666658; 0.837600 / 0.690529 | 0.799900 / 0.687323; 0.827800 / 0.693669 |
| test_unseen_chain | lookup | 0.000000 / 0.000000; 0.000000 / 0.000000 | 0.000000 / 0.000000; 0.000000 / 0.000000 |
| test_unseen_chain | char_logistic | 0.441572 / 0.716331; 0.478845 / 0.845756 | 0.538011 / 0.426114; 0.552235 / 0.470245 |
| not_in_db_control | lookup | 0.005078 / 0.000733; 0.005133 / 0.000956 | 0.005841 / 0.000836; 0.005960 / 0.001096 |
| not_in_db_control | char_logistic | 0.822200 / 0.648135; 0.901100 / 0.668702 | 0.820700 / 0.651050; 0.904400 / 0.709682 |
| test_fr_qc | lookup | 0.008675 / 0.002689; 0.008675 / 0.004145 | 0.008764 / 0.002618; 0.008764 / 0.004145 |
| test_fr_qc | char_logistic | 0.749500 / 0.580944; 0.800100 / 0.616774 | 0.862600 / 0.646595; 0.866800 / 0.665291 |

Train majority 0.092183. Split population majorities, sample hashes, shuffle results, warnings and resource measurements are in `reports/baselines.json`.

### Review and provenance

Independent precision sample: 300 merchant events, 50/split, seed 202610344 plus split ordinal; `F:/projects/finance-models-data/synthetic/categorizer-v4.3/reports/precision_sample.jsonl`, SHA-256 `7dcb244b9b571067964e522a4418a31a3177874e7d10968fa92c49e7a3c61603`. Includes amount/currency and provenance. Implementation agent did not read or judge it. Parent independent reviewer must measure <=3% wrong; pending is not PASS.

Final separate Q6 informational self-review: 3/240 (1.2500%) flagged; all 240 separate rows actually read, reasons recorded in `reports/self_review.json`. No changes follow this final draw. A prior Q6 draw prompted disclosed policy corrections and invalidated untouched holdout status; neither self-review is independent label precision.

Independent deterministic 1% rerender: 14584 rows, 61 shard hashes, identical=True. New transport and price URLs/retrieval date (2026-10-28) are in `contracts/transport_providers.json` and `contracts/merchant_amounts.json`. Biller sources/attribution and inherited Overture/NSI/Wikidata/aggregate receipts remain in `sources.json` and the inherited contracts. Only public identity facts and numeric prices recorded; no website prose or private content redistributed.

## 10. Expected vs actual

| Gate | Expected | Actual | Verdict |
|---|---|---|---|
| Q1 | >=95% accepted-source L3 reach 200 train rows | {"accepted": 150, "at_200": 147, "fraction": 0.98, "thin": {"event_venue": {"accepted_sources": 1, "train_rows": 0}, "family_service": {"accepted_sources": 1, "train_rows": 0}, "shopping": {"accepted_sources": 1, "train_rows": 0}}} | PASS |
| Q2 | zero identity and merchant descriptor overlap | {"generic": {"not_in_db_control": 0, "test_fr_qc": 0, "test_unseen_chain": 0, "test_unseen_city": 935, "val": 572}, "groups": 0, "merchant_descriptors": 0} | PASS |
| Q3 | zero full-population integrity and per-L3 amount errors | {"parent_violations": {}, "precision_violations": {}, "render_violations": {}, "rows": 1465422, "violations": {}} | PASS |
| Q4 | CA40%, QC15%, French CA15%/QC50% | {"CA_merchant": 0.46390829085191104, "FR_of_CA": 0.3724518135258897, "FR_of_QC": 0.7547572044659804, "QC_merchant": 0.18654188541428898} | PASS |
| Q5 | full lookup; capped character/shuffle row/macro L3 and L2; shuffle<=2x majority | {"char_splits": 5, "lookup_rows": 1465422, "majority": {"not_in_db_control": {"l3": "coffee_shop", "population_n": 50165, "rate": 0.14978570716635103, "sample_n": 10000}, "test_fr_qc": {"l3": "food_and_beverage_store", "population_n": 21565, "rate": 0.16545328077904012, "sample_n": 10000}, "test_unseen_chain": {"l3": "fast_food_restaurant", "population_n": 8366, "rate": 0.29046139134592397, "sample_n": 8366}, "test_unseen_city": {"l3": "public_transit_facility_or_service", "population_n": 233462, "rate": 0.11018923850562404, "sample_n": 10000}, "train": {"l3": "coffee_shop", "population_n": 1016945, "rate": 0.09218295974708564, "sample_n": 120000}, "val": {"l3": "coffee_shop", "population_n": 134919, "rate": 0.10441820647944322, "sample_n": 10000}}, "shuffle_passes": 5} | PASS |
| Q6 | 240 actually read informational self-review rows | {"rate": 0.0125, "rows": 240, "unrealistic": 3} | PASS |
| Q7 | independent deterministic 1% rerender identical | {"identical": true, "shards": 61, "subset_rows": 14584} | PASS |
| Q8 | datasheet, receipts, count dimensions, per-path/per-L3 acceptance, assumptions and limitations | {"acceptance": "reports/precision_audit.json", "counts": "reports/counts.json", "datasheet": "reports/datasheet.md", "sources_sha256": "06d645ef928a45afa7867bd37662d2316091e8fb7baf7239e99dd5930de9757b"} | PASS |
| R1 | top10 L2 shares within +/-30% inherited targets | {"community_and_government.utilities": {"actual_share": 0.018551905702349852, "pass": true, "relative_deviation": -0.2530369292638245, "target_share": 0.024836442963727605}, "digital_services.software_and_media": {"actual_share": 0.06166822109149294, "pass": true, "relative_deviation": 0.05021567270180105, "target_share": 0.05871957798234368}, "food_and_drink.coffee_and_beverages": {"actual_share": 0.1790545611546706, "pass": true, "relative_deviation": 0.029411599564188595, "target_share": 0.17393874445408922}, "food_and_drink.restaurants": {"actual_share": 0.11963196392160302, "pass": true, "relative_deviation": 0.0698833470618192, "target_share": 0.11181776429191448}, "shopping.clothing_and_beauty": {"actual_share": 0.06510875633083782, "pass": true, "relative_deviation": 0.07489387975900086, "target_share": 0.06057226444105876}, "shopping.food_retail": {"actual_share": 0.10084478632420973, "pass": true, "relative_deviation": 0.01770567903584852, "target_share": 0.09909032483708631}, "shopping.general_retail": {"actual_share": 0.04952009593021785, "pass": true, "relative_deviation": -0.052421299651942976, "target_share": 0.052259612749873466}, "shopping.pharmacies": {"actual_share": 0.07174865203539704, "pass": true, "relative_deviation": 0.08371421341466556, "target_share": 0.06620624805623325}, "travel_and_transportation.fuel_and_charging": {"actual_share": 0.04880078795003129, "pass": true, "relative_deviation": -0.017721667474142944, "target_share": 0.049681222046854705}, "travel_and_transportation.ground_transport": {"actual_share": 0.11575124255604784, "pass": true, "relative_deviation": 0.20710506617410362, "target_share": 0.09589160529573384}} | PASS |
| R10 | all veto rules counted; zero applicable surviving veto patterns | {"counts": "reports/v43_audit.json", "rules_reported": 46, "surviving_rows": 0} | PASS |
| R2 | zero denylist/processor/recurring violations | 0 | PASS |
| R3 | all rows with rule, all 338 contracts retained | {"contracts": 338, "rows_with_rule": 1465422, "uncertain": 311} | PASS |
| R4 | store/terminal maximum <=0.1% | {"max_rows": 180, "share": 0.00012283151201496905} | PASS |
| R5 | 5000 govt events; required jurisdictions | {"CA-AB": 400, "CA-BC": 400, "CA-ON": 800, "CA-QC": 1600, "CA-federal": 1600, "US-CA": 800, "US-MA": 400, "US-NY": 400, "US-federal": 800, "all": 7200} | PASS |
| R6b | <=3% wrong in independent 300 merchant row review | {"per_split": {"not_in_db_control": 50, "test_fr_qc": 50, "test_unseen_chain": 50, "test_unseen_city": 50, "train": 50, "val": 50}, "sample_rows": 300, "sha256": "7dcb244b9b571067964e522a4418a31a3177874e7d10968fa92c49e7a3c61603", "wrong_rate": null} | pending independent review |
| R7 | zero address/intersection names and unlisted billers | 0 | PASS |
| R8 | zero brand/chain identities with multiple L3 | {"conflicts": 0, "identities": 41596} | PASS |
| R9 | all subscriptions on recorded points; no below-floor delivery | {"delivery_below_minimum": 0, "delivery_rows": 43973, "subscription_off_point": 0, "subscription_rows": 73130} | PASS |

## 11. Deviations and follow-ups

- Source-only preflight attempt 1 found a Rogers retail/biller identity conflict and utility dilution below R1 tolerance. Before any emitted shard or scoring, incompatible Rogers retail sources were dropped and repeat allocations compressed to 0.90 with source/coverage floors. This preserves target weights, source partitions and price/label evidence. Attempt 1 is archived outside the release; final preflight had no identity/group/veto errors and all frequency forecasts within tolerance.
- A partial render was interrupted by KeyboardInterrupt after 25,000 source parents. The interrupted output/index are archived outside the release; no completed build, baseline or review sample existed. The clean restart preserves exact frozen parents and source selection. Before restarting, source review clarified subscription billing geography against the recorded tax scenario and changed new taxi/parking/toll provenance from the inherited public-fare marker to an explicit sourced-transport marker. Code hashes were resnapshotted before the clean render; these metadata corrections were not prompted by final scores or sample content.
- A further source-only coverage check found that omitting AWS for the one-L3 Amazon policy left cloud_hosting with DigitalOcean in evaluation only. The partial restart was stopped before completed metrics/samples. Added 2000 sourced Akamai/Linode Nanode full-month USD 5.00 recipes in a previously unbound whole provider identity, using free-provider train-coverage stratification; existing physical/DigitalOcean owners were not moved. Public price source and cap are recorded in subscription_providers.json and merchant_amounts.json. A console interruption during this metadata-only freeze was recovered from the intact archived parents; final writes use staging and atomic replacement. Final source preflight and all rendering then restarted in a detached bounded controller. No baseline or review-sample outcome prompted the correction.
- The detached Linux controller was also interrupted with KeyboardInterrupt. Its partial artifacts were archived as categorizer-v4.3-shared-console-interruption. The final run used a separate hidden Windows wsl.exe process with the same frozen parents/contracts and serial four-thread jobs; no data policy changed for that restart. Console isolation is an operational workaround, not a new permission or application-validation claim.
- Protocol deviation: the prior 240-row Q6 review (10 plausibility flags) prompted corrections to known flaw families rather than leaving them unresolved. Generalized FOODS-only retail vetoes, compound generic/ambiguous brand names, retailer repair tenants, print/packaging specificity, major-city/province contradictions and authored name-only fast-food identities were frozen for the final rebuild. Shared brand components with incompatible inherited split owners are dropped, not migrated. A recovered brand had a minimum ten-design budget above 2000; deterministic source-parent selection caps each chain at 200 parents before repeat allocation. The registered section 5 is unchanged, but the earlier no-content-informed-tuning procedure was not followed: all five evaluation slices are development diagnostics and cannot be claimed as untouched final holdouts. Parent independent R6b sample remains unjudged. See development_review_receipt.json and archived prior self_review.json.
- Prior full readback found 16773 out-of-range transport/delivery rows before a completed baseline fit. Final L3 tables explicitly cover parking/fare/toll ticket and delivery-total unions; smoothie/juice tickets also cover the delivery minimum. A final amount guard runs after all overrides. Bounded constructor diagnostics and full readback enforce these contracts before final baselines; this is a material correction, not a waived gate.
- A second Q6 development draw (240 actually read, seven flags) prompted 316 source-only exclusions: generic farmer-market names, street/cardinal forms, city-only names, unidentified compound locations without keyword/registered-alias evidence, and instruction providers mislabeled as attractions. A third draw flagged three concerns and prompted another 52 exclusions through all-338-leaf generic-name checks, Bitcoin/crypto ATM tenant vetoes, and positive warehouse-membership evidence. Total across these two passes: 368 source parents. Retained labels and event counts are unchanged. Retained row bodies are read from hash-verified provisional shards; every row is rescored against a rebuilt train-only index, and the 1% subset is independently reconstructed from the final frozen parents. No baseline scores were used to choose exclusions. No independent precision draw was read or judged. The final self-review is a separate draw after this curation.
- The inherited 338-leaf taxonomy has no dedicated jewellery-store, liquor-store or billiards leaf. Specific evidence is retained; supported destinations are specialty_store for jewellery/liquor and gaming_venue for billiards. This removes apparel/groceries/fitness collapses without inventing taxonomy support. Chain identity canonicalization uses specific brand evidence, then brand-map evidence, then unweighted parent majority before augmentation.
- Vehicle dealers are dropped. FOODS corporate/wholesale, landmark/generic/institutional pharmacy/custom-printing and additional known keyword ambiguities have ordered veto/relabel counts, including zero counts. Resto lounges become restaurant; burger bars become bar. `reports/v43_audit.json` has per-rule counts and full-population surviving-pattern results.
- Exact subscription points use provider/plan/currency and explicit fictional tax scenarios, Decimal rounding and the 2026-10-28 snapshot transaction date. No historical price or universal tax assertion. CAD Kindle could not be confirmed on the public Canadian page; Kindle recipes use confirmed USD, and DigitalOcean bills USD without invented conversion. AWS is omitted to give Amazon one L3. Adobe CAD Photography price came from the official indexed public pricing page. Delivery floors are authored plausible order totals, not claimed mandatory platform policies; other ticket bands and transport fares remain explicitly fictional.
- PG&E/Con Edison gas bills are omitted to give each provider one L3. Equivalent explicitly ELECTRIC events replace them within the inherited family budget and split; no gas-labelled electric events. All utility/telecom/insurance rows still require the sourced authored biller list. Legacy authored digital/fare populations above 2000 events/provider are inherited exceptions to the new-family cap; no such provider is augmented.
- Descriptors truncate on whitespace boundaries while retaining complete hyphenated tokens; a visible separator distinguishes name from locality. Trademark junk removed. Former informational review concerns about ATM denominations, coffee-equipment rental and guitar-build workshops were also addressed before final data generation.
- Precision remains weak supervision; no automatic invariant or self-review makes it human gold. R6b remains pending with the parent. Any Q6 concerns are reported without retuning final data. No claimed real-bank accuracy or approved production training.

Registered section 5 UTF-8 SHA-256: `95eddb1f60d65f36c395e12000cd15a4dab3e69d17b6413064deef2645e8b4b8`.
