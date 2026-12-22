# Reviews

Reviews are how this project finds problems before they become code. A review is a
file in this directory, named `R-nn-<name>.md`, written from
[docs/templates/review.md](../docs/templates/review.md).

## What gets reviewed

| What | When | Required |
|---|---|---|
| A set of docs (specs, ADRs, plans) | Before specs move from `draft` to `reviewed` | Yes |
| A slice | Before it merges | Yes |
| Changes to the scorer, checks, gates, budget ledger or protected-store code | Every time | Yes, by someone other than the author |
| A milestone exit | At exit | Yes, an independent gate review |
| An incident or near miss | After it | As needed |

## Rules

1. **Independence.** The reviewer is not the author. For gate reviews, the reviewer
   uses a different model or person than the slice reviewer where possible.
2. **Evidence.** Every finding cites evidence: a path and line, a spec ID, a command
   and its output, or a test. A claim without evidence is not a finding.
3. **IDs.** Reviews are `R-nn`. Findings are `F-nn-nn`, where the first number is the
   review. IDs are never renumbered or reused.
4. **Scope is stated.** A review says what it checked and what it did not.
5. **No self-approval.** An author does not close a finding as `fixed` on their own
   work without the reviewer confirming.

## Finding lifecycle

```
            +------+   fix made, reviewer confirms   +-------+
 reported ->| open |-------------------------------->| fixed |
            +--+---+                                 +-------+
               |
               +--- owner accepts residual risk ---> accepted risk
               |        (adds or extends a RISK-nn in docs/risks.md,
               |         with the finding ID and the reason)
               |
               +--- reviewer or owner disagrees ---> rejected
                        (a written reason is required)
```

| Status | Meaning | Requirement |
|---|---|---|
| open | Reported and not resolved | Default on creation |
| fixed | The fix is merged and the reviewer confirmed it | The commit, pull request or doc change is named in the resolution |
| accepted risk | The problem is real and will stay | A RISK entry in [docs/risks.md](../docs/risks.md) cites the finding, with mitigation and owner. `spec_check` fails a RISK without a mitigation |
| rejected | The claim is wrong or out of scope | A written reason. A rejection without a reason is invalid |

A review is **closed** when no finding is `open`, except at a milestone gate (see below). A slice does not merge, and a spec
does not move to `reviewed`, while a `blocker` or `major` finding is `open`.

## Milestone gate exit

A milestone exit has one independent gate review. Each blocker and major finding is fixed, and the reviewer confirms the
fix once. Each minor and nit finding is recorded as an open question with an owner, in the plan's open items. Minor and nit
findings do not block the milestone from closing. This is the only case where a review closes with findings still open. A
slice review and a spec review keep the rule above.

## Severity

| Severity | Meaning |
|---|---|
| blocker | Breaks a hard constraint, an outcome or a contract. Do not merge. |
| major | A requirement is unmet, or a test is missing or wrong. Fix before merge. |
| minor | Real but small. May merge with a recorded plan. |
| nit | Style or wording. Optional. |

## What to look for

Beyond correctness, reviewers check against the hard constraints in
[AGENTS.md](../AGENTS.md): model size cap, privacy enforcement in code, holdout and
scorer isolation, money as integer minor units, budget reservation, no AGPL, document
text kept out of instruction position, and real data deciding.

For specs and docs, they also check that every requirement is one testable line, every
REQ has an AC, every ID cited exists, and no number is invented.

## Files

Review files are added here as `R-01-<name>.md`, `R-02-<name>.md` and so on. There are
none yet.
