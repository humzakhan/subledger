# Tickmark Open v0: the north star

**Read this first, before you build or research anything.** It is the source of
truth for what this repo is working towards. If a plan, skill or older doc
disagrees with it, this file wins; record the conflict in
[docs/questions.md](docs/questions.md). Rules that never change (privacy,
holdout, money, commits) stay in [AGENTS.md](AGENTS.md). Live progress is in
[ROADMAP.md](ROADMAP.md) and [STATUS.md](STATUS.md).

Decided by the user 2026-11-19. Change it only on a user decision, and record
the change in [docs/decisions.md](docs/decisions.md) and the [notebook](notebook/README.md).

## One sentence

**Tickmark Open v0** is offline AI that reads any bank or card statement,
understands a person's or business's spending history, and files every
transaction to *their* chart of accounts, asking only when it is unsure.

## The pieces

| Piece | Kind | Job | Detail |
| --- | --- | --- | --- |
| **tm-reader-9b** (flagship) | LLM agent: Qwen3.5-9B + LoRA | Read statements, answer history questions, route to the tools below | [02](docs/northstar/02-components.md#tm-reader-9b) |
| **tm-cat-0.6b** | ~~Classifier: Qwen3-Reranker-0.6B + LoRA, recipe C~~ **NO-GO 2026-11-19 (S4); not in v0.** v0 categorization is suggest-only; the suggester is chosen at M7 from stock, untrained candidates (e.g. zero-shot Qwen3-Reranker-4B, TF-IDF+LR) | Suggest a category from the user's own list | [02](docs/northstar/02-components.md#tm-cat-06b) |
| **tm-gate** | Calibrated classifier. **Deferred: v0 is suggest-only** (no S5 to fit it) | File silently, or ask | [02](docs/northstar/02-components.md#tm-gate) |
| **Benchmarks** | Public test sets: `na-txcat` + a statement-reading bench | Prove every claim | [02](docs/northstar/02-components.md#benchmarks) |
| **Harness** | Code + tools | Parser, Decimal money core, reconciliation, offline runtime | [02](docs/northstar/02-components.md#harness) |

## What "number one" means

- **tm-reader-9b** beats every model we measured on bench-v1 (extraction ≥ 0.87;
  the best open model, DeepSeek V4.1 Flash, scored 0.867) **and** wins on the
  user's real statements, scored locally only. A fictional score alone never counts.
- ~~**tm-cat-0.6b** beats the stock 9B and TF-IDF+LR by ≥ 5 points top-1 (canonical k0 slice of the frozen shared baseline subset) on the
  sealed E-test, with paired CI90 lower bound > 0.~~ Not reached: S4 NO-GO (4B transfer +0.47 < +2; R1-dev C −6.47 pts vs zero-shot 4B). E-test stays sealed.
- ~~**tm-gate** files silently at precision ≥ 0.95 on E-test.~~ Deferred; v0 ships suggest-only.

Full bars, fixed before training: [03-acceptance](docs/northstar/03-acceptance.md).

## The one rule

**Only public and fictional data goes into released weights.** Real statements
are for local evaluation only. Real-trained models (rc1, rc2, rc2.1, the matcher)
stay private. See [04-data-privacy](docs/northstar/04-data-privacy.md).

## Detail pages

1. [Product](docs/northstar/01-product.md): who it is for, the jobs it does.
2. [Components](docs/northstar/02-components.md): one spec card per piece.
3. [Acceptance](docs/northstar/03-acceptance.md): the "done" bars.
4. [Data and privacy](docs/northstar/04-data-privacy.md): what may train, what may not.
5. [Release](docs/northstar/05-release.md): what ships, where, with which cards.
6. [Non-goals](docs/northstar/06-non-goals.md): what v0 will not do.

## How work proceeds

Milestones come from [ROADMAP.md](ROADMAP.md); its **Now** board shows the
current step of every workstream and is kept current by every agent, alongside
the append-only [notebook](notebook/timeline.md). Each milestone gets a
pre-registered plan in [planning/plans/](planning/plans/README.md), then an
Opus-high review, then the run, then the gate. Each result goes in the plan's results section, in
STATUS.md and in the [notebook](notebook/README.md). Nothing is published or
paid for without the user's explicit go.
