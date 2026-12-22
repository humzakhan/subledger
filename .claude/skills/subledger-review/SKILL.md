---
name: subledger-review
description: Use when reviewing a Subledger slice or diff (S-M0-nn), writing a review file under reviews/ (R-nn, F-nn-nn findings), or approving a commit. Gives the reviewer checklist: diff only in Owns, every REQ has a correctly named test that fails without the code, AC table matches tests, no weakened check, hard constraints (money, privacy, holdout, no pickle, lazy sklearn), cross-slice interfaces, determinism, nothing from M1. Load before you start a slice review, and never review your own work.
---

# Review a slice

A review finds what the builder could not see in their own work. It is a
different worker from the author, always (reviews/README.md rule 1). It checks
the diff against the slice file and the specs, not against taste. The format and
severities are in [reviews/README.md](../../../reviews/README.md); the template
is [docs/templates/review.md](../../../docs/templates/review.md).

## Set up

1. Get the exact commit SHA under review: `git rev-parse HEAD` on the slice
   branch, and the base. Review `git diff <base>..<sha>`. Why: an approval must
   name what it approved.
2. Read the slice file (Builds, Owns, Depends, Done when), the builder's
   hand-back and the REQs under Builds. Read the Contract section of the cited SPECs.
3. Run the checks yourself (AGENTS section 11) if the host allows it, and quote the
   output. If it does not, say "not run" and read the builder's quoted output
   critically instead.

## Checklist

Go in this order. Stop at the first blocker and report it.

1. **Owned paths.** `git diff --name-only` lists only paths under the slice's Owns.
   Any other file is a finding (blocker if it is a spec, scorer, gate or lock file).
2. **Every REQ has a test.** For each REQ under Builds: find the test
   `test_req_<spec>_<req>_<what>`, read it, and ask: would it fail if the code were
   deleted? A test that only checks the function exists, or that asserts what it
   just computed, is not a test (finding, major). A REQ whose AC test is missing is
   a blocker.
3. **AC table matches.** Each `AC-nnn-nn` line names a test that exists at that
   path with that name. The diff holds the tests the AC lines name and no others:
   an extra test (property, fuzz, parametrised matrix or "nice to have") is a
   finding (minor), and the fix is to remove it. A test helper is not an extra test.
4. **No weakened check.** Search the diff for removed or changed asserts, a new
   `skip`, `xfail`, a loosened threshold, a widened tolerance, a changed golden
   value, a new `noqa`, `type: ignore`, `Any` or `cast` without a reason. Each is a
   finding. A golden value changed from the spec's value is a blocker.
5. **Hard constraints** (AGENTS section 3):
   - Money is integer minor units plus currency. No float in a money field.
   - A `local_only` task's row text, labels and amounts appear in no output, log or
     error (REQ-013-35). Privacy refusal is code, exit 8.
   - The holdout and scorer boundary holds: only `scoring/evaluator.py` calls
     `holdout_read`; nothing answers "is this row in the holdout".
   - No pickle, joblib or `.npy` of objects. Paths stored relative to the project root.
   - `sklearn` imported lazily and only in `backends`.
   - No AGPL dependency; a new dependency has its licence recorded.
6. **Interfaces other slices consume.** File formats, function signatures and
   names that a spec fixes (for example `payee_key`, `select_threshold`, the
   artifact files of SPEC-009 section 1.3, `ProtectedStore`) match the spec
   exactly. A silent rename breaks the next slice.
7. **Deterministic outputs.** Queries have a total `ORDER BY`; sorted iteration;
   seeded RNG passed in; hashes do not contain absolute paths or timestamps.
8. **Nothing from M1.** No code for a REQ tagged `[M1]` or later, no extra command or
   flag, no entry point. Early work is scope creep and is a finding (minor, or
   major if it adds an attack surface).
9. **Read some real output.** Run or read one end-to-end example (synthetic) and
   look at the rows. Green tests are not proof (lessons item 8 in
   [subledger-course-correct](../subledger-course-correct/references/lessons.md)).

## Writing findings

- One finding per defect, in `reviews/R-nn-<name>.md`, IDs `F-nn-nn`. Never renumber.
- Each finding has: severity, claim (one sentence), evidence (path and line, REQ ID,
  command and output), fix, status `open`.
- Severity as in reviews/README.md: **blocker** breaks a hard constraint or contract;
  **major** a requirement is unmet or a test is missing or wrong; **minor** real but
  small; **nit** wording or style.
- State the scope: what you checked and what you did not.
- A claim without evidence is not a finding. Delete it.

## Closing

- **Fix critical and high only.** Blocker and major findings go back to the builder to
  fix. Minor and nit are recorded and may merge. Do not start another review round
  for them: no re-check loops. The coordinator confirms the blocker and major fixes
  from the diff.
- Approve an **exact commit SHA**: "Approved at `<sha>`". A later commit needs its
  own look at the changed files only.
- Do not fix the code yourself. A reviewer who edits the diff becomes an author.
- Record the review lesson for the coordinator to append to the
  [lessons log](../subledger-course-correct/references/lessons.md).
