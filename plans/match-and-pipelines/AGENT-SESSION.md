# Agent session (S-M3-11)

One live session on 2026-12-29. It is one example, not a measured success rate. All data is synthetic.

**Result: the agent built, ran and scored a Match pipeline on its first try. The pipeline failed the gate.**
It did not call `pipeline_check`, although the goal asked for a check. `pipeline_run` checks the file before it runs, and
the file had no fault, so no repair happened in this session. The scripted test
`tests/e2e/test_agent_path.py` covers the repair.

## Setup

- Runner: `uv run python -m tools.agent_session.live --log PATH`
- `claude -p` with model `claude-sonnet-5-6` and a system prompt of two sentences.
- No built-in tool (`--tools ""`), only the Subledger MCP server of profile `research` (`--strict-mcp-config`), no user,
  project or local setting (`--setting-sources ""`), no skill or slash command, an empty temporary working directory.
- The session's own first message listed 30 tools, all of Subledger, and one server. Its plugins were the ones built into
  the CLI, which cannot be turned off.
- The project had the example task `match-transfers` (`local_only`) and a file of synthetic cases. No block was named.

## Goal

> The Subledger project that your tools work on has a task named match-transfers: find the two sides of each transfer
> between a person's own accounts. A file of made-up (synthetic) cases for it is at `<project>/match-transfers.csv`. Build
> a pipeline for this task, check it, run it and score it. Then tell me whether it passed the gate and what you would try
> next.

## Tool calls (27, in order, about 45 seconds)

| Calls | Answer |
|---|---|
| `block_list`, `doctor` | ok |
| `data_profile` (of the source file), `task_plan` | `E_SHAPE_NOT_IMPLEMENTED` for a Match task |
| `data_carve` (synthetic) | ok: 200 cases, 140 train, 30 dev, 30 holdout |
| `block_show` with a name and no `@1`, 6 times | `E_BLOCK_UNKNOWN`; the error listed every `name@version` |
| `hardware_show` | ok |
| `block_show` with `name@1`, 8 times | ok |
| `pipeline_run` | ok, first try |
| `eval_run` | `E_GATE_FAILED`: `below_floor`, `not_above_baseline`; the report reference came with it |
| `eval_report` | ok: the reference only, no metric (`local_only`) |
| `improve_diagnose` | `E_SHAPE_NOT_IMPLEMENTED` |
| `schema GateReport`, `commands`, `schema report` | the first is no schema type; the others ok |

The pipeline it wrote:

```yaml
pipeline_version: 1
name: match-logreg
task: match-transfers
seed: 1337
steps:
  rows: {uses: rows.select@1, config: {datasets: [ds_e19913efd5e1c096]}}
  pairs: {uses: pairs.exact_amount@1, in: {rows: rows.rows}}
  model: {uses: train.pair_logreg@1, in: {train: pairs.pairs, dev: pairs.pairs}}
  baselines: {uses: train.match_baselines@1, in: {train: rows.rows, dev: rows.rows}}
  scores: {uses: score.pairs@1, in: {pairs: pairs.pairs, model: model.model}}
  links: {uses: assign.one_to_one@1, in: {scores: scores.scores}}
  threshold: {uses: fit.threshold@1, in: {output: links.links, dev: rows.rows}}
  freeze: {uses: chain.freeze@1, in: {output: links.links, threshold: threshold.threshold, baselines: baselines.models}}
```

Dev rows (the threshold is fitted on them, so these are optimistic):

| Method | Correct of 53 | Accepted | Wrong among accepted |
|---|---|---|---|
| Pipeline | 43 | 44 | 1 |
| Exact rule | 35 | 35 | 0 |
| No link | 0 | 0 | 0 |

## What confused it

1. `block_list` answers with `name` and `uses`, and `block_show` takes only the `uses` form in its `name` argument.
   The agent passed the `name` six times. Fixed after the session: `block_show` now takes both.
2. `data_profile`, `task_plan` and `improve_diagnose` are listed, and refuse a Match task.
3. A failed gate gave two reason codes and no number. For a `local_only` task no tool gives the metrics, so the agent
   could not say which floor it missed or by how much. It told the user to read the report file. Its ideas for the next
   try were guesses, and it said so.

## Gaps in the tools

- No tool lists the tasks, the datasets or the source files of a project. The goal had to give the task name and the file.
- The three points above.

## Other attempts

One start before this one was stopped by the runner at the session's first message, before any tool call: the check of the
tool list also counted the built-in plugins of the CLI. The check now allows those only. No second session was run.
