# Categorizer v4.2 handoff

**Not accepted: independent R6b precision review pending.**

Output: F:/projects/finance-models-data/synthetic/categorizer-v4.2/. Total rows 1,468,697; accepted-source L3s at 200 train rows 147/150.

Q1 PASS; Q2 PASS; Q3 PASS; Q4 PASS; Q5 PASS; Q6 PASS; Q7 PASS; Q8 PASS; R1 FAIL; R2 PASS; R3 PASS; R4 PASS; R5 PASS; R6b pending independent review; R7 PASS.

Registration: 86061f91a409a4a903d86e4639707d136c533042
Results: 8ced0e18d87a0892f9b9bcad10eca30e5817f936

Plan sections 9-11 and append-only notebook entries pushed through a temporary origin/main worktree, then removed. Section 5 identical. Only authorized documentation committed; original experiment branch/head unchanged. All catv42 scripts and this note remain uncommitted.

Precision sample: F:/projects/finance-models-data/synthetic/categorizer-v4.2/reports/precision_sample.jsonl. Exactly 300 merchant rows, 50 per split; seed 202610343 plus split ordinal. Implementation agent did not read or judge this sample. Parent must independently judge it against <=5% wrong. Informational self-review is separate and cannot satisfy this gate.

Read reports/quality.md for all measured gates and v4.1/v4.2 lookup/character comparisons (row L3, macro L3, row L2). Full metrics, train/evaluation majority rates, shuffled-label controls and sample hashes are in baselines.json and lookup.json. Full accepted-path/L3/split counts, retained/thin/absent leaves and per-L3 emitted amount limits are in precision_audit.json.

Reuse: final v4.1 frozen source candidates and contracts, unchanged weights/processors/bookkeeping/identifier/split/provider lineage. New seed 202610276; assignment seed 202610274. New sourced consumer billers; no arbitrary Overture biller places. All emitted amounts checked; taxi/chauffeur minima corrected. No final-test-content-informed retuning follows scoring or self-review.

Bounded native WSL Python 3.12.14 builds, dataset diagnostics and same capped character/shuffle baselines ran on the authorized PC, <=2 heavy processes with four native threads. No new unit tests, full-project validation, dependency changes, private data, PDF/OCR, services or production model. Public biller pages were read; this included State Farm/GEICO/Desjardins consumer insurance pages, exceeding the literal utility/telecom-only web wording. No gated sources/accounts/customer data; no uploads except authorized Git pushes. Places DB was not mutated or rescanned.

Preparation attempt1 (null category metadata) and pre-render index attempt1 (chauffeur substring bug) stopped before emitted shards. Preserved outside release payloads. Frozen labels and splits were not changed by renderer correction. A partial source-identity attempt was also stopped before final sampling/baselines; biller base aliases and shared chain budgets were then refrozen for the clean final build. Preserved at categorizer-v4.2-before-biller-identity-fix outside the final root. catv42_author.py is a one-time adapter; final generated source files also contain reviewed reporting additions. Run final sources directly; do not rerun author over them.

Limitations: repeated rows are not independent merchants; same-L2 high-confidence categories and keyword polysemy can still give wrong fine labels. Accepted-source coverage is limited to v4.1 selected candidates. Inherited source licenses/attribution are retained; these are weak synthetic labels, not real-statement or human-reviewed gold. Failed gates stay failed. Independent precision review is still required.
