# CHECKPOINT (Round 2 failed at E10; model work stopped)
- Fresh export completed; E11=0 and E12=0 including brand/cue reservations. Original 3pp format and 20-row/tier agent text review passed. Full readback, source exports and protected code hashes passed.
- Frozen headline/control training and cross-evaluation completed; no convergence warnings. E2=1, E3=1, E4=.946039, E8=.984817 precision/1 coverage, E9=.442052. E6=0 and E7=.985587 miss report-only expectations.
- E10 falsifier87/144=.604167. Assigned81/82; unassigned lexicon6/62; outside lexicon72/156; cued49/100. All30 saved E10 errors reviewed. 56/57 E10 errors lack training exposure. No tuning/further inference after falsifier; lexicon unchanged.
- Control deletion was policy-blocked; complete control root archived under reports/shuffle_control_archive. Data and headline model retained at v3.1-catpatch1.
- Manifest SHA9096c935c56095f6b1c05df660002a2b9e47cc14016b70e33ec80cf50f029c42; headline SHA7e9ae64ceaa476414899f94b645acab8bc2418520840d5fe75372a4538a0f405.
- Main plan/index pushed and remote SHA verified: af5418ec20c167feb0cba049597120fddb64fabe. Section5 unchanged; experiment branch remains uncommitted/unpushed.
# Round 1 checkpoint (retained)
- FINAL RESULT: failed E12; stopped under the single hard-gate-fix rule. No model trained or probe opened.
- Attempt 1 completed: E11=0 differences, E12=0 overlaps, format failed; 20 rows/tier source-reviewed. Evidence archived as reports/*attempt1*.
- Sole corrective round was interrupted once before a completed gate to restore public household location overrides; restarted correction stopped on identity-map failure.
- E12: held-out opaque transportation IRVING collides with ordinary training fuel brand IRVING: 1 name + 1 stem incidence, one held-out merchant. Stem filtering omitted canonical brand reservation. No further fix made.
- E1-E10 not run; corrective E11/descriptor/format/eyeball checks incomplete. No shuffle-control root created by this run.
- WORK skipped; default target mix; no private statements or holdout opened. Lexicon unchanged (397 brands, 210 assigned in train).
- No consumable dataset. Mixed/partial task files quarantined under reports/failed_corrective_export/categorizer/; original v3.1-full and protected code unchanged.
- Manifest SHA-256: f738050c342fb6f4d9a459d9224b92e6ccddfeb8087796f1f892b68d902c73bb. Model hash: absent.
- Published ONLY plan sections 9-11/status and README status to main: f6f40f1aa21daed6c9e8075d61c67d4ab693123b. Remote SHA verified; temporary worktree removed. Section 5 unchanged. Experiment branch never committed/pushed.


# ROUND 2 CHECKPOINT
- D-R2 explicitly authorized by parent/user; local Humza-Desktop CPU execution authorized.
- Round 1 entire root archived as v3.1-catpatch1-round1-archive; fresh root uses immutable inventory/calibration only.
- Both stem pools now reserve all brand names, spellings and component tokens (conservative); E12 asserts fictional brand conflicts and cue equalities before rendering.
- Lexicon remains frozen; probe unopened. Rebuilding step 4 onward.
- ROUND 2: identity preflight passed all five E12 counters at zero. Short-stem reservation required shortest-first fallback to remaining reviewed public-pool stems. Model/probe untouched. Main had no D-R2 text despite handoff claim, so explicit user authorization is recorded in its Round 2 subsection.
- ROUND 2 runtime uses the existing /home/humza/tickmark-train/.venv Python 3.12.14 environment. Repository .venv lacks PyYAML; its initial invocation failed before output generation. No dependencies or protected files changed.
- ROUND 2 CHECKPOINT: completed fresh export. E11=0; E12 all five counters=0. Original 3pp format gate passes (largest delta +0.057471pp OOD store rate); D-R2 format relaxation unused. Agent text-reviewed all 60 saved sample rows (20/tier); no gibberish or label contradiction. Full independent written-file readback underway, then frozen headline training.
- ROUND 2 CHECKPOINT: independent readback passed all 1,798,619 rows; nonmerchant bytes and immutable fields preserved; source exports and six protected code hashes unchanged. All hard gates (including original 3pp format) passed. Frozen smoke_train_cat.py headline run active; probe remains unopened.
- ROUND 2 CHECKPOINT: headline completed, model SHA 7e9ae64ceaa476414899f94b645acab8bc2418520840d5fe75372a4538a0f405. E1=.99712267, E2=1, E3=1, E4=.94603875; no headline falsifier. E5=.18659099, E6=0 (report-only miss), E7=.98558690 (above preregistered range), E8 precision=.98481660/coverage=1. Validation threshold=.147760822 at full coverage. Proceeding to frozen descriptor-shuffle control; probe unopened.
- ROUND 2 CHECKPOINT: E9 merchant control accuracy=.44205160 (headline .98241454); no headline/control falsifier. Full cross-evaluation complete. Proceeding to exactly one independent probe evaluation with frozen lexicon; no tuning.
- ROUND 2 STOP: E10 falsifier87/144=.60416667; assigned81/82, unassigned lexicon6/62, absent lexicon72/156, cued49/100. All30 saved E10 errors reviewed; no tuning/further inference. Recursive control deletion was policy-blocked; root archived to reports/shuffle_control_archive instead. Finalizing failed plan/index only.
