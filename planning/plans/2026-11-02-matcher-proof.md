# Matcher proof on the work split, plus a business lookup gate

- Status: completed 2026-11-02: matcher "insufficient n" (26/26, 0 FP, 0 FN; CP lower bound 0.868) -> ships as confirm-suggestions; B0 adopted, B1 as review suggestions
- Written: 2026-11-02 by Claude Opus 5.5 (orchestrator)
- Executor: Claude Sonnet subagents (labelling, engineering); Opus reviews and adjudicates
- Related: [v5 real-full plan](2026-11-02-v5-real-full-dataset.md), [per-client tiers plan](2026-11-02-per-client-tiers.md) §11,
  `experiments/v7/pairing.py`, `experiments/statement-trial/MATCHER.md`, `experiments/public_ledgers/tiers_eval.py`

## 1. Problem

Part A. The matcher target (precision >= 0.99, recall >= 0.95) has never been measurable on real data. v5 realfull labelled only
212 rule/hard candidates (26 positives, 10 in dev); the recall scan was replaced by category labels, so pairs the generator never
proposed are unknown. Dev: rule 10 TP / 1 FP / 0 FN; matcher auto 10/0/0 (`private/lab/v5/realfull/match2.json`). With 10
positives no claim above ~0.7 recall is supported.

Part B. In the per-client simulation the M0 lookup tier filed 7.3% of business rows silently at 0.784 precision: household and
synthetic lookup keys collide with business vendors whose category differs.

## 2. First principles

A matcher links two rows of the same money movement across the user's own accounts (card payment, inter-account transfer). Its
signal is amount, sign, date lag, account pair and descriptor. Recall can only be measured against a pair list built without the
generator, so a reader must go through every row. One household has few such pairs (about 2 cards x 12 months of payments plus
transfers), so exact-binomial lower bounds stay wide: 0 errors in n gives a 95% one-sided lower bound of 0.05^(1/n), which needs
n >= 59 for 0.95 and n >= 299 for 0.99. This plan states what one household can prove and does not inflate it.

For Part B, the app knows whether a client is a business. Household/synthetic merchant keys were learned from personal spending;
for a business client the same merchant often maps to a different category (e.g. a restaurant as meals vs. supplies).
That the app knows the client type is a product assumption (onboarding field), recorded in `docs/questions.md`.

## 3. Decisions

- **A-D1 Universe.** All 1,770 work rows in `private/lab/v5/realfull/labelled.jsonl` (1,294 train, 476 dev). Holdout statements are
  never read. Only Claude models read rows; stdout and committed files are counts/metrics only. Export fields: row id, date,
  amount, currency, account id, account type, description only (no prior category labels or pair labels), plus each account's
  covered date range.
- **A-D2 Exhaustive gold.** Two independent Sonnet passes with different orderings: A by calendar month across all accounts with a
  10-day edge overlap; B per account over the full range, sorted by date. Each pass gives every row a disposition: linked (with the
  counterpart row id and type `card_payment`, `transfer`, `refund`, `duplicate`), `one_sided`, or `none`. Line-of-credit draws/
  repayments and investment movements are `transfer`. Neither pass sees generator candidates, system outputs or prior labels.
  Links are deduplicated by row-id pair; conflicting counterparts go to adjudication. Opus adjudicates seeing only the rows and the
  two passes (the 4 prior `needs-user` pairs keep their flag). The gold sha256 is recorded before any scoring; the cross-check
  against the prior 212 labels runs after that freeze and never edits the gold. The gold is model-labelled, not human-reviewed.
- **A-D3 Gated scope and scoring.** Gated gold = `card_payment` + `transfer` pairs with both rows in the work split. Precision
  denominator = all predicted pairs; TP = prediction equals a gated gold pair; a prediction matching a refund/duplicate is reported
  separately and counts as FP; matching `one_sided`/`none` is FP. Dev set = pairs with at least one dev row (same for all
  systems). Rows labelled `one_sided` within 10 days of an account's coverage edge are counted (possible holdout counterparts).
  Recall denominator = all gated gold pairs in the scored set; pairs a system's generator never proposes are FN.
- **A-D4 Systems.** (S1) the `rf_pairs.py` `kind=='rule'` logic unchanged: different accounts, opposite sign, exact amount, lag
  <= 5 days. (S2) matcher-v6 as persisted (sha256 recorded at run; prefix `a1d7cff0`) over the `rf_pairs.py` candidate generator,
  auto-match = the match2 dev `auto` rule as coded, labelled "dev, selection-exposed" (dev was used to compare arms earlier).
  (S3) matcher retrained on the 69,040 synthetic v5 pairs plus **new-gold** pairs with both rows in train, same features as match2
  (no `source_pair`), auto threshold by train CV zero-FP rule. Assignment for all systems: greedy one-to-one by (score, then smaller
  lag). Generator recall on gated gold is reported. S1 is scored on all work rows and on dev; S2/S3 on dev only.
- **A-D5 Statistics.** Clopper-Pearson 95% intervals are the only gate statistic; a month cluster bootstrap is shown only when
  there are errors. Pair types reported separately.
- **B-D1 Gate.** For business clients, household/synthetic lookup keys are not used for silent filing. B0: drop them (rows fall to
  review/ask). B1: B0 plus a public business lookup (majority category, support >= 5, purity >= 0.95) built from A-train + F + DC
  payee keys **excluding every unit that appears in F2**. B1 lookups go to the flagged review tier, never silent.
- **B-D2 Check.** Re-run `tiers_eval.py` on F2 in the adopted D-011 configuration (tier 3 folded into review; m=6, n_min=40,
  t_review 0.90) for baseline, B0, B1; report all tier shares and precision, plus the `new_unseen` slice. F2 is spent and its labels
  are merchant-code derived, so B1 precision is an upper bound. Household is not simulated here and is reported as not re-measured;
  the gate only applies when the client is marked business.
- Rejected: grouped CV over train+dev for S3 (fits on dev); synthetic pair metrics as proof (reported only, fictional).

## 4. Scope and constraints

In: two labelling passes, adjudication, scoring script, B0/B1 rerun, close-out, STATUS/GOAL updates. Out: new pair features,
model search, holdout. Privacy: work rows only to Claude; nothing real in repo, Notion or non-Claude prompts; local desktop
execution allowed; no spend. Budget ~1.5 hours.

## 5. Expected outcomes (pre-registered, do not edit after start)

| Metric | Expected |
| --- | --- |
| Gated pairs (card_payment + transfer), all work rows | 35-90 |
| Pairs not in the prior 212 candidates | 3-15 |
| A/B agreement on gated pairs | >= 0.95 |
| S1 rule precision / recall, all work rows | 0.88-0.97 / 0.85-0.98 |
| S2/S3 dev precision / recall | 0.90-1.00 / 0.80-1.00 |
| Any system meets 0.99 / 0.95 with CI lower bounds >= target | no |
| B0 lookup-tier share on F2 business rows | 0.073 -> 0 (by construction) |
| B1 lookup tier precision / share | 0.93-0.98 / 0.03-0.10 |
| Silent total precision, B0 (memory only) | >= 0.99 |

Falsified (for Part A's "rule is close") if S1 recall < 0.85 on gated pairs.

## 6. Procedure

1. Export work rows by month (in-process, scratchpad only, outside the repo) for the two passes; run passes A and B in parallel.
2. Merge, adjudicate, write `private/lab/v7/match-gold.jsonl` and counts.
3. Score S1-S3 (`experiments/v7/match_proof.py`), write `private/lab/v7/match-proof.json`.
4. In parallel with 1-3: implement B0/B1 in `tiers_eval.py` behind a flag; rerun on F2; write `fresh2/tiers-lookupgate.json`.
5. Fill §9-11, update STATUS/GOAL matcher rows, notebook, commit and push.

## 7. Acceptance gates

- **GA1 (gold quality):** agreement = |A ∩ B| / |A ∪ B| on gated typed pairs >= 0.90 before adjudication. Fail -> a third pass on the
  disagreements; if it still fails, the gold is reported as low-agreement and no system can be "consistent".
- **GA2 (target):** "proven at target" = precision CP lower bound >= 0.99 and recall CP lower bound >= 0.95 (expected impossible at
  this n). "Consistent with target" = point precision >= 0.99, zero FN, and >= 59 gated pairs scored on data not used to select the
  system; only S1 on all work rows can qualify. Otherwise "below target". S2/S3 dev results can only make them suggesters.
- **Ship rule:** auto-match only for a "consistent" system; otherwise matches are suggestions the user confirms. Never re-tune on
  the gold after seeing it; any fix is a new plan.
- **GB1:** ship B0 for business clients by default. B1 may add flagged review-tier suggestions if its F2 precision (upper bound)
  >= 0.95; a silent B1 needs a fresh evaluation on non-merchant-code labels.

## 8. Deliverables

`experiments/v7/match_proof.py`, `tiers_eval.py` flag, local metrics files, this plan completed, STATUS/GOAL updates, notebook
entries; one commit on main, pushed.

---

## 9. Results (filled after execution)

Part A (local evidence `private/lab/v7/matchgold/match-gold.json`, sha256 124f421c..., and `private/lab/v7/match-proof-S1.json`):

- Two Sonnet passes over all 1,770 work rows. Gated pairs A 26, B 26, Jaccard 1.0 (GA1 pass). Types: card_payment 18, transfer 8.
  Refunds: A 5, B 4 (4 agreed; 1 disputed, non-gated). one_sided: A 38, B 49 (B also marked crypto e-transfer credits). No
  duplicates. Adjudication was needed only for non-gated rows (refund = agreed set; one_sided = union).
- Cross-check after freeze: the gold equals the prior 26 positives exactly (0 new pairs, 0 prior negatives in gold).

| System | Scored set | Pred | TP | FP | FN | Precision [CP lb] | Recall [CP lb] |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S1 rule, one-to-one | all work rows | 26 | 26 | 0 | 0 | 1.000 [0.868] | 1.000 [0.868] |
| S1 rule, one-to-one | dev | 10 | 10 | 0 | 0 | 1.000 [0.692] | 1.000 [0.692] |
| S2 matcher-v6 auto (match2, dev, selection-exposed) | dev | 10 | 10 | 0 | 0 | 1.000 [0.692] | 1.000 [0.692] |

- Generator (rf_pairs.py) recall on gated gold 1.0. Without one-to-one, the rule's 30 candidates carried 4 FP (repeated amounts);
  greedy one-to-one by lag removes all 4.

Part B (public, `v7/public_ledgers/fresh2/tiers-lookupgate.{json,md}`), F2 months 7-12, 394,173 rows, D-011 configuration:

| Run | Memory (silent) | Lookup (silent) | Review | Ask, top-3 | Silent total |
| --- | --- | --- | --- | --- | --- |
| none | 0.574 @ 0.9986 | 0.073 @ 0.784 | 0.225 @ 0.968 | 0.128, 0.878 | 0.647 @ 0.9745 |
| B0 | 0.623 @ 0.9987 | 0 | 0.248 @ 0.970 | 0.130, 0.879 | 0.623 @ 0.9987 |
| B1 | 0.623 @ 0.9987 | 0 | 0.263 @ 0.971 (B1 0.063 @ 0.988) | 0.114, 0.875 | 0.623 @ 0.9987 |

- B1 build excluded 536 F2 units (1,748 keys). On new_unseen F2 vendors B1 has no hits.

## 10. Expected vs actual

| Metric | Expected | Actual | Verdict |
| --- | --- | --- | --- |
| Gated pairs | 35-90 | 26 | miss (fewer) |
| Pairs not in prior 212 | 3-15 | 0 | miss |
| A/B agreement | >= 0.95 | 1.0 | hit |
| S1 precision / recall | 0.88-0.97 / 0.85-0.98 | 1.0 / 1.0 (one-to-one) | miss (better) |
| S2/S3 dev | 0.90-1.00 / 0.80-1.00 | S2 1.0 / 1.0; S3 not run | hit (S2) |
| Proven at target | no | no | hit |
| B0 lookup share | 0 | 0 | hit |
| B1 precision / share | 0.93-0.98 / 0.03-0.10 | 0.988 / 0.063 (review) | precision miss (higher), share hit |
| B0 silent precision | >= 0.99 | 0.9987 (upper bound) | hit |

GA2: 26 < 59 gated pairs, so no system is "consistent with target"; per section 7 the matcher ships as suggestions the user
confirms. This household's money movements are simple (exact-amount card payments and transfers within 5 days), so the rule with
one-to-one assignment makes no errors here; that cannot prove 0.99 and says nothing about FX, partial payments or business ledgers.
GB1: B0 ships for business clients; B1 adds flagged review suggestions (0.988, upper bound on merchant-code labels).

## 11. Deviations and follow-ups

- S3 not run: the new gold equals the prior positive set, so S3 would refit S2's labels. S2 numbers are match2's dev auto result
  (identical labels), not a re-run.
- B0 disables all of tier 2 (incl. M0 high-confidence LR rows), slightly broader than "household/synthetic keys".
- d011+none memory 0.574 vs prior 0.549: under D-011, former tier-3 rows go to review, are confirmed, and feed memory. The lookup
  tier reproduced exactly (0.0728 @ 0.784). The memory cause was not isolated by a separate run.
- Household not re-measured (not simulated in tiers_eval).
- Follow-ups: a matcher proof needs >= 59 (ideally ~300) error-free pairs: design partners' multi-account ledgers or more household
  months; add FX/partial-payment cases.
- **Correction 2026-11-02 (rc1 plan):** the 26/26 result depended on the input row order of `pair-rows.jsonl` for equal-lag
  ties among repeated amounts. Order-independent variants on the same gold: tiebreak (lag, date, id) 22 TP / 4 FP / 4 FN;
  abstain-on-ties 22 TP / 0 FP / 4 FN (precision lb 0.846). See `reports/rc1-not-fresh.md`. D-012 (confirm-suggestions) stands;
  tied candidates should be shown together, not resolved silently.
