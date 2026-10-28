# Categorizer v4.7 incremental patch

## 1. Scope
Deterministic filter/relabel pass over frozen v4.6. No new identities, descriptors or split assignments. Name/city ambiguities are dropped conservatively. Only affected amounts are redrawn.

## 2. Baseline
v4.6: 11/300 WRONG (3.7%), 28/300 MINOR (9.3%). v4.5: 1.3% WRONG, 9.3% MINOR. Automated gates do not establish independent precision.

## 3. Inputs
Local v4.6 shards and contracts; read-only places_v1.sqlite. No private files, uploads or hosted inference.

## 4. Rules
Population-wide frequency-backed distinctive names, compound/category and tagline rejection; sourced administrative-name exclusions and explicit user postal aliases; canonical coffee_shop and automotive_service leaves; source/chain contradictions; bounded per-leaf amount redraw; cue-only local Qwen consumer audit; identity repetition and French-QC leaf caps.

## 5. Targets (frozen before pilot)
- Independent review: WRONG <=2%, MINOR <=3%; implementation never self-grades.
- Zero split moves, new row IDs, or unrelated field changes; deterministic patch receipts.
- Zero surviving name/city/leaf/amount/B2B rule violations.
- At most 5 rows per merchant identity per split; French-QC L3 share <= train share +2 percentage points (or unavoidable one-row granularity).
- Re-run inherited v4.6 gates honestly; report changed-population failures, never silently waive them.
- Pilot val first, 100-row ungraded sample and gates, then remaining splits; final new-seed 300-row sample, 50/split.

## 6. Execution
Local Windows/WSL execution authorized. Sequential CPU work, one local llama.cpp server with four native threads maximum; no more than two heavy processes. Preserve v4.6 and existing experiment edits.

## 7. Evidence
Record input/output hashes, per-defect actions, counts, contradictions, audit decisions and baseline measurements. Holdouts are review-informed development diagnostics.

## 8. Publication
Only this plan/results file is committed and pushed to main via temporary worktree. catv47 code and notes remain uncommitted on experiment/statement-trial.
