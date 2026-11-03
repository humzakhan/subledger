# rc2: first-occurrence household categorizer, matcher tie handling, and the training release that freezes them

- Status: frozen r2 (Opus-high review applied 2026-11-03)
- Written: 2026-11-03 by Claude Sonnet 5.5 (drafter); reviewed by Claude Opus 5.5 high, 12 changes applied
- Executor: Claude Sonnet worker on the user's desktop (local exec, CPU + RTX 3080 Ti); no spend, no cloud, no LLM fine-tune
- Related: [rc1 datasheet](../../docs/datasets/rc1.md), [rc1 train and bench](2026-11-02-rc1-train-and-bench.md),
  [v6 Overture synthetic](2026-11-02-v6-overture-synthetic.md), [v7 ledger dataset](2026-11-02-v7-ledger-dataset.md),
  [matcher proof](2026-11-02-matcher-proof.md), [what-failed](../../notebook/what-failed.md), D-009..D-012

## 1. Problem

- Household categorizer `household-cat-rc1` (lookup mk2 -> TF-IDF LR at 0.95 -> ask): holdout silent coverage 0.552 at precision
  0.979 [lb 0.944]; dev 0.580 / 0.996. Bar: coverage >= 0.70 at precision >= 0.95. 95.7% of unseen dev merchants are first
  occurrences (memory -0.015). v7 stage-2 (synthetic-trained ledger model) failed real dev calibration (unseen -0.167).
- The v6 PM model (real lookup -> rendered Overture/lexicon rows -> synthetic mk lookup) reached on real dev overall 0.723-0.729 @
  0.986-0.988, unseen 0.368-0.383 @ 0.950-0.961 (`reports/v7-ledger-dataset.md`), yet rc1 shipped arm a (see `docs/questions.md`).
  rc2 must therefore beat PM, not only rc1.
- Matcher `matcher-rc1`: exact-amount rule. Holdout 18/18 (tiebreak), 17/18 (abstain), 0 FP. Work split, order-independent: abstain
  22/26 0 FP; tiebreak 22 TP / 4 FP. Misses are equal-lag ties and non-exact pairs.
- The holdout is SPENT (Opus-labelled, scored once). Dev has been looked at at least 6 times (selection exposed).

## 2. First principles

- At inference the categorizer sees one description (+ sign, account type). For an unseen merchant the only signal is string
  shape and outside knowledge of what the name is. Encoders hold little brand knowledge (catpatch3), so knowledge must come from
  name -> type tables: rendered Overture/lexicon rows (PM) and the on-disk places database (fuzzy name lookup).
- Grouped-by-mk2 CV never fires the real lookup: every validation merchant is unseen. A0 therefore equals TF-IDF on unseen
  merchants only (priors: v5 nested 0.056 / 0.217, v6 aG 0.108 @ 0.993, rc1 dev unseen 9/209), NOT 0.55. Numbers must be read on
  that scale and projected: overall = 0.561 + 0.439 x unseen coverage (dev: seen share 267/476 = 0.561, assumed fully covered).
  The projection is labelled "CV-projected"; it is not a measured overall coverage and the bar is never "met" from it.
- Honest ceiling: policy-label noise about 5.7%; the labels are Claude-policy labels, not user gold.
- Matcher gold is model-labelled (two Sonnet passes), not human-reviewed; 26 pairs cannot prove 0.99. `auto` means "preselected,
  awaiting user confirmation" (D-012), never silent filing.

## 3. Decisions

- **D1 Folds.** Outer 5-fold and inner 4-fold by `mk2` using the existing `fold_of(mk2, k, 'outer'|'inner-f')` hashes (as v5/v6), on
  household TRAIN only (1,294 rows). The fold assignment file (mk2 -> fold) is frozen and hashed before any fit. Leave-one-statement-out
  is a drift check only.
- **D2 Arms (same folds; M weights {0.3, 1, 3} chosen by inner CV as in v6):**
  A0 = rc1 equivalent (lookup + TF-IDF aG); A0p = v6 PM on `v6/pilot50k-m2/rows.jsonl`; A0p_nl = PM with the no-lexicon synthetic
  lookup (`lookup_nl`); A1 = A0 + places tier; A1p = PM + places tier; A3 = PM + deduplicated v7 text rows (weight in {0.1, 0.3}).
  A2 (e5-small) is cut. Report the count of real train/dev mk2 keys that exactly match a lexicon-source entry (count only).
- **D3 Places tier (P).** Real `train+dev` descriptors only (plus public spot-check keys), not v7 keys; no v7 places features. Use
  `experiments/statement-trial/places_lookup.py` scoring (rapidfuzz ratio, prefix rule); its 0.85 threshold was calibrated on rendered
  names, not real descriptors, so the score cut s in {0.85, 0.95} is chosen by inner CV. Place `l3` maps to a guide category via
  `v6/map/overture_map.json` (`EXCLUDE`/unmapped = no vote). Tier order: real lookup, synthetic lookup, places, model; each tier gated
  per category by inner-CV U > 0 (the v6 P-gate). Stacker is not used (a tier + threshold is the simplest form of the preregistered
  L2-LR/monotone idea, avoids stacking 1.3k rows); the stacker is dropped and recorded as a deviation from the draft.
  Preflight: sqlite is the post-Canada-fix build (count of CA rows > 1.5M); open `mode=ro&immutable=1`; FTS queries bounded (min token
  length 3, `LIMIT 129`, progress-handler step cap, per-key time cap 5 s); cache `mk2 -> (l3 category, score)` privately.
- **D4 Thresholds are cross-fitted.** Fold f's threshold and gates come only from inner CV within the other folds (train_v6 `tune`);
  stacked inputs are inner out-of-fold. G3 uses coverage at those frozen per-fold thresholds. Best-case coverage-at-precision is
  descriptive only. The threshold rule is the v6 U-rule (U = correct - 19 x wrong, a precision-0.95 break-even; kept for comparability
  with PM); pooled Clopper-Pearson lower bounds are reported and used in gates. Number of configurations tried is reported.
- **D5 A3 corpus.** v7 train rows deduplicated to distinct (folded name, category), capped per class (`load_syn` max_per_class
  precedent, 1,500); the vectorizer is fit once per fit set. If behind schedule, A3 uses 1x5-fold only and says so.
- **D6 Slices.** Row-weighted pooled CV, group-weighted (weight 1/size per mk2), and singleton-merchant slice. Dev: all rows, seen,
  unseen (209 rows), with Clopper-Pearson bounds and paired bootstrap (by mk2, 1,000) gain over max(A0, A0p).
- **D7 Matcher M2 (optional LightGBM, time-boxed <= 1.5 h, cut first if behind).** Candidates: rc1 real pair records (212 candidates,
  26 gold, plus 49 one-sided records) and the rule's candidate generator. Folds = connected components of the candidate graph assigned
  to statement/month folds, so each pair is held out exactly once and held components leave the weight-20 real training set. Training
  adds v5 synthetic pairs (69k) and a v7 pair sample (hard decoys kept). Determinism: stable-id tie-breaks, LightGBM
  `deterministic=True`, fixed threads/seed. Holdout pairs are never used. Fallback matcher-rc2 = rule + "ties shown together".
- **D8 Release rc2.** `release/rc2/` (public manifest) and `private/lab/release/rc2/` (private). Unchanged rc1 files are hard links;
  rc1 sources are never modified. Real-derived artifacts (fold file, places cache, features) exist ONLY under
  `private/lab/release/rc2/`; the public manifest records their sha256 only. Two builds compared. Holdout rows and gold excluded from
  every input (assert 0 overlap). Models under `private/lab/models/rc2/` (D-009).
- **D9 Shipped refit.** `household-cat-rc2` is fit on train+dev with train-only CV thresholds/gates (rc1 precedent); it has no
  not-fresh bench. Any future score of a frozen rc2 on the spent holdout needs a D-010 decision (`docs/questions.md`), not tonight.
- **Rejected:** LLM/encoder fine-tuning on 1.3k rows; remote APIs for real text (D-009); rebuilding v7; holdout-informed anything;
  adding spent-holdout gold to training; e5-small arm; v7 places features.

## 4. Evaluation protocol

- **Selection:** grouped CV on train as in D1/D4 only. Paired bootstrap of coverage differences vs max(A0, A0p) on identical folds.
- **Dev (476 rows, not fresh, looked at >= 6 times):** each frozen arm scored once after thresholds freeze (manifest written first).
  Regression check, plus the G3 conditions below. **Holdout:** not opened, not scored. **Fresh sets:** none for household; no fresh claim.
- **Matcher metrics (3):** (1) preselected TP/FP, at most rule-unique pairs, FP counted over all 186 non-gold candidates and the 49
  one-sided records; (2) top-1 accuracy on equal-lag tie groups vs rc1 tiebreak and vs "show all tied"; (3) recall@3 over all 26.
  Plus order invariance over 20 row shuffles.

## 5. Expected outcomes (pre-registered, do not edit after start)

| Metric (grouped CV on train, unseen-merchant scale; cross-fitted thresholds) | Expected | Falsified if |
| --- | --- | --- |
| A0 coverage / precision | 0.03-0.12 / 0.98-0.995 (best case 0.15-0.25) | outside 0.02-0.30 (protocol bug) |
| A0p (PM) coverage / precision | 0.25-0.42 / 0.93-0.97 | coverage < 0.15 |
| A0p_nl (PM, no lexicon lookup) coverage | 0.18-0.38 | - |
| A1p vs max(A0, A0p) pooled coverage gain | +0.00 to +0.06 | gain <= 0 (places add nothing) |
| A3 vs A0p coverage gain | -0.02 to +0.03 | - |
| Places match rate on distinct real keys (score >= 0.85) | 0.10-0.35 | < 0.05 |
| CV-projected overall coverage of best arm (0.561 + 0.439 x unseen) | 0.68-0.75 | < 0.62 |
| Dev (not fresh), best arm overall coverage / precision | 0.70-0.76 / 0.96-0.99 | precision < 0.95 |
| Dev unseen (209), best arm coverage / silent precision | 0.37-0.45 / 0.93-0.97 | silent precision < 0.90 |
| Matcher: preselected FP over 186 + 49 | 0 | any FP |
| Matcher: tie-group top-1, ranking vs tiebreak | >= tiebreak (4 tie groups expected) | worse than tiebreak |
| Matcher: recall@3 over 26 | 0.92-1.00 | < 0.85 |
| Matcher order invariance | identical | any difference |
| Two rc2 builds | identical manifests | any diff |

Likely outcome: PM-level knowledge is already in A0p; places add a small increment; the bar is at best CV-projected.

## 6. Procedure (about 7 h compute; log configuration counts)

1. (0.3 h) Preflight: env (`models/encoder-env` or `uv run --extra lab-train --with rapidfuzz`), freeze/hash fold file, holdout-id exclusion.
2. (0.7 h) Places: preflight counts; features for distinct real train+dev keys to the private cache.
3. (0.3 h) Count of real mk2 keys exactly matching lexicon entries; A3 corpus build.
4. (2.5 h, background) CV: A0, A0p, A0p_nl, A1, A1p, A3 (nested; 20 workers); pooled, group-weighted, singleton, bootstrap.
5. (0.3 h) Freeze arm + thresholds in a manifest; score dev once each; slices with CP bounds; paired gain.
6. (1.0 h, parallel) Matcher folds/harness, metrics (1)-(3), shuffle test; LightGBM optional <= 1.5 h.
7. (1.0 h) Build rc2 (two builds), fit final models on train+dev, artifacts + manifests + reload equality.
8. (0.5 h) Reports (aggregates only), datasheet, sections 9-11, STATUS, notebook, push.

## 7. Acceptance gates

- **G1 integrity:** fold file hashed before fits; holdout read 0; stdout aggregate only; two builds identical; no real content in the diff.
- **G2 reproduction:** A0 inside the section 5 range (unseen scale) and A0p inside its range. Fail: stop, find the bug.
- **G3 household ship (all):** best arm beats max(A0, A0p) in pooled coverage AND in the group-weighted slice (each > 0, paired
  bootstrap lower bound reported); CV precision lower bound >= 0.93 (pooled CP); dev overall precision >= 0.95; dev-unseen silent
  precision >= 0.90 (point; lower bound reported); paired dev coverage gain > 0 over max(A0, A0p); reload equality. Pass: ships as
  `household-cat-rc2` (private). Fail: the best of rc1/PM stays shipped per this rule, negative result recorded.
- **G4 matcher ship:** LightGBM ranking ships only if metric (2) >= deterministic tiebreak and metric (1) has 0 FP; otherwise
  matcher-rc2 = rule + "ties shown together". Order invariance required either way.
- **G5 bar:** reported as "CV-projected" only. No "met", "validated", or "holdout" wording for rc2. STATUS keeps rc1 holdout
  0.552 @ 0.979 as the last fresh measurement. Required wording: "grouped-CV (train, Claude-policy labels, nested/cross-fitted
  selection, N configurations) unseen-merchant coverage X->Y at precision lower bound >= 0.95; projected overall Z on the dev mix; dev
  (not fresh, used >= 6 times) A @ B; no fresh evaluation."

## 8. Deliverables

`experiments/rc2/*.py` (no real content), `release/rc2/` + private part, `private/lab/models/rc2/` with manifests,
`docs/datasets/rc2.md`, `reports/rc2-cv.md` (aggregates only), plan sections 9-11, STATUS, notebook, questions (why rc1 shipped arm a;
whether a frozen rc2 should ever be scored on the spent holdout, D-010).

## Risks

- Places match real descriptors poorly (processor prefixes, truncation): bounded by section 5 falsifier; slow F: reads (batch unique keys).
- Overfitting to 1,294 rows: few tunables (M weight, v7 weight, score cut), nested selection, configuration count reported.
- Dev exposure (>= 6 looks) makes dev a regression check only; no fresh household set exists.
- Matcher gold is tiny and model-labelled; thresholds unprovable to 0.99; D-012 confirm-suggestions either way.
- Places and Overture licences are not re-verified; features stay private, nothing redistributed.

## 9-11. Results, expected vs actual, deviations

(Filled after execution.)
