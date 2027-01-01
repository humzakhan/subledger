---
name: subledger-improve
description: Use when someone asks what to try next for a finished Subledger run or monthly replay, for example why it files too few rows or files wrong ones. Covers `improve diagnose`, who may do each step, the paired replay for reranker confidence, reused and fresh months, and when to stop.
---

# Improve a run or a replay

This skill is for helping with a user's project. It grants no authority.
[AGENTS.md](../../../AGENTS.md) wins if the two disagree. The rules of the advice are
[SPEC-018](../../../docs/spec/SPEC-018-improve-target-check.md).

1. Read the advice. It reads only and trains nothing.
   `subledger improve diagnose --task TASK --run RUN_ID --project PATH --json`, or the MCP tool
   `improve_diagnose`.
2. Report `state`, each symptom with its counts and stop rule, and `next`. A withheld table or
   `cannot_tell` is not a pass. Do not guess a cause that the counts do not show.
3. Follow `who`. An `available` option holds the call to make. A `needs_person` step is for the
   person: do not open their rows for them. Every step of replay advice is one of these.
4. If a symptom has `guide`, point the person to that section of
   [replay advice](../../../docs/exercises/replay-advice.md). The item's stop rule still holds:
   change no original setting, threshold or tuning choice because of the months of the advice.
   The paired replay is a separate fixed pair. Defer it until the months declared for it are
   labelled and no decision has read them, and run it only when the person asks. Have those exact
   months written down before the run. Its older months do decide whether a candidate qualifies,
   but never count as fresh. Call the result fresh only when `data.choice.confirm_months` of
   `replay show --json` matches the declared months exactly and both entries are complete.
   Otherwise it is inconclusive, even with a winner. Months read before, also in exploratory
   runs, are never fresh.

Never promise a gain. Never read the holdout or promote a model. For a `local_only` task, keep
rows, labels and reports on the project machine, out of chats and logs.
