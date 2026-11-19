# Where to look (agent index)

Lost? Read in this order: [NORTHSTAR.md](NORTHSTAR.md) → [ROADMAP.md](ROADMAP.md) → [STATUS.md](STATUS.md) → this
file → [AGENTS.md](AGENTS.md) (permanent rules). Then load the matching skill.

## Questions → files

| Question | Look here |
| --- | --- |
| What are we building and what counts as done? | [NORTHSTAR.md](NORTHSTAR.md) + [docs/northstar/](docs/northstar/03-acceptance.md) |
| Which milestone is active? | [ROADMAP.md](ROADMAP.md) |
| What works today, with which score? | [STATUS.md](STATUS.md) |
| Every benchmark number we have, internal and public | [docs/benchmarks.md](docs/benchmarks.md) |
| Why did we decide X? | [docs/decisions.md](docs/decisions.md) |
| Model strategy and why we fine-tune | [docs/models.md](docs/models.md) |
| What was tried, what worked, what failed | [notebook/](notebook/README.md) (`timeline`, `what-worked`, `what-failed`) |
| Plans with pre-registered expectations | [planning/plans/](planning/plans/README.md) |
| Run reports (results, costs, pilots) | [planning/reports/](planning/reports/) |
| How do we run the next fresh test? | [docs/fresh-tests.md](docs/fresh-tests.md) (`experiments/fresh/`) |
| Privacy, holdout, money and commit rules | [AGENTS.md](AGENTS.md) |
| Open questions for the user | [docs/questions.md](docs/questions.md) |
| Where are the final model weights Tickmark uses? | `F:/projects/finance-models-data/private/lab/models/final/` (`FINAL.json` lists sha256; private, never in the repo) |

## Code

Aggregate-only dataset profiling, comparison and merchant-grouped descriptor realism:
[package and CLI](src/finlab/lab/profile/README.md).

Work-only autolabel: [package and CLI](src/finlab/lab/autolabel/README.md),
[category guide](docs/category-guide.md).

| Area | Path |
| --- | --- |
| JSONL dataset registry, patch receipts, grouped sampler and leakage | `src/finlab/lab/data/` ([README](src/finlab/lab/data/README.md)) |
| Package (storage, PDF evidence, normalization, synth, release, bench scoring) | `src/finlab/` |
| Fictional benchmark (bench-v1), scoring, model list | `bench/`, `src/finlab/bench/` |
| Guarded work evaluation, adapters, bootstrap, baselines and aggregate reports | `src/finlab/lab/evaluate/` ([contracts](src/finlab/lab/evaluate/README.md)) |
| **Real-statement code parser and real eval** (aggregates only) | `experiments/real-extract/` |
| LLM training-data generator (v4 → v5.3) | `experiments/llm-gen-v4/`, `experiments/v52/`, `v53/`, `v53_full/` |
| Categorizer/matcher status scripts | `experiments/statement-trial/` |
| Schemas and configs | `schemas/`, `configs/` |
| Empty placeholders (not used yet) | `datagen/`, `eval/`, `train/`, `export/`, `baselines/` |

## Data on disk (`F:/projects/finance-models-data`, outside Git)

| Path | Holds | Rules |
| --- | --- | --- |
| `private/` | Real-statement analysis, labels, eval outputs | **Never open in agent context.** Aggregates only |
| `C:\Users\humza\Documents\Statements` | The user's original statements | Never open or modify |
| `synthetic/` | Fictional statements, all generator versions (~129 GB) | Old versions retired |
| `training/` | Training sets and downloaded adapters (`v53-full-20261029/adapter`) | Fictional only |
| `models/` | Base GGUFs, categorizers, encoder env | — |
| `bench/` | bench-v1 runs and predictions | Fictional |
| `runtime/` | llama.cpp build | One server, `--parallel 1` |

## Skills (`.agents/skills/<name>/SKILL.md`)

`python-engineering`, `data-collection`, `document-intake`,
`financial-normalization`, `dataset-curation`, `synthetic-statements`,
`evaluation-review`. Personas in `.claude/agents/` and `.codex/agents/` route to them.

## Holdout (never read, never tune on)

Latest 6 Amex statements and latest 3 periods per Tangerine account. Never
open `review_holdout.csv`. Opened once, at the end, to confirm a frozen model.

## Real-data workflow

Read [docs/playbook.md](docs/playbook.md). Load [real-eval](.agents/skills/real-eval/SKILL.md), [real-labels](.agents/skills/real-labels/SKILL.md), [train-mix](.agents/skills/train-mix/SKILL.md), or [release-gate](.agents/skills/release-gate/SKILL.md). These skills document missing guards/pipelines; they do not authorize jobs.

Local merchant-grouped category review: [tool and usage](src/finlab/lab/review/README.md).

Product metric: [chronological categorizer replay](src/finlab/lab/replay/README.md)
measures user questions and silent errors with immediate merchant memory.

Local weighted recipes, model manifests, ledger, plan decisions and release gate: [contracts and commands](src/finlab/lab/train/README.md). Worked fictional recipe and plan: `configs/lab/`.
