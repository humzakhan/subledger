# Release candidate rc2: datasheet

Counts, schema and permission states only. No descriptions, merchants, amounts or dates appear here.
Builder: `experiments/rc2/build_rc2.py` (rc2-builder-1); plan `planning/plans/2026-11-03-rc2-categorizer-matcher.md` (frozen at commit 975be30).
rc2 is rc1 plus the inputs the rc2 models use. Every unchanged rc1 file is a hard link to the rc1 file; rc1 is never modified. The unified
data-version rule is respected: rc2 shares the rc1 rows and adds derived inputs only.

## Parts

| part | location | content |
| --- | --- | --- |
| public | `F:/projects/finance-models-data/release/rc2/` | hard links to all rc1 public files, `manifest.json` (sha256 only for rc2 additions), this datasheet |
| private | `F:/projects/finance-models-data/private/lab/release/rc2/` | hard links to rc1 private files plus the rc2 real-derived inputs below, `manifest.json` |

## Added inputs (private part only; the public manifest records sha256 only)

- `folds.json`: mk2 -> outer fold (5 folds by `fold_of(mk2, 5, 'outer')`, as v5/v6) for household train (389 distinct mk2; fold sizes 70, 76, 80, 80, 83). Inner folds are the same hash with salts `inner-<f>` (4 folds) and `inner-full`.
- `places-feat.jsonl`: places lookup results for 558 distinct real mk2 (train + dev): 64 with any candidate, 31 mapped to a guide category at score >= 0.85. Source: `places_v1.sqlite` (Overture 2026-10-21.0, 1,632,140 Canadian rows, read-only immutable), scoring `places-lookup-1`, map `v6-map-2`. Manifest hashes the sqlite metadata.
- `v7-text.jsonl`: 24,616 distinct (folded key, category) text rows from v7 full train (146,202 distinct pairs, cap 1,500 per class, 23 classes); fictional.
- `prep.manifest.json`: counts and hashes. Lexicon-source exact key matches with real keys: train 8 of 389, dev 6 of 270 (counts only).

## Models trained from rc2 (private, D-009)

- `household-cat-rc2`: arm A0p (v6 PM: real lookup -> gated synthetic key lookup -> TF-IDF aG with rendered Overture/lexicon rows at weight 1.0) at threshold 0.9; train+dev fit with train-only CV thresholds.
- `matcher-rc2`: exact-amount rule plus a LightGBM ranking of rule candidates for equal-lag ties (preselect only, awaiting confirmation, D-012).

## Permission states

Unchanged from [rc1](rc1.md): household rows and pairs are local only (D-009); Overture/places terms not re-verified; v6 synthetic rows (`v6/pilot50k-m2`) are fictional renderings of Overture names and a Claude-written lexicon; no redistribution is authorised by this release.

## Holdout check

No holdout row, pair or gold label is read by any rc2 input (rc2 inputs are the rc1 work-split rows, v6/v7 fictional rows and public places data; the rc1 holdout-id assertions carry over unchanged). The spent rc1 holdout is not scored or used by rc2.

## Verification state

Built locally; two builds of both manifests compared byte for byte. Model results are in `reports/rc2-cv.md`. They are cross-validation on train and a not-fresh dev check, not a fresh evaluation.
