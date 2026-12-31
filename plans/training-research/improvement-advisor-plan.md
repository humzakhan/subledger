# Improvement advisor plan

- Status: proposed. Not accepted. This document changes no spec, ADR, slice, code or test.
- Date: 2026-12-30
- Base: `origin/main` at `6de8fb8`
- Related: [RECOMMENDATIONS.md](RECOMMENDATIONS.md), [BUILD-PLAN.md](BUILD-PLAN.md), [SPEC-016](../../docs/spec/SPEC-016-replay-and-label-review.md), [SPEC-017](../../docs/spec/SPEC-017-stronger-classify-candidates.md), [ADR-030](../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md), [ADR-031](../../docs/adr/ADR-031-payee-intervals-and-cannot-tell.md), [SPEC-007 section 1.7](../../docs/spec/SPEC-007-scoring-gates-promotion.md)

No slice IDs are assigned here. The labels P1 to P6 are section numbers. The owner assigns real `S-Mx-nn` IDs on acceptance.

## 1. Summary

The accuracy loop has been tuned on the same replay months for several rounds. Its gains have levelled off. The next work should make the evidence cleaner and the advice more specific before any new tuning.

This plan proposes six pieces, in priority order:

1. Dataset completeness, chronological support and a missing-category audit.
2. A detailed look at filed errors and at correct-but-deferred rows.
3. Replay-aware, deterministic advice, built by extending the existing `improve` code.
4. A ranked top-three human review, with "none" and "new category" answers and correction feedback.
5. Checkpoint retention, as an optional and bounded prerequisite.
6. Fresh later months that no design choice has read.

Four metrics are reported separately: filing, accuracy, review and learning.

## 2. Why the gains have plateaued, and the rule that follows

- Each replay month that informs a choice is used up a little. A setting, threshold or model picked because it scored well on a month is fitted to that month.
- Published work finds the same effect. Of 102 checkpoints, 38 looked more than 10% better on validation than on held-back data (`2606.11045`, see [RECOMMENDATIONS.md](RECOMMENDATIONS.md) R8).
- Once the same months decide every choice, a flat result is the expected outcome. More tuning on those months mostly finds noise.
- The plateau is not measured in this document. Results from any run stay out of this repository (section 7).

**Rule:** no more tuning on reused months. A month counts as reused once any design choice, threshold or setting was read from its results. New choices need fresh months (P6). Until then, work in this plan only adds measurement and advice, not tuning.

## 3. Priority order

### P1. Dataset completeness, chronological support and missing-category audit

- **Problem.** A replay is only as good as its months. A month may be incomplete, out of order, or too short in history. A category may appear in a replay month with no training support at all.
- **Change.** Add a completeness report per replay month:
  - row counts and date coverage, with gaps shown;
  - a check that every training window ends before its test month starts;
  - the minimum earlier history each window has;
  - a missing-category audit that lists categories with no training support, and categories below a training-row threshold the owner sets.
- **Reuse.** Outcome counts for unseen categories already exist (REQ-016-42, on `main`). The audit extends them. It does not replace them.
- **Output.** Aggregate counts and names only. Cells under five are suppressed, as in SPEC-016 section 1.10.
- **Stop rule.** A month that fails completeness is left out of the decision set, and the report says so. The report must not quietly drop it.
- **Depends on.** SPEC-016 section 1.10 diagnostics on `main`.

### P2. Filed-error and correct-but-deferred investigation

- **Problem.** The headline error hides two different costs. A filed error is a wrong answer the system accepted. A correct-but-deferred row is a right answer sent to review, which costs human time but no accuracy.
- **Change.** Split both groups by cause, using the existing diagnostics:
  - label history and ambiguity (SPEC-016 section 1.10);
  - neighbour support;
  - exact, normalised and fuzzy matching;
  - filing ties and uncertainty (REQ-016-38).
- **Output.** Counts by cause, with suppression. Dev rows and train rows only. Holdout rows are never read.
- **Stop rule.** If one cause explains most filed errors in a month, the report names it. It does not propose a fix in the same report. The fix goes through P3.
- **Depends on.** P1, so that each cause is counted on complete months.

### P3. Replay-aware deterministic advice

- **Problem.** Today the owner reads several reports and decides the next step alone.
- **Change.** Extend the existing code in `src/subledger/improve/` (`symptoms.py`, `menu.py`, `diagnose.py`, `target.py`). Do not add a second advisor. Each advice item must carry:
  - **evidence:** the aggregate numbers it used, with a reference to the report;
  - **next step:** one item from a fixed menu in `menu.yaml`;
  - **stop rule:** the condition under which the advice says stop, such as reused months, too few rows, or a "cannot tell" result (ADR-031).
- **Deterministic.** Rules live in code. No model writes advice text. Advice comes from the fixed menu. Document text never appears in advice (AGENTS section 8).
- **Open point.** These modules cite SPEC-018. No SPEC-018 file exists in `docs/spec/` on `main`. The owner must say where it lives before any P3 slice cites it (section 9).
- **Depends on.** P1 and P2 reports. Its advice may only point to a next step that the report supports.

### P4. Ranked top-three human review, with "none", "new category" and correction feedback

- **Problem.** Human review time is limited. Review sessions must show the rows where a person changes the outcome most.
- **Change.** Each review batch shows at most three rows, ranked by how strongly out-of-fold scores disagree with the label. Use train and dev rows only. Mix in random rows so the reviewer's judgement stays independent (RECOMMENDATIONS R5).
- **Answers the reviewer may give:**
  - the label is correct;
  - the label is wrong, and the correct known category is named;
  - none of the offered categories fit (**none**);
  - a category that does not exist yet (**new category**). This is a proposal only. It is never added to the category list automatically.
- **Correction feedback.** Corrections are stored as label review. They reach training only in a later build, and only after the owner accepts them. They never flow into the holdout.
- **Stop rule.** If under 20% of the first 50 reviewed rows are real errors, stop the queue (RECOMMENDATIONS R5).
- **Depends on.** P2, for the same signals.

### P5. Checkpoint retention (optional, bounded prerequisite)

- **When needed.** Only if P3 or P6 must re-score a past month without retraining. If neither needs it, skip P5.
- **Bounds.** A fixed disk budget and a fixed number of kept checkpoints, both set by the owner. Oldest removed first. Each kept checkpoint is listed in its run record.
- **Privacy.** A checkpoint trained on private rows is private data (RECOMMENDATIONS section 4). It stays `local_only`. Its contents never reach a log, an output or a report.
- **Depends on.** Owner's disk and count decision (section 9).

### P6. Fresh, untouched later months

- **Problem.** Every decision in P1 to P4 must be checked on months it did not read.
- **Change.** The owner names a set of later months before any tuning starts. No design choice may read them. Each fresh month is used once for each decision, not repeatedly.
- **Role.** These months are replay evidence for choosing the advisor's and the model's next steps. They are not gate evidence. The locked holdout stays the only gate evidence (ADR-030 and AGENTS section 7). Agents see counts only.
- **Depends on.** The owner's list of fresh months (section 9). P1 checks that each fresh month is complete.

## 4. Four separate metrics

Report these four separately. Do not combine them into one score. Write each pass or fail rule before the run.

| Area | Question | Measure | Where it comes from |
|---|---|---|---|
| Filing | How many rows get a filed answer? | Filed rate at a fixed error, with "cannot tell" shown | ADR-031, SPEC-007 section 1.7 |
| Accuracy | Are filed answers right? | Error among filed rows, with intervals | SPEC-016 section 1.10 |
| Review | How much human time is spent, and does it find real errors? | Rows reviewed, share that were real errors, corrections accepted | P4 |
| Learning | Does a change help on months it did not read? | Paired difference from the reference, on fresh months only | P6 |

## 5. Roles, cost and verification

- **Orchestrator.** Coordinates only. Chooses the next slice, checks dependencies, and sends briefs. It does not write specs, code or reviews.
- **Scout.** Claude Haiku. Reads files, counts and inventories cheaply. Its output is a summary, never a decision.
- **Builder.** Claude Sonnet. Builds one slice on one branch, test first.
- **Verifier.** A reviewer who did not write the change. The current team rule is Claude Fable, never the author (as in S-M3-14). The verifier runs its own checks and does not rely on the builder's report.
- **Claude models only** for this project, by owner instruction. No other provider works on Subledger.
- **Cost.** Every paid or cloud job needs an explicit USD cap from the owner (AGENTS section 12). This plan starts none.

## 6. Build rules for each slice

1. **Specs first.** Change or add the SPEC and its requirements in the same pull request as the code, with the reason in the description (AGENTS section 4).
2. **Acceptance tests first.** Write the tests the AC lines name, before the code. Name each test `test_req_<spec>_<req>_<what>`. Add no extra tests (AGENTS section 6).
3. **Dependencies.** Confirm every slice under "depends" is merged before starting. If not, stop and report it.
4. **Branch.** One branch from `origin/main` per slice (AGENTS section 12).
5. **Merge.** One tested pull request at a time. The next starts only after the last is merged.
6. **Owner inputs.** Ask only for the decisions in section 9, and only when the slice reaches them.
7. **No training in planning.** This plan and its reviews train nothing and spend nothing.
8. **Holdout.** Engineer and experiment agents never read or write holdout labels, per-row holdout outputs, scorer state or the budget ledger (AGENTS section 7).
9. **Privacy.** No real client data in this repository, its issues, its pull requests or its logs. Document text is untrusted data (AGENTS section 8).

## 7. Privacy and what this document leaves out

- No run results, row examples, category lists from real data, or machine details appear here. Those stay in the owner's local records.
- Every number in this plan is either a rule from the existing specs or a figure from the published research cited in [RECOMMENDATIONS.md](RECOMMENDATIONS.md). Any figure from a real run must be added only as an aggregate, under the suppression rule, and only by the owner.

## 8. Slice dependencies

```
P1 completeness and missing categories
  |
  +-- P2 filed errors and deferred rows --+-- P3 deterministic advice
  |                                         |
  |                                         +-- P4 top-three review
  |
  +-- P6 fresh months (needs P1 checks)    P5 checkpoint retention (only if P3 or P6 needs re-scoring)
```

Specs come first for each slice. Acceptance tests come next. Code comes last.

## 9. Owner inputs needed

Only the items below need the owner, and only before the slice named in the last column.

| Question | Owner | Needed before |
|---|---|---|
| Where does SPEC-018 live? `src/subledger/improve/` cites it, but no file exists in `docs/spec/` on `main`. Is it on another branch, or does it need writing? | project owner | P3 spec |
| What minimum training-row count makes a category "missing"? | project owner | P1 spec |
| Which later months are fresh, and will no design choice read them? | project owner | P6 start |
| Disk budget and number of kept checkpoints, if P5 is needed | project owner | P5 spec |
| Keep the 20% stop threshold for the review queue (RECOMMENDATIONS R5)? | project owner | P4 spec |

## 10. Out of scope

- No product implementation, training, new model, or threshold change.
- No change to the holdout, the scorer, the gate or the budget ledger.
- No change to the accept rule. RECOMMENDATIONS section 2 records that the strict rule is reported, not enforced.
- No pushes, pull requests or delegated work from this plan. Those need separate instructions.
