# v5 real-full dataset: categorizer + matcher, built end to end overnight

- Status: planned
- Owner: Opus orchestrator. Sonnet/Opus subagents label (work split only). Sol never sees real rows.
- User: unavailable overnight. Their checks are deferred to a short morning list.
- Scope: categorizer and matcher only, trained and run locally. No LLM training, no upload, no spend.

## Why
- Synthetic v5 failed categorizer acceptance twice, so the stop rule fired.
- Dev check: lookup + TF-IDF reached precision 0.80, coverage 0.148.
  - 87% of dev rows are merchants never seen in train.
  - All 8 errors were train-vs-dev label conflicts.
  - Train gold overuses Other (25%).

Conclusion: the dataset itself must be fixed and widened. That means all non-holdout real rows, labelled consistently by one policy, with honest tiers.

## Procedure
0. **Policy.** Add a nightlife rule to `docs/category-guide.md`:
   - bars, pubs and lounges → Dining & coffee;
   - nightclubs, venues, cover charges, event tickets → Entertainment;
   - "gas" in a venue name ≠ utility.

   Freeze the guide (sha256) before labelling.
1. **Population.**
   - Include all work-split transactions in the frozen v2 train and dev statements.
   - The holdout is never read.
   - Train and dev keep the existing statement split, unchanged.
2. **Double-blind Claude labels.**
   - Two independent Sonnet passes (A, B), by merchant group (mixed merchants per row). Each sees the frozen guide but never the other pass, existing gold, or model output.
   - Each row gets a category, a confidence and a short reason code.
3. **Adjudication.**
   - A == B → tier `claude-double`.
   - A ≠ B, or either pass says Other / low confidence → an Opus adjudicator picks the label → tier `claude-adjudicated`, flagged `needs-user`.
   - Existing user gold that conflicts with A == B → adjudicated and flagged. User gold stays the label until the user decides.
4. **Publish** `real-cat` v5 (registry, private), with:
   - input hashes, guide hash, and pass/adjudicator receipts;
   - tiers `user-gold` / `claude-double` / `claude-adjudicated`;
   - a frozen split.

   Counts only on stdout.
5. **Categorizer candidates**, trained locally on train:
   - (a) lookup + TF-IDF;
   - (b) lookup + e5 (local multilingual-e5, prefetched);
   - (c) (b) + public lexicon features.

   Thresholds come from nested leave-statement-out with U = correct − 19 × wrong (ties go to the higher threshold). Then one dev run. Report on all dev rows and on `claude-double` rows only.
6. **Matcher candidates.**
   - Over all non-holdout real transactions:
     - rule = same |amount| after sign normalization, opposite direction, different account, ≤5 days;
     - plus hard negatives: ≤10 days, near amounts within 2%, and same-account look-alikes.
   - Two independent Claude passes label match / no-match; disagreements are adjudicated and flagged.
7. **Matcher dataset + model.**
   - Real pairs, split by statement, plus 69,040 synthetic v5 pairs.
   - LightGBM is trained locally on synthetic + real-train and evaluated on real dev against the rule baseline.
   - Precision is reported with its CI. "Not estimable" is used where there are too few negatives.
8. **Morning list for the user (≤15 min):**
   - every `needs-user` row, plus a seeded 5% random audit of `claude-double`;
   - one confirm/correct page each for categories and pairs.

   The audit's error rate is published as the label-noise estimate.

## Gates (stop and report instead of continuing)
- Any holdout id is touched, any real row reaches Sol/Codex, the repo or stdout, or any network upload is attempted.
- Pass A vs B agreement < 0.80 → the policy is ambiguous. Stop after step 3 and report.
- Registry/hash receipts are missing, or the train/dev statement overlap is > 0.

## Expected outcomes (pre-registered; do not edit)
- A/B agreement 0.85–0.93; `needs-user` 8–15% of rows.
- Train Other share drops from 25% to ≤10%.
- Categorizer on dev at the U-optimal threshold: precision ≥ 0.95 on `claude-double` rows, with coverage
  - 0.15–0.30 for lookup + TF-IDF,
  - 0.25–0.45 for e5 variants.

  e5 beats TF-IDF on coverage by ≥ 0.05 at equal precision. 95% coverage is NOT expected; unseen merchants dominate.
- Matcher: LightGBM precision ≥ 0.98 at recall ≥ 0.95 on real dev pairs, and no worse than the rule baseline.

## Deviations
(none yet)

## Results
(pending)

## Expected vs actual
(pending)
