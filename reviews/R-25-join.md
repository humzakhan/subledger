# R-25 Join of `main`, the accuracy loop and the pipelines branch

- Review: R-25
- Scope: `c7a82d3`, `beb91a7` and `75281d6`, then the fixes and the joins of S-M3-13 and S-M3-02 up to `ad4cd25`
- Reviewer: one reviewer, Claude Opus 5.6, both rounds. Not the author.
- Author(s) of the work: the merge agent, Claude Sonnet 5.6. The coordinator wrote the fix of F-25-06.
- Date: 2026-12-29
- Verdict: request changes, then approved at `ad4cd25`
- Serves: SPEC-007, SPEC-013, SPEC-015, SPEC-016, SPEC-018 (draft), ADR-028

## Summary

The join is safe on the holdout, the quota, replay records and existing Classify runs. One blocker came in with the accuracy loop: its
target check printed class names of a `local_only` task. It is fixed, and no other path was found.

## What was checked

- One path before the charge for `eval_run` and `holdout_evidence`. A used-up quota is refused before any chain check.
- Replay records are refused by evaluation, report, promotion and prediction, for both shapes.
- Champions built by both parents still predict the same.
- A `local_only` task with planted class names, through about 20 CLI and MCP calls. `eval report` and `replay run` were read, not run.
- An unchecked member cannot be scored: the loader uses only members from the manifest that the scorer walked.
- 22 breaks in round one. 18 were caught, 3 are findings below, and 1 gave no result because torch was not installed.
- The merge agent ran the full suite without GPU at `ad4cd25`: 505 passed, 18 skipped. One timeout under load and three modules with an
  import error passed when they ran alone.

Not checked:

- The reviewer did not repeat the full suite at `ad4cd25`, and did not run GPU tests. The coordinator ran those at `5ed9800`.
- `SCORER_VERSION` is now 4. An old champion needs a new evaluation and promotion, by the existing rule.

## Findings

### F-25-01 The target check prints class names of a `local_only` task

- Severity: blocker
- Claim: `run start`, `improve diagnose` and the MCP tool `improve_diagnose` returned both planted labels.
- Evidence: `src/subledger/improve/symptoms.py:72` at `75281d6`.
- Fix: leave the names out for `local_only`.
- Status: fixed
- Resolution: `5ed9800`, `tests/improve/test_privacy.py`.

### F-25-02 No test covers the artifact check in `holdout_evidence`

- Severity: minor
- Fix: change an artifact after `eval run`, then ask for a comparison.
- Status: fixed
- Resolution: `64ba62c`, `test_req_007_47`.

### F-25-03 No test covers two sibling checks

- Severity: minor
- Fix: call `verify_manifest` on a changed sibling, a missing sibling and a junction.
- Status: fixed
- Resolution: `f70ea85`, `test_req_009_15`.

### F-25-04 `improve diagnose` offers a call that always fails

- Severity: minor
- Claim: it offered the lookup for a pipeline run, which has no ladder model.
- Fix: mark it as blocked.
- Status: fixed
- Resolution: `5eeea02`, `test_req_018_09`.

### F-25-05 A chain accepts a joined member that it cannot verify

- Severity: nit
- Claim: freezing worked, and only the later check refused it.
- Fix: refuse it when the chain is frozen.
- Status: fixed
- Resolution: `4e8bf58`, `test_req_015_06`.

### F-25-06 The chain loader reads its steps again without a comparison

- Severity: nit
- Claim: a `chain.json` changed in the instant after the check could run other settings, with listed members only.
- Evidence: `src/subledger/pipelines/chain.py:232` at `ad4cd25`.
- Fix: compare the hash of the bytes that are used.
- Status: fixed
- Resolution: the commit that adds this file, `test_req_015_06_the_loader_refuses_steps_changed_after_the_check`.

## Sign-off

- Reviewer confirms all findings are closed (no `open`): F-25-01 to 05 by the reviewer. F-25-06 by the coordinator, who wrote that fix.
- Date closed: 2026-12-29
