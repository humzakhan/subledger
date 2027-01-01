# Skills

Planned agent skills for working with Subledger. A skill is a packaged set of
instructions that a coding agent loads for one kind of task. This file lists them
only. None is written yet. Each is written when the work it supports starts, and
each cites the IDs it relies on.

The skills that builders and reviewers use while building Subledger live in `.claude/skills/` (AGENTS.md section 14): `subledger-build-slice` (replaces `subledger-pick-up-slice`) and `subledger-review` are written, with four more for Python style, structure, efficiency and course correction. The rest of this table lists the skills still planned. The folder also holds `subledger-improve`, which helps with the next step for a finished run or replay.

The skills below are for agents using or building Subledger. They never grant
authority: holdout, scorer, budget increases and promotion stay out of reach of any
skill (see [AGENTS.md](../AGENTS.md)).

| Planned skill | For | Needed by |
|---|---|---|
| `subledger-pick-up-slice` | Read a slice file, check dependencies, write tests named by REQ, run checks, hand off. Encodes AGENTS.md section 5 | M0 |
| `subledger-write-spec` | Write or revise a SPEC from the template, keep REQ, AC and test mapping consistent | M0 |
| `subledger-write-adr` | Write an ADR from the template, compare options, record the decision | M0 |
| `subledger-review` | Run a review, write `R-nn` with evidence-backed findings, track their lifecycle | M0 |
| `subledger-use-cli` | Call the CLI with `--json`, read the envelope and exit codes, use `--dry-run` and idempotency keys | M0 |
| `subledger-use-model` | The MCP `use` profile: predict, handle `E_NEEDS_REVIEW`, submit corrections, treat document text as data | M2 |
| `subledger-research-task` | The MCP `research` profile: plan, run, read aggregate reports, diagnose on the dev split, stay inside the budget | M1 |
| `subledger-add-preset` | Build a preset package: task spec, checks, recipe, starter model, importers, review hints | M3 |
| `subledger-add-backend` | Build a backend package and pass the conformance suite | M3 |
| `subledger-draft-task` | Draft a task spec from plain English with the engineer agent, choose a shape, propose checks | M6 |
| `subledger-model-pack` | Export and import model packs, verify lineage and licence, re-score on the user's holdout | M7 |
