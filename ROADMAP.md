# Roadmap to Tickmark Open v0

Serves [NORTHSTAR.md](NORTHSTAR.md). One milestone active at a time unless the
user says otherwise. Each milestone opens its own pre-registered plan in
[planning/plans/](planning/plans/README.md); flow is
plan → Opus-high review → run → gate → record (plan results, STATUS, notebook).

Legend: ◐ active · · not started · ✓ done · ✗ failed

| # | Milestone | State | Done when | Plan |
| --- | --- | --- | --- | --- |
| M1 | tm-cat-0.6b gates | ◐ | R1-dev veto, S4 go/no-go, S5 full run, S6 E-test scored once | [open-cat line](planning/plans/2026-11-16-open-cat-line.md) |
| M2 | tm-gate | · | Gate gate on E-test, or suggest-only recorded | open-cat line S5–S6 |
| M3 | Reading benchmark | · | Public/fictional split + local real fresh split built and frozen; extraction fresh-set scorer (counts only); history Q&A bars frozen; stock 9B, code parser and best open baselines scored | to write |
| M4 | 9B training data | · | Raw-text fictional statements (many layouts, EN/FR, OCR noise), history Q&A + tool-call traces, licence ledger; generator audit (no real-derived inputs) done | to write |
| M5 | 9B pilot (cloud) | · | One small LoRA run beats stock 9B on the reading bench dev; **needs user spend OK** | to write |
| M6 | 9B full fine-tune | · | All tm-reader-9b bars in [03-acceptance](docs/northstar/03-acceptance.md) | to write |
| M7 | Harness | · | Offline runtime wiring reader → cat → gate → Decimal core; public subset chosen | to write |
| M8 | Release | · | [Release checklist](docs/northstar/05-release.md#release-checklist-m8) + user go | to write |

M3 and M4 may start while M1 runs (no shared GPU need). M5 waits for M3's
frozen bench.
