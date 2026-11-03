# Tickmark status scoreboard

Updated 2026-10-30. **Every merge that changes a model, dataset or benchmark
updates this file.** Real-data scores decide; fictional scores are smoke tests.
Goal and bars: [GOAL.md](GOAL.md). Where things live: [INDEX.md](INDEX.md).
All numbers and sources: [docs/benchmarks.md](docs/benchmarks.md).

## Scoreboard

| Component | Current best | Real data | Fictional | Next step |
| --- | --- | --- | --- | --- |
| **Code parser** (Amex, Tangerine) | `experiments/real-extract/extract.py` | **Work 33/33 statements reconcile; Amex 1,112/1,112 rows match CSV; holdout 12/12 reconcile** | — | Promote to `src/finlab` as the primary reader for known banks |
| **4B LLM** | v5.3 full LoRA, job `ft-1c366916-c561` | **0/1,112 Amex rows** (FT); base 11/1,112. 0 statements reconcile | Headline 0.981; recall 0.930, precision 0.927 (fails 0.98 gate) | Real-data benchmark first; then training inputs that look like real text |
| **9B LLM** | Base only, not fine-tuned | Not tested | Base 0.741 | Wait until a 4B works on real data |
| **Categorizer** | v3-lite e5-small, `models/categorizer-v3-lite-20261029` | Not tested: needs user label review | cat-1k L3 0.769 [0.718, 0.817] (target 0.79) | User reviews `labels/review.csv` via `python -m finlab.lab.review` |
| **Matcher** | LightGBM `matcher-v6.joblib` (v3.1-full) | Not tested: no real pair labels | Test F1 0.997, OOD 1.000 (no CI) | Label real transfer pairs from code-parser output |

**Lab tooling (2026-10-30):** `finlab.lab` review UI, data registry/patch/sample, evaluate, replay, train/ledger/plan/gate merged to main; verified on fictional fixtures only (TF-IDF path); E5/LightGBM trainers unrun.

**Public benchmarks:** [Survey and top five](docs/benchmarks.md#4-public-benchmarks-and-datasets) added 2026-10-30; permission gates recorded, no datasets acquired or local runs.

**Business categorizer (2026-11-02):** on unseen US public business vendors the current categorizer covers 0.01-0.07; ledger-aware M2 / M0-first cascade reach 0.23-0.37 coverage but at 0.87-0.93 precision (below 0.95), so not adopted; multi-source calibration also failed (no portable threshold); M2 top-3 0.72-0.87 supports a suggester role. See [calibration plan](planning/plans/2026-11-02-multisource-calibration.md), [cascade plan](planning/plans/2026-11-02-cascade-calibration.md), [report](reports/public-business-ledgers.md).

## Backlog after the business categorizer (saved 2026-11-02, in order)

1. **Matcher proof.** Only 10 real labelled pairs. Label transfers/card payments from the work split (Claude may read it) to test the
   precision >= 0.99 / recall >= 0.95 bar. Weakest component now.
2. **Household categorizer coverage 0.58 -> 0.70.** Measure whether per-client answer memory closes the gap (time-ordered work split).
3. **Canadian business source.** No public transaction-level source passed the gate; likely design partners' anonymized ledgers,
   local only.
4. **LLM fine-tune** (v4 data ready). Only step that spends money; needs user approval.

## Money

Together balance about $6.19. Spent on 4B training: 3 pilots × $4 + full run
$16.81. Quotes undercount bills by about 27%; budget a 30% buffer. No job is
authorized now.

## Open branches (not merged)

- `t3/fix-real-eval-harness` (local worktree `t3-9fd6f668`, cancelled mid-run
  2026-10-30). Findings so far: the real scorer reproduces the fictional bench
  exactly (0.930 / 0.927), so the 0% is real, not a scorer bug. The FT emits
  rows with null date, amount and sign on real text. The fictional bench feeds
  pre-structured fields (ISO dates, separate signs); real input is raw PDF text
  lines. The fictional 0.93 row score does not check the sign field.

## Paused

All activity paused by the user on 2026-10-30 pending this reorganisation and
a new plan.
