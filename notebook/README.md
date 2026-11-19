# Tickmark project journal

A factual, append-only log of the Tickmark work: the datasets and public sources
found, the techniques tried, what worked and failed (with numbers), and every
change of direction and why. Tickmark is the offline accountant app built on two
fine-tuned LLMs (Qwen3.5-9B and Qwen3.5-4B), a matcher and a categorizer; see
[`docs/models.md`](../docs/models.md) for the model strategy.

This journal records what happened. It does not replace the pre-registered plans in
[`planning/plans/`](../planning/plans/README.md), which hold the full expected-vs-actual
tables. Link to them; do not copy them.

## Files

| File | Holds |
| --- | --- |
| [`timeline.md`](timeline.md) | Dated log, oldest first: milestones, direction changes, decisions |
| [`datasets-and-sources.md`](datasets-and-sources.md) | Every dataset/source: URL, licence, version, contents, how we used it |
| [`techniques.md`](techniques.md) | Every technique tried, result, verdict, evidence |
| [`what-worked.md`](what-worked.md) | Short bullets: result with numbers, and the lesson |
| [`what-failed.md`](what-failed.md) | Short bullets: result with numbers, and the lesson |

## Append-only rules

1. Append, never rewrite. Do not edit or delete an existing entry's facts. To correct
   one, add a new dated entry that says what was wrong and links the old one. Typo and
   broken-link fixes are the only in-place edits.
2. Facts only, each traceable. Every number cites a source file path or a commit SHA.
   Write `unknown` where a fact is not available. Never estimate or round up.
3. Separate evidence from interpretation. State the measured result first, then the
   lesson. Say which population a metric covers (synthetic, external synthetic, rendered
   public names, real). Synthetic metrics are not real-statement performance.
4. Record failures and abandoned work the same way as successes. Negative results are
   evidence.
5. No private content. Never write real statement text, real merchant names taken from
   statements, amounts, or account details. Aggregates and counts only. Never open
   `F:/projects/finance-models-data/private/**` or the user's Statements folder to
   write an entry.
6. Do not claim an experiment passed that its plan marks failed. Quote the plan's
   verdict.
7. Local-only artifacts (under `F:/projects/finance-models-data/`, or uncommitted files in
   `experiments/statement-trial/`) are not in this repo. Cite them by path and mark them
   `local, not in repo`.

## How to add a dated entry

1. Add the entry at the **end** of `timeline.md` using this template (ISO date,
   oldest first):

   ```markdown
   ### YYYY-MM-DD: short title
   - **Who:** agent/model and task or thread id.
   - **What:** what was done or decided.
   - **Why:** the reason, or `unknown` if not recorded.
   - **Outcome:** measured result with numbers, or `in progress`.
   - **Next:** the next step and its owner (mirror it on the
     [ROADMAP Now board](../ROADMAP.md#now-live-board-edit-in-place)).
   - **Links:** commit SHAs, plan files, report paths.
   ```

2. If the work used a new dataset or source, append a row or section to
   `datasets-and-sources.md`.
3. If it tried a technique, append a row to `techniques.md` with a verdict of `works`,
   `failed` or `untested`, and the evidence.
4. Append a bullet to `what-worked.md` or `what-failed.md` (or both) with the number and
   the lesson.
5. Commit only `notebook/**` for a journal-only change.

Agents: do this after any experiment, direction change or new source.
