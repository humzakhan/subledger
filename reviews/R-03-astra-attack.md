# R-03 Astra independent gate review

- Review: R-03
- Scope: Subledger v0.9 (supplied revision `d45a4a2`), planning brief §14, architecture, decisions, roadmap, M0 plan, all six slices and their contracts
- Reviewer: independent cross-family gate reviewer, GPT-6.3 Astra, medium reasoning
- Author(s) of the work: project owner and Claude planning team
- Date: 2026-12-21
- Verdict: reject
- Serves: OUT-01, OUT-02, OUT-03, OUT-04, OUT-05, SPEC-001, SPEC-002, SPEC-003, SPEC-004, SPEC-006, SPEC-007, SPEC-008, SPEC-009, SPEC-013, S-M0-01, S-M0-03, S-M0-04, S-M0-07, S-M0-09, S-M0-10

## Summary

Personalisation is plausible where descriptions encode a client's recurring choices. Repeated merchants also make a lookup table a formidable competitor, and identical descriptions can hide different business purposes. M0 can measure that opportunity cheaply, but its scorer currently compares the model to itself and evaluates a review policy that users will never run. Keep the six slices and allow a negative real result, then require an explicit decision about further model investment based on incremental safe automation.

## What was checked

- Read the working documents against D1–D15, ADR-016 through ADR-019, the risk register and both earlier reviews. Traced carve through prediction and promotion, including failure paths and what an agent sees.
- Matched 100 distinct M0 requirements to 100 slice assignments with no omissions or duplicates. Recomputed the SPEC-002 content ID examples, SPEC-006 bucket and three SPEC-009 feature indices. All matched.
- Substantive fixes include reduced scope and real evidence (F-01-01), history and optional starters (F-01-04), conditional teacher comparison in OUT-01 (F-01-05), deferred runner and ledger (F-01-08), design partners (F-01-09), stable report inputs for the time fixture (F-02-03), accepted runner and CLI decisions (F-02-05), decoded leak scanner (F-02-06) and privacy names (F-02-07). RISK-02 correctly acknowledges same-user file access and terminal simulation at T0/T1. The remaining findings distinguish these accepted risks from failures inside the specified interfaces.
- Static contract review only. No code, real books, empirical model scores, runtime isolation tests or independent revision verification. Numerical examples below illustrate contract behavior.

## Findings

### F-03-01 The candidate competes with itself

- Severity: critical
- Claim: The default gate cannot establish a win even when the learned model greatly improves on both lower rungs.
- Evidence: SPEC-013 §§1.4–1.6 serves `tfidf_logreg`. REQ-007-30 includes it in `baselines`, and SPEC-007 §1.4 takes the maximum over that entire list. With candidate accuracy 90/100 and lower rungs at 60 and 70, the Wilson lower bound is about 0.826 against at least 0.90. Even perfect finite-sample accuracy fails. A degenerate macro-F1 interval can instead pass a tie at zero margin. ADR-019 decision 1 says lower rungs. SPEC-007 §1.3 omits primary, floors, minimum size and margin from the report, so SPEC-004 §1.6 cannot independently replay the verdict from it.
- Fix: Scoring owner should mark the preselected candidate separately from eligible comparators, keep all rows for display, and include the frozen decision inputs and comparator IDs in the report. Specify tie semantics. Test the above win, a loss, a tie and a missing comparator with predetermined outcomes before running the generator.
- Status: fixed — SPEC-007 section 1.3, 1.4, REQ-007-12, REQ-007-30, REQ-007-36 (candidate separate from comparators, `GateInputs` in the report, pure `replay_gate`, equality passes, win/loss/tie/missing tests); docs: Writer A (outcomes, ADR-019 wording)

### F-03-02 Local-only output and consent contradict each other

- Severity: critical
- Claim: The required default CLI can return client labels to the host, and its exposure override has no human boundary.
- Evidence: F-02-08 persists. REQ-013-19 and REQ-004-14 demand actual labels on the local-only example while REQ-013-35 forbids them. SPEC-006 §1.3 and SPEC-007 §1.3 expose missing or unscored class names, which can be account names. SPEC-013 §1.3 offers `--expose-to-host` to any initializer despite security-privacy.md §6.1 explicitly forbidding such a flag. SPEC-001 §1.7 lacks that control. SPEC-002 §1.3 routes tracebacks to stderr, also captured by the host. PLAN.md asks to attach the real report without defining a safe copy.
- Fix: Core owner should return a typed local result reference and redacted counts by default, including on failure. Keep raw predictions and real reports local. Remove the flag in M0 and defer exposure until protected human consent exists. Test labels, headers, invalid inputs and exception text on both streams and in hand-back artifacts. Test raw prediction semantics locally. Use the same projection for MCP resources and tools.
- Status: fixed — SPEC-013 REQ-013-35 and REQ-013-19, section 1.4 `PredictSummary` and `ReportRef`, section 1.7, no `--expose-to-host` in M0, SPEC-006 `n_missing_labels` and SPEC-007 `n_unscored_classes` as counts, SPEC-002 `E_INTERNAL` stderr rule; docs: Writer A (security-privacy.md section 6.1)

### F-03-03 The frozen policy is consulted too late

- Severity: critical
- Claim: A task edit can change the policy applied to existing data before the scorer rejects the edit.
- Evidence: F-02-02 and F-02-08 remain partial. SPEC-003 §1.2 puts privacy in editable YAML. SPEC-006 §1.5 records no immutable privacy class. SPEC-013 §§1.5–1.7 check the current task for training and do not bind prediction to the original task policy. Only REQ-007-32 checks the frozen spec at evaluation. SPEC-002 §1.7 allows all destinations for public data. M0 has a host transcript even without a cloud backend.
- Fix: Storage and API owners should bind task, project, dataset, run and effective privacy at carve. Reject inconsistent bindings before import, training, evaluation, prediction or report disclosure. Require protected consent for relaxation. Test a local-only carve followed by a changed class and a mismatched task/run pair, including refusal before any output or submission.
- Status: fixed — REQ-001-32 and REQ-013-36 (privacy class, project, task and dataset frozen at carve, `check_binding` before any read or output, refusal exit 8), SPEC-013 section 1.5 steps 4 and 7; docs: Writer A (ADR-019, roadmap)

### F-03-04 Coverage rewards a different decision from production

- Severity: high
- Claim: The report can claim accurate automation at 80% coverage when the deployed rule answers no rows.
- Evidence: F-01-06 remains open. ADR-019 decision 2 and SPEC-013 §§1.4, 1.7 use a dev threshold. SPEC-007 §1.2 takes the top fraction of the holdout even if every confidence is below that threshold. Ties use a row ID derived partly from the true label (SPEC-006 §1.3), unavailable at prediction. Constant-confidence majority exposes the discrepancy immediately.
- Fix: Scoring owner should define dev quantile, ties and empty-dev handling, freeze each threshold with its artifact and reuse the prediction decision function. Report achieved coverage, review count, errors among accepted rows and their interval. Fail insufficient coverage or zero answers explicitly. Keep the ranking curve diagnostic. Test shifted confidence and all ties.
- Status: fixed — SPEC-007 section 1.2 (frozen dev threshold, tie and empty-dev rules, no label-derived ordering), REQ-007-31, REQ-007-37, SPEC-009 REQ-009-31 (`select_threshold`, `decide`, `decision.json`), SPEC-013 REQ-013-19, SPEC-003 `gate.coverage` and `gate.max_accepted_error`

### F-03-05 A real score alone cannot decide whether learning is worthwhile

- Severity: high
- Claim: The experiment can justify more model work without measuring any advantage over a bookkeeper's recurring-payee rule.
- Evidence: PLAN.md gate part 2 and REQ-004-22 require report shape regardless of result. SPEC-009 §1.4 caps keyword rules at three tokens per class. No comparator remembers each normalized payee's historical modal account. SPEC-006 §§1.2–1.3 allow a target column to double as input, and schema validity cannot establish whether an edited memo existed before posting. README's big-model parity claim exceeds the revised OUT-01 evidence (F-01-05).
- Fix: Owner should predeclare a train-only payee lookup with fallback, available-at-prediction columns and a tolerable error rate. Reject direct target mappings. On the same future period report accepted errors and reviews saved per 100 transactions against lookup, with repeat and new payees separated where safe. Record whether to ship rules, investigate missing context or test a higher rung. Keep a negative measurement valid for M0. Limit claims to this entity and measured comparators.
- Status: fixed — SPEC-009 REQ-009-30 (`payee_lookup`), SPEC-004 `payee_field` and `payee_key`, SPEC-007 REQ-007-38 (incremental automation, reviews saved and accepted errors per 100, repeat and new payees where safe), SPEC-004 REQ-004-22 (decision record, negative result completes M0), SPEC-006 REQ-006-02 (`mapping_target_leak`), PLAN gate part 2; README claim reworded to OUT-01 by coordinator

### F-03-06 T1 still discloses holdout membership through ordinary imports

- Severity: high
- Claim: Combining exclusion reasons into a total does not satisfy the interface guarantee.
- Evidence: F-01-02 and F-02-19 persist under ADR-017 rule 3. REQ-006-15 compares two excluded inputs, never included versus excluded. SPEC-006 §§1.1–1.4 permit time plus group keys. For an otherwise eligible historical row, acceptance depends on whether its group occurs in holdout. Counts, resulting dataset identity and visible rows reflect that choice. REQ-007-03 also counts only “successful” calls although failed gates return metrics with `ok=false`.
- Fix: Data owner should remove post-lock agent imports from M0 or restrict them to a human-only workflow beyond the agent surface. Define the observable outputs and test neighboring holdouts with identical visible history. Scoring owner should charge every new disclosed evaluation, including failed gates, atomically before release. Replay an existing protected score without charging twice.
- Status: fixed — post-lock `data import` and `filter_excluded` deferred to M1 and human-only (REQ-006-07, REQ-006-14, REQ-006-15, SPEC-006 section 1.1), REQ-007-03 (every disclosed evaluation charged atomically, failed gates included, replay not charged twice)

### F-03-07 The store cannot independently establish its own identity

- Severity: high
- Claim: The specified pin cannot locate an overridden store on reopen or distinguish a different valid project binding.
- Evidence: F-02-02 remains partial. SPEC-001 §§1.5–1.7b and REQ-001-31 put the only pin inside the selected store, read the override only at init, yet require later detection of an override change. The editable project ID selects the store. No independent canonical project-root binding exists. The schema is created on first use.
- Fix: Storage owner should persist an owner-controlled root-to-store binding at a fixed location outside project configuration. Separate create from open, fail closed on missing state and specify relocation. Test fresh-process reopen after a custom init, a changed environment, a missing store and two existing projects with exchanged IDs. Retain the same-user caveat.
- Status: fixed — SPEC-001 section 1.5 binding record, `ProtectedStore.create` and `open`, REQ-001-31 (fresh-process reopen, missing store, exchanged IDs, fail closed, no relocation in M0)

### F-03-08 Carve can lock an unsealed and unrecoverable task

- Severity: high
- Claim: The final source move can fail after an irreversible lock, leaving conflicting tier claims.
- Evidence: SPEC-006 §1.6 and REQ-006-23 lock before verified move and reject a second carve. SPEC-013 §1.8 requires the sealed file for T1, but §1.5 requires only a lock to run. REQ-007-29 gives no incomplete state. SPEC-001 §1.7b has no durable sealing receipt. This weakens F-01-02's fix even for an honest human.
- Fix: Storage owner should stage privately, record pending status and source digest, verify the sealed copy and original removal, then finalize. Refuse training and scoring while pending. Specify safe resume after copy, deletion and finalization failures. Require a human-run real carve and explicitly scope agent rehearsal to synthetic data.
- Status: fixed — SPEC-006 section 1.6 and REQ-006-23, REQ-006-25 (pending `carves` row with source digest, staged copy and verify, `--resume`, tasks refused while pending, real carve is human-only, agent rehearsal synthetic), SPEC-001 section 1.7b `carves` table

### F-03-09 The revised run order still lacks the data it needs

- Severity: high
- Claim: A manifest-only planner cannot compute the required post-filter dataset hash.
- Evidence: F-02-04's old run-ID cycle is removed. SPEC-013 §1.5 step 7 and SPEC-006 §1.7 now require a pure function of manifests. Section 1.5 contains neither partition row IDs nor input-to-label relationships. Deduplication, conflict removal and protected exclusions determine the lists hashed by REQ-006-19. Step 8 also derives an ID before `RunStore.create`, whose SPEC-001 §1.7 API generates its own random nonce.
- Fix: Data owner should define one read-only selection routine over visible rows and protected filtering. Pass its immutable selection to the writer or revalidate the same snapshot. Let RunStore generate the ID once and return it. Test overlapping datasets, conflicts, reversed order and changed files before materialization.
- Status: fixed — SPEC-006 section 1.7 and REQ-006-19 (one read-only `select_rows` producing an immutable `Selection`, manifest `rows_sha256` and `partition_hashes`, `materialize` revalidates), SPEC-013 section 1.5 steps 8 to 11, SPEC-001 `RunStore.create` generates the run ID once

### F-03-10 Promotion lacks a trusted link to the scored candidate

- Severity: high
- Claim: Token removal resolves the transport conflict but leaves approval of the exact evaluated bytes unproven.
- Evidence: F-02-01's single terminal step landed. SPEC-007 §1.6 checks an editable report and spec hash without requiring the protected evaluation record, current artifact digest, threshold or holdout identity. SPEC-001 §1.7b records a report ID but no required verification path. SPEC-009 §1.1 verifies files against their accompanying manifest. ADR-017 claims T2 closes terminal simulation without specifying which principal alone may commit promotion. SPEC-007 exposes a caller-supplied `tty`.
- Fix: Scoring owner should bind a protected evaluation receipt to project, task, holdout, scorer, report body, serving artifact and decision threshold. Revalidate before committing and loading a champion. Keep test terminal injection private. At T2 grant only the human-side process promotion authority and test that the agent principal cannot commit even with a terminal. Defer implementation to M1, define receipt inputs now.
- Status: fixed — SPEC-007 section 1.6 and REQ-007-39 (M1: protected evaluation receipt binding project, task, holdout, scorer, report body, serving artifact digest and threshold, T2 human-side commit, `tty` is a private seam); receipt inputs are already recorded by M0 (S-M0-07 notes)

### F-03-11 Smoke refusal has incompatible expected outcomes

- Severity: high
- Claim: A failed synthetic run cannot satisfy the required promotion checks and gate transcript simultaneously.
- Evidence: SPEC-007 §1.6 stops at a failed gate before checking evidence. REQ-007-33 requires evidence refusal on smoke. SPEC-004 §1.6 and PLAN.md part 1 allow evidence refusal or missing terminal, although S-M0-07 never opens a terminal. Pinning the observed verdict at build time cannot reconcile these branches.
- Fix: Scoring owner should publish one precedence table. Check smoke first after finding the report, then real gate failure, then M0 approval refusal. Test all three cases and missing report with fixed expected codes and zero champion writes. Carry smoke warnings through failed envelopes as well as successful ones.
- Status: fixed — SPEC-007 section 1.6 precedence table and REQ-007-33 (smoke first, then failed gate, then stale, then `E_APPROVAL_REQUIRED`; warnings carried in failed envelopes), SPEC-004 section 1.6 and PLAN gate part 1 (one expected outcome, exit 4 `E_GATE_EVIDENCE_NOT_REAL`)

### F-03-12 The first slice cannot certify its dependency set

- Severity: high
- Claim: Wave 1 requires metadata for packages outside the environment being scanned.
- Evidence: SPEC-001 §§1.2, 1.4 and REQ-001-30 require every locked package through installed metadata alone, while CI installs dev and train and the lock includes future platform-specific extras. The core-only job runs pytest without installing its dev extra. The slow job has no empty-suite allowance or assigned first slow test. The licence allowlist can also exempt AGPL contrary to AGENTS.md §10.
- Fix: S-M0-01 owner should defer unused extras and define a lock-wide metadata source with exact version coverage, test an uninstalled dependency, and forbid AGPL exceptions. Install test tooling separately for the core-only job. Start the slow job with its first test. Align ADR-012's full checker requirement with the SC-01-only scope by explicit amendment.
- Status: fixed — SPEC-001 section 1.2 and 1.4 and REQ-001-30 (lock-wide `name==version` metadata check, uninstalled package fails, no AGPL exemption), unused extras not declared, `dev` as a dependency group so `core-only` installs pytest, `slow` job exit 5 allowance until S-M0-09's first slow test; ADR-012 amendment (SC-01 only in M0) added by coordinator

### F-03-13 Split and interval rules can misstate the strength of the evidence

- Severity: high
- Claim: Valid inputs can yield empty partitions, inconsistent group handling or misleadingly narrow intervals.
- Evidence: F-01-03 remains partial. SPEC-006 §1.4 indexes `dates[n]` when the rounded holdout count is zero. A single date can put all rows in holdout. With time plus vendor grouping, §1.3 keeps returning vendors in visible history while §1.7 later removes their history based on future holdout membership. SPEC-007 §1.2 resamples individual rows, even when one recurring payee dominates. With one supported class and perfect predictions every macro-F1 bootstrap replicate can equal 1, despite REQ-003-14 allowing one row.
- Fix: Data and scoring owners should distinguish future transactions from unseen-vendor evaluation. Disallow mixed methods until defined, validate dates and require usable train, dev and holdout partitions and training class support before lock. State the independent sampling unit, use paired vendor or period blocks for lift where appropriate and mark evidence insufficient when there are too few units. Test date ties, tiny samples and concentrated vendors.
- Status: fixed — SPEC-006 section 1.4 (`time_cutoffs` clamp, usable-partition rules, `evaluation_kind`), REQ-003-16 (mixed time and group rejected), REQ-006-16, REQ-006-24, REQ-007-40 and SPEC-007 section 1.2 (unit bootstrap, `min_units`, `evidence_insufficient`); Q-007-4 records that Wilson stays row-level in M0

### F-03-14 The loader can accept a scorer with nothing to compare

- Severity: high
- Claim: A Classify task can ignore its sole output and make the all-fields accuracy test vacuously true.
- Evidence: REQ-003-20 permits every property to be ignored with a reason. SPEC-004 §1.4 has one output. SPEC-007 §1.2 checks every scored field. The example uses `category`, while REQ-009-15 returns `label` and `confidence`. No mapping between the two is specified. SPEC-006 §1.2 also allows a mapped input column to carry the target.
- Fix: S-M0-03 owner should require exactly the configured label field as a required and scored output with no ignored fields in M0. S-M0-07 should explicitly project predictor labels onto that key and keep confidence separate. Test a wrong category, an ignored category, a missing category and a field named differently from `label`.
- Status: fixed — REQ-003-20 (scored fields exactly the label field, none ignored), SPEC-004 section 1.4 and REQ-007-06 (predictor `label` projected onto `label_field`, confidence separate), REQ-006-02 (no column both input and label)

### F-03-15 The slice boundaries leave required types and calls without an owner

- Severity: medium
- Claim: Builders following only their assigned contracts must invent incompatible interfaces or reach into later slices.
- Evidence: SPEC-001 §1.7 references undefined `PrivacyClassName` and `RunRecord`. Its init signature takes none of the protected control values. SPEC-013 §§1.3–1.4 lack `ProjectInfo`. SPEC-002 §1.4 requires mutators to advertise capabilities that REQ-013-02 forbids. S-M0-04 freezes the scorer hash before dependent S-M0-07 exists. REQ-004-04 assigns an eval call to S-M0-03, which owns no scorer. S-M0-10 wires scoring and backend submission without SPEC-007 or SPEC-009 in Reads.
- Fix: Coordinator should publish typed init options, records and service signatures in the owning specs, reuse `PrivacyClass`, make support flags milestone-aware and inject the scorer fingerprint at composition time with a stub in storage tests. Assign the eval assertion to S-M0-07 and add both Reads to S-M0-10. Rehearse one typed call per boundary before accepting the specs.
- Status: open

### F-03-16 The agent rehearsal omits its task and its human boundary

- Severity: medium
- Claim: The catalog-only exercise cannot be completed as described from an empty project.
- Evidence: SPEC-004 §1.6 requires copying a task. REQ-004-23 supplies only a generator command and catalog and checks only catalog commands. SPEC-013 §1.3 has no task installation command. ADR-017 and AGENTS.md §7 reserve real carve and run control to a human. PLAN.md requires the recorded session at closure while S-M0-10 requires its validating test to pass before handoff.
- Fix: Coordinator should supply an explicit synthetic-only harness that provisions the example at init, documents its exception for supervised rehearsal and records harness actions separately. Verify the ordered commands, IDs passed between steps, smoke verdict and refusal. Schedule recording before slice acceptance and keep real carve outside the agent session.
- Status: open

### F-03-17 The named learned baseline and exported probabilities differ from the recipe

- Severity: medium
- Claim: The baseline name misstates the features, and the binary export changes confidence.
- Evidence: SPEC-009 §1.4 computes normalized hashed counts with no inverse document frequency. For binary logit z, softmax of [-z, z] gives sigmoid(2z), while logistic regression gives sigmoid(z). At z = log(3) that changes 0.75 to 0.90. No behavior is defined for a configured class absent from training.
- Fix: Backend owner should either name the count model accurately or fit and serialize training-only IDF. Export [0, z] or symmetric half-logits, record fitted class order and test probability parity before and after reload, including missing training classes and empty text.
- Status: fixed — SPEC-009 section 1.4 and REQ-009-15 (train-only IDF, `[0-row, w]` binary export, fitted class order); coordinator chose the simpler option of D16 (planning brief section 15)

### F-03-18 Repeating the generator does not prove replay from lineage

- Severity: medium
- Claim: M0 claims OUT-04 without a test that reconstructs a run from recorded inputs.
- Evidence: docs/01-outcomes.md OUT-04 requires retraining from lineage. REQ-004-19 starts twice from known generator settings. SPEC-007 §1.3 lacks seed, effective parameters, dataset IDs and the dev decision threshold, while REQ-007-17 defers completeness. SPEC-013 §1.4 keeps some values in a separate config. The protected split salt must stay private.
- Fix: Run-store owner should define a local replay record linking immutable config, versions, selected rows, artifact and threshold hashes. Rebuild from that record with a nondefault seed and parameters, without the original argv. Keep secrets and volatile IDs out of the stable report body. Otherwise move the proof milestone.
- Status: open

### F-03-19 Plugin metrics and future surfaces need explicit authority boundaries

- Severity: medium
- Claim: A plugin can still supply the function that decides quality, and the future transport descriptions disagree on privileged operations.
- Evidence: F-01-07 is largely addressed for M0, but SPEC-004 §1.5 allows a registered metric function without saying who validates its result outside the trusted scorer. SPEC-013 §1.9 and REQ-013-25, REQ-013-29 default to the use profile in M1 while roadmap M2 supplies its runtime. Architecture surfaces.md §5 sends an approval request while REQ-013-34 forbids an approval route.
- Fix: Architecture owner should keep plugin metrics diagnostic until independently reviewed and implemented in trusted scoring code. Use the Extract paper exercise to specify document identity, record alignment and failure accounting. Expose only available research operations in M1. Specify a separate trusted desktop confirmation channel bound to the same evaluation receipt. Defer all three implementations.
- Status: open

## Severity scale

| Severity | Meaning |
|---|---|
| critical | Invalidates the core decision or a hard privacy guarantee. |
| high | Blocks a required flow or materially undermines its evidence. |
| medium | Requires a contract decision before the affected slice or trigger. |
| low | Limited impact with a local correction. |

## Sign-off

- Reviewer confirms all findings are closed (no `open`): no
- Date closed: pending
- Verdict: **not ready**
