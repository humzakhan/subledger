# v3.2 implementation notes

Registration: main commit `7006f3c`. Plan:
`planning/plans/2026-10-28-llm-dataset-v3-2.md`. Section 5 is immutable.

Execution is explicitly authorized on Humza-Desktop. No new tests, full-project
validation, private-original/holdout reads, training or uploads. Existing aggregate
profile loading is restricted to the pre-existing pipeline and aggregate-only
diagnostics. One heavy worker is used while the categorizer child is active;
OMP/OpenBLAS/MKL/NumExpr threads are one. Original v3.1-full is read-only.

Existing modified layout.py, scan.py and templates/family.html.j2 were preserved.
v32 forks copy the current pipeline, including those existing scan changes, with
explicit versioned adaptations; originals are not overwritten. The final source
identities are recorded by the build and renderer. Experiment code is uncommitted.

## Diagnosis

See plan section 1 and local `synthetic/v3.2-diagnosis/{baseline,world}.json`.
The baseline diagnosis ran only on fictional saved media/evidence. The world
diagnostic used the existing aggregate profile loader without exposing values.
It reproduced h00496's MXN reserve-funding failure on attempt 1. Profile misses:
monthly spend 140/300, rows 71/300, median ticket 120/236 evaluable. Payment ratio
had no evaluable fitted bands; it is not a measured cause of PROFILE-FIT failure.

## Bounded generator probe, first iteration

h00496 passed all household checks on attempt 1, 3931 rows / 346 eligible links.
The four old shortfalls passed on attempt 1: eligible links 29/27/30/25.
Calibrated h00001/h00008/h00003/h00004/h00010/h00007/h00011 passed their household
and PROFILE-FIT checks. h00009's unconstrained lognormal joint basket produced
sub-minimum tickets and was rejected on every bounded attempt. The recipe was
corrected to generate a one-unit minimum ticket plus a lognormal residual budget
before creating transactions, preserving total spend and fitted median jointly.
This is a generator feasibility fix, not clipping labels or changing gate bands.
Re-check is pending. No full-build gate passes are inferred from these probes.

## OCR probe

Train-only paired source sample, all four capture profiles, with the original
truth and new source-resolution/severity/detector settings. Actual GPU OCR;
frozen content-CER and exact amount matching. Outputs are written separately
under `synthetic/v3.2-diagnosis/ocr-probe-1`. The major Tangerine layout's narrative
has been moved into a separate vertical band so neighboring summary rows cannot
merge with it; all printed monetary source/evidence bindings remain explicit.
Results pending. Hard captures are retained; no image is declared illegible from
OCR failure alone.

- 2026-10-28 05:55:30 UTC: pilot world START.

- Household h00013 REJECTED after20 attempts; split=train; gates={'funds_limited_payment': 20}; continuing without substitution.

- Household h00033 REJECTED after20 attempts; split=test; gates={'funds_limited_payment': 20}; continuing without substitution.

## Pre-full-build contract and layout update
Paired 16-capture probe: CER 4954/33273 -> 1013/33461 (14.8889% -> 3.0274%); amount exact 587/692 -> 688/692; dates 225/252 -> 249/252. No thresholds/normalization changed. Tangerine table widened; rates/legend moved to a separate page, all fields preserved. Four parser probes: 126/126 rows and all fields exact. This is a revised synthetic layout, not issuer authenticity.
The first 50-household probe was interrupted after installment amounts under the old statement-window-1 contract were correctly rejected. Added statement-window-2 and a separate verifier adapter for cumulative installment targets; legacy contract rejects installment fields. G2's 34 realism gates unchanged. Scoped rechecks h00013/h00033/h00009 passed on attempt 1 with independent funds predicates included. No failed checkpoints reused; second pilot uses a new checkpoint root.


- 2026-10-28 05:57:24 UTC: pilot world START.

- 2026-10-28 06:00:35 UTC: pilot world PASS; 190.66s.

- 2026-10-28 06:00:35 UTC: pilot split_audit START.

- 2026-10-28 06:00:37 UTC: pilot split_audit PASS; 1.9s.

- 2026-10-28 06:00:37 UTC: pilot realism START.

- 2026-10-28 06:01:54 UTC: pilot realism PASS; 76.58s.

## Pilot result / full source freeze
Second 50-household build: 50/50 accepted; all 34 realism gates PASS, zero warning/fail/not-evaluable; frozen split audit PASS. World stage 190.66s. A fresh full-1000 build is starting from frozen source identities in v3.2-full/reports/source-freeze.json. Pixel/output guard and annotation-only source edits occurred during the pilot, so the full build is fresh rather than reusing pilot checkpoints. One heavy worker; native threads one. Source AST parsing is an authoring check, not runtime validation. The full build's eight gates and parent review remain pending.


- 2026-10-28 06:02:23 UTC: full world START.

FULL ACTIVE: v32_build.py --mode full --workers 1 --stages world,split_audit,realism. Tool session 70683. New root v3.2-full; checkpoints .v3.2-full-checkpoints. No renderer/OCR/task stages yet. Do not change frozen generator sources during this run. Pilot realism details: digit MAD .006239 (was .040270 baseline), round share .060564; max stem .006962 (was .01025); USD location violations 0 (was127); PROFILE-FIT 0/15 violations (baseline191/300). Pilot figures are not full-build results. Registration section5 unchanged.


- Household h00018 REJECTED after20 attempts; split=train; gates={'PROFILE-FIT': 20, 'heldout_descriptor_leak': 1}; continuing without substitution.

## Full candidate r1 stopped / joint parameter correction
The first full candidate was stopped after h00018 failed median-ticket PROFILE-FIT in all 20 attempts (spend/count within band). Diagnosis counts: all six generated monthly baskets already had median below band. Independently drawn univariate count/spend/median targets were jointly infeasible for the right-skewed positive-ticket model; retries of transactions could not fix fixed infeasible parameters. Corrected the seeded parameter sampler to reject incompatible tuples within the original aggregate bands before creating transactions. All 300 calibrated households have feasible bounded parameter draws; no profile values/bounds exposed. Scoped h00018/h00001/h00009/h00496 passed on attempt1 including independent funds/interest/descriptor predicates. The 64 fitted zero-spend/prior-median accounts are excluded from random purchase routing. No realism threshold changed. Old full checkpoints and source-freeze-r1.json retained. Full restart uses a fresh helper-aware checkpoint namespace and updated source freeze. No release acceptance or gate pass inferred from r1.


- 2026-10-28 06:08:33 UTC: full world START.

- Household h00004 REJECTED after20 attempts; split=train; gates={'CHQ-BALANCE-BOUND': 20}; continuing without substitution.

## Empty-account checker correction, documented before next build
R2 full stopped on h00004 CHQ-BALANCE-BOUND: 22 missing replay balances, zero actual out-of-bound account-month balances. Its no-fee/zero-spend selected account has zero ledger rows. Context.balance_audit initialized only accounts present in by_account rows, contradicting REALISM_GATES.md carry-forward semantics. Plan section1 documents the defect before rebuilding. v32_realism_gates initializes every declared account from explicit opening/open-date; an empty account missing either fails, and undeclared ledger accounts fail. No bound, threshold, denominator or exemption changed; original realism_gates.py/YAML untouched. Scoped h00004/h00007/h00018 passed on attempt1 under the corrected audit and independent funds predicates. The concrete checker diff must be reviewed by the parent in results. No independent approval claimed. R2 checkpoint namespace/source-freeze-r2.json retained. Restart R3 tool command unchanged; new hash namespace.


- 2026-10-28 06:13:50 UTC: full world START.

## Emitted matcher coverage guard
A read-only v3.1 task audit found emitted minimum8, beyond the four known availability shortfalls (eligible minimum10). v32 will require both availability and emitted genuine links >=12. The v32 task adapter fills legacy per-case sampling caps to12 only from the same genuine deduplicated eligible choices; eligibility, PairGuard, negatives, hardness, budget and FX guards are unchanged. v32_task_compatibility.json proves all other pilot_tasks AST, including all LLM/categorizer code/constants, identical to v3.1 (authoring evidence only). This is the extra matcher sampling change needed for the stronger emitted-link guarantee; task exports otherwise retain v3.1 contracts and frozen lineage. Task phase command uses v32_tasks_entry.py; run v32_export_audit.py afterward. Generator remains frozen during active R3 session71681.


## Active handoff checkpoint
R3 full world/split/realism tool session71681, currently >280 households accepted with no rejection. At end inspect reports/household_acceptance.json (must1000/1000), split_audit.json and realism.json (must34 pass/0warn). Then use aggregate-safe v32_entry.py for --mode full --workers1 --stages render, then render_verify, then --ocr-device cuda --fax-preprocess median3 --stages ocr (separate phases; inspect each receipt). Heavy cap2 machine-wide; reserve1 for categorizer. Task generation uses v32_tasks_entry.py (not legacy v32_full_build --stages tasks), followed by v32_export_audit.py, v32_tasks_entry.py --export, and a final scoped --stages realism --rerun realism because tasks/matcher becomes an additional gate input. Run v32_report.py and v32_markdown.py only after all artifacts exist; they require emitted-link receipt. Final sample reports/review_sample.md has30 fixed-seed full targets. Source-freeze.json describes generator-start sources; later task/report-only adapters are separately hashed and do not alter the frozen generator. Publish measured plan9--11 plus notebook append-only entries through fresh origin/main worktree, trailer requested, no experiment commits. Parent review of checker empty-account correction and sample remains required. Never read private originals/holdout, never print profile values, no LLM training/uploads. Current section5 hash cfdd7bde0484ce1f5828fba0a12032b5457a0ed6d6e62df91718aab654222155. Registration7006f3c.


- 2026-10-28 07:09:34 UTC: full world PASS; 3343.04s.

- 2026-10-28 07:09:34 UTC: full split_audit START.

- 2026-10-28 07:10:00 UTC: full split_audit PASS; 26.73s.

- 2026-10-28 07:10:00 UTC: full realism START.

## World complete / aggregate gates active
R3 accepted1000/1000 (792/103/101/4), rejected0, substitutions0, attempts1026, PROFILE-FIT soft failures0. Published1615717 ledger rows,6026 accounts,93191 statement truths. World stage3343.04s; split_audit26.73s PASS. Aggregate realism stage active in session71681. All28 generator-source hashes matched the frozen plan before any post-generation CLI update; exact original bytes archived at reports/generator_source_snapshots/<sha>/<name>. After archiving, only worker parser defaults/caps in v32_full_build and v32_pilot_render changed to default1/max2 for operator safety. Every executed phase already explicitly uses --workers1, so no generation behavior or existing artifact changed. Subsequent renderer/task/report sources have their own actual hashes. Next inspect 34-gate summary before media.


Report guards now compare OCR/flag counts against the complete seeded per-profile capture assignment and renderer totals; missing captures/profile measurements fail G1. Dropped counts/fractions are derived, not assumed. Added v32_field_diagnose.py for an optional bounded field-level exactness breakdown on the already-fixed 16-capture train probe, to run after the current heavy phase. It uses printed-reference-grounded field requests, no ledger correction and no private inputs. Added v32_provenance.py to hash final measured inputs/report outputs and enforce the immutable registered section5 hash.


- 2026-10-28 07:35:18 UTC: full realism FAIL; 1518.09s.

## Post-task realism recheck scope refinement
Source review shows only HARD-NEGATIVE-TIGHT gains task-file inputs; the other33 gates read unchanged world/aggregate-profile inputs. Use v32_realism_finalize.py after task export instead of repeating all34 gates. It requires the original34-pass pre-task receipt; matches the exact pre-task plan/build-receipt/checker/YAML/four-profile input identity; verifies every household/root world-gate file hash; and re-executes the unchanged HARD-NEGATIVE-TIGHT function on world+emitted pairs. It preserves33 actual measurements only if inputs are byte-identical, otherwise fails and requires full remeasurement. This avoids an unnecessary full repeated gate run; it changes no score or threshold. The incremental receipt labels reused/rechecked scopes explicitly. Parent reviews checker correction as before.


## R3 aggregate result and transfer phrase fix
R3 full realism measured33PASS/0WARN/1FAIL: h00217-t0001047 third_party_transfer became INTERAC E-TRANSFER TO. The generic bank-text template allowed truncation inside an indivisible transfer phrase. v32_descriptors now sets transfer/fx/third-party minimum to the longest complete chosen phrase; no gate/threshold edit. R4 regenerates all households under a new hashed checkpoint namespace and reruns split/realism before media. R3 reports/source snapshots retained as diagnostic history. No dataset release claim yet.

- 2026-10-28 07:39:12 UTC: full world START.

Resource authoring correction before media: inherited v32_render_verify hard-coded3workers; changed to1. Generator captured its old (unused during world generation) source hash; old bytes are already archived with R3. Runtime verifier records its own actual hash. v32_pipeline.py sequences media/OCR/tasks and checks each result before proceeding; one heavy worker, native threads1, no real-data stages.

Active R4 world/split/realism session10731, started after R3 one-orphan failure. Full rebuild newnamespace, explicit rerunworld,split_audit,realism. After finish inspect full_build_progress/realism actual statuses. If34pass run v32_pipeline.py in tickmark-train Python with native thread env1; it sequentially renders/verifies/OCR/tasks/audit/export/posttaskrealism/reports/provenance and stops onfailedreceipt. It does not publish docs. Continue diagnosis onanyfailure. Final plan9--11+notebook docs still pending publication; registration7006f3c; no experiment commits. Current automated receipts remain R3 until R4 publishes.

- 2026-10-28 08:32:35 UTC: full world PASS; 3203.54s.

- 2026-10-28 08:32:35 UTC: full split_audit START.

R4 world PASS3203.54s; acceptance1000/1000,0rejected,0substitution,1026attempts. Published former orphan h00217-t0001047 now INTERAC E-TRANSFER TO PERSON. Split thenall34realism active in session10731; do not render until34PASS/0WARN. v32_pipeline.py first archivesexactfrozengeneratorsources thensequencesremainingphases. v32_publication.py preparesplan9--11andappend-onlynotebooks inexplicittemp mainworktree afterall8gatespass; Gitreview/commit/pushremainseparateoperatoractions. Usefullpipelineonlyafterfinalrealismreceipt.

- 2026-10-28 08:33:01 UTC: full split_audit PASS; 25.13s.

- 2026-10-28 08:33:01 UTC: full realism START.

- 2026-10-28 08:57:05 UTC: full realism PASS; 1444.62s.

R4 finalpre-mediarealism PASS34/34,0WARN,0FAIL,0not-evaluablegates,0missingfields;1444.62s. SplitPASS25.13s. Fullgate metrics MAD0.003172993153993119, maxstem0.008893, USDviolations0, orphanfragments0, PROFILEFIT0/300violations. Fielddiagnostic16pairedtraincaptures: amount218/258->257/258; transactiondate185/217->213/217 (41native-unlocatedeach); postingdate224/258->257/258; description180/238->240/250 (native-unlocated20->8). Initialoptionalfielddiag stopped on unlocatablecanonicalwrappedtext; fixed byusing the same exact printed-reference eligibility as existingcapture_grounded, recordingunlocatedseparately; noCERmetricchange. Fullreportwillinclude table. Document-intake skillread; existingbounds/deadlines/geometry retained; no newbackend orweightsneeded. Startingv32_pipeline.pyafterall34PASS. Sourcearchivefirst, thenrender/render_verify/OCR/tasks/export/posttaskrealism/reports. Source�5hashunchanged; publicationstillpending.

- 2026-10-28 08:58:48 UTC: full render START.

## Active media pipeline checkpoint
Tool session52525 is v32_pipeline.py (oneheavyworker/native threads1), currentlyrender stage,4675/93191 rendered0fail at1108.5s. R4world3203.54sPASS; split25.13sPASS; realism1444.62sPASS34/0warn/0fail/0missing. Source_snapshot phasePASS0.59s:28exactarchives, onlylaterchange v32_render_verify3->1worker (oldhash7443d5b4eab26de56dec32f5fbbf15345af1a982ae283f2198115033946e6c3f,newa6e263f2682be396d91e31fcb1c042efb2ca9a78e3a277128dbb6ffef0c27ff8). Pipelineauto-runs render_verify,actualCUDAOCRmedian3,tasks,emittedmatcher/export,posttaskrealism,report/markdown/provenance andstopsanyfailure. Pollsessionandread reports/render_progress.json; itsinternalstdoutquiet. Othercategorizerheavyjobstillactive, keeponeworker. Do not modifygenerator/render core whileactive. v32_field_diagnose completed16pairedfields withinput/sourcehashes atsynthetic/v3.2-diagnosis/field_error_diagnosis.json; countsrecordedabove. Itinitiallyrejectedunlocatablecanonicalwrappedtext,then exactreferenceeligibilitymatchedexistingcapture_grounded, separateunlocatedcounts. Reportwritersv32_markdown/provenance includeit. Doc-intakeskillread. AfterpipelineinspectallG1-G8actualvalues,diagnose/rebuildifanyfail. Noresultscommit yet. v32_publication.py--worktree preparesONLYplan+fournotebooks onceallgatespass; createsnoGitcommits itself. Freshorigin/mainworktree needed,reviewconcretediff,stageonlyfivepaths,committrailerCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>,push,rebaseifneeded,remove worktree. ExperimentbranchHEADmuststay2b78244; preserve3trackeduserchanges andalluntrackedothers. Plansection5immutablehashcfdd7bde0484ce1f5828fba0a12032b5457a0ed6d6e62df91718aab654222155; registration7006f3c. Parentreviewsample/checker/geometry/installmentchangespending; never selfcertifyrealism. Finaldeliverablesusergatetable,profileCERbeforeafter,diagnoses,allcounts,commitSHAs,samplepath,anythingunfixed.

## User resource clarification and two-worker resume
The user explicitly clarified: categorizer v4.4 may use2 heavy processes; machine-wide cap4 and2perchild. They instructed use2workers now, native threads<=4, singleGPUOCR. Keptnative threads1. SentSIGINTonlytoourrenderercoordinator1812641 afterverifyingitsparent1812639; pooldrained andpipeline52525stopped with exit-2after2450.18s. No worker killed midpublication. Savedoldpipeline receipt/progress withworkers1 suffixes. Rendering source/provenance unchanged; v32_pipeline resumes2CPUworkers, verifier2beforefirstverification, OCRsingleprocess. This supersedespriorone-worker assumptions. Source_snapshot reruns torecordactualverifier2hash, allgeneratorarchivesremainexact. No money/label/gate/threshold change.

- 2026-10-28 09:40:18 UTC: full render START.

Active pipeline session is now11286; session52525 ended on authorized resource resize. Two render workers successfully verified/reused10300 old receipts and are rendering new documents (11200total processed,0fail at203.9s afterrestart). Keep native threads1 and singleGPUOCR. User clarified machine-wide4heavy,2perchild; do not revert toobsoleteoneworker assumption. Othercategorizer isv4.4 and may use2heavy. Allremainingphases stillserialized; source_snapshot re-ranPASS0.57s withcurrentverifier2. Pipeline logs/receipts inrelease reports; finalpublicationandG1/G4emitted/G6/G7/G8pending.

- 2026-10-28 13:03:51 UTC: full render PASS; 12213.74s.

- 2026-10-28 13:03:52 UTC: full render_verify START.

- 2026-10-28 13:07:16 UTC: full render_verify FAIL; 203.78s.

Rendering PASS all93191 truths,10000PDFs,2986captures,0fail; resumedphase12214.3s plusprior2450.18s. Capture count difference fromv31 isfrozenselection, notfiltering: h00496's34original PDF IDsrestoreinplaceof34v31backfills; oldseededcaptures10,new9. All4profilesretained. Verifierinherited3staticshardsdespite2workers, causingoneworkeridleforlastthird; after~3.4min/partial0fail, archivedsource dd3b81d443215706112e49c7e3cd6aabaadd9c37242c409e272a89d42cff8fd5andpartialprogress, terminatedonlyour2read-only verifierworkers afterPID/parentcheck. Pipeline11286 stoppedasexpected(notagatescorefailure). Changedonlypartitioni::3/range3toi::2/range2. RerunusescachedPASSrender stageandexecutesfreshbalanced2workerverification, predicates/thresholdsidentical. Failedattemptreceiptretained. Allrenderedartifactsunchanged. Nextpipelineautosequencecontinuesifverificationpasses.

- 2026-10-28 13:07:32 UTC: full render_verify START.

Active pipeline48188 afterbalancedverifierrestart;11286endedasexpected. CachedrenderPASSreused0.31s. Resourcecapstill2perchild/4global, threads1, GPUOCR1. Correctselectioncounts10oldseededcaptures->9restored(34PDFseach); reporthelperwillrecomputehash-boundmedia_selection_lineage.json, notusemanualcounts. Noartifactdeletion/filtering. Newverifierstride2workers2;allpredicatesunchanged.

- 2026-10-28 14:10:48 UTC: full render_verify PASS; 3795.62s.

- 2026-10-28 14:10:48 UTC: full ocr START.

## Native artifacts passed; full GPU OCR active
The balanced two-worker native verifier passed in 3796.02 seconds. Both batches checked all 93,191 truths with zero failures; the deterministic sample and final receipt also passed. Inventory: 10,000 clean PDFs, 2,986 captures, 100,215 CSVs, 1,985 packages. Capture profiles: scan 767, rotated 765, photo 712, fax 742. No source changes since rendering. The final metadata census waited on Windows-mounted filesystem I/O (p9_client_rpc); it completed normally.
Active pipeline session: 48188. It advanced automatically to one GPU OCR process with median3 fax preprocessing and native threads=1. First 54 captures completed; CUDAExecutionProvider is listed first for detection, classification and recognition, with CPU fallback. Full G1 metrics remain pending; do not use early slice CER as the population result. The pipeline will then build tasks, audit emitted links, export, recheck task-dependent realism, and author reports/sample/provenance. All results publication remains pending. User cap remains 4 heavy processes machine-wide, 2 per child; do not revert to earlier one-worker assumptions. The other build is categorizer v4.4.

- 2026-10-28 16:34:45 UTC: full ocr PASS; 8636.9s.

## Full population OCR measurements
OCR completed all 2,986 seeded captures in 8637.36 seconds. Content CER: 160325/5335432 = 3.0049113174% (v3.1 9.4367433%). Amount exact: 105328/110314 = 95.4801747738% (v3.1 93839/119561 = 78.4862956984%). Wrong-resolved amounts: 0. Unresolved printed amounts: 4986. All four profiles retained: scan 767, CER 2.3003086123%, amount 26734/27864; rotated 765, CER 2.3394552375%, amount 26501/27488; photo 712, CER 2.6081817404%, amount 25991/27329; fax 742, CER 4.7846519334%, amount 26102/27633. Flagged-capture fraction will be computed in the final report; no image-legibility certification is claimed. Native artifact verifier already passed all 93,191 truths, no failures/source changes. Pipeline session 48188 automatically advanced to tasks; it will audit emitted links, export, post-task realism, report/sample/provenance. G1 numerical targets met; remaining full gate disposition and publication await actual task/export receipts. Experiments remain uncommitted; registration 7006f3c, section5 hash unchanged.

Task coordinator resumed at 12:42 local after its execution session disappeared during context handoff. No task manifest had been completed; the first group is rebuilt. Measured render/native verification/OCR receipts are reused unchanged, not remeasured; original timings remain in render.json, render_verify.json and ocr_metrics.json. Thread limits remain one and the two-worker/single-GPU ceilings remain unchanged.

Pre-export source review found the legacy root-name restriction skipped the summary-provenance validation for v3.2. Extended only that exact v3.1-full check to include v3.2-full. Task compatibility receipt normalizes only this explicit guard extension and excludes the already documented matcher sampling function; prompts, targets, serialization and categorizer logic must still match by AST. Stopped the incomplete first task group, retaining its partial files; new task source identity rebuilds tasks with the full guard active. No completed task group was reused across this edit.

Task construction now uses two forked workers with at most two pending household shards. Each worker owns its output directory; the coordinator waits and merges only after workers exit, in original household-group order. Parent loads the existing local tokenizers once, shared by fork, and native thread limits remain one. No prompt, label, selection, eligibility or merge predicate changes. Incomplete pre-change shard files remain in their distinct source-bound checkpoint namespaces. Minimal AST syntax authoring check only; the actual build remains the runtime evidence.

G6 scope strengthened before final audit: the unchanged strict messages-only LLM export guard is supplemented by a bounded UTF-8/hash scan of all twelve actual LLM/categorizer/matcher task split files for private/real references. Synthetic merchant_holdout and descriptor_variants metadata remain legitimate task fields; no original export guard rule was relaxed. Every scanned file must match the merged task manifest SHA256. Reports record zero matches only on a successful complete scan; missing measurements fail G6. Native verification and this task reference receipt are included in final bundle provenance.

All 40 task groups and ordered merge passed in 4290 seconds. Counts: LLM 111784 (88611/10733/11931/509), categorizer 1615717 (1273849/162424/173420/6024), matcher 62710 (50868/5492/6062/288). Emitted genuine link minimum 12, zero households below 12. All twelve task split files passed the manifest-bound private/real reference scan (0 matches, 1704212219 bytes). Messages-only LLM export guard passed in 81.79 seconds. First post-task finalizer stopped at its overly narrow four-file identity allowlist: the original gate also hashed existing aggregate metadata _receipt.json and _schema.json. No profile values were printed; the explicit six-file allowlist now reconstructs the original identity unchanged. Failed pipeline receipt archived before resuming only post_task_realism and later phases; completed tasks/exports are preserved. This does not change a gate or threshold.

FINAL measured disposition: G1-G8 automated PASS. CER 160325/5335432 = 3.0049113%; amount exact 105328/110314 = 95.4801748%, wrong-resolved 0. Realism post-task 34 PASS/0 WARN/0 FAIL/0 not-evaluable, exact unchanged world files verified 10003. Households 1000/1000, available genuine matcher links minimum 16, emitted minimum 12. Zero split leakage; strict LLM export guard plus all twelve task-file reference scans PASS (0 private/real references). Both local Qwen tokenizers: 111784/111784 <=8192, p50 1522/p95 3675/p99 5124/max 7184. Captures 2986, dropped 0, flagged 874 (29.2699263%); unresolved OCR fields remain null/reasoned. Profile counts scan767/rotated765/photo712/fax742, all measured. Counts LLM111784/categorizer1615717/matcher62710/PDF10000; sample reports/review_sample.md has exactly30 fixed-seed input excerpts with complete targets. Generation seed2026102832. Parent independent review of the sample, empty-account checker correction, revised geometry and installment verifier remains pending; no implementation self-certification of realism. No new unit tests or full-project validation. All experiment code remains uncommitted; existing tracked user edits preserved.

Publication completed on main: registration7006f3c08098f5d3944fc0988b92787d9ffa7fc5, measured results371df9b66ef80dceae0a9b4cf7d0e5a1f3d3fc57. Results commit contains exactly the plan and four notebook files, with requested coauthor trailer; pushed origin/main successfully. Clean temporary publication worktree removed. No commits on experiment/statement-trial; experiment code remains uncommitted. Independent parent review is pending.
