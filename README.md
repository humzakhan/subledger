# Subledger

Subledger trains small local models for accounting tasks, using your own data.
The models are at most 9B parameters and run on your machine.

> The big model designs, the small model works, and code decides.

Status: **M0 built (v0.x)**. The M0 foundation is in: the CLI, the core API,
storage, the synthetic task flow, scoring, and the MCP server (`research` and
`use` profiles). It is ready to try on synthetic data and on a real export
following the runbook. M1 and later are planned only
([plans/roadmap.md](plans/roadmap.md)).

## Install and try it

Needs Python 3.12 and [uv](https://docs.astral.sh/uv/).

```
uv sync --group dev --extra train --extra mcp --locked
uv run subledger doctor
uv run subledger commands
```

Extras:

- `train`: scikit-learn, for the baseline recipes.
- `cuda`: training on an NVIDIA GPU (Windows and Linux). It installs software under
  NVIDIA's terms, which you accept by installing it. Subledger does not bundle or
  redistribute that software
  ([ADR-022](docs/adr/ADR-022-cuda-wheel-licence-exception.md)).
- `mcp`: the MCP server (`subledger mcp serve --profile research` or `use`).
  It never exposes holdout rows, approval, promotion or budget changes.

Try a real export with [docs/exercises/real-export-runbook.md](docs/exercises/real-export-runbook.md).
Compare with a model you already have: [docs/exercises/replace-a-model-runbook.md](docs/exercises/replace-a-model-runbook.md).
Real client data stays on your machine and never goes in this repo.

## Give an agent the tools and a goal

A coding agent can build, check, run and score a pipeline with the MCP tools alone.

1. You make the project (`subledger project init`), put a task file in `tasks/<task>/task.yaml`, and put the source file
   inside the project. Carve real data yourself: an agent session refuses data that is declared real. It cannot tell when
   a real file is declared synthetic, so give the agent no path to real data.
2. Point your agent at the server. For Claude Code, save this as `subledger.json`:

   ```json
   {"mcpServers": {"subledger": {
     "command": "uv",
     "args": ["run", "--directory", "<this repo>", "subledger", "mcp", "serve", "--profile", "research"],
     "env": {"SUBLEDGER_PROJECT": "<your project>", "SUBLEDGER_AGENT": "1"}
   }}}
   ```

3. Give it a goal in plain words, with the task name and the file. No tool lists those. Block names are not needed:

   ```
   claude -p "<goal>" --mcp-config subledger.json --strict-mcp-config --tools "" --setting-sources "" --allowedTools mcp__subledger
   ```

   An example goal: "The task match-transfers has a file of synthetic cases at `<file>`. Build a pipeline for it, check it, run
   it and score it. Tell me whether it passed the gate."

   `--tools ""` takes away the shell and the file reader, and `--setting-sources ""` your own settings and hooks. The agent then
   has the Subledger tools only. These tools take a `project` path, so the agent can also reach another Subledger project on
   this machine if it knows the path.

The tools give no holdout row and cannot loosen privacy, change a gate or promote
(`tests/e2e/test_agent_path.py`). One recorded session, with what confused the agent, is in
[AGENT-SESSION.md](plans/match-and-pipelines/AGENT-SESSION.md).

## Why

Large models can do accounting tasks such as categorising a transaction or
reading a bank statement. They have four problems for this work:

- They cost money on every call.
- They are slow.
- They send financial data off your machine.
- They can change underneath you.

Small models fix all four, but a small model out of the box is bad at these
tasks. Subledger makes "small, local, and measurably better than simple
baselines on this narrow task" a repeatable process, and it proves the result
with numbers from real data (OUT-01). Matching a big model is a goal it
measures only where the big model may see the data. It is never assumed.

## Research

We compared 14 of Subledger's design decisions with published research, and recorded where it supports them, where it is mixed
and where no evidence was found. The [research library](docs/research/README.md) holds notes on 150 sources about training,
small models, measurement and agent safety. AI agents wrote the notes and other AI agents checked them against the sources. The
first design came before the library. Changes to training and measurement cite it. Some are built, such as replay and the small encoder. Others are specified only.

## The 60-second picture

```
 You / your accounting data                     A big model (optional)
        |                                         "the ML engineer"
        v                                                |
  +-------------+   task spec    +---------+             | drafts specs, plans,
  |  pick a     |--------------->| planner |<------------+ diagnoses failures
  |  preset or  |                +----+----+
  |  describe a |                     | plan + cost estimate
  |  task       |                     v
  +-------------+              you approve the plan and the budget
                                      |
                  label + verify -> train -> score on a locked holdout
                       |             |              |
                    checks        backend        scorer (code, not the big model)
                    (code)    (local or cloud)        |
                                      |               v
                                      |       gate passed? -> you approve promotion
                                      v               |
                              small local model <-----+
                              does the daily work
                              on your machine
```

Three roles, kept apart:

- **Big model designs.** Claude, or a coding agent such as Claude Code or Codex,
  acts as the ML engineer: it drafts task specs, picks recipes and models, runs
  experiments and diagnoses failures. It is optional. The common tasks ship as
  presets that need no engineer.
- **Small model works.** A model of 9B parameters or fewer does the daily work
  locally.
- **Code decides.** Deterministic checks, a locked holdout and a scorer that the
  big model cannot change decide whether a model is good enough. A human
  promotes, at a terminal or a confirmation dialog. How strong the protection is
  depends on the isolation tier, and every report states it (T0 convention, T1
  sealed, T2 isolated).

Two rules shape everything else:

- **Local first.** Real client data never leaves the machine unless you opt in,
  task by task. The code enforces this.
- **Real data decides.** Scores on synthetic data are smoke tests. A model is
  done only on a real holdout, and it must beat simple baselines, with a
  confidence interval.

## Who it is for

| User | Surface | When |
|---|---|---|
| Coding agents (Claude Code, Codex) | CLI `subledger <noun> <verb> --json` first, then the MCP server | M0 (CLI and MCP `research` and `use`), more tools from M1 |
| Developers | CLI and Python library | M0 |
| Accountants, bookkeepers, small businesses | Subledger Desktop: pick a preset, import your history, verify labels, train, use | M4 |

All surfaces call one core API. There is no logic in a surface. See
[docs/architecture/surfaces.md](docs/architecture/surfaces.md).

## Doc map

Read in this order.

| Path | What it is |
|---|---|
| [AGENTS.md](AGENTS.md) | Permanent rules for every agent. Start here if you are an agent. |
| [docs/agents/](docs/agents/) | Full rule text for AGENTS.md sections 4 to 11. Agents open one file when its trigger matches. |
| [docs/00-vision.md](docs/00-vision.md) | The 2-3 year picture and what Subledger will never be. |
| [docs/01-outcomes.md](docs/01-outcomes.md) | OUT-01 to OUT-08: what success means and how it is measured. |
| [docs/architecture/](docs/architecture/) | `overview.md` (layers, components), `data-flow.md` (task lifecycle, improve loop), `surfaces.md`, `training-backends.md`, `security-privacy.md`. |
| `docs/spec/` | SPEC-001 to SPEC-014. Contracts, requirements (REQ), acceptance criteria (AC). |
| [docs/adr/](docs/adr/README.md) | ADR-001 to ADR-015. Why each decision was made. |
| [docs/risks.md](docs/risks.md) | RISK-01 to RISK-14, with mitigations and owners. |
| [docs/glossary.md](docs/glossary.md) | Every term, defined once. |
| [docs/templates/](docs/templates/) | Templates for specs, slices, ADRs and reviews. |
| [plans/planning-brief.md](plans/planning-brief.md) | The decisions made with the owner. Source of truth for this planning run. |
| [plans/roadmap.md](plans/roadmap.md) | M0 to M7 with exit criteria. |
| `plans/M0-foundation/` | The M0 plan and slices (`PLAN.md`, `slices/`). Only M0 is planned to slice level. |
| [reviews/](reviews/README.md) | Review process and review files (R-nn). |
| [skills/](skills/README.md) | Planned agent skills (listed only). |
| [backends/](backends/README.md) | Training backend packages (planned). |
| [presets/](presets/README.md) | Preset packages (planned). |

## How agents should start

1. Read [AGENTS.md](AGENTS.md) and follow it.
2. Read `plans/planning-brief.md` and [docs/glossary.md](docs/glossary.md).
3. Open the slice file you were assigned in `plans/M0-foundation/`. It lists the
   REQ IDs you build, the paths you own and what must be merged first.
4. Read the SPECs and ADRs the slice cites.
5. Write tests named `test_req_<spec>_<req>_<what>`, then the code.
6. Never read or write the holdout or the scorer from an engineer role. Never
   put real data in this repo.

## History

This repo continues from `finance-models-lab` (the `finlab` CLI). Its full
history is kept: `git log 7ddbef7^` shows the finlab work, and commit
`7ddbef7` cleared its tree before the plan was merged in. The original repo,
`humzakhan/finance-models-lab`, is unchanged and still holds its experiment
branches. Lessons from it are in `plans/planning-brief.md` §4.

## Licence

Apache-2.0. See [LICENSE](LICENSE). No AGPL dependencies are allowed
([ADR-011](docs/adr/ADR-011-apache-2-no-agpl.md)).
