---
name: subledger-build-slice
description: Use when you pick up or build a Subledger slice (S-M0-nn), implement REQ-nnn-nn requirements, write pytest tests named by requirement, or prepare the hand-back note. Covers the order of work (check depends, read only the cited REQs, map REQ to test name, failing test first, owned paths only), the AGENTS section 11 checks (ruff, pyright, pytest, spec_check, lint-imports), the commit format and the hand-back template. Load this before writing any code for a slice, even a small one.
---

# Build a slice

A slice is one worker's brief. This skill is the order of work that keeps the
slice small, tested against the spec and easy to review. The rules live in
[AGENTS.md](../../../AGENTS.md) section 5 (pick up a slice), section 6 (tests by
requirement), section 11 (checks) and section 12 (git). This file adds the how.

## Steps

1. **Start the clock.** Run `date` and note the time. The hand-back reports actual
   elapsed minutes. Your slice file has a "Budget: N agent minutes" line. At 1.5
   times N, stop and report (see the `subledger-course-correct` skill). The
   coordinator then re-plans. It does not wait for the owner.
2. **Check `Depends`.** Every slice under "Depends" in the slice file must be
   merged (`git log --oneline` shows it). If not, stop, unless the milestone plan records an
   owner-authorised execution override. Then build against the pushed interface commits and the spec
   contracts. Merges still follow dependency order, each with its own review and a green Linux verify. Why: building on an
   unmerged slice means building on a contract that may still change.
3. **Read narrowly.** Read the slice file, then only the REQs under "Builds" and
   the Contract section of each SPEC it cites. Read the ADRs it names. Do not
   read the whole spec: it holds REQs for other slices and later milestones, and
   building those early is scope creep.
4. **Map REQ to test names before any code.** Write the table in
   [references/hand-back-template.md](references/hand-back-template.md) first.
   One row per REQ, with the test name `test_req_<spec>_<req>_<what>` and the file
   from the AC line. These are the tests you write, and no others (see "Write the
   minimum" below). The test docstring quotes the REQ line. Why: a REQ without a
   named test is the commonest defect found in review.
5. **Write the failing test first.** Run it and watch it fail for the right
   reason. Why: a test you never saw fail may test nothing. For anything with
   numbers in the spec (vectors, tables, thresholds), copy the golden values from
   the spec into the test before you write the function. The spec is the oracle.
6. **Write the smallest code that passes.** Follow `subledger-python` for style
   and `subledger-structure` for where files go. Create files only under "Owns".
7. **Need something outside Owns?** Do not edit it. Write it down for the
   hand-back and carry on with what you can finish. The coordinator owns
   `.claude/**`, AGENTS.md, CLAUDE.md, `docs/`, `plans/` and `reviews/`.
8. **Run the checks** (AGENTS section 11) and fix what they report:

   ```
   uv sync
   uv run python -m tools.check        # the one-command full check
   uv run ruff format --check
   uv run ruff check
   uv run pyright
   uv run lint-imports
   uv run pytest
   uv run python -m tools.spec_check
   ```

   Quote the real commands and the real last lines of output in the hand-back.
   A check you did not run is reported as "not run", never as passed.
9. **Check "done when" line by line** against the slice file and quote evidence
   for each line (a command and its output, or a test name).
10. **Hand back** with the template. Do not mark your own slice reviewed.

## Commits

Conventional Commits, with the slice as the scope (AGENTS section 12):
`feat(S-M0-04): add run store (REQ-001-07)`. Types: feat, fix, docs, test,
refactor, chore, ci, build, perf. Put the REQ IDs the commit serves in the
subject or body. Commit small and often: a test and the code that passes it are
one natural commit. Never commit secrets, models, datasets or run directories.

## What a tool already catches

You do not need to remember these. Run the checks and fix the report.

- Style, bare `except`, `print`, relative imports, banned APIs (`pickle`,
  `pandas`, global `random`): enforced by `ruff check`.
- Missing types, `Any` leaks, unused `type: ignore`: enforced by `pyright`.
- Wrong import direction, `sklearn` outside backends, `subledger.testing` in
  `src`: enforced by `lint-imports`.
- A REQ with no AC: enforced by `spec_check`.
- Float money fields: enforced by the money lint test (REQ-002-21).

## Write the minimum

Write exactly the tests the AC lines name, and no others (AGENTS section 6). One test
may hold several assertions for its REQ. Do not add property, fuzz, parametrised-matrix
or "nice to have" tests. A test helper (a fixture or a builder function) is fine. A
reviewer flags an extra test as a finding to remove. Why: every extra test is run on
every merge check and has to be read in every review.

## Rules a tool cannot catch

- A test must fail without the code. Delete the code mentally and ask what fails.
- Never weaken a test, check or threshold to get green (AGENTS section 6).
- A spec that is unclear is a spec bug. Report it. Do not guess the meaning and
  do not widen the scope.
- Fixtures are synthetic and say so (AGENTS section 8). No real client data.
