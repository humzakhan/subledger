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

## Review changes (Opus 5.5 high, AGREE-WITH-CHANGES; all accepted before work starts)
These amend the procedure and the expected outcomes above. Where they conflict, they take precedence.
1. **Threshold tuning.** Use folds grouped by `merchant_key_v2`, not by statement, so held-out folds mostly contain unseen merchants, as dev does.
2. **Two labelling passes.**
   - Pass A is Sonnet.
   - Pass B is Opus, with a reworded prompt and shuffled batches.
   - Agreement and the 0.80 gate are measured per merchant group. `claude-double` is silver, not gold.
3. **Dev labelling and reporting.**
   - Dev is labelled in separate batches.
   - Dev metrics are reported as "agreement with the Claude policy", split into seen and unseen merchants.
   - The morning audit covers ≥20% of dev rows. Dev precision is corrected by the audit error rate.
4. **Existing labels.**
   - The 271 dev rows (`user-declared-correct-draft`) are not user gold; they are relabelled like everything else.
   - Train user-gold rows that conflict with the new policy go to the morning list instead of being kept.
   - The "Other ≤10%" target is measured over all train rows.
5. **Decision rule.**
   - The candidate (a/b/c) is chosen on train-CV only.
   - Dev passes when precision ≥0.95 with the 95% lower bound ≥0.90.
   - Variants are compared on coverage at precision 0.95, with a paired statement bootstrap.
6. **Matcher.**
   - Pairs whose two legs fall in different splits go to dev, or are dropped.
   - Precision is also reported without the same-account look-alike negatives.
   - A Claude scan of transfer and payment rows that have no candidate gives a recall denominator.
   - With about 10 dev positives, precision may be reported as not estimable.
7. **Adjudicator.** It sees no model outputs and no labels from the other split. Its inputs are logged.
8. **Unattended-run safeguards.**
   - Checkpoint and resume per batch.
   - Schema-validate outputs, with capped retries.
   - Abort on a guide-hash mismatch or on injection-like descriptors (treated as data, flagged).
   - Cap wall-clock time and tokens.
   - The agreement gate runs before adjudication.
   - The morning list is prioritised (dev audit first), capped at about 150 rows, and the rest is deferred.

## Deviations
(none yet)

## Results
(pending)

## Expected vs actual
(pending)
