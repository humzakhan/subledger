# Published real-gold training integration

- Status: completed
- Written: 2026-10-30; retrospective implementation record
- Executor: Codex implementation sub-agent on Windows
- Size: M; requested budget 45 minutes

## Scope and decisions

Implement immutable statement-group real-train/dev assignment, tier/source
weights, real-class mapping, gold-primary and silver-secondary evaluation,
private model handling, baseline adapters and four example recipes.
No private inputs, holdout, Claude or network LLMs; no new test suite.

## Expected outcomes

The user supplied acceptance requirements before implementation. No separate
pre-registered plan was written; this retrospective record does not claim one.
Fictional verification should exercise deterministic group assignment, weighted
fit, mapping drops, tier separation, new merchants and private export refusal.

## Results and expected versus actual

| Requirement | Actual | Verdict |
| --- | --- | --- |
| Fictional end-to-end | 28 real-train plus 7 mapped fictional; 9 dev gold, 3 dev silver | Passed |
| Mapping and weights | 1 unmapped drop; source weight 0.3; tier weight 0.3; sum checked | Passed |
| Group separation | Deterministic repeat and no train/dev statement overlap | Passed |
| Private export | Refused | Passed |
| Existing model inference | Adapter authored; bundle absent in temporary root | Unverified |
| Real-data results | No private reads | Unverified |

## Verification and deviations

One temporary fictional end-to-end scenario was rerun while correcting authoring
and fixture issues. No suite was added. Optional lab-train dependencies were
synced from the frozen lock. Source diff and whitespace reviewed. E5 training,
existing bundle inference and release-gate execution were not run. The requested
branch already existed 69 commits behind origin/main, with no unique commits
or changes; it was fast-forwarded after the initial branch creation failed.
