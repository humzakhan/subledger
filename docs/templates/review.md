# R-nn <name>

<!--
Copy this file to reviews/R-nn-<name>.md. Use the next unused review number. Never
renumber or reuse an ID. Finding IDs are F-<review number>-<finding number>, for
example F-03-02 is the second finding in R-03.
Delete these comments before saving.
-->

- Review: R-nn
- Scope: what was reviewed (paths, slice IDs, spec IDs, commit or pull request)
- Reviewer: who (role and model or person). Must not be the author of the work reviewed.
- Author(s) of the work: who
- Date: YYYY-MM-DD
- Verdict: approve | approve with required fixes | reject
- Serves: OUT-nn, SPEC-nnn, S-Mx-nn

## Summary

Two to five sentences. What was checked, what was found, what must happen next.

## What was checked

A list. Include what was not checked, so the reader knows the limits.

## Findings

One block per finding. Order by severity, most severe first.

### F-nn-01 Short title

- Severity: blocker | major | minor | nit
- Claim: one sentence stating what is wrong or missing.
- Evidence: where and how it shows. Cite a path and line, a spec ID, a command and its
  output, or a test. A claim without evidence is not a finding.
- Fix: the change that would resolve it. Say who should make it.
- Status: open | fixed | accepted risk | rejected
- Resolution: required when the status is not `open`.
  - fixed: the commit, pull request or doc change that fixed it.
  - accepted risk: the RISK ID in `docs/risks.md` that now records it, and why it is
    acceptable.
  - rejected: the reason. A rejection without a reason is invalid.

## Severity scale

| Severity | Meaning |
|---|---|
| blocker | Breaks a hard constraint, an outcome or a contract. Do not merge. |
| major | A requirement is unmet or a test is missing or wrong. Fix before merge. |
| minor | Real but small. Fix soon. May merge with a recorded plan. |
| nit | Style or wording. Optional. |

## Sign-off

- Reviewer confirms all findings are closed (no `open`): yes | no
- Date closed:
