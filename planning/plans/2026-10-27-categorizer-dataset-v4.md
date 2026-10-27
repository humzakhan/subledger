# Categorizer dataset v4

- Status: ready
- Written: 2026-10-27 by Codex implementation sub-agent
- Executor: Codex on Humza-Desktop
- Related: [places and taxonomy](2026-10-27-places-reference-taxonomy.md), including §12; [catpatch3](2026-10-27-categorizer-patch-3.md); [models](../../docs/models.md)

## 1. Problem

The categorizer needs a large, geographically weighted CA/US source-mapped dataset
under taxonomy v2. Earlier character models did not infer unseen brand identity;
synthetic accuracy is not real-statement accuracy. The Canada reference repair
restored unknown-status businesses without claiming they are confirmed open.

## 2. First principles

Descriptors contain public merchant names and fictional transaction context.
Source category mappings are weak supervision, not reviewed transaction gold.
Budget/bookkeeping views are taxonomy contracts, not deductibility decisions.
Freeze identity, city and household assignments before any descriptor augmentation.

## 3. Decisions

Seed 202610274. Aim for 1.8M rows: approximately 150,000 merchant parents with
10 bounded renderings each plus up to 300,000 unambiguously crosswalked existing
nonmerchant rows. This supplies category diversity without pretending millions
of transformations are independent businesses. Accept 1.5–2.5M actual rows;
report source scarcity rather than invent businesses or ambiguous labels.
Target merchant geography: 50% Canada, 20% Quebec, prioritizing QC/ON/BC/AB.
Balance available L3s with explicit per-place cap 10 and per-chain cap 2,000 rows.
QC render language target 70% FR; other Canada 10% FR. French describes generated
bank wrappers, not a verified language attribute of the public business name.
Reuse places_eval.rendered and existing normalization/PlacesLookup candidate logic.
Assign cities, business/chain identities and normalized business names independently
to compatible split partitions; exclude incompatible intersections. Canonicalize
province aliases. Missing-city records are excluded, not invented locations.
Train/val/test partitions: train, val, test_unseen_city, test_unseen_chain,
not_in_db_control, test_fr_qc. Every evaluation partition also has unseen cities
and businesses; unseen-chain specifically requires a sourced chain identity.
Train-visible SQLite includes selected train places/chains only, with evaluation
sources absent before candidate limits. Control sources are never searchable.
No public source acquisition, production training, PDF/OCR or private data.

## 4. Scope and constraints

Authorized local WSL venv on Humza-Desktop; OVH restriction does not apply.
At most two heavy processes; native threads bounded. Never open private roots or
Documents/Statements. Preserve existing checkout changes. Code/notes remain
uncommitted in experiments/statement-trial. Publish only plan/index and required
notebook entries via temporary worktree, rebasing concurrent main changes.
Amounts/date/client context are fictional; missing v3.1 exact amounts are generated
within their recorded amount bucket and explicitly marked as generated.

## 5. Expected outcomes (pre-registered, do not edit after start)

- Q1: ≥95% of L3s that have source places have ≥200 train rows. List missing/thin L3s and reasons.
- Q2: zero leakage: no place_id, chain_id or held-out city crosses train↔val/test. Exact normalized-descriptor overlap between train and test merchant rows = 0. Generic nonmerchant overlap is reported separately.
- Q3: 0 mojibake patterns; 100% valid Decimal amount strings; 100% rows with label_source; every l3 exists in taxonomy_v2 with consistent l2/l1/view fields; 0 private/real-v1/holdout references in the dataset export-guard scan.
- Q4: French rows ≥50% of QC merchant rows and ≥15% of all CA merchant rows. CA ≥40% and QC ≥15% of merchant rows.
- Q5: report lookup-pipeline accuracy per split/slice and char TF-IDF + logistic regression trained on train only, evaluated on val/test at L1/L2/L3. Shuffled-label L3 control accuracy ≤2× majority-class rate.
- Q6: reports/review_sample.md contains 30 fixed-seed random rows per split, including descriptor, l3, budget, bookkeeping, render_ops.
- Q7: same-seed build rerender on a deterministic 1% subset reproduces identical shard SHA-256s.
- Q8: reports/datasheet.md records sources, licenses/attribution (Overture CDLA/Apache/CC0, NSI BSD-3, Wikidata CC0), counts per split/L1/L3/region/language/client_type, known limitations, intended use.

## 6. Procedure

1. Commit/push registration before generation. Inventory current source schema,
   source and taxonomy hashes, packages and nonmerchant crosswalk evidence.
2. Sample a bounded L3/geographic reservoir; map chains only with unambiguous
   source evidence. Exclude ambiguous crosswalk rows with counts. Freeze parent
   and household manifest, rule/seed and SHA-256 before rendering.
3. Render generic processors/store/truncation/locality/accent/case/EN/FR profiles.
   Generate Decimal amounts from a recorded per-L3 range table and fictional dates.
   Record source lineage, mapping confidence, groups and every transform.
4. Build train-only lookup index; compute lookup_resolvable for every distinct
   descriptor through PlacesLookup (cache repeated queries). Write bounded shards.
5. Run integrity and VAL diagnostics. Use at most ONE fix round based only on
   VAL/integrity; record omissions/collisions. Then freeze hashes before final
   baseline scoring. Never tune on final test labels or error rows.
6. Train report-only character TF-IDF/logistic and shuffled-label sanity controls.
   Use bounded deterministic train/evaluation samples if full fitting exceeds
   resources; preregister caps of 120k train and 10k evaluation rows per split,
   reporting sample hashes, population and uncertainty. Lookup statistics cover
   the complete emitted population. Fixed settings, no model search.
7. Rerun deterministic 1% subset construction; compare shard bytes/hashes. Write
   quality JSON/Markdown, review sample, datasheet, file hashes and disk counts.
8. Fill §§9–11 and index; append notebook entries if present on latest main;
   commit/push results only, stop after dataset and report.

## 7. Acceptance gates

Q1–Q8 retain their stated targets. A missing/unmeasured target fails. Any final
failure is reported without target changes or further fixes. No new unit tests or
full-project validation. Only the requested dataset diagnostics and sanity fits.

## 8. Deliverables

F:/projects/finance-models-data/synthetic/categorizer-v4/: sharded JSONL, frozen
split manifest and hash, train-visible lookup index, range/crosswalk contracts,
source/version/hash receipts, reports/quality.json and .md, review_sample.md,
datasheet.md and checksums. Uncommitted catv4 helpers and CATV4_NOTES.md.
Registration and results commits carry the requested co-author trailer.

---

## 9. Results (filled after execution)

Pending.

## 10. Expected vs actual

Pending.

## 11. Deviations and follow-ups

Pending.
