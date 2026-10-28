# Categorizer dataset v4.4

- Status: pre-registered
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

Pending.

## 10. Expected vs actual

Pending.

## 11. Deviations and follow-ups

Pending.