# Categorizer dataset v4.2

- Status: done; R1 FAIL, R6b PASS (independent review 2026-10-27)
- Written: 2026-10-27 by Codex implementation sub-agent
- Executor: Codex on Humza-Desktop
- Related: [v4.1](2026-10-27-categorizer-dataset-v4-1.md)

## 1. Problem

V4.1 failed label realism: self-review 11.25%, independent 20-row spot check
approximately 25% wrong. Overture category mapping alone is insufficient L3 truth.

## 2. First principles

Precision before coverage. Public names and fictional transactions remain weak
supervision, not reviewed gold. Drop unsupported labels; do not pad with weak labels.
Preserve inherited weights, bookkeeping uncertainty and whole identity splits.

## 3. Decisions

Seed 202610276, assignment lineage 202610274. Reuse frozen v4.1 source candidates,
contracts and bounded renderer/baselines in new catv42 files. Accept merchants only
by consistent NSI/Wikidata chain identity, authored EN/FR per-L3 confirming lexicon,
or recorded high Overture confidence with every source category mapping to one L2.
Contradictions and nonbusiness names veto every path. High-confidence acceptance
will use >=0.999; unknown alternate mappings fail. Author consumer utility,
telecom and insurance billers with public source URLs; exclude arbitrary places
for those leaves. Freeze acceptance and amount tables before rendering/scoring.
Preserve source identity partitions and caps (10 designs, 1000/place, 2000/chain).
Source-availability resampling can restore frequency targets within those caps.
Report any remaining frequency, geography or coverage failures without weakening
acceptance. Amounts are fictional ranges, never claimed current tariffs.

## 4. Scope and constraints

Local Windows/WSL Python builds, diagnostics and capped baselines explicitly
authorized. No new unit tests, full-project validation, private data, PDF/OCR,
services or production training. At most two heavy processes, native threads <=4.
Places SQLite read-only. Web access only public consumer-biller pages. V4/v4.1
untouched. Experiment code and notes uncommitted. Only this plan and append-only
notebook results published through temporary origin/main worktrees with the
requested co-author trailer. No commits on experiment/statement-trial.

## 5. Expected outcomes (pre-registered, do not edit after start)

- Q1: >=95% of L3s with accepted sources reach 200 train rows; list retained/thin, absent leaves and literal v4.1 coverage denominator. Accepted evaluation-only sources remain in the denominator.
- Q2: zero train/evaluation place, chain, business, normalized-name, held-out-city and household overlap; zero merchant normalized-descriptor overlap. Generic nonmerchant overlaps reported separately.
- Q3: zero mojibake/export-guard/invalid Decimal/label-source/taxonomy-parent/budget/bookkeeping inconsistencies; every emitted amount within its recorded per-L3 range, including towncar/limo minimums.
- Q4: CA >=40%, QC >=15% of physical merchants; French >=50% QC and >=15% CA merchants.
- Q5: full-population lookup and capped character TF-IDF/logistic L1/L2/L3; row and macro L3 and L2 accuracy, v4.1 comparison, majority rates; shuffled-label L3 <=2x population majority per split. Fixed v4.1 caps/settings: 120k train, 10k per evaluation split, char 3-5, 20k features, liblinear one-vs-rest, no search.
- Q6: separate informational self-review of 40 fixed-seed rows per split, actually read, with every unrealistic row/reason recorded. Self-review cannot satisfy R6b.
- Q7: independent deterministic 1% rerender with identical shard SHA-256s.
- Q8: datasheet/sources with URLs, retrieval date, licenses/attribution, full split/L1/L3/region/language/client counts, assumptions/floor effects/limitations/intended use; acceptance counts by path and L3.
- R1: actual top-10 merchant L2 shares within +/-30% relative of inherited l3_weights.csv frequency targets; list source shortfalls.
- R2: zero denylisted-category rows and zero processor/L2 implausibilities; recurring/PAD renders only recurring-plausible leaves.
- R3: 100% rows carry per-L3 bookkeeping rule id; all 338 taxonomy rules retained and uncertain leaves listed.
- R4: no individual store-number or terminal token exceeds 0.1% of all rows; report top-20 non-name tokens before/after, separating structural words from identifiers.
- R5: >=5000 government/tax rows, CA federal/QC/three other provinces and US federal/three states, EN/FR bill/PAD descriptors and explicit taxonomy mapping.
- R6b: INDEPENDENT label-precision review of 300 fixed-seed random merchant rows, 50 per split; reports/precision_sample.jsonl records descriptor, L3, acceptance path and provenance. Implementation agent does not judge this sample. Parent supplies independent reviewer. Target <=5% wrong; pending independent review is not PASS.
- R7: zero intersection/address-pattern merchant names; zero utility/telecom/insurance bill rows outside authored sourced biller list.

## 6. Procedure

1. Push registration before v4.2 implementation/build; inventory existing sources.
2. Read public biller pages; author keyword/contradiction/nonbusiness/biller/range
   contracts and bounded v4.1 adaptation; freeze before augmentation and scoring.
3. Build new root, measure full-population integrity/leakage/acceptance/coverage,
   source shortfalls and geography. No final-test-informed rule changes.
4. Run same capped baselines, train-only lookup and deterministic 1% rerender.
5. Prepare independent merchant precision sample without judging it. Separately
   read informational self-review sample and record reasons; no subsequent tuning.
6. Write reports/datasheet/hashes and sections 9-11; append notebook results;
   publish only authorized documents and remove temporary publication worktree.

## 7. Acceptance gates

All Q1-Q8 and R1-R5/R6b/R7 required. Missing measurement FAIL. R6b remains pending
until parent independent review; no overall acceptance before that verdict.
Section 5 must remain byte-identical. Failed gates stay visible.

## 8. Deliverables

F:/projects/finance-models-data/synthetic/categorizer-v4.2/ shards, frozen parents,
train index, inherited and new contracts, receipts/hashes, acceptance/drop/amount/
coverage/leakage/token/frequency diagnostics, comparison baselines, self-review,
precision_sample.jsonl and datasheet. Uncommitted catv42_*.py/CATV42_NOTES.md.
Registration and results commit SHAs. Independent verdict supplied by parent.

---

## 9. Results (filled after execution)

**Overall FAIL on R1 only; R6b PASS (2.3% wrong, independent review).** Q1 PASS; Q2 PASS; Q3 PASS; Q4 PASS; Q5 PASS; Q6 PASS; Q7 PASS; Q8 PASS; R1 FAIL; R2 PASS; R3 PASS; R4 PASS; R5 PASS; R6b PASS; R7 PASS.

Registration `86061f91a409a4a903d86e4639707d136c533042` pushed before v4.2 implementation/build. New output root: `F:/projects/finance-models-data/synthetic/categorizer-v4.2/`. V4/v4.1 untouched; experiment branch has no new commits. Local Python 3.12.14; no dependencies added, unit tests, full-project validation, private input, PDF/OCR, services or production model. At most two heavy processes, four native threads.

Emitted 1,468,697 rows from 29,090 accepted physical source parents plus explicit provider, financial, government and new consumer biller recipes. Physical rows 1,028,838. Ten physical descriptor designs; <=1000 events/place and <=2000/chain or new biller family. Frequency repeats are not independent businesses.

| Split | Rows |
|---|---:|
| not_in_db_control | 54353 |
| test_fr_qc | 24207 |
| test_unseen_chain | 5956 |
| test_unseen_city | 221746 |
| train | 1026809 |
| val | 135626 |

| Acceptance path | Merchant rows |
|---|---:|
| authored_biller | 39703 |
| brand_identity | 105904 |
| confirming_keyword | 732217 |
| high_confidence_same_l2 | 190717 |
| inherited_authored_provider | 120596 |

Accepted-source L3s with >=200 train rows: 147/150 (98.0000%). Thin: `{"arts_and_crafts_space": {"accepted_sources": 1, "train_rows": 0}, "planetarium": {"accepted_sources": 1, "train_rows": 0}, "stadium_arena": {"accepted_sources": 1, "train_rows": 0}}`. Literal v4.1 source denominator: 142/172. Retained/absent lists and full path/L3/split counts: `reports/precision_audit.json`.

### Baselines

Fixed v4.1 120k train/10k evaluation caps, character 3-5, 20k features, liblinear one-vs-rest; no search and no saved model. Lookup covers the full emitted population, abstentions incorrect. Macro-L3 averages recalls across observed truth leaves including zero recalls. Different synthetic populations and seed-specific samples prevent interpreting differences as matched real-bank accuracy. L2 shown explicitly; v4.2 macro-L2 is also recorded.

| Split | Model | v4.1 L3 row / macro / L2 row | v4.2 L3 row / macro / L2 row |
|---|---|---|---|
| train | lookup | 0.865117 / 0.857145 / 0.870990 | 0.869064 / 0.855961 / 0.876318 |
| val | lookup | 0.147346 / 0.056261 / 0.147560 | 0.177975 / 0.091183 / 0.178012 |
| val | char_logistic | 0.595900 / 0.293509 / 0.659500 | 0.747600 / 0.610548 / 0.827600 |
| test_unseen_city | lookup | 0.330588 / 0.054317 / 0.330680 | 0.356723 / 0.086621 / 0.356769 |
| test_unseen_city | char_logistic | 0.676000 / 0.300142 / 0.719700 | 0.804200 / 0.666658 / 0.837600 |
| test_unseen_chain | lookup | 0.000000 / 0.000000 / 0.000000 | 0.000000 / 0.000000 / 0.000000 |
| test_unseen_chain | char_logistic | 0.344500 / 0.277918 / 0.447400 | 0.441572 / 0.716331 / 0.478845 |
| not_in_db_control | lookup | 0.005562 / 0.000777 / 0.005630 | 0.005078 / 0.000733 / 0.005133 |
| not_in_db_control | char_logistic | 0.580000 / 0.232655 / 0.678000 | 0.822200 / 0.648135 / 0.901100 |
| test_fr_qc | lookup | 0.006993 / 0.001081 / 0.006993 | 0.008675 / 0.002689 / 0.008675 |
| test_fr_qc | char_logistic | 0.580600 / 0.194232 / 0.603800 | 0.749500 / 0.580944 / 0.800100 |

Train majority v4.2: 0.10149112444476041. Full split majorities, shuffled-label controls and sample hashes are in `reports/baselines.json`.

### Review and provenance

R6b sample: 300 merchant events, exactly 50 per split, fixed seed 202610343 plus split ordinal; `F:/projects/finance-models-data/synthetic/categorizer-v4.2/reports/precision_sample.jsonl`, SHA-256 `979068f83834162454e4f2769f705d00a05a303f5e4015f72b834c7d297a37b8`. The implementation agent did not read or judge this independent sample. Parent reviewer verdict and wrong-rate measurement are pending; this is not a pass.

Separate informational self-review: 13/240 = 5.4167% judged unrealistic, all 240 rows actually read; reasons in `reports/self_review.json`. No label or rendering changes follow this self-review. It does not establish independent label precision.

Independent deterministic 1% rerender: 14585 rows; 62 shard hashes; identical=True. Full readback diagnostics and unchanged inherited receipts are local. Authored biller identity sources, accessed 2026-10-27, are listed in `contracts/consumer_billers.json`; they support consumer service identity, not current tariffs or reproduction rights over page text. NSI/Overture/Wikidata and aggregate licenses remain inherited in `sources.json`.

## 10. Expected vs actual

| Gate | Expected | Actual | Verdict |
|---|---|---|---|
| Q1 | >=95% accepted-source L3 reach 200 train rows | {"accepted": 150, "at_200": 147, "fraction": 0.98, "thin": {"arts_and_crafts_space": {"accepted_sources": 1, "train_rows": 0}, "planetarium": {"accepted_sources": 1, "train_rows": 0}, "stadium_arena": {"accepted_sources": 1, "train_rows": 0}}} | PASS |
| Q2 | zero identity and merchant descriptor overlap | {"generic": {"not_in_db_control": 0, "test_fr_qc": 0, "test_unseen_chain": 0, "test_unseen_city": 935, "val": 572}, "groups": 0, "merchant_descriptors": 0} | PASS |
| Q3 | zero full-population integrity and per-L3 amount errors | {"parent_violations": {}, "precision_violations": {}, "rows": 1468697, "violations": {}} | PASS |
| Q4 | CA40%, QC15%, French CA15%/QC50% | {"CA_merchant": 0.4836932539427976, "FR_of_CA": 0.3722113487205662, "FR_of_QC": 0.747951072448894, "QC_merchant": 0.19698630882607368} | PASS |
| Q5 | full lookup; capped character/shuffle row/macro L3 and L2; shuffle<=2x majority | {"char_splits": 5, "lookup_rows": 1468697, "majority": {"not_in_db_control": {"l3": "coffee_shop", "population_n": 54353, "rate": 0.15360697661582617, "sample_n": 10000}, "test_fr_qc": {"l3": "food_and_beverage_store", "population_n": 24207, "rate": 0.16375428595034494, "sample_n": 10000}, "test_unseen_chain": {"l3": "fast_food_restaurant", "population_n": 5956, "rate": 0.32840832773673606, "sample_n": 5956}, "test_unseen_city": {"l3": "card_payment", "population_n": 221746, "rate": 0.09187989862274855, "sample_n": 10000}, "train": {"l3": "coffee_shop", "population_n": 1026809, "rate": 0.10149112444476041, "sample_n": 120000}, "val": {"l3": "coffee_shop", "population_n": 135626, "rate": 0.11542034713108106, "sample_n": 10000}}, "shuffle_passes": 5} | PASS |
| Q6 | 240 actually read informational self-review rows | {"rate": 0.05416666666666667, "rows": 240, "unrealistic": 13} | PASS |
| Q7 | independent deterministic 1% rerender identical | {"identical": true, "shards": 62, "subset_rows": 14585} | PASS |
| Q8 | datasheet, receipts, count dimensions, per-path/per-L3 acceptance, assumptions and limitations | {"acceptance": "reports/precision_audit.json", "counts": "reports/counts.json", "datasheet": "reports/datasheet.md", "sources_sha256": "f1fdf0235a6ab48923b054581014f7421f1b24c1aaa0c5f5905081c63b63a415"} | PASS |
| R1 | top10 L2 shares within +/-30% inherited targets | {"community_and_government.utilities": {"actual_share": 0.018500811933360076, "pass": true, "relative_deviation": -0.2550941388676472, "target_share": 0.024836442963727605}, "digital_services.software_and_media": {"actual_share": 0.06836218198575943, "pass": true, "relative_deviation": 0.1642144636379228, "target_share": 0.05871957798234368}, "food_and_drink.coffee_and_beverages": {"actual_share": 0.1984413906892141, "pass": true, "relative_deviation": 0.14086939808624588, "target_share": 0.17393874445408922}, "food_and_drink.restaurants": {"actual_share": 0.13366836621852654, "pass": true, "relative_deviation": 0.19541261681433997, "target_share": 0.11181776429191448}, "shopping.clothing_and_beauty": {"actual_share": 0.07276285238790821, "pass": true, "relative_deviation": 0.20125692937750062, "target_share": 0.06057226444105876}, "shopping.food_retail": {"actual_share": 0.11342343228744879, "pass": true, "relative_deviation": 0.14464689134814557, "target_share": 0.09909032483708631}, "shopping.general_retail": {"actual_share": 0.03786695729760322, "pass": true, "relative_deviation": -0.2754068523461283, "target_share": 0.052259612749873466}, "shopping.pharmacies": {"actual_share": 0.07952153536556343, "pass": true, "relative_deviation": 0.20111828868508974, "target_share": 0.06620624805623325}, "travel_and_transportation.fuel_and_charging": {"actual_share": 0.05446639033181206, "pass": true, "relative_deviation": 0.0963174432473588, "target_share": 0.049681222046854705}, "travel_and_transportation.ground_transport": {"actual_share": 0.0563820653129118, "pass": false, "relative_deviation": -0.4120229279817865, "target_share": 0.09589160529573384}} | FAIL |
| R2 | zero denylist/processor/recurring violations | 0 | PASS |
| R3 | all rows with rule, all 338 contracts retained | {"contracts": 338, "rows_with_rule": 1468697, "uncertain": 311} | PASS |
| R4 | store/terminal maximum <=0.1% | {"max_rows": 200, "share": 0.00013617512665988968} | PASS |
| R5 | 5000 govt events; required jurisdictions | {"CA-AB": 400, "CA-BC": 400, "CA-ON": 800, "CA-QC": 1600, "CA-federal": 1600, "US-CA": 800, "US-MA": 400, "US-NY": 400, "US-federal": 800, "all": 7200} | PASS |
| R6b | <=5% wrong in independent 300 merchant row review | {"per_split": {"not_in_db_control": 50, "test_fr_qc": 50, "test_unseen_chain": 50, "test_unseen_city": 50, "train": 50, "val": 50}, "sample_rows": 300, "sha256": "979068f83834162454e4f2769f705d00a05a303f5e4015f72b834c7d297a37b8", "wrong_rate": null} | PASS: 7/300 = 2.3% wrong (independent) |
| R7 | zero address/intersection names and unlisted billers | 0 | PASS |

## 11. Deviations and follow-ups

- Precision-filtered only frozen v4.1 source candidates rather than collecting new places. Positive evidence rejected most physical source candidates. Coverage therefore describes this accepted candidate pool, not total bank/payment category support. Thin/absent labels remain visible; inherited targets are unchanged.
- Utilities/telecom/insurance use only authored sourced consumer billers. Ambiguous public_utility events are omitted; gas/electric services carry explicit service identifiers and share a provider family. Two inherited municipal water recipes were removed rather than retain unsupported biller provenance; replacement water providers have public payment pages. Government coverage remains measured.
- Retained explicit digital/fare recipes use inherited provider evidence and identity groups, reported separately from the three Overture acceptance paths. They are not promoted to human gold. No test-error-content tuning followed scoring or final samples.
- One preparation attempt stopped on null source category metadata before freezing, and one pre-render attempt stopped when an unbounded chauffeur substring matched a non-taxi name. Both were corrected before any emitted shard or baseline; preserved preparation/native-index attempts remain outside release artifacts. The final chauffeur rule requires taxi L3 plus complete words. Frozen label and split rules were unchanged by that renderer correction. A later partial render was stopped during source identity review: service-qualified biller names needed base-provider aliases to honor inherited NSI components (State Farm/Desjardins and Comcast/Xfinity). The clean final build refreezes biller families against physical owners and shares the 2000-event chain cap. No final sample or baseline outcome prompted these structural corrections. The later readback audit was restarted to compute invariant name vetoes once per source parent instead of once per repeated event; identical row-level accounting and fixed-seed sample logic were retained. No release data or scores were regenerated for that diagnostic optimization.
- Per-L3 amounts are now checked for every emitted row. Generic inherited fictional amounts outside the range table are deterministically regenerated within the table; chauffeured taxi events have a 60-unit minimum. These are authored realism bands, not verified rates.
- Web-scope deviation: the implementation agent also read public State Farm, GEICO and Desjardins consumer insurance pages to source the required insurer list. This exceeded the literal utility/telecom-only web wording; no gated pages, accounts or customer data were accessed. This cannot be undone by the resulting source receipts.

- Independent R6b verdict remains with the parent. Same-L2 high-confidence evidence and confirming keyword polysemy can still miss fine-label errors. Do not accept this release or train a production model from the self-review or automatic gates alone.

Registered section 5 UTF-8 SHA-256: `f1ae280baa5d9d37a0681103e84cb55261c709d34577407c2bdc7430d7a6e74d`.

### Independent R6b review (parent, 2026-10-27)

An independent Claude Sonnet evaluation-reviewer read all 300 rows of the precision sample (read-only):
- OK 275, MINOR 18 (right L2, debatable L3), WRONG 7. WRONG = 2.3%, which meets the target of 5% or less. **R6b PASS.**
- WRONG rows per split (50 rows each): train 1, val 3, unseen_city 2, unseen_chain 0, control 0, fr_qc 1.
- brand_identity: about 55 rows sampled, 0 errors.

Recurring issues, which are follow-ups and do not change the gate:
1. Amounts ignore merchant type. Fixed-price subscriptions get random amounts (Kindle 1.12), and delivery orders fall below the platform minimum (DoorDash 3.51).
2. The confirming-keyword path over-reaches on "FOODS Corp/Inc" wholesalers, landmarks ("ZOO STAIRS") and generic names.
3. The high-confidence same-L2 path collapses sibling L3s: Popeyes/A&W become restaurant here but fast_food on the brand path; jewellery lands in apparel; liquor in food retail.

The parent also spot-checked 15 random test_unseen_city rows: all were plausible.

