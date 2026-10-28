# Categorizer dataset v4.3

- Status: registered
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

Pending.

## 10. Expected vs actual

Pending.

## 11. Deviations and follow-ups

Pending.
