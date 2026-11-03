# Tickmark: the goal

Read this first. If you are lost, read [INDEX.md](INDEX.md) next, then
[STATUS.md](STATUS.md). Permanent rules (privacy, holdout, money) are in
[AGENTS.md](AGENTS.md).

## One sentence

Build **Tickmark**, a fully offline desktop app for an accountant. Four local
models turn client bank and card statements into a complete, categorized,
matched and **reconciled** ledger. Every model must be proven on the user's
**real** statements, not only on fictional data.

## The four models

| Model | Job in the app | Notes |
| --- | --- | --- |
| **Qwen3.5-9B** (main LLM) | Read statements the code cannot parse, clean merchant names, explain, Q&A via tool calls | LoRA fine-tune on fictional data only. Ships only if it clearly beats the 4B on real statements |
| **Qwen3.5-4B** (flash LLM) | Same jobs, for weaker machines | Trained first; it is the cheaper test of each idea |
| **Categorizer** (small local model) | Category for each transaction | Client memory → lookup → review-flagged ledger-aware model → ask with top-3 suggestions → remember the answer (D-011) |
| **Matcher** (LightGBM decision model) | Link transfers, card payments, duplicates so money is not double counted | Engineered pair features |

A **deterministic code core** owns arithmetic, signs, dates, reconciliation and
exports. Models never do the arithmetic. For banks the code already knows
(Amex, Tangerine), a code parser is the primary reader; it already reconciles
every real statement we have. LLMs handle layouts the code cannot read, and
messy text. See [decisions](docs/decisions.md) D-006.

## What "done" means (acceptance bars)

Proposed 2026-10-30, pending user confirmation. Real-data bars are measured
locally on the **work split** of the user's statements; the holdout is opened
once, at the end, for confirmation only.

| Model | Real-data bar (decides) | Fictional bar (smoke test only) |
| --- | --- | --- |
| 4B / 9B extraction | Row recall ≥ 0.98, precision ≥ 0.98, signed amount exact ≥ 0.99 on matched rows, ≥ 90% of statements reconcile in code, strict JSON ≥ 0.99 | 9B ≥ 0.86, 4B ≥ 0.81 headline; recall/precision ≥ 0.98 |
| 9B vs 4B | 9B ships only if its real score beats the 4B with separated CIs | — |
| Categorizer | On the user's reviewed real labels: auto-categorized precision ≥ 0.95 at coverage ≥ 0.70; the rest is asked | cat-1k L3 ≥ 0.79 |
| Matcher | On labelled real pairs: precision ≥ 0.99, recall ≥ 0.95 | F1 ≥ 0.99 |

A fictional score never counts as "done". The v5.3 4B scored 0.98 on fictional
data and 0% on real statements (see [STATUS](STATUS.md)).

## Current priority (2026-10-30)

**No training spend until the real-data benchmark exists and the plan is agreed.**

1. Make real statements the only test that decides. Build one real-data
   benchmark harness and one benchmark index ([docs/benchmarks.md](docs/benchmarks.md)).
2. Survey public benchmarks and datasets to compare against and to cover banks
   we have no statements for.
3. Decide the LLM's role given the code parser (fallback vs primary).
4. Only then fix the training data so fictional inputs look like real
   extracted text, and run one $4 pilot judged on real data.
5. User reviews `labels/review.csv` so the categorizer can be judged on real data.

## Out of scope

- Cloud inference on real statements; uploading anything real or real-derived.
- Authenticated banking or credential use.
- 27B or larger models in the app.
- New generator versions or training runs that are judged only on fictional data.

Follow the [real-data playbook](docs/playbook.md) for labels, eval tiers and mixed training.
