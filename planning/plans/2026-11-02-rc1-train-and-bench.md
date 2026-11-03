# Train the categorizer and matcher from rc1; not-fresh bench and one blind holdout run

- Status: completed 2026-11-03: holdout household 0.552 @ 0.979 (not falsified; bar 0.70 unmet); matcher 18/18, 0 FP (tiebreak); gold by Opus on the user's behalf (deviation)
- Written: 2026-11-02 by Claude Opus 5.5 (orchestrator)
- Executor: Claude Sonnet subagents (code + runs); the user reviews holdout labels; Opus reviews
- Related: [rc1 datasheet](../../docs/datasets/rc1.md), [household memory + release](2026-11-02-household-memory-and-release.md),
  [matcher proof](2026-11-02-matcher-proof.md), [per-client tiers](2026-11-02-per-client-tiers.md), D-009..D-012

## 1. Problem

Release rc1 is frozen (public manifest 1e43bc8a, private 770bb33c), but no model artifact is trained from it, and every real
number so far comes from the work split, which has been used for selection (dev 0.580 / 0.996 household; matcher 26/26). The
only unseen real data is the holdout (19 statements, ~678 rows). It has no reviewed gold: the existing holdout labels in
`private/real-v1/labels/categories.jsonl` are taxonomy-v0 model output, and `apply_review.py` refuses holdout gold without
reviewed=yes. The review UI (`finlab.lab.review`) refuses holdout queues by design.

## 2. First principles

- Training adds nothing new in method: rc1 freezes the inputs the current components already use. The value is (a) hashed,
  reloadable artifacts the app can ship and (b) an honest real-data number on data no model or person tuned on.
- Holdout gold must come from the user, without anchoring on the system under test. Suggestions from the tested models would
  inflate precision; the holdout queue shows no category suggestion.
- Training labels are Claude-policy labels; holdout gold is the user's. Holdout precision therefore includes policy disagreement
  (dev audit upper bound ~5.7%), so it is the number that matters for the product.
- The holdout is later in time than the work split, so first-occurrence share is likely higher and coverage lower than dev.
- The matcher holdout will hold few pairs (likely < 20); it can detect breakage, not prove 0.99.

## 3. Decisions

- **D1 Household categorizer `household-cat-rc1`.** A slim, picklable class holding only the merchant-key lookup (`mk2` -> train
  label), the conflict set, TF-IDF and LR (arm a) at threshold 0.95, as in `experiments/v5/realfull_cat.py`, but with no e5 model and
  no `vec[id]` dependence (works on unseen rows). Fit on rc1 private train rows only (1,294). Check: dev predictions equal
  `Models` arm a row for row. Private, local only (D-009).
  **Product variant `household-cat-rc1-full`:** the same class fit on train + dev (1,770), declared here before any holdout
  review, scored in the same single holdout run. It has no not-fresh bench (dev is inside it).
- **D2 Business categorizer `business-cat-rc1`.** The D-011 + B0/B1 components as produced by `tiers_eval.refit` (M0/M1/M2,
  lookup tables, priors, B1 table), packaged with a manifest that hashes every input actually read, including the household
  rows (`HH_WEIGHT` 5.0) and the private caches. It is therefore **private (D-009)**, "repackaged from the existing fit", not a
  rc1-only refit. No holdout evaluation (the holdout is a household).
- **D3 Matcher `matcher-rc1`.** The exact-amount rule (different accounts, opposite sign, exact amount, lag <= 5 days, greedy
  one-to-one by lag) as a code artifact: parameters + code sha256 in a manifest, no fitting (D-012). LightGBM refit dropped.
- **D4 Not-fresh benchmark.** Household dev (476) from `household-cat-rc1`; business F2 months 7-12 under D-011 + B0/B1 from the
  packaged artifact; matcher rule on the work split (26 gated pairs). Every table is labelled "not fresh: used for selection".
- **D5 Holdout review pack (code only).** `experiments/release/holdout_pack.py` reads the code parser's holdout rows from the
  named parsed-rows file (the worker confirms the file exists from file names and work-split schema only; if holdout rows are not
  already parsed, stop and report) selected by statement id from `private/real-v1/manifest.jsonl`. It writes, under
  `private/lab/holdout/rc1/` only: (a) a category queue in the review-UI CSV format with `mk2` computed by code
  (`merchant_key_v2`), `category`, `confidence` and every suggestion column blank or constant; (b) a link queue of all candidate
  pairs from the named generator file (exact path + sha256 in the pack manifest) with a blank label; (c) a pack manifest with
  input hashes and the category-guide sha (16c33e58). Stdout counts only. Recall is reported relative to this generator.
- **D6 UI holdout mode.** `python -m finlab.lab.review --holdout-queue PATH` uses `gate=True` only for paths inside
  `private/lab/holdout/rc1/`; every other holdout path stays refused; the work-split check is replaced by a holdout-split check in
  this mode only. Labels: the 22 guide categories + `unsure`. Groups with more than one distinct description open in individual
  review; every row records `labelled_as` = group | individual. A minimal link page offers yes / no / unsure per pair.
  "User-only" is a written rule (code cannot tell who typed the flag): agents never start this server on holdout data.
- **D7 Freeze models first, then gold, then score once.** (1) Commit the artifact manifests (sha256) before the pack is handed to
  the user. (2) `holdout_freeze.py` hashes the reviewed queues and records the reviewed share; the score is computed only when
  100% of rows are reviewed (`unsure` counts as reviewed and is scored as "not silently fileable"). (3) `holdout_score_rc1.py`
  verifies artifact and gold hashes, scores both household variants and the matcher, writes only aggregates
  (`private/lab/holdout/rc1/score.json`, no per-row predictions), and refuses a second run. Both scripts wrap `main` so any error
  prints only the exception class and a fixed message, and no message contains row values. Agents may run them (aggregates only)
  and never open pack, gold or score inputs. The score hash is committed right after the run.
- **D8 Statistics.** Clopper-Pearson plus a cluster bootstrap (1000) by statement and by `mk2`; gates use the lowest bound. Also
  report precision on `labelled_as=individual` rows separately.
- Rejected: Claude labelling the holdout (user rule); suggestions in the queue (anchoring); dropping skipped rows (bias);
  LightGBM refit (speed; not fresh); any GPU/LLM/cloud step (no spend).

## 4. Scope and constraints

In: three artifacts + manifests, the not-fresh bench, holdout pack/UI mode/freeze/score scripts, the user's review, one holdout
run, close-out. Out: new model families, threshold changes, LLM fine-tune, uploads. Privacy: only Claude reads work-split rows;
nobody but the user sees holdout rows; stdout, committed files and reports are counts/aggregates only; no real content in the
repo. CPU, local desktop execution allowed; no spend. rc1 sources are hard links and are never modified.

## 5. Expected outcomes (pre-registered, do not edit after start)

| Metric | Expected |
| --- | --- |
| Household dev from artifact (equivalence) | 0.580 / 0.996 exactly; predictions equal `Models` arm a |
| Business F2 from artifact (equivalence) | refit `eq` pass; silent 0.623 @ 0.9987; review 0.248 @ 0.970; ask top-3 0.879 (3 dp) |
| Matcher rule on work split | 26/26, 0 FP |
| Holdout category rows scored | 550-700, 100% reviewed |
| Holdout `unsure` share | 0.00-0.08 |
| Holdout coverage (silent), `household-cat-rc1` / `-full` | 0.45-0.60 / 0.48-0.63 |
| Holdout silent precision, both variants | 0.90-0.98 |
| Household bar met on holdout (precision >= 0.95 at coverage >= 0.70) | no (p ~ 0.05) |
| Holdout gold pairs | 4-15 |
| Holdout rule precision / recall (relative to generator) | 0.90-1.00 / 0.85-1.00 |

Falsified (silent filing at 0.95 is safe on the user's labels) if the holdout silent precision lowest bound < 0.90.

## 6. Procedure

1. Artifacts (Sonnet A): `experiments/release/train_rc1.py {household,household-full,business,matcher}` ->
   `private/lab/models/rc1/<name>/` with artifact + `manifest.json` (artifact and input sha256, code commit, library versions).
   Reload check: reloaded predictions equal in-memory predictions.
2. Not-fresh bench (Sonnet A): `experiments/release/bench_rc1.py` -> `private/lab/bench/rc1/not-fresh.json` and a counts-only
   `reports/rc1-not-fresh.md`. G1 first.
3. Holdout tooling (Sonnet B, parallel): D5, D6 (smoke on a fictional fixture only), D7, D8. Then run the pack build once.
4. Commit code, artifact manifest hashes (G2) and plan progress; push. Hand the user one command.
5. After the review: freeze, score once, commit the score hash; fill sections 9-11, STATUS/GOAL, notebook, memory; push.

## 7. Acceptance gates

- **G1 equivalence:** all section-5 equivalence rows hold. Fail -> stop and fix the artifact; never re-tune.
- **G2 artifacts:** every artifact has a manifest and reloads to identical predictions; manifests committed before the pack is
  handed over.
- **G3 holdout integrity:** pack built by code with blank suggestions; 100% reviewed; gold frozen before scoring; score ran once;
  no artifact changed after the G2 commit. Fail -> the holdout result is reported as compromised, not a product number.
- **G4 product bar (reported, not blocking):** household precision >= 0.95 (lowest bound >= 0.93) at coverage >= 0.70.

## 8. Deliverables

`experiments/release/{train_rc1,bench_rc1,holdout_pack,holdout_freeze,holdout_score_rc1}.py`, the UI holdout mode, artifacts +
manifests (local), `reports/rc1-not-fresh.md`, this plan completed, STATUS/GOAL/notebook/memory updates; commits pushed.

---

## 9. Results (filled after execution)

G2 record, committed before the holdout pack is handed to the user (manifest sha256, first 16 hex):
household-cat-rc1 89e2886ed6c62bc1, household-cat-rc1-full c0677e54c9546e58, business-cat-rc1 06bd2c183a7b5c20,
matcher-rc1 e6ad279b41bb5a22 (variants `tiebreak` and `abstain`, both scored on the holdout); holdout pack-manifest
e3e1f8358e4055e2 (678 rows, 285 mk2 groups, 13 statements, 90 candidate pairs). G1 passed (see `reports/rc1-not-fresh.md`).

Holdout run (once; gold freeze sha256 a0741d9b..., score.json sha256 a1a89df9...; gold = Claude Opus 5.5 high labels, see section 11):

- Category rows 678 (13 statements), all reviewed, 2 `unsure`; 22 of 23 categories used. Link candidates 90: 18 yes, 72 no.

| Artifact | Silent coverage [lowest bound] | Silent precision [lowest bound] | Wrong silent |
| --- | --- | --- | --- |
| household-cat-rc1 (train only) | 0.552 (374/678) [0.447] | 0.979 (366/374) [0.944] | 8 |
| household-cat-rc1-full (train + dev) | 0.574 (389/678) [0.477] | 0.974 (379/389) [0.939] | 10 |

| Matcher variant | Pred | TP | FP | FN | Precision [CP lb] | Recall vs generator [CP lb] |
| --- | --- | --- | --- | --- | --- | --- |
| tiebreak | 18 | 18 | 0 | 0 | 1.000 [0.815] | 1.000 [0.815] |
| abstain | 17 | 17 | 0 | 1 | 1.000 [0.805] | 0.944 [0.727] |

## 10. Expected vs actual

Not-fresh part (holdout rows pending the user's review):

| Metric | Expected | Actual | Verdict |
| --- | --- | --- | --- |
| Household dev from artifact | 0.580 / 0.996 exactly; equal to arm a | 0.580 / 0.996 (276 / 275 of 476); row-for-row equal | hit |
| Business F2 from artifact | eq pass; 0.623 @ 0.9987; review 0.248 @ 0.970; top-3 0.879 | pass; 0.6225 @ 0.9987; 0.2478 @ 0.9699; 0.879 | hit |
| Matcher rule on work split | 26/26, 0 FP | 26/26 only in `pair-rows.jsonl` order; order-independent tiebreak 22 TP / 4 FP, abstain 22 TP / 0 FP | miss: the prior result was order-dependent |

Holdout part:

| Metric | Expected | Actual | Verdict |
| --- | --- | --- | --- |
| Holdout category rows scored | 550-700, 100% reviewed | 678, 100% | hit |
| `unsure` share | 0.00-0.08 | 0.003 | hit |
| Coverage, rc1 / full | 0.45-0.60 / 0.48-0.63 | 0.552 / 0.574 | hit |
| Silent precision, both | 0.90-0.98 | 0.979 / 0.974 | hit |
| Bar met (>= 0.95 at >= 0.70) | no | no (coverage 0.55-0.57) | hit |
| Gold pairs | 4-15 | 18 | miss (more) |
| Rule precision / recall | 0.90-1.00 / 0.85-1.00 | tiebreak 1.000 / 1.000; abstain 1.000 / 0.944 | hit |

Not falsified: silent precision lowest bound 0.944 (rc1) and 0.939 (full) is above 0.90 and also meets the G4 precision part
(lowest bound >= 0.93). G4 fails on coverage only. Silent filing at 0.95 held on unseen statements; the gap to the
product bar is coverage. The train+dev refit adds 0.022 coverage at -0.005 precision. On the holdout the tiebreak variant made no
errors (no equal-lag ties of the kind that broke it on the work split); abstain missed one pair.

## 11. Deviations and follow-ups
- **Gold source deviation (G3):** the plan required the user's review. On 2026-11-03 the user declined to review and authorized
  Claude Opus 5.5 to label the holdout on their behalf. Opus labelled blind (no model predictions, no suggestions, each row
  individually) under the same category guide as the training labels. The holdout result therefore measures agreement with the
  Claude labelling policy on unseen statements, not with the user; it is still the first number on data no model or threshold was
  tuned on. Everything else in G3 held: code-built pack, 100% reviewed, models hashed and committed (38b0b6a) before labelling, gold
  frozen before scoring, one score run.
- Holdout has 13 parsed statements (the split manifest lists 19 holdout ids; 6 have no parsed rows). The guide has 23 categories
  incl. Other (plan said 22). The `confidence` column held a constant "low" (no information).
- Follow-ups: first-occurrence household coverage 0.55 -> 0.70 remains the main gap; matcher tie handling: show equal-lag candidates
  together (D-012 confirm-suggestions).
