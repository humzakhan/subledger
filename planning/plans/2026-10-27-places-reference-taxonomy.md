# Places reference database and taxonomy v2

- Status: ready
- Written: 2026-10-27 by Codex implementation sub-agent
- Executor: Codex on Humza-Desktop
- Related: [model strategy](../../docs/models.md); categorizer-patch-1/2/3 and LLM-fallback plans in this directory

## 1. Problem

The existing public brand lookup covers about 38% of probe brands; character and
embedding models cannot reliably infer unseen merchant identity. The current
coarse categorizer categories also mix personal budgeting and business tax use.

## 2. First principles

Public place identity, locality and category provide external knowledge. A
descriptor may omit locality, truncate a name or identify several branches;
uncertainty must cause abstention. Rendered public descriptors measure controlled
robustness, not real statement accuracy. Fine leaves permit parent-level backoff.

## 3. Decisions

User Decision 2026-10-27: download open place data and normalize it locally for
both runtime lookup and categorizer data generation; support maximum categories
through one fine hierarchical taxonomy and multiple views. Use latest official
FSQ OS Places and Overture places, CA/US only, record-level licenses, provenance,
closed filtering and name/location/category deduplication. Stop any gated source.
Use SQLite FTS5, bounded fuzzy candidates and a separately identified chain layer.
Budget and CRA T2125/T776 views are contracts, never inferred deductibility.
Reject world downloads, bypassing login/terms, private data and test tuning.

## 4. Scope and constraints

This is authorized local WSL Python/DuckDB work on Humza-Desktop; the OVH execution
restriction does not apply. At most two heavy processes. Public reference output:
`F:/projects/finance-models-data/reference/places/`; code stays uncommitted in
`experiments/statement-trial/`. Never access `private/**` or Documents/Statements.
No unit tests or project-wide validation. Two explicitly authorized commits to
main through a temporary worktree; preserve existing experiment edits.

## 5. Expected outcomes (pre-registered, do not edit after start)

- T1: sources.json records each source's URL, release/version, SHA-256 of the fetched files, license, row counts before and after filtering, and attribution/NOTICE text.
- T2: the place DB contains CA+US open places only, with closed places removed and dedup applied. Report the counts for each.
- T3: taxonomy mapping covers ≥95% of retained places at L3, with the rest marked "unmapped" plus counts. Every L3 maps to L2 and L1. The budget view and bookkeeping view are complete for every L3; "needs_context" is allowed only where the tax treatment truly depends on the client.
- T4: descriptor→place lookup on held-out rendered descriptors: top-1 correct place ≥.80; precision ≥.95 when abstention is allowed, at coverage ≥.70; L1 category accuracy on matched rows ≥.97.
- T5: not-in-DB control. Remove 10% of places (held-out cities and businesses) from the index; ≥.90 of their descriptors must abstain or match only a same-L3 place. Report the false-match rate.
- T6: query latency p95 ≤20 ms on this PC. Report the DB size on disk.

## 6. Procedure

1. Commit and push this registration and the models decision before sourcing.
2. Inventory dependencies; snapshot official access/license/category/MCC/CRA
   documentation. Resolve latest releases; stop gated sources without substitutes.
3. DuckDB remote predicate filtering on bbox and country, preserving source fields
   and per-record licensing. Hash local filtered downloads and record remote URLs,
   filters and counts honestly (global counts may be unavailable without scanning).
4. Author 12–18 L1, 50–80 L2 and 200–350 L3 nodes, source mappings, applicable
   MCCs, budget and contextual bookkeeping views, nonmerchant leaves and v3.1
   split/merge crosswalk. Unknown source categories stay unmapped.
5. Build SQLite plus provenance, disagreement and chain tables. Deduplicate exact
   normalized names within 100 m and compatible categories; retain disagreements.
6. Freeze deterministic city and normalized-business group split assignments
   before rendering. Calibration and test groups are disjoint in both city and
   business. Reference entries stay searchable for T4; T5 removes a deterministic
   10% by city/business groups, reporting actual fraction and any group overshoot.
   Sample up to 2,000 places per VAL/TEST/control and render six deterministic
   variants: prefix, store number, 22/25-character truncation, city/region, accents.
7. Choose threshold and margin on VAL only for precision >=.95 and maximal
   coverage. One VAL-only fix round at most; freeze code/threshold/sample hashes
   before a single final test/control evaluation. Report top-1, precision,
   coverage, L1 accuracy, control false matches and query latency including parsing.
8. Fill sections 9–11, notes, index and models status; review concrete diffs and
   publish results and taxonomy in the second main commit.

## 7. Acceptance gates

T1–T6 are hard targets; any miss or unmeasured gate is FAIL. Source gating is a
reported deviation, not authorization to bypass access. No post-test fixes, no
moving targets. Ambiguous chain identity is never a correct exact-place hit.

## 8. Deliverables

This plan and README index; models decision/status; `docs/taxonomy/taxonomy_v2.yaml`
and `.md` on main. Local sources.json, immutable raw slices, places_v1.sqlite,
source/category mappings, splits, rendered descriptors, VAL/final metrics,
hashes, dependency inventory, places_lookup.py and PLACES_NOTES.md. No private data.

---

## 9. Results (filled after execution)

Pending.

## 10. Expected vs actual

Pending.

## 11. Deviations and follow-ups

Pending.
