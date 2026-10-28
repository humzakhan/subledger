# Categorizer dataset v4.6

- Status: pre-registered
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

Pending build.

## 10. Expected vs actual

Pending measurements.

## 11. Deviations and follow-ups

Independent precision review belongs to the parent after implementation handoff.