# Categorizer dataset v4.1

- Status: registered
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
