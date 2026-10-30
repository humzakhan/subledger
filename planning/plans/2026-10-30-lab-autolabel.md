# Bounded work-only autolabel

- Status: completed
- Written: 2026-10-30
- Executor: implementation sub-agent

## Problem and decisions
Build a resumable local label pipeline reusing lab registry, review, and legacy
candidate logic. Independent model prompts; human review alone creates gold.

## Scope and constraints
Only fictional execution on Windows, no Claude invocation, no private reads,
no new test suite. Hard row, byte, prompt and call bounds.

## Expected outcomes (pre-registered)
One fictional exercise completes snapshot, fake labels, blind review import,
immutable registry publication and zero-call resume. Holdout is refused.

## Procedure and acceptance
Read contracts, author pipeline and guide, review diff, run one temporary
fictional end-to-end exercise. Fix material failures before commit/push.

## Deliverables
Package, guide, review compatibility, documentation, pushed task branch.

## Results
Temporary fictional fixture exercise (Windows, uv run --quiet python; no test
suite added) completed: 22 work rows, 13 groups, 28 fake calls, zero cached
resume calls. Includes four extra fictional transfer rows added to the fixture
ledger to exercise one unique and two ambiguous candidates. Imported three pair
decisions and 22 category decisions. Published silver before import, then 22
gold rows after explicit fictional review. Registry row loading and identical
immutable republishing succeeded. Mixed holdout ledger was refused before export.
Blind audit: 13 reviewed groups, zero seeded-fixture errors, rule-three 3/13
(descriptive only). No private reads, Claude invocation, model or training run.

| Expected | Actual | Verdict |
| --- | --- | --- |
| Fictional pipeline and review import | 22 rows, category and pair import | met |
| Zero-call resume | 0 calls | met |
| Immutable registry publish | v1 silver, v2 gold, repeated v2 identical | met |
| Holdout refusal | mixed ledger rejected | met |

Source review and git diff --check accompanied the bounded fictional exercise.
No independent Claude review: this task explicitly forbids invoking Claude.
Real-data behavior, real label quality, Claude JSON envelopes/timeouts and
large-scale resource behavior remain unverified. Existing training intentionally
refuses silver and work-split training; publication does not authorize split
reassignment. Pair review is a separate CSV contract, not the category UI.
