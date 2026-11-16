# Open categorizer line v1: status tracker

- **Plan:** [2026-11-16-open-cat-line.md](../../planning/plans/2026-11-16-open-cat-line.md). Numbers go in plan §9;
  this file tracks progress only.
- **Update rule:** the orchestrator updates this file after every step change and commits it.
- **Columns:**
  - State: todo / running / done / blocked / failed.
  - Owner: who does the work.
  - Task: the T3 task ID or commit.

| Step | What | State | Owner | Task | Done when |
| --- | --- | --- | --- | --- | --- |
| S1a | Licence check: ≤ 6 new US ledgers (allowlist only), NSI, Wikidata, IRS MCC list | todo | Sonnet data-collector | | `sources.yaml` rows with licence evidence + sha256 |
| S1b | Official Qwen3-Reranker 0.6B/4B + Qwen3.5-9B cards and LICENSE fetched and hashed | todo | Sonnet data-collector | | Hashes in licence ledger |
| S1c | R3 candidates (real small-business/nonprofit public ledgers; terms allow eval) | todo | Sonnet data-collector | | 3–5 candidates or "none found" |
| S1d | Opus check of the licence table | todo | Opus | | Approved table |
| S0a | Eval harness `experiments/opencat/eval/` (manifests, metrics, ledger-clustered paired bootstrap, tickets, counts-only private mode) | todo | Codex (spec + fictional fixtures) | | Code reviewed by Opus |
| S0b | Base models downloaded locally (0.6B, 4B reranker) | todo | Sonnet | | Weights + sha256 under finance-models-data/opencat/base/ |
| S0c | Provisional E-dev from Delaware, frozen | todo | Codex | | Manifest + hash |
| S0d | Day-0 baselines on E-dev, R1-dev, R3 → plan §9 | todo | Sonnet (local) | | Day-0 table filled |
| S2 | Pipeline build + label audit + throughput timing | todo | Codex / Opus | | Data frozen, rates measured |
| S3 | Pilot hill-climb (≤ 12 × 0.6B, 1 × 4B overnight) | todo | Sonnet runs, Opus decides | | Pilot log in `pilots.md` |
| S4 | Go/no-go | todo | Opus 5.5 high | | Decision recorded in plan |
| S5 | Full run + `tm-gate` | todo | Sonnet runs | | Checkpoints + frozen threshold |
| S6 | Final scoring (once, ticketed) | todo | Sonnet | | Plan §9 complete |
| S7 | Release prep (cards, NOTICE, PII review, privacy scan) | todo | Opus checkpoint | | Prepared, not published |

## Log

- 2026-11-16: plan approved (`124dfca`); tracker created.
