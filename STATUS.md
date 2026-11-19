# Tickmark status scoreboard

Updated 2026-10-30. **Every merge that changes a model, dataset or benchmark
updates this file.** Real-data scores decide; fictional scores are smoke tests.
Goal and bars: [NORTHSTAR.md](NORTHSTAR.md) (read first); milestones: [ROADMAP.md](ROADMAP.md). Where things live: [INDEX.md](INDEX.md).
All numbers and sources: [docs/benchmarks.md](docs/benchmarks.md).

**Final models (2026-11-03, single source of truth):** `F:/projects/finance-models-data/private/lab/models/final/` (read-only copies, `FINAL.json` with sha256): `household-cat-rc2` (model.pkl `666656da`), `matcher-rc2` (`e5d0bf5e`), `business-cat-rc1` (`740db0ac`). Replace only by a newer scored release; archive the old one under `models/final-archive/<date>/`.

## Scoreboard

| Component | Current best | Real data | Fictional | Next step |
| --- | --- | --- | --- | --- |
| **Code parser** (Amex, Tangerine) | `experiments/real-extract/extract.py` | **Work 33/33 statements reconcile; Amex 1,112/1,112 rows match CSV; holdout 12/12 reconcile** | — | Promote to `src/finlab` as the primary reader for known banks |
| **4B LLM** | v5.3 full LoRA, job `ft-1c366916-c561` | **0/1,112 Amex rows** (FT); base 11/1,112. 0 statements reconcile | Headline 0.981; recall 0.930, precision 0.927 (fails 0.98 gate) | Real-data benchmark first; then training inputs that look like real text |
| **9B LLM** | Base only, not fine-tuned | Not tested | Base 0.741 | Wait until a 4B works on real data |
| **Categorizer** (household) | `household-cat-rc1`: lookup + TF-IDF LR >= 0.95 (rc1, hashed) | **Holdout (blind, once, Opus-labelled): silent 0.552 @ 0.979 [lb 0.944]**; dev 0.580 @ 0.996 (not fresh) | — | Coverage 0.55 -> 0.70 via first-occurrence model |
| **Matcher** | `matcher-rc1` exact rule + one-to-one (tiebreak / abstain) | **Holdout: tiebreak 18/18, 0 FP [CP lb 0.815]; abstain 17/18, 0 FP.** | **Work split, order-independent (rc1): abstain-on-ties 22/26, 0 FP (prec. lb 0.846); tiebreak 22 TP / 4 FP. Earlier 26/26 depended on row order** | Test F1 0.997, OOD 1.000 (no CI) | Ships as confirm-suggestions (D-012); proof needs >= 59 pairs (design partners) |

**Lab tooling (2026-10-30):** `finlab.lab` review UI, data registry/patch/sample, evaluate, replay, train/ledger/plan/gate merged to main; verified on fictional fixtures only (TF-IDF path); E5/LightGBM trainers unrun.

**Public benchmarks:** [Survey and top five](docs/benchmarks.md#4-public-benchmarks-and-datasets) added 2026-10-30; permission gates recorded, no datasets acquired or local runs.

**Business categorizer (2026-11-02, D-011):** client memory → lookup → review (M2 ≥ 0.90) → ask with top-3. Simulated on fresh public clients (Delaware 2014-2019, months 7-12): silent 0.837 of rows at 0.964 precision, review 0.064 at 0.961, ask 0.099 with top-3 0.863; questions −57% from memory. Not yet measured on accountant labels or Canadian businesses; business lookup collisions (0.784) to fix. See [per-client plan](planning/plans/2026-11-02-per-client-tiers.md), [report](reports/public-business-ledgers.md).

**rc2 (2026-11-03, private, not fresh):** Household categorizer: grouped-CV (train, Claude-policy labels, nested/cross-fitted selection, 1,155 configurations) unseen-merchant coverage 0.108 -> 0.500 at precision lower bound >= 0.95 (CP lower 0.982), v6 PM tiers over the rc1 model; projected overall 0.781 on the dev mix; dev (not fresh, used >= 6 times) 0.710 @ 0.985, unseen 0.340 @ 0.944 [lb 0.862]; no fresh evaluation. Places-database and v7-text levers added +0.005 or less and failed the dev gates. Matcher: LightGBM ranking of exact-amount candidates preselects 22/0 FP and picks the right pair in 4/4 equal-lag tie pairs vs 0/4 for the rule tiebreak (n = 4, model-labelled gold); confirm-suggestions stays (D-012). The rc1 holdout 0.552 @ 0.979 above remains the last fresh measurement. See [plan](planning/plans/2026-11-03-rc2-categorizer-matcher.md), [report](reports/rc2-cv.md), [datasheet](docs/datasets/rc2.md).

## Backlog after the business categorizer (saved 2026-11-02, in order)

1. ~~**Matcher proof.**~~ Done 2026-11-02 ([plan](planning/plans/2026-11-02-matcher-proof.md)): 26/26, 0 errors, too few pairs to
   prove 0.99; ships as confirm-suggestions. Business lookup gate B0 adopted (silent 0.999 upper bound), B1 as review suggestions.
2. **Household categorizer coverage 0.58 -> 0.70.** Memory tested 2026-11-02: no gain (95.7% of unseen dev merchants are first
   occurrences). Route now: better first-occurrence categorization. Training release rc1 built ([datasheet](docs/datasets/rc1.md)).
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
