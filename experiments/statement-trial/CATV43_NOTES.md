# Categorizer v4.3 handoff

**Not accepted: independent R6b precision review pending (<=3% wrong required).**

Output: F:/projects/finance-models-data/synthetic/categorizer-v4.3/. Seed 202610277; assignment lineage 202610274. V4.2 untouched.

Q1 PASS; Q2 PASS; Q3 PASS; Q4 PASS; Q5 PASS; Q6 PASS; Q7 PASS; Q8 PASS; R1 PASS; R10 PASS; R2 PASS; R3 PASS; R4 PASS; R5 PASS; R6b pending independent review; R7 PASS; R8 PASS; R9 PASS.

Rows per split: `{"not_in_db_control": 50165, "test_fr_qc": 21565, "test_unseen_chain": 8366, "test_unseen_city": 233462, "train": 1016945, "val": 134919}`.

Retained at >=200 train rows: 147/150; thin: `{"event_venue": {"accepted_sources": 1, "train_rows": 0}, "family_service": {"accepted_sources": 1, "train_rows": 0}, "shopping": {"accepted_sources": 1, "train_rows": 0}}`. Formerly empty leaves: `{"arts_and_crafts_space": 1007, "planetarium": 1394, "stadium_arena": 1438}`. Full retained/absent lists: reports/precision_audit.json.

Registration: 457b5158f18679b5466f1baee09a5355778a831d
Results: 838a85c4f0858fac50af8576f973d9b95ad6af10

Only the plan/results and append-only notebook entries committed through temporary origin/main worktrees; section 5 preserved. No commit on experiment/statement-trial. All catv43 scripts and this note remain uncommitted.

Independent sample: F:/projects/finance-models-data/synthetic/categorizer-v4.3/reports/precision_sample.jsonl. 300 merchant rows, 50/split; seed 202610344 plus split ordinal; SHA-256 7dcb244b9b571067964e522a4418a31a3177874e7d10968fa92c49e7a3c61603. Implementation agent did not read or judge it. Parent must run independent review.

reports/quality.json and quality.md contain all measured gates. baseline_comparison.csv compares full-population lookup and fixed capped character baselines, row/macro L3 and L2, with v4.2. baselines.json includes majority/shuffle controls, sample hashes and resource measurements. No saved model.

Fixes: sourced CA/US transport; one L3 per connected identity; name/alternate-category specificity; ordered veto/relabel counts; merchant ticket bands and exact sourced subscription points with explicit fictional tax scenarios; token-boundary truncation, full hyphenated tokens, visible locality separator and trademark cleanup. Vehicle dealers dropped. ATM denominations and prior coffee-equipment/guitar-workshop ambiguities also addressed.

The inherited 338-leaf taxonomy has no jewellery/liquor/billiards leaves: specialty_store and gaming_venue are the supported destinations with subtype evidence retained. AWS dropped to retain one Amazon L3; PG&E/Con Edison gas recipes replaced by explicitly electric events within family budgets. Kindle and DigitalOcean use verified USD points, no invented CAD conversion. Delivery floors and transport fares are authored plausibility assumptions, not current mandatory platform policies/tariffs.

First source-only preparation attempt found a Rogers identity conflict and utility dilution; archived outside the release before any shards/baselines. The final attempt drops incompatible Rogers retail sources and compresses repeated physical event allocations by 0.90 with source/coverage floors. Existing direct digital/fare populations above 2000 are inherited exceptions to the new-family cap and receive no additions. Source-only preflight passed before rendering.

A partial render was interrupted by KeyboardInterrupt after 25,000 parents; archived outside the release. The clean restart preserved exact frozen parents/selection. Before restarting, subscription billing geography and new transport provenance markers were clarified; generator code hashes resnapshotted before any completed build, baseline or review sample. See reports/restart.json.

A subsequent source-only coverage check found cloud_hosting would have no train provider after omitting AWS. The partial restart was stopped before completed metrics/samples, and a free Akamai/Linode identity received 2000 sourced Nanode USD 5.00 full-month recipes, within the new-family cap. Existing physical/DigitalOcean ownership was not moved. A console interruption during metadata freezing was recovered from intact archived parents; final parent writes use staging/atomic replacement. Final detached controller reran source preflight and rendering. See cloud_coverage_fix.json and contracts/subscription_providers.json.

The detached Linux controller was also interrupted. The final build ran in a separate hidden Windows wsl.exe process, retaining identical frozen data policies. Its partial predecessor is archived as categorizer-v4.3-shared-console-interruption outside the release. catv43_author.py is a one-time adapter: do not rerun it over final reviewed source files.

Local Python 3.12.14 builds/diagnostics/capped baselines were explicitly authorized on Humza-Desktop. Our heavy jobs ran serially alongside the concurrent sibling, with native thread cap four. No new unit tests, full-project validation, private input, PDF/OCR, containers/services, dependency changes or production training. Places DB not mutated or rescanned. Public transport/provider names and subscription prices read; no gated sources or uploads beyond Git pushes.

A prior Q6 review read all 240 rows and flagged ten plausibility concerns. These prompted universal source-policy fixes before the final rebuild, plus a source-chain parent cap and explicit transport/delivery amount unions after structural readback failures. This deviates from the registered no-content-informed-tuning procedure: section 5 is identical, but all five evaluation slices are content-informed development diagnostics and have lost untouched-final-holdout status. The final Q6 and independent R6b draws are separate; independent R6b was never read or judged. See development_review_receipt.json.

A second 240-row development review flagged seven source-name/instruction-provider concerns, prompting 316 source exclusions. A third draw flagged three concerns: bare taxonomy names, Bitcoin ATM tenants and unsupported warehouse membership. The final ontology-wide generic-name/ATM/warehouse evidence pass excludes another 52 parents (368 across the two source-only passes), preserving retained labels and event counts. Hash-verified provisional row bodies are rescored against a rebuilt train-only index, and the selected subset is independently reconstructed from final frozen parents. See final_name_exclusions.json and frozen_splits.json reuse_rendered_shards. No baseline scores chose these exclusions.

All automatic passes are dataset-only measurements, not independent label precision or real-bank accuracy. Final informational Q6 concerns are in self_review.json and do not satisfy R6b. No changes follow the final draw. Weak-label and source-pool limitations remain; independent acceptance is pending.
