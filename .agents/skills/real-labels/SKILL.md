---
name: real-labels
description: Build or refresh real-work category review queues and matcher label proposals, and summarize review status. Do not use to approve model predictions as gold.
---

# real-labels

Orientation: read [NORTHSTAR](../../../NORTHSTAR.md) first (Tickmark Open v0). This skill serves the **private real-data line**: anything trained on real rows stays local and never enters released weights (D-009, D-014). "GOAL bars" below means the [archived goal](../../../docs/archive/goal-2026-10-30.md).

Read [playbook](../../../docs/playbook.md), especially its shared skill execution
guard, and root AGENTS.md. Apply aggregates-only output and the holdout guard
before invoking anything. Refuse holdout paths/mixed roots without the explicit
release-gate `--allow-holdout` request; that future flag is not implemented by the
legacy commands below. Never open private files or review_holdout.csv in agent
context. Missing enforcement means stop, not bypass. Commands are source-inspected
WSL Python interfaces, not evidence of successful execution. No spend is authorized.

## Inputs and outputs

Require verified parser artifacts, work-only ledger manifest, taxonomy/rubric
version and user review audit. Produce private labels/review.csv, pair proposals,
label_source/reviewer-status records and aggregate pending/reviewed/rejected/
unresolved counts. Preserve prior reviewed labels and provenance on refresh.

## Existing interfaces and missing pipeline

Existing user-operated commands, from the repository root with approved local
PY and ROOT (see experiments/real-extract/LEDGERS.md):

```sh
"$PY" -I experiments/real-extract/ledger.py --root "$ROOT"
"$PY" -I experiments/real-extract/categorize.py --root "$ROOT"
"$PY" -I experiments/real-extract/match.py --root "$ROOT"
"$PY" -I experiments/real-extract/apply_review.py --root "$ROOT" --review "$REVIEW" --reviewer "$REVIEWER"
```

Ledger merges parser output; categorize writes categories.jsonl and review.csv
plus review_holdout.csv; match writes labels/matches.jsonl and match-report.json.
Apply-review records human_reviewed/reviewer and a review-history audit. These
commands load both splits and have no split/gate switch. Categorize can start a
local LLM and overwrite labels; do not run it as an automatic refresh. Do not
run these commands on a mixed root under this skill.

MISSING: guarded work-only queue/proposal refresh that preserves human decisions
and never touches holdout; unified label_source/reviewer-status schema and count
report; pair-review import plus independently sampled missed-link/negative
labels. Until built, hand the user the interface inventory only. User review
creates gold; model/rule proposals and reconciliation alone do not.

## Local user review tool

`python -m finlab.lab.review [--queue PATH] [--no-browser]` opens the local,
merchant-grouped work queue UI. `--stats` emits aggregate review progress only.
See [tool README](../../../src/finlab/lab/review/README.md) for explicit decisions,
keyboard controls, backups and stale-write refusal. Agents exercise this tool
only with the fictional fixture, never private queues. This resolves the user
review UI and queue progress interface; the refresh, provenance and pair-label
MISSING items above remain unresolved. The tool never opens holdout queues.
