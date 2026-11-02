# v5 realfull: final dataset, train categorizer + matcher overnight

- Status: in progress (Opus-high review AGREE-WITH-CHANGES, all 11 accepted)
- Written: 2026-11-02 by Claude Opus 5.5 (orchestrator)
- Executor: Claude Opus 5.5 + Sonnet/Opus labelling subagents (no Sol/Codex: real rows involved)
- Related: [v5 real full dataset](2026-11-02-v5-real-full-dataset.md), [category guide](../../docs/category-guide.md)

## 1. Problem

The 1,770 non-holdout real rows are labelled. The user checked all 131 morning items and 4 pairs and said "all look right"; there was no export.

The categorizer (lookup + TF-IDF) scores dev precision 0.996 at coverage 0.58. Unseen-merchant coverage is only 0.043, and that is the gap to "95% precision at maximum coverage".

The matcher has only 26 real positive pairs, 10 of them on dev. All 46 statements are already parsed, so no more real rows exist outside the holdout.

## 2. First principles

- At inference the categorizer sees one descriptor, the account type and the direction.
- Seen merchants are solved by lookup. Coverage on unseen merchants needs knowledge of merchant brands and descriptor noise that 515 labelled train items cannot provide.
- Both can come from sources that contain no private content:
  - a public merchant-to-category lexicon written from general knowledge;
  - descriptor-noise augmentation of the real train merchants, done by code.
- The matcher's signal is amount, date, direction and account. It is near-deterministic, so the main risk is the precision of near-amount and lag matches, not the model's capacity.

## 3. Decisions

- **Morning answers.** Fold them in as tier `user-confirmed` (verbal "all correct", recorded as such).
  - For the 33 user-conflict items, the confirmed Claude label supersedes the older user-gold.
  - Dev audit: 63 of 63 correct. The Wilson 95% upper bound on the label error rate is about 5.7%.
- **Lexicon L.** An Opus agent writes about 2,500 North American and Canadian merchant brands across the 23 guide categories. It uses general knowledge only, with no real rows in the prompt.
  - A second independent Sonnet pass labels the same brand list blind.
  - The lexicon keeps only brands where both passes agree, and it is committed to the repo because it is public knowledge.
- **Augmentation G.** Deterministic code variants of each train descriptor: store numbers, city/province suffixes, processor prefixes (SQ *, TST*, PAYPAL *), truncation to 18–25 characters, case and spacing.
  - Each variant inherits its parent's mk2, so it stays in the same CV fold.
- **Categorizer candidates.** Same nested merchant-grouped CV as before.
  - a: baseline lookup + TF-IDF.
  - aL: a, trained with lexicon rows as low-weight examples plus an exact brand-token lookup tier.
  - aG: a, with augmentation.
  - aLG: a, with both.
  - dLG: e5-small fine-tuned with a classification head on train + L + G (CUDA if it installs cleanly in a separate venv, otherwise CPU), lookup kept.
  - Selection is by U; ties go to the simpler model.
- **Matcher.** A two-tier output, because 26 positives cannot support a learned-only claim:
  - **auto-match** = rule AND LightGBM ≥ t;
  - **suggest** = rule OR LightGBM ≥ 0.5.
  - LightGBM trains on 69k synthetic pairs plus real-train pairs at weight 20.
  - t is chosen by leave-one-statement-month-out CV over all 212 real pairs (26 positives), then confirmed on dev.
- **Final models.** Refit on train+dev with the frozen hyperparameters and thresholds. Saved privately under `lab/models/v5-realfull/`, because under D-009 they are trained on real rows.
- **Rejected:**
  - More synthetic categorizer training: it failed twice (2026-10-31).
  - LLM categorizer: out of scope.
  - Tuning on the holdout: forbidden.

### Review changes (accepted 2026-11-02, before start; these override the sections above)

The Opus-high review returned AGREE-WITH-CHANGES. All 11 changes are accepted.

1. **Holdout labels.** The holdout scorer reports where its labels came from and which guide hash they follow. If they predate the current guide, the user relabels before any holdout number is used.
2. **How precision is reported.** Dev results are "Claude-policy agreement", reported next to the label-noise bound (Wilson upper bound 5.7%). A 95% claim can only come from a user-labelled holdout.
3. **Dev is a confirmation set.** It is not an unbiased estimate, because candidate c's dev result motivated the lexicon.
4. **Which model the numbers describe.** Dev numbers describe the train-only model. The holdout scores the refit model that actually ships.
5. **Matcher CV.** Run leave-one-statement-month-out on train pairs only, retraining per fold. Score dev once. The gate becomes 0 false positives in CV and 0 on dev. Auto-match stays a strict subset of the rule.
6. **Lexicon independence.**
   - The author prompt is committed verbatim and runs in a fresh subagent that has no session context.
   - The orchestrator never edits the list.
   - Overlap is reported separately against train mk2 and dev mk2, and flagged if dev overlap clearly exceeds train overlap.
7. **Lexicon tier threshold.** The lexicon tier gets its own CV-tuned switch and per-category allow-list under the U rule, instead of a fixed score of 1.5.
8. **Augmentation leakage.** CV held-out folds score original rows only. Augmentation patterns are frozen before step 4 and use train data only. Each parent gets at most 4 variants.
9. **Threshold grid.** Add 0.97, 0.98 and 0.99.
10. **Shippable model by morning.**
    - New step 0: refit baseline a and the rule-only matcher on the v2 labels and save them before any improvement work.
    - The lexicon step is capped at 90 minutes.
    - dLG (e5 fine-tune) is dropped.
11. **Summary wording.** Report precision together with its lower bound, never a bare "95%".

## 4. Scope and constraints

- **In scope:** categorizer + matcher only, local CPU/GPU (≤90% GPU), no spend, no uploads.
- **Holdout:** never read, never tuned on, never sent to any LLM. Final holdout scoring is one user-run command that prints aggregates only.
- **Where content goes:**
  - Real content stays in `private/`.
  - Lexicon agents see brand names only, never real descriptors.
  - Labelling agents may see train/dev rows (2026-10-30 permission).
- Shipped thresholds are frozen before dev scoring.

## 5. Expected outcomes (pre-registered)

| Metric | Expected |
|---|---|
| Lexicon size after A/B agreement | 1,800–2,400 brands; agreement 0.85–0.95 |
| Chosen categorizer on dev: precision | ≥0.97 |
| Chosen categorizer on dev: coverage | 0.62–0.72 (was 0.58) |
| Unseen-merchant coverage | 0.10–0.25 at precision ≥0.90 |
| e5 fine-tune (dLG) vs best TF-IDF variant, CV oracle coverage at p≥0.95 | within ±0.03; not chosen |
| Matcher auto-match | precision 1.0 on dev; CV precision ≥0.98 at recall ≥0.85 |
| Matcher suggest | recall 1.0 |
| Wall time | ≤5 h |

The approach is falsified if L and G add less than 0.03 of oracle coverage, or if the dev lower bound falls below 0.90.

## 6. Procedure

1. Write the morning answers into `labelled.jsonl` v2: tier `user-confirmed`, conflicts resolved, receipt re-hashed. Check: counts reconcile to 1,770.
2. Build the lexicon: an Opus pass writes the brand list and its categories, and a Sonnet pass labels the list blind. Keep agreements and drop the rest. Output `data/lexicon/merchants-na-v5.jsonl` (public). Check: no brand string is copied from real rows (a counts-only script compares overlaps by mk2; overlap is allowed but not sourced from real rows).
3. Write augmentation code in `experiments/v5/realfull_aug.py`. Check: variants stay in the parent's fold.
4. Run the categorizer CV for the five candidates; record U, CIs and oracle coverage, then pick a winner and freeze its thresholds.
5. Score the winner on dev once, reporting all / claude / seen / unseen.
6. Matcher: leave-one-statement-month-out CV for t, freeze it, then score on dev.
7. Refit both models on train+dev and save artifacts and model cards (input hashes, versions, thresholds). Write `experiments/v5/realfull_predict.py` and `experiments/v5/realfull_holdout_score.py`, which print aggregates only.
8. Commit the code, lexicon, plan and journal; push; update memory.

## 7. Acceptance gates

- **Categorizer:** dev precision ≥0.95 with a 95% lower bound ≥0.90. On failure, ship baseline a, which already passes.
- **Lexicon:** A/B agreement ≥0.80. On failure, drop L.
- **Matcher:** auto-match CV precision ≥0.98. On failure, ship rule-only auto-match with LightGBM as suggest-only.
- **Leakage:** no train/dev mk2 leakage inside CV folds; zero holdout reads (the holdout path is never opened by the pipeline).

## 8. Deliverables

- `lab/models/v5-realfull/{categorizer,matcher}/` (private)
- `data/lexicon/merchants-na-v5.jsonl`
- `experiments/v5/realfull_{aug,predict,holdout_score}.py`
- Updates to `experiments/v5/realfull_cat.py` and `experiments/v5/realfull_match.py`
- This plan with results; a journal entry; memory

---

## 9. Results (filled after execution)

(pending)

## 10. Expected vs actual

(pending)

## 11. Deviations and follow-ups

(pending)
