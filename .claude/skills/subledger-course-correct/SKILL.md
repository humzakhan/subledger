---
name: subledger-course-correct
description: Use when work on a Subledger slice is going wrong or surprising: a test fails twice, a number looks too good or too bad, you need a file outside Owns, the spec seems ambiguous or conflicts with another, a test or check seems wrong, you are tempted to skip, loosen or delete a check, or you are at 1.5 times the slice budget. Tells you when to stop and what to report. Also holds the lessons log of past mistakes (references/lessons.md). Load at the first sign of drift, and again before you hand back.
---

# Notice drift, stop, report

Most expensive mistakes in this project's predecessor were not hard bugs. They
were a worker who kept patching after the signal to stop had already appeared.
This skill lists the signals and says what to do. Stopping and reporting is a
correct result. A third patch on a guess is not.

## Stop triggers

Stop work on the subtask when any of these happens. Then write a report (see the
end) and wait for the coordinator. The coordinator re-plans and decides. It halts
for the owner only in the cases listed in the PLAN.

1. **The same subtask failed twice.** Do not make a third attempt. Re-read the
   REQ and its AC. Write down what you assumed, what you saw and what you tried.
   The report goes to a diagnosis step. After the diagnosis you get one more
   attempt, and no more (PLAN.md, "When a slice fails"). Why: two failures mean your model of the
   problem is wrong, and more patches build on it.
2. **A surprising number.** A metric far better or worse than the baselines,
   a score of 1.0, an empty result. First test the measurement itself on known
   inputs: feed the scorer rows whose answer you know and check it. The
   predecessor read a bad model out of an unparsed fenced-JSON reply (lessons,
   item 7). Suspect the ruler before the thing measured.
3. **You need a path outside Owns.** Do not edit it. Report it.
4. **Spec conflict or ambiguity.** Two documents disagree, or a REQ has two
   readings. Precedence is in AGENTS section 2. If it does not settle it, stop
   and report. Do not pick a side silently.
5. **A test seems wrong.** It may be. Do not change it to pass. Report the test,
   the REQ line and why you think they disagree.
6. **1.5 times the slice budget.** The budget is the "Budget: N agent minutes"
   line in your slice file. Report progress, the blocker and a revised estimate.

## Never do these

- Delete, skip (`pytest.mark.skip`, `xfail`), loosen or edit a test, check,
  threshold or the scorer to make it pass (AGENTS sections 6 and 7). Fix the
  code, or change the requirement through the spec process.
- Add a `noqa`, `type: ignore`, `Any` or `cast` to silence a tool without
  understanding the error. These hatches grew in the predecessor (lessons, item 10).
- Read holdout labels or scorer state "just to check" (AGENTS section 7).
- Hand back with a check unrun and call it passed.

## Done-when evidence is not proof

Green checks show the code meets the tests you wrote. They do not show the tests
were enough. Before you hand back:

- Look at real outputs. Print five rows of what your code produced (synthetic
  data only) and read them. Do they look right to an accountant?
- Run the code on an input with an edge: empty file, one row, missing column,
  a negative amount, a tie, a duplicate. Does it fail the way the spec says?
- Re-read each REQ line you built. Is each clause tested, or only the first?
- The predecessor passed all gates while rows were wrong (lessons, item 8).

## Reporting

Write the report in the hand-back format
([subledger-build-slice](../subledger-build-slice/references/hand-back-template.md)).
Say what was **not run** as "not run". Say what you do not know as "not known".
Include: the REQ, what you expected, what happened (command and output), what you
tried, and your best guess marked as a guess.

## The lessons log

[references/lessons.md](references/lessons.md) is the running list of mistake
classes, with the evidence for each. Read it once at the start of a slice.
The coordinator appends a line after each slice review. A class seen twice
becomes a check, not more prose.
