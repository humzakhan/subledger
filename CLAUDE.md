# CLAUDE.md

All rules for agents working in this repo are in [AGENTS.md](AGENTS.md). Read it
first and follow it exactly. This file adds nothing to it.

Quick reminders (full text in AGENTS.md):

- `plans/planning-brief.md`, `docs/spec/` and `docs/adr/` are the source of truth.
  Code and slice work follow them. If they are wrong, write an ADR or a review
  finding. Do not work around them.
- Never read, write or reason about holdout labels or the scorer from an
  engineering or experiment role.
- Money is integer minor units plus an ISO currency code. Never a float.
- No real client data in this repo. No AGPL dependencies.
- Project skills live in `.claude/skills/` (AGENTS.md section 14). Load the one that fits before you start.
