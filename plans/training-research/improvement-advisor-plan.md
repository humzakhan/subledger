# Improvement advisor plan

- Status: proposed. Not accepted. This document changes no spec, ADR, slice, code or test.
- Date: 2026-12-30
- Base: `origin/main` at `6de8fb8`
- Related: [RECOMMENDATIONS.md](RECOMMENDATIONS.md), [BUILD-PLAN.md](BUILD-PLAN.md), [SPEC-016](../../docs/spec/SPEC-016-replay-and-label-review.md), [SPEC-017](../../docs/spec/SPEC-017-stronger-classify-candidates.md), [ADR-030](../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md), [ADR-031](../../docs/adr/ADR-031-payee-intervals-and-cannot-tell.md), [SPEC-007 section 1.7](../../docs/spec/SPEC-007-scoring-gates-promotion.md)

No slice IDs are assigned here. The labels P1 to P6 are section numbers. The coordinator assigns real `S-Mx-nn` IDs when a slice is accepted.

## 1. Summary

The accuracy loop has been tuned on the same replay months for several rounds. Its gains have levelled off. The next work should make the evidence cleaner and the advice more specific before any new tuning.

This plan proposes six pieces, in priority order:

1. Dataset completeness, chronological support and a zero-example category audit.
2. A detailed look at filed errors and at correct-but-deferred rows.
3. Replay-aware, deterministic advice, built by extending the existing `improve` code.
4. Ranked human review of label suspects, with up to three category suggestions per row, "none" and "new category" answers, and correction feedback.
5. Checkpoint retention, as an optional and bounded prerequisite. Default: off.
6. Fresh later months, each used for one decision only.

Four metrics are reported separately: filing, accuracy, review and learning.

## 2. Planning and feature build

- **This document is planning only.** It trains nothing, spends nothing, changes no code and assigns no IDs.
- **Feature build is separate.** Each P1 to P6 becomes a slice only after the coordinator accepts it. Each slice then goes through its own spec, acceptance tests, build and review, as section 7 describes.
- **Existing or planned.** Each priority below says which parts already exist on `main` and which are planned.

## 3. Why the gains have plateaued, and the rule that follows

- Each replay month that informs a choice is used up a little. A setting, threshold or model picked because it scored well on a month is fitted to that month.
- Published work finds the same effect. Of 102 checkpoints, 38 looked more than 10% better on validation than on held-back data (`2606.11045`, see [RECOMMENDATIONS.md](RECOMMENDATIONS.md) R8).
- Once the same months decide every choice, a flat result is the expected outcome. More tuning on those months mostly finds noise.
- The plateau is not measured in this document. Results from any run stay out of this repository (section 8).

**Rule:** no more tuning on reused months. A month counts as reused once any design choice, threshold or setting was read from its results. New choices need fresh months (P6). Until then, work in this plan only adds measurement and advice, not tuning.

## 4. Priority order

### P1. Dataset completeness, chronological support and zero-example category audit

- **Status.** Planned. It extends REQ-016-42 and the SPEC-016 section 1.10 diagnostics, which exist on `main`.
- **Problem.** A replay is only as good as its months. A month may be incomplete, out of order, or too short in history. A category may appear in a replay month with zero earlier training examples.
- **Change.** Add a completeness report per replay month:
  - row counts and date coverage, with gaps shown;
  - a check that every training window ends before its test month starts;
  - the minimum earlier history each window has;
  - a category audit with two groups:
    - **missing:** categories with zero earlier training examples;
    - **rare:** categories counted in the existing frequency bins (0, 1, 2–4, 5–9, 10+, from SPEC-016 section 1.10).
- **Reuse.** Outcome counts for unseen categories already exist (REQ-016-42). The audit extends them. It does not replace them.
- **Output.** Aggregate counts and names only. Cells under five are suppressed, as in SPEC-016 section 1.10.
- **Stop rule.** A month that fails completeness is left out of the decision set, and the report says so. The report must not quietly drop it.

### P2. Filed-error and correct-but-deferred investigation

- **Status.** Planned. It uses the diagnostics that exist in SPEC-016 section 1.10 and REQ-016-38.
- **Problem.** The headline error hides two different costs. A filed error is a wrong answer the system accepted. A correct-but-deferred row is a right answer sent to review, which costs human time but no accuracy.
- **Change.** Split both groups by cause, using the existing diagnostics:
  - label history and ambiguity (SPEC-016 section 1.10);
  - neighbour support;
  - exact, normalised and fuzzy matching;
  - filing ties and uncertainty (REQ-016-38).
- **Output.** Counts by cause, with suppression. Dev rows and train rows only. Holdout rows are never read.
- **Stop rule.** If one cause explains most filed errors in a month, the report names it. It does not propose a fix in the same report. The fix goes through P3.

### P3. Replay-aware deterministic advice

- **Status.** Planned. The `src/subledger/improve/` modules (`symptoms.py`, `menu.py`, `diagnose.py`, `target.py`) and `menu.yaml` exist on `main`. Replay-aware rules do not.
- **Problem.** Today the owner reads several reports and decides the next step alone.
- **Change.** Extend the existing code in `src/subledger/improve/`. Do not add a second advisor. Each advice item must carry:
  - **evidence:** the aggregate numbers it used, with a reference to the report;
  - **next step:** one item from a fixed menu in `menu.yaml`;
  - **stop rule:** the condition under which the advice says stop, such as reused months, too few rows, or a "cannot tell" result (ADR-031).
- **Deterministic.** Rules live in code. No model writes advice text. Advice comes from the fixed menu. Document text never appears in advice (AGENTS section 8).
- **Spec reference.** These modules cite SPEC-018, and no SPEC-018 file exists in `docs/spec/` on `main`. The coordinator reconciles that reference from the code and tests before P3 starts.
- **Depends on.** P1 and P2 reports. Its advice may only point to a next step that the report supports.

### P4. Ranked human review of label suspects

- **Status.** Planned as S-M3-18, which waits for its dependencies. SPEC-016 section 1.6 and REQ-016-20 to REQ-016-23 specify the workflow. The `review_labels` option exists in `menu.yaml`. No `data review-labels` implementation was found in `src/` on this base.
- **Reuse.** Use the SPEC-016 section 1.6 workflow where it applies:
  - `data review-labels` writes the suspects and random rows in a shuffled order, with the model's label hidden;
  - `data review-apply` changes labels only through `data.correct`, and returns counts;
  - the review file and its suspect file stay under `data/<task>/label_reviews/`.
- **Change.** Each reviewed row shows up to three category suggestions, with no fixed limit on rows per batch. Use train and dev rows only. Keep random rows in each batch so the reviewer's judgement stays independent (RECOMMENDATIONS R5).
- **Answers the reviewer may give:**
  - the label is correct;
  - the label is wrong, and the correct known category is named;
  - none of the offered categories fit (**none**);
  - a category that does not exist yet (**new category**). This is a proposal only. It is never added to the category list automatically.
- **Correction feedback.** Corrections are stored as label review. They reach training only in a later build, and only after the owner accepts them. They never flow into the holdout.
- **Historical audit and ongoing review.** A one-time audit of old labels is a different activity from ongoing review of new rows. This plan sets no stop rule for a historical audit. Ongoing review is measured only as section 5 describes.
- **Measures.** Record, per batch: the share of proposed corrections the reviewer accepts, the number of corrections, and the time per reviewed row.
- **Depends on.** P2, for the same signals.

### P5. Checkpoint retention (optional, bounded prerequisite)

- **Default: off.** Retention stays off unless the owner turns it on. A replay or advice slice that does not need re-scoring must not depend on it.
- **When needed.** Only if P3 or P6 must re-score a past month without retraining.
- **Bounds.** When the owner turns it on, a fixed disk budget and a fixed number of kept checkpoints apply. Oldest removed first. Each kept checkpoint is listed in its run record.
- **Privacy.** A checkpoint trained on private rows is private data (RECOMMENDATIONS section 4). It stays `local_only`. Its contents never reach a log, an output or a report.

### P6. Fresh, untouched later months

- **Status.** Planned. It needs an owner decision on which months to set aside (section 10).
- **Problem.** Every decision in P1 to P4 must be checked on months it did not read.
- **Change.** Each fresh month informs exactly one decision in total. After that decision it counts as reused (section 3). Run history identifies which months have been read: each run record lists the months it used. The owner confirms only private facts that run history cannot show.
- **Role.** These months are replay evidence for choosing the advisor's and the model's next steps. They are not gate evidence. The locked holdout stays the only gate evidence (ADR-030 and AGENTS section 7). Agents see counts only.
- **Depends on.** The owner's confirmation of the fresh months. P1 checks that each fresh month is complete.

## 5. Four separate metrics

Report these four separately. Do not combine them into one score. Write each pass or fail rule before the run.

| Area | Question | Measure | Where it comes from |
|---|---|---|---|
| Filing | How many rows get a filed answer? | Filed rate at a fixed error, with "cannot tell" shown | ADR-031, SPEC-007 section 1.7 |
| Accuracy | Are filed answers right? | Error among filed rows, with intervals | SPEC-016 section 1.10 |
| Review | Does the queue help, and at what cost? | Share of proposed corrections accepted, number of corrections, time per reviewed row | P4 |
| Learning | Does a change help on months it did not read? | Paired difference from the reference, on fresh months only | P6 |

## 6. Roles, cost and verification

- **Orchestrator.** Coordinates only. Chooses the next slice, checks dependencies, assigns IDs and sends briefs. It does not write specs, code or reviews.
- **Scout.** Claude Haiku. Reads files, counts and inventories cheaply. Its output is a summary, never a decision.
- **Builder.** Claude Sonnet. Builds one slice on one branch, test first.
- **Verifier.** A reviewer who did not write the change. The current team rule is Claude Fable, never the author (as in S-M3-14). The verifier runs its own checks and does not rely on the builder's report.
- **Claude models only** for this project, by owner instruction. No other provider works on Subledger.
- **Cost.** Every paid or cloud job needs an explicit USD cap from the owner (AGENTS section 12). This plan starts none.

## 7. Build rules and checks for each slice

1. **Specs first.** Change or add the SPEC and its requirements in the same pull request as the code, with the reason in the description (AGENTS section 4).
2. **Acceptance tests first.** Write the tests the AC lines name, before the code. Name each test `test_req_<spec>_<req>_<what>`. Add no extra tests (AGENTS section 6).
3. **Dependencies.** Confirm every slice under "depends" is merged before starting. If not, stop and report it.
4. **Branch.** One branch from `origin/main` per slice (AGENTS section 12).
5. **Merge.** One tested pull request at a time. The next starts only after the last is merged.
6. **Owner inputs.** Ask only the items in section 10, and only when the slice reaches them.
7. **No training in planning.** This plan and its reviews train nothing and spend nothing.
8. **Holdout.** Engineer and experiment agents never read or write holdout labels, per-row holdout outputs, scorer state or the budget ledger (AGENTS section 7).
9. **Privacy.** No real client data in this repository, its issues, its pull requests or its logs. Document text is untrusted data (AGENTS section 8).

**Proposed owned paths.** To be confirmed by the coordinator when each slice is accepted.

| Priority | Proposed owned paths |
|---|---|
| P1 | `src/subledger/replay/` (completeness and category audit modules), `tests/replay/` |
| P2 | `src/subledger/replay/diagnostic_*.py`, `tests/replay/test_diagnostic*.py` |
| P3 | `src/subledger/improve/**`, `menu.yaml`, matching tests |
| P4 | label review code under `src/subledger/data/`, `tests/data/test_label_review.py` (named in AC-016-22) |
| P5 | run-store retention code, only if the owner enables it (path to be chosen by the coordinator) |
| P6 | no code. Run-record metadata only |

**Shared checks (AGENTS section 11).** Every slice runs the same list before hand-off:

```
uv sync
uv run python -m tools.check        # the full check
uv run ruff format --check
uv run ruff check
uv run pyright
uv run lint-imports
uv run pytest
uv run python -m tools.spec_check
```

For documents only, the check is by hand: every cited ID exists, every relative link resolves, and no placeholder text remains outside "Open questions".

## 8. Privacy and what this document leaves out

- No run results, row examples, category lists from real data, or machine details appear here. Those stay in the owner's local records.
- Every number in this plan is either a rule from the existing specs or a figure from the published research cited in [RECOMMENDATIONS.md](RECOMMENDATIONS.md). Any figure from a real run must be added only as an aggregate, under the suppression rule, and only by the owner.

## 9. Slice dependencies

```
P1 completeness and zero-example categories
  |
  +-- P2 filed errors and deferred rows --+-- P3 deterministic advice
  |                                         |
  |                                         +-- P4 ranked suspect review
  |
  +-- P6 fresh months (needs P1 checks)    P5 checkpoint retention (default off; only if P3 or P6 needs re-scoring)
```

Specs come first for each slice. Acceptance tests come next. Code comes last.

## 10. Open questions

Owner inputs are limited to these four kinds. Each is asked only when it arises.

| Input | Owner | Needed when |
|---|---|---|
| Additional data locations, if a slice needs data the repository does not already reference | project owner | the slice reaches that data |
| Ambiguous policy decisions, if a slice meets one that the specs do not settle | project owner | the slice meets it |
| Fresh months: which later months are set aside, and confirmation of any private facts that run history cannot show | project owner | before P6 starts |
| Optional retention: whether to turn P5 on, and if so its disk budget and checkpoint count (default off) | project owner | only if P5 is wanted |

Not owner questions: assigning slice IDs, and reconciling SPEC-018 from code and tests before P3. The coordinator handles both.

## 11. Out of scope

- No product implementation, training, new model, or threshold change.
- No change to the holdout, the scorer, the gate or the budget ledger.
- No change to the accept rule. RECOMMENDATIONS section 2 records that the strict rule is reported, not enforced.
