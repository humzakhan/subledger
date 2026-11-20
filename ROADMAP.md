# Roadmap to Tickmark Open v0

Serves [NORTHSTAR.md](NORTHSTAR.md). One milestone active at a time unless the
user says otherwise. Each milestone opens its own pre-registered plan in
[planning/plans/](planning/plans/README.md); flow is
plan → Opus-high review → run → gate → record (plan results, STATUS, notebook).

## Now (live board: edit in place)

Last updated: 2026-11-19 by Claude Opus 5.5 (orchestrator).

**Every agent reads this board first and edits only its own row** when it
starts, changes step, finishes, fails or gets blocked. One row per active
workstream. Rules: [AGENTS.md, running ledger](AGENTS.md#running-ledger-every-agent-every-session).
History and numbers go in the [notebook](notebook/timeline.md), not here.

| Workstream | Milestone · step | Owner (agent · task/thread) | State | Updated | Next action | Blocker |
| --- | --- | --- | --- | --- | --- | --- |
| Lock tm-cat | M1 · R1-dev veto vs zero-shot 4B | Claude Haiku · veto part 2 | ◐ running | 2026-11-19 | Record veto; S4 go/no-go; lock recipe C (no new levers or pilots); then tm-gate calibration and E-test once | none |
| Reader eval | M3 · sealed test built (ba330db: 240 parents, 480 inputs, 400 history Qs); overlap adjudication + exclusion freeze; sealed gold review | Sol 6.2 · custodian helper b28f2276 + sealed reviewer 70423d80 | ◐ running | 2026-11-19 | Adjudicate 1 structural relative; apply public pin handoff and freeze exclusions; re-run M4 admission; accept sealed gold; re-score queued stock-9B/v5.3 on dev 908f6167 | GPU busy (veto); comparator halted for user budget |
| 9B data | M4 · phase A done (af0ccf3); phase B gated | Claude Opus · orchestrator | ⏸ blocked | 2026-11-19 | Phase B (recipe + 4 dev layouts, 160-statement pilot, 64-pair review, bulk) on Sol 6.2 high | M4 admission blocked: 1 structural-relative finding pending custodian adjudication; exclusion file not yet frozen |

State: ◐ running · · next · ⏸ blocked · ✓ done (then delete the row) · ✗ failed (then delete the row)

### Up next (in order)

1. M5 9B pilot: one small LoRA scored on the frozen M3 bench. **Needs user spend OK.**
2. M6 full 9B fine-tune, only if the pilot beats stock 9B.
3. M7 harness, then M8 release (user go).

## Milestones

Legend: ◐ active · · not started · ✓ done · ✗ failed

| # | Milestone | State | Done when | Plan |
| --- | --- | --- | --- | --- |
| M1 | tm-cat-0.6b gates | ◐ | R1-dev veto, S4 go/no-go, S5 full run, S6 E-test scored once | [open-cat line](planning/plans/2026-11-16-open-cat-line.md) |
| M2 | tm-gate | · | Gate gate on E-test, or suggest-only recorded | open-cat line S5–S6 |
| M3 | Reading benchmark | ◐ | Public/fictional split + local real fresh split built and frozen; extraction fresh-set scorer (counts only); history Q&A bars frozen; stock 9B, code parser and best open baselines scored | [M3 plan](planning/plans/2026-11-19-m3-reading-bench.md) |
| M4 | 9B training data | ◐ | Raw-text fictional statements (many layouts, EN/FR, OCR noise), history Q&A + tool-call traces, licence ledger; generator audit (no real-derived inputs) done | [M4 plan](planning/plans/2026-11-19-m4-reader-data.md) |
| M5 | 9B pilot (cloud) | · | One small LoRA run beats stock 9B on the reading bench dev; **needs user spend OK** | to write |
| M6 | 9B full fine-tune | · | All tm-reader-9b bars in [03-acceptance](docs/northstar/03-acceptance.md) | to write |
| M7 | Harness | · | Offline runtime wiring reader → cat → gate → Decimal core; public subset chosen | to write |
| M8 | Release | · | [Release checklist](docs/northstar/05-release.md#release-checklist-m8) + user go | to write |

M3 and M4 may start while M1 runs (no shared GPU need). M5 waits for M3's
frozen bench.
