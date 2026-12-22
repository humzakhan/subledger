# R-GATE-opus: M0 gate review

- Reviewer: Claude Opus 5.5 (fresh gate reviewer, medium effort, fast off)
- Target: `origin/int/M0-C` at `97805ae` (main `6d44bdc` plus integration C)
- Date: 2026-12-22

## Verdict

**Pass with fixes.** The owner can start testing now.

M0 is built: all nine slices are merged, all 115 M0 REQs have a named test, the architecture matches the ADRs, and no
M0-due spec question is open. One major finding needs an owner decision. It does not block testing. Three minor
findings are paperwork the coordinator closes.

Gate parts still open, as the plan expects:

- Part 1: the `python -m tools.check` result on Linux is being run elsewhere. This review did not run it.
- Part 2: the owner-run real number is owner-only and not done yet.
- Part 3: the agent session fixture is recorded at `97805ae`. The REQ-004-23 test still needs its run on a fresh Boat verify VM.
- Part 4: `docs/exercises/statement-extraction-paper.md` exists. Its content was not reviewed here.

## Findings

### F-GO-01 (major): a MUST of REQ-004-23 was widened without an owner record

- File: `docs/spec/SPEC-004-shapes-and-recipes.md` (commit `424ad2c`, the REQ-004-23 line and the section 1.7 exit-code list)
- Failure: the coordinator changed REQ-004-23 to accept an exit-2 `E_VALIDATION` agent line when the next line
  repeats the command and succeeds. `tests/e2e/test_agent_session.py` now accepts that log. PLAN.md "When a slice
  fails", step 4, puts a change to a MUST in a REQ under owner halt. The branch has no owner approval. The recorded
  fixture (`tests/e2e/fixtures/agent_session.jsonl`) has no retry line, so the widening was not needed for this session.
- Smallest fix: the owner either approves the wording in writing (a line in the run ledger or an ADR note), or the
  coordinator reverts the REQ-004-23 widening and the `_recovered_log` case. The `REQ-013-39` money help can stay.
- Owner: project owner.

### F-GO-02 (minor): README says there is no code and has no install line

- File: `README.md:8-10`
- Failure: the README says "Status: planning (v0.x)" and "There is no application code yet." An owner who starts
  there finds no install command, no pointer to the runbook and no mention of the `train` and `mcp` extras.
  `subledger mcp serve` without the `mcp` extra exits 2 with an install hint (`src/subledger/surfaces/launcher.py:15`),
  which is correct but unexpected.
- Smallest fix: replace the status lines with "M0 built" and a three-line quick start:
  `uv sync --group dev --extra train --extra mcp --locked`, a link to `docs/exercises/real-export-runbook.md`, and
  `uv run subledger commands`.
- Owner: coordinator (README is coordinator-owned).

### F-GO-03 (minor): five slice reviews are not on main

- Files: `reviews/R-10-s-m0-10.md`, `reviews/R-13-s-m0-13.md`, `reviews/R-14-s-m0-14.md`, `reviews/R-15-s-m0-15.md`,
  `reviews/R-INT-A.md`
- Failure: they exist only on the `origin/review/*` branches. `reviews/` on main ends at R-09. The definition of done
  says each slice is merged with its review closed. A reader of main cannot see that S-M0-10, 13, 14, 15 and INT-A
  were reviewed.
- Smallest fix: merge the five review branches into main, with each finding's status set.
- Owner: coordinator.

### F-GO-04 (minor): spec and slice statuses were not moved to built

- Files: `docs/spec/SPEC-001` to `SPEC-004`, `SPEC-006`, `SPEC-007`, `SPEC-009`, `SPEC-013` (each `- Status: accepted`);
  `plans/M0-foundation/slices/S-M0-*.md` (each `- Status: planned`)
- Failure: PLAN.md "Definition of done for M0" says the M0 specs move to `built` in the commit that merges the last
  slice. None did.
- Smallest fix: one coordinator commit that sets the eight specs to `built` and the nine slices to `merged`.
- Owner: coordinator.

## What was checked

1. **Slices merged.** PRs #1 (S-M0-01), #3 (03), #4 (09), #5 (04), #6 (07), #7 (10), #8 (13), #9 (14) and #12
   (15-fix) are on main, plus integrations INT-A (#10), INT-B1 (#11) and INT-B2 (#13).
2. **REQ to test.** Every REQ in the nine `Builds` lists (115) has a `def test_req_<spec>_<nn>_*` under `tests/`.
   None is missing. Only the REQ-004-23 test was read in depth (F-GO-01). The other tests were not read for strength.
3. **Owner flow.** The runbook commands match the CLI catalog (`--project`, `--task`, `FILE`, `--provenance`,
   `--resume`, `--dataset`, `--run`). The carve maps `amount` plus `currency` into money (`src/subledger/data/mapping.py:30`).
   The report goes to `runs/<run_id>/report.md` and `report.json` (`src/subledger/scoring/report.py:129`). The
   `subledger` script points at `subledger.surfaces.launcher:main`, which routes `mcp serve` and passes everything
   else to the CLI. `python -m subledger mcp serve` goes to the CLI, as SPEC-013 states.
4. **Architecture.** The import-linter `layers` contract has `subledger.surfaces` on top, then `cli`, `api`, as
   SPEC-001 section 1.3 orders them. `cli_surface` forbids every package except `api` and `core`, as SPEC-001 states.
   `sklearn` is allowed only in `backends`. `core` imports no I/O library.
5. **MCP boundary.** `TOOLS` holds the eight M0 tools of SPEC-013 section 1.9 (`predict` in `use`, seven in
   `research`). `model.promote`, `approval.issue` and `ledger.show` are excluded (`mcp_manifest.py:9`). The server
   sets `SUBLEDGER_AGENT`, so a real carve over MCP is refused with exit 6 (`data/holdout.py:168`).
6. **Open questions.** Q-013-4 and Q-013-5 were due in M0 and both are resolved. No other `Due: M0` or
   "before the M0 gate" question is open.

Not checked: no install, test, check or build was run on this host (shared-host policy). Test strength beyond
REQ-004-23, the paper exercise content and determinism claims were not reviewed.

## What the owner should try first

1. `uv sync --group dev --extra train --extra mcp --locked`, then `uv run subledger doctor` and `uv run subledger commands`.
2. Run the synthetic flow in a scratch directory: `project init`, `python -m tools.synth_classify`, `data carve
   --provenance synthetic`, `run start`, `eval run`, `predict run`, `model promote` (expect exit 4).
3. Run `uv run subledger mcp serve --profile research` from an MCP client and list the tools. Check that no
   promote tool appears.
4. Then follow `docs/exercises/real-export-runbook.md` with your own export (gate part 2).

## Lesson for the log

A REQ loosened to make an agent session pass is an owner-halt change, even when the coordinator writes it as a
spec edit. Record the owner's approval next to the commit.
