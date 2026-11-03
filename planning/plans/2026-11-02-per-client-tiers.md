# Per-client three-tier categorizer: simulate on spent ledgers, confirm once on fresh Delaware 2014-2019

- Status: completed 2026-11-02: G1 fail on the tier-3 clause (0.935); silent 0.964, G2/G3 pass; adopted without tier 3 (see section 11)
- Written: 2026-11-02 by Claude Opus 5.5 (orchestrator)
- Executor: Claude Sonnet python-engineer subagents; Opus reviews
- Related: [multi-source calibration](2026-11-02-multisource-calibration.md), [cascade](2026-11-02-cascade-calibration.md),
  [public ledgers](2026-11-02-public-business-ledgers.md); code `experiments/public_ledgers/{cascade_eval,calib_eval,fresh}.py`

## 1. Problem

One global M2 threshold does not hold 0.95 across sources or periods (held-out 0.64-0.92). The app sees one client at a time and
collects that client's answers, so it can calibrate per client. We have not measured whether per-client calibration plus a
per-client answer memory reaches 0.95 for silent filing, how fast, or what precision a "review" tier runs at.

## 2. First principles

A deployed categorizer is a loop per client: it files some rows silently, flags some for review, asks about the rest, and remembers
answers. Reviewed and asked rows become labelled (the accountant checks them); silent rows do not. Per-client calibration uses only
that client's earlier labelled rows, in time order, so it is honest about drift between clients. Precision must be measured on the
client's later months only.

## 3. Decisions

- **D1 Clients.** Client = (source, unit, window), merging sub-ledgers; month index = months since the window start (1..12),
  processed in posted_date order.
  Dev clients (step 1): all F (fresh/, 2019-10..2023-09) and DC clients (rows never used for M0/M1/M2 fitting; both spent). DC
  clients include all DC rows: dc_audit rows are routed through the tiers (M0/M2 scored) and can become labelled, but are excluded
  from metrics.
  Test clients (step 2): F2 (fresh2/) ledgers excluding the partial 2013-10 window. Mappable rows are scored; U rows are skipped in all
  metrics but stay in ledgers as context (ledger features as built).
- **D2 Models.** M0 and M2 refit exactly as in cascade_eval.py (equivalence check must pass). No new model is fitted. M2 probs and
  M0 conf per row; M2 top-3 per row. For the simulation, ledger features for a row in month j are recomputed from that client's rows
  posted in months 1..j only (same features() code, prefix ledger; models not refit). The equivalence check still uses full-ledger
  features. Report tier-3/review precision under both feature sets on dev.
- **D3 Tiers per row (in month order).**
  1. *Client memory*: if this client has a labelled earlier row with the same mk2, file the most recent labelled category silently.
  2. *Lookup*: else if M0 conf >= .998 and M0 pred != Other, file M0 silently.
  3. *Per-client M2 silent*: else if the client has a threshold t_c and M2 top-1 prob >= t_c and pred != Other, file M2 silently.
  4. *Review*: else if M2 top-1 prob >= t_review (= 0.90, the prior A-dev M2 threshold, fixed) and pred != Other, file M2 flagged.
  5. *Ask*: else ask; show M2 top-3.
  Rows in tiers 4 and 5 become labelled with gold at the end of their month (accountant reviewed/answered). Silent rows stay unlabelled.
- **D4 t_c.** Set once, at the end of burn-in month m, from that client's labelled rows in months 1..m whose tier was 4 or 5 (all
  non-memory, non-lookup rows in burn-in are labelled, since no t_c exists then): t_c = smallest t in thresholds_grid() with precision
  >= 0.95 on labelled rows with M2 prob >= t and >= n_min such rows; if none, the client has no tier 3. Fixed thereafter.
  Precision for t_c counts only rows with M2 pred != Other.
- **D5 Step-1 settings choice (dev only).** Grid m in {1, 2, 3, 6}, n_min in {10, 20, 40}. Choose the pair with the highest silent
  share on months 7..12 for every m (common window) among pairs whose pooled silent precision >= 0.955 and tier-3 precision >= 0.95
  on dev, ties -> larger n_min. Also report full-year (months 1..12) silent share and questions per 100 rows, burn-in rows counted
  as not silent, and the share of clients and rows whose client obtained a t_c. If none
  qualify, choose the pair with the highest silent precision and record "no qualifying pair". Frozen before step 2.
- **D6 Metrics (months 7..12 primary for every m; months m+1..12 and 1..12 secondary).** Per tier: share of rows, precision; silent total share/precision; review share/precision;
  ask share and top-3 accuracy; questions (tier 5) per 100 rows by month index; silent share vs cumulative labelled count bucket
  (<25, 25-50, 50-100, 100-200, >200). Cluster bootstrap by client (1000) for silent precision and review precision.
  Every metric is also reported for F2-new unseen rows and for seen rows separately, both row-weighted and client-weighted (median
  client). G1's tier-3 clause is evaluated on F2-new unseen rows as well; failure there means tier 3 is adopted for seen vendors only.
  Report counts of U rows routed to each tier (their correctness cannot be measured).
- **D7 Household.** Not simulated (one household ledger; its split is by merchant fold, not time). Household tiers are reported from
  the existing result (M0 0.955 precision at 0.79 coverage on household dev) and labelled as not re-measured.
- Rejected: re-calibrating t_c monthly (labelled rows above t_c stop arriving, selection bias); global K (failed G0).

## 4. Scope and constraints

In: simulation code, dev grid, one frozen test run on F2, close-out, GOAL/STATUS/decisions update, backlog. Out: model retraining,
map edits, new sources, household simulation. Privacy: household rows only in-process for the refit; stdout and committed files are
counts/metrics only; holdout never opened; nothing real leaves the machine. Local desktop execution allowed. Budget ~1.5 hours.

## 5. Expected outcomes (pre-registered, do not edit after start)

| Metric (after burn-in) | Dev (F+DC) expected | F2 test expected |
| --- | --- | --- |
| A qualifying (m, n_min) pair exists | yes (p ~ 0.7) | - |
| Silent precision (tiers 1-3) | 0.955-0.98 | 0.94-0.975 |
| Silent share | 0.30-0.60 | 0.30-0.60 |
| Of which client memory | majority of silent | majority of silent |
| Review precision | 0.80-0.92 | 0.78-0.92 |
| Review share | 0.10-0.30 | 0.10-0.30 |
| Ask share | 0.20-0.50 | 0.20-0.50 |
| Top-3 on asked rows | 0.60-0.85 | 0.60-0.85 |
| Questions per 100 rows, month 12 vs month m+1 | lower by >= 25% | lower by >= 25% |

Falsified if F2 silent precision < 0.93 or silent share < 0.15.

## 6. Procedure

1. Write `experiments/public_ledgers/tiers_eval.py` (simulate per D1-D6; reuse cascade_eval refit + equivalence check).
2. Dev run on F+DC over the D5 grid; choose and freeze (m, n_min); write `fresh2/tiers-dev.json` (public). Check: per-tier counts
   sum to scored rows; no client uses labels from its own later months.
3. Test run once on F2 with the frozen settings; write `fresh2/tiers-test.{json,md}`.
4. Close-out: §9-11, report addendum, notebook, STATUS/GOAL/decisions (three-tier design + numbers), backlog in STATUS.

## 7. Acceptance gates

- **G1 (F2 silent):** pooled silent precision >= 0.95 (point) and client-bootstrap lower bound >= 0.93; silent share >= 0.15; AND
  tier-3 (per-client M2) precision >= 0.95 (point) with lower bound >= 0.90 on >= 300 tier-3 rows (fewer = tier 3 not adopted).
  Tier-1 precision is reported as an upper bound set by merchant-code label consistency, with the share of (client, mk2) pairs having
  more than one gold category in the window; it is not evidence of memory precision on accountant labels.
- **G2 (F2 suggester):** top-3 accuracy on asked rows >= 0.70.
- **G3 (learning):** in months 10-12, questions per 100 rows with tier 1 enabled <= 0.75 x the same simulation with tier 1 disabled
  (same clients, months, t_c), pooled, with client-bootstrap upper bound < 0.85.
- Adopt the three-tier design (with frozen m, n_min, t_review) for the business categorizer iff G1 passes; G2/G3 decide whether
  the suggester and memory claims are made. Never re-tune on F2.

## 8. Deliverables

`tiers_eval.py`, dev/test json+md, this plan completed, report addendum, notebook entries, STATUS/GOAL/decisions updates; commits on
main, pushed.

---

## 9. Results (filled after execution)

- Equivalence exact (M2 t 0.90, DC-unseen 0.3766 / 0.889, M0 t 0.99, drift 0). Prefix features at the last month equal cached full
  features (max diff 0). Runtime: dev 322 s, test 255 s (20 workers). Evidence: `v7/public_ledgers/fresh2/tiers-{dev,test}.json` (local).
- Dev (F+DC): 1,184 clients, 609,281 scored rows, 307,798 in months 7..12. No (m, n_min) pair qualified (tier-3 precision 0.921-0.941
  < 0.95); D5 fallback chose m=6, n_min=40 (highest silent precision 0.977). Prefix vs full features tier-3 0.9412 vs 0.9419.
- F2 test (months 7..12, 394,173 scored rows, 1,409 clients), m=6, n_min=40, t_review 0.90:

| Tier | Share | Precision |
| --- | --- | --- |
| 1 client memory | 0.549 | 0.9987 (upper bound: merchant-code labels; multi-gold (client, mk2) pairs 0.2%) |
| 2 lookup (M0) | 0.073 | 0.784 |
| 3 per-client M2 silent | 0.215 | 0.935 [0.930, 0.940] (84,678 rows); F2-new unseen 0.868 [0.857, 0.879] |
| Silent total (1-3) | 0.837 | 0.964 [0.960, 0.967] |
| 4 review | 0.064 | 0.961 [0.956, 0.965] |
| 5 ask | 0.099 | top-3 accuracy 0.863 |

- G3: questions per 100 rows in months 10-12 with memory = 0.427x without [0.398, 0.459]. t_c reached by 51.9% of clients (84.7% of rows).

## 10. Expected vs actual

| Metric | Expected (F2) | Actual | Verdict |
| --- | --- | --- | --- |
| Qualifying (m, n_min) on dev | yes (p ~ 0.7) | none | miss |
| Silent precision | 0.94-0.975 | 0.964 | hit |
| Silent share | 0.30-0.60 | 0.837 | miss (higher: memory 0.549) |
| Memory majority of silent | yes | 0.549 of 0.837 | hit |
| Review precision / share | 0.78-0.92 / 0.10-0.30 | 0.961 / 0.064 | miss (better, smaller) |
| Ask share | 0.20-0.50 | 0.099 | miss (lower) |
| Top-3 on asked | 0.60-0.85 | 0.863 | miss (higher) |
| Questions drop | >= 25% | 57% vs memory off | hit |
| G1 | - | silent clause pass; tier-3 0.935 < 0.95 | **fail** |
| G2 / G3 | - | 0.863 / 0.427 | pass / pass |

Public card vendors recur heavily within a client, so memory (labels confirmed earlier for that client) carries most rows; its 0.999 is
an upper bound because public labels are merchant-code derived and consistent per merchant, while accountant labels are not.
Per-client M2 silent filing reaches 0.935, close to but under 0.95 (0.868 on new vendors). M0 lookup is the weakest silent tier on
business rows (0.784): household/synthetic lookup keys collide with business vendors whose category differs.

## 11. Deviations and follow-ups

- Deviations: a remembered "Other" is not filed silently; U rows routed but never labelled; G3 tier-1-off reuses the tier-1-on t_c;
  4 F2 clients merged from 8 sub-ledgers; F2 seen includes household keys; client-weighted metrics use the median over clients with
  >= 10 relevant rows.
- **Adopted design (post-hoc reading of the gates, recorded as such):** G1 failed only on tier 3, so the business categorizer ships as
  memory -> lookup -> review (M2 >= 0.90, flagged) -> ask with M2 top-3. Per-client M2 rows go to the review tier, not silent, until
  a tier-3 variant passes 0.95 on fresh data. This configuration (tier 3 folded into review) was not simulated as a single run; its
  numbers follow from the tier table above but are not a separate measurement.
- Follow-ups: fix lookup collisions on business rows (0.784): gate household/synthetic lookup keys by entity type or demote them to
  review; measure memory on accountant-style labels (design partners). F2 is now spent.
