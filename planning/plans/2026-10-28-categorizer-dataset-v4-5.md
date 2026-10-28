# Categorizer dataset v4.5

- Status: pre-registered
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

Pending execution.

## 10. Expected vs actual

Pending execution; missing measurement FAIL.

## 11. Deviations and follow-ups

Independent R6b review belongs to the parent.
