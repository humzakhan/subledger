# v7 ledger dataset: simulated books for collection-level categorization and matching

- Status: frozen r4 (2026-11-02; Opus-high review READY after round-3 D9 fix; execution started)
- Written: 2026-11-02 by Claude Opus 5.5 (orchestrator)
- Executor: Sol (simulator code; fictional/public inputs only); Claude Sonnet (archetype specs, independent
  business set, real-data targets and checks); Claude Opus (gates, review, integration). User runs holdout only.
- Related: `2026-11-02-v6-overture-synthetic.md` (row-level PM arm, renderer, Overture map v6-map-2);
  `2026-11-02-v5-realfull-train.md`; `docs/category-guide.md` @ a3b2d24; memory notes on generality and
  ledger-level requirements (2026-11-02). Round-1 reviews: Opus-high evaluation reviewer (15 findings) and
  Sonnet dataset-curator/bookkeeper (13 findings), both NOT READY; resolutions in §11.

## 1. Problem

Tickmark will mostly serve businesses, plus developers building private apps for individuals. No model can
know every vendor. v6 row-level signal (name, brand lexicon, Overture key lookup, rendered rows) reaches real dev
coverage 0.729 at precision 0.986, but only 0.383 at precision 0.950 on dev rows from unseen merchants (209 rows).
The rest are rows whose descriptor alone does not identify the vendor or purpose.

Bookkeepers resolve those by reading the *books as a whole*: the same unknown payee billed monthly at a fixed
amount; a biweekly payroll-provider debit plus a CRA remittance on the 15th; processor deposits that follow sales;
a business whose large vendors are food wholesalers is a restaurant, so those buys are cost of goods; a chequing
debit with an equal card credit two days later is a card payment. Per-row models and all our current datasets
cannot see any of this. v6 rejected a persona simulator; the product requirement now changes the model, so that
decision is reversed.

Data we have: 1,770 labelled real rows from **one household** (4 accounts; 1,294 train / 476 dev), 10 real matcher
dev pairs, a user-only holdout. We have **no real business statements**. Every business result in v7 is
synthetic-on-synthetic and is reported as unmeasured on real books. Finding public sample business statements is
a follow-up (§11), not a blocker, and the user is not asked to supply any.

## 2. First principles

- At inference the app sees all imported rows of one entity (accounts × months): descriptors, amounts, dates,
  signs, account types. Using unlabelled rows of the same ledger as context is legitimate if no label leaks.
- Collection cues computable from unlabelled rows only: (1) payee recurrence (count, months present, gap median and
  CV, day-of-month stability); (2) amount behaviour (fixed / drifting / variable, roundness, size relative to the
  ledger); (3) flows (sign, account type, counterpart rows of equal or near amount across own accounts, lags);
  (4) entity profile (mix of payee kinds → business type → re-weights ambiguous classes); (5) consistency (one
  payee, one class, unless amounts or flows split it).
- Simulation gives ground truth by construction but cannot certify precision. Only real rows score precision.
  Because a simulator makes structure cleaner than reality, cues must not determine labels by construction
  (shortcut control, D7), and an independently authored business set (D12) checks transfer across generators.
- Two label layers: the guide's 23 categories (scoreable on real gold), and a synthetic-only business class
  (`biz_class`) needed because the guide has no home for wages, remittances, COGS, owner draws, customer receipts.

## 3. Decisions

1. **Data version v7** for every artifact. Fictional outputs → `F:/projects/finance-models-data/v7/`;
   real-derived → `F:/projects/finance-models-data/private/lab/v7/`.
2. **Unit = ledger**: one entity, 1–4 own CAD accounts (chequing, business or personal card(s), savings, LOC;
   USD accounts are a follow-up), 12–24 consecutive months. Observable columns: `ledger_id, account_id, account_type, currency,
   posted_date, amount` (Decimal string), `raw_description`. Truth columns (export only, never feature inputs):
   `category` (guide v1), `biz_class`, `guide_mappable`, `payee_id`, `stream_id`, `pair_group_id`, `pair_type`,
   `reversal_of`, `refund_of`, `personal` (bool).
3. **Labels.** `biz_class` (synthetic only), 22 values: customer_receipt, processor_payout, cogs_inventory,
   wages_net, payroll_provider, subcontractor, payroll_remit, sales_tax_remit, income_tax_instalment,
   workers_comp, tax_refund, loan_payment, loc_interest, loc_draw_repay, lease, owner_draw, owner_contribution,
   shareholder_loan, capital_purchase, merchant_fees, operating_expense, personal. `schema.md` fixes a
   **total, deterministic map** `(event type, biz_class, vendor kind) → guide category`, with an explicit
   `unmappable` set (e.g. wages_net, owner_draw, loan principal) that sets `guide_mappable=false`; those rows are
   **excluded from guide-layer training and scoring**, and a predicted `Other` counts as abstention in every
   coverage metric. Examples: payroll_remit / sales_tax_remit / instalment → Government & taxes;
   processor_payout / customer_receipt → Income; merchant_fees / loc_interest → Fees & interest; cash deposit →
   Cash & ATM (guide wins on the primary layer). Real dev is scored on guide categories only; the entity-profile
   cue is scored on `biz_class` (synthetic only). T2125 lines are dropped (ill-defined for corporations and not
   descriptor-derivable).
4. **Archetypes (spec, public knowledge only)**: 15 business + 4 individual, authored by a Claude Sonnet worker
   as YAML (`experiments/v7/archetypes/`), never from real rows:
   - Business: B01 restaurant/café; B02 retail boutique (POS + Shopify); B03 general contractor; B04 professional
     services corp (accounting/law); B05 physio/health clinic; B06 hair/beauty salon; B07 trucking/courier
     owner-operator; B08 e-commerce store (online only, USD costs); B09 software/marketing agency corp (SaaS-heavy,
     USD); B10 residential landlord; B11 daycare; B12 fitness studio; B13 auto repair shop; B14 rideshare/delivery
     gig sole proprietor (one account); B15 freelance consultant sole proprietor (mixed).
   - Individual: I1 student, I2 single renter, I3 family homeowner, I4 retiree.
   - **Pre-registered `test_archetype` holdout: B11 daycare, B12 fitness studio, B13 auto repair** (no near-twin
     in train: no other childcare, membership-gym or vehicle-repair archetype). They draw train-group vendors only,
     so the slice isolates unseen business *type*, not unseen names.
   - Each YAML: entity form (sole prop / corp), province, accounts; income streams; vendor slots
     `{vendor source (Overture category set | lexicon category | template | person pool), biz_class, cadence law,
     amount law, seasonality, count range}`; payroll mode; owner-pay mode; tax filer profile; financing;
     card payoff behaviour; `personal_share`.
5. **Business mechanics (simulator rules, not per-archetype hand values)**:
   - Processor payouts = daily gross sales − fees, posted T+1/T+2 on the business-day calendar, batched; negative
     payouts after refunds/chargebacks; some banks show a separate monthly merchant-fee debit. Sales rows never
     reach the bank.
   - GST/HST/QST remittance = collected tax on trailing-period sales (province rate) − ITC share, filer frequency
     drawn per ledger (monthly/quarterly/annual); QST to Revenu Québec. Payroll remittance = employee withholding +
     employer share of the period's runs, due by the 15th (regular) or more often (accelerated). Income-tax
     instalments on Mar/Jun/Sep/Dec 15; workers' compensation (WSIB/CNESST/WorkSafeBC); occasional CRA refund
     credits (`tax_refund`, not Income on the business layer).
   - Payroll modes: provider lump debit (Wagepoint/ADP/Ceridian/Payworks), per-employee deposits, per-employee
     e-transfers, none. Net pay varies with hours. Owner pay: draw / salary / dividend; shareholder-loan movements
     both signs, usually one-sided (owner's personal account not imported).
   - Financing: loan payment (principal+interest single debit), LOC monthly variable interest at month end,
     LOC draws/repays, equipment/vehicle leases, BDC-style loans.
   - `personal_share ~ U(0.1, 0.6)` for sole proprietors and business cards; personal rows are `personal=true`.
   - Calendar: business-day posting rules, Canadian + Quebec holidays, weekend shifts, month-end clustering,
     seasonality curves, start/stop mid-window, step price increases, one-off shocks (equipment buy, reassessment).
   - Density: rows per account-month law per archetype (retail/restaurant card and POS-heavy ledgers reach
     several hundred rows/month).
6. **Payees.** Local vendors from Overture places (map v6-map-2, v6 address/noise filters) near the ledger's city;
   chains/online/SaaS from the agreed lexicon; banks/government/processors/payroll providers from templates; a
   **fictional person-name pool** (EN/FR/other, generated, not real people) for e-transfers, cheques, customers,
   staff, contractors, landlords. Cheques are sequential with gaps and clear 3–10 days after issue. A ledger reuses
   its payees. Names are never renamed.
7. **Shortcut control.** Cadence and amount laws are shared across classes: each guide category and each
   biz_class gets ≥ 2 laws, and each law serves ≥ 3 classes. Add skipped months, price changes, usage-based and
   annual subscriptions, irregular payment of fixed bills. Bank profile is assigned independently of archetype.
   G3 reports a **cadence/amount-only HGB** (no text) as the shortcut ceiling: accuracy on synthetic test vs the
   same model under merchant-grouped CV on real train (guide layer; biz_class reported too). If synthetic exceeds
   real by > 0.10, laws are re-mixed once before release.
8. **Renderer reused**: `experiments/v6/gen.py` `render()` imported (not copied), one bank profile per account
   fixed across the ledger, v6-iter2 calibration, FX tails only for foreign vendors with amounts derived from the
   row amount. **New business templates per bank profile, EN and FR** (step 2): MERCHANT DEPOSIT, SQ *, STRIPE
   PAYOUT, SHOPIFY PAYMENTS, MONERIS, CHQ 000123, PAD/PREAUTH CRA PAYROLL / GST-HST, REVENU QUEBEC, WIRE IN/OUT,
   ABM/BRANCH DEPOSIT, BUSINESS PLAN FEE, RETURNED ITEM/NSF, LOAN PMT, LOC INTEREST, e-transfer sent/received/
   autodeposit with names, payroll-provider debits. Processor/FX tails no longer depend on category.
9. **Matcher data.** `pair_group_id` supports n:m groups with `pair_type` ∈ {card_payment, transfer, loc_draw,
   loc_repay, refund, reversal, payout_fee, chargeback} and recorded amount delta and lag. Cases:
   multiple card payments per cycle, partial payments, same-account reversals (`reversal_of`), NSF/returned items. Decoys ≥ 1 per 20 positives: equal-amount non-pairs
   (twin subscriptions, external e-transfer equal to a later card payment, owner draw equal to a transfer).
   **Dropout augmentation**: 20% of ledgers get a copy that drops one account or 1–3 months after simulation
   (truth kept), so ≥ 20% of pair groups appear one-sided in those copies. `pairs/` exports labelled candidate pairs:
   same ledger, opposite signs, different own accounts (except reversals: same account, equal absolute amount),
   |Δamount| ≤ max($1, 0.5%) (payout_fee uses its type band), lag ≤ 10 days, at most 5 candidates per row
   (nearest lag first). Same-account candidates are also allowed for `refund`, `chargeback` and `payout_fee`
   (opposite signs, each type's own amount band). Matcher recall is computed over **all true pair groups** in the
   split, not only exported candidates; candidate-generation recall (true groups that reach `pairs/`) is reported
   per pair_type. The hard-decoy subset is reported separately.
10. **Splits frozen before any training**, assigned by hash of a **cross-source canonical payee group key**
    (folded name with legal suffix/store number removed; lexicon brand and Overture brand/name variants unified;
    groups sharing a folded 2-token prefix after removing stopwords/generic terms (LE, LA, LES, THE, DE, DU,
    CAFE, RESTAURANT, BAR, PIZZA, STORE, INC, LTD) are merged; merges are not transitive beyond the brand key;
    G3 reports the 10 largest groups and the test_vendor share per category). Splits: `train`, `val` (5% of train ledgers, for
    early stopping), `test_vendor` (ledgers that draw only test-group local/lexicon vendors; template/government/
    bank/processor lines are shared by design and reported separately by source), `test_archetype` (D4).
    Individuals split by ledger hash (80/10/10, no archetype holdout). Test groups must be absent from every
    synthetic tier of the PM prior used in v7. Ledgers and all derivatives (dropout copies) stay in one split.
    Per-ledger seed = hash(global seed, ledger_id) → parallel build is deterministic.
11. **Feature function is truth-blind.** `experiments/v7/ledger_features.py: features(rows)` accepts only the
    observable columns of D2. Payee/stream grouping is inferred by one descriptor normalizer on both synthetic and
    real rows. G3 asserts the signature and that no truth column is read. Features are computed per ledger window;
    "months present" is truncated at the window end (dev window included), never extended by future rows.
12. **Independent business set (transfer check)**: a separate Claude Sonnet worker, who never reads
    `simulate.py`, the archetype YAMLs or the law catalogue (it gets only the biz_class list, the category map and
    the category guide), authors 12 fictional business ledgers (6–12 months each) with its own
    script and its own judgment: late payments, irregular amounts, mixed personal use, missing months, odd
    descriptors. Labelled with guide category + biz_class. Reported separately; never pooled with household numbers.
13. **Real targets from real train only** (Claude, private, aggregates): rows per account-month and pair rate are
    **fitted**; gap-CV, amount-CV and day-of-month distributions are **held-out checks** (not fitted).
    Individual profiles spread ±50% around the fitted targets so the household is one point in a range; the
    held-out KS is computed on the I-profile closest to the fitted point (spread ×0) and also reported for the full
    spread. Fixes change fit-set parameters only; KS is reported before and after fixes.
14. **Stage-2 usefulness check (not a dataset gate; decides adoption)**: one gradient-boosted classifier
    (sklearn HGB) over [PM row prior + ledger features].
    - PM priors are **out-of-fold everywhere**: real-train rows by merchant-grouped folds (= threshold-CV folds);
      synthetic-train rows by 5 payee-group folds with PM's synthetic tiers refit per fold (v7 test groups never
      included). The PM baseline on real dev is the same PM that produced the real-dev priors.
    - One variant, S: stage-2 trained on synthetic train only; real train used only for thresholds. (S+R is a
      follow-up.)
    - **Matched precision**: both stage-2 and PM thresholds are chosen on real-train merchant-grouped CV so their
      CV precisions are equal (and each U-optimal under U = correct − 19·wrong at that precision), then applied to
      dev unchanged. Report paired U, a paired-bootstrap 95% CI of the coverage gain, and the dev risk–coverage
      curve.
    - **Headline = unseen-merchant dev slice.** All-row and seen-merchant gains are reported but not claimed
      (one household; vendor memorization risk).
    - Real context uses work rows (train + dev) descriptors/amounts/dates only; dev labels never used; holdout
      never read or used as context.
15. **Matcher check (data validity, not a model)**: the v5 exact rule scored on synthetic `pairs/` test, per
    pair_type and on the hard-decoy subset, to confirm the data contains cases the rule gets wrong. A learned
    matcher is a follow-up; real dev stays the known rule result (10/10, 1 FP).
16. **Size**: 4,000 ledgers (3,200 business, 800 individual) + 20% dropout copies; target 3–5M rows, cap 6M.
    Built once at full size. A 20-ledger run is only a crash/determinism test.
17. Rejected: LLM-written transactions (Xu 2406.14541; v3.1); renaming vendors (v3.1); replacing the guide as the
    primary label (breaks real scoring); T2125 labels; GAN/diffusion tabular generators; per-row-only datasets;
    staged pilots (user, 2026-11-02); 40+ archetypes today (scope; expansion is follow-up).

## 4. Scope and constraints

- In scope: archetype specs + schema map, business templates, simulator, independent business set, real targets,
  full build, exports, feature function, stage-2 and matcher checks, report. Target: data side done 2026-11-02.
- Out of scope: LLM fine-tuning, app integration, PDF statement rendering, new real labelling, archetype expansion.
- Privacy: real rows/targets never go to Sol/Luna or the web; Sol gets the fictional schema, YAMLs, Overture/
  lexicon paths and gen.py only. Real-data stdout counts-only. Holdout never read. Real-trained models stay
  private (D-009). No uploads, no spend. CPU local; GPU ≤ ~90% if used.
- Memory: streaming to shards (≤ 250k rows each); peak RSS ≤ 4 GiB; Overture via DuckDB with column projection,
  per-province pools cached under `v7/cache/`.
- Must not change: `docs/category-guide.md`, v6 outputs, `experiments/v5/**`.

## 5. Expected outcomes (pre-registered, do not edit after start)

| metric | baseline | expected | falsified if |
|---|---|---|---|
| household fidelity, held-out stats (gap-CV, amount-CV, day-of-month): KS vs real train | — | KS ≤ 0.20 each | any KS > 0.35 after 2 fixes |
| row fingerprint vs real train (v6 shape flags) | v6 pilot | within ±5 pts | > 10 pts |
| shortcut ceiling: cadence/amount-only accuracy, synthetic test minus real-train CV | — | ≤ +0.05 | > +0.10 after re-mix |
| v5 rule on synthetic `pairs/` test: precision / recall overall; precision on hard decoys | — | ≥ 0.95 / 0.70–0.90; decoys < 0.80 | rule ≥ 0.99/0.99 (data too easy) or recall < 0.50 (data broken) |
| stage-2 S, real dev **unseen** slice, coverage gain at matched precision vs PM | PM 0.383 | +0.05 to +0.20 | CI lower ≤ 0 |
| stage-2 S, real dev all rows, coverage gain at matched precision | PM 0.729 | +0.01 to +0.08 | reported, not headline |
| synthetic `test_archetype`, biz_class macro-F1 stage-2 vs PM-only (indicative) | PM-only | +0.10 or more | indicative only |
| independent business set, guide coverage at matched precision, stage-2 vs PM | PM | gain > 0 | ledger-resampled bootstrap CI lower ≤ 0 → cues don't transfer across generators |

Stage-2 or matcher misses do not block the dataset release; they decide whether stage-2 is
adopted, and the report states which cue failed to transfer.

## 6. Procedure

0. **Freeze inputs** (Claude): v6-map-2 hash, lexicon hash, gen.py commit, Overture 2026-10-21.0, guide @ a3b2d24.
   Commit v6 code first. Freeze this plan (r-final) before step 1.
1. **Real targets** (Claude Sonnet, private, aggregates only) → `private/lab/v7/ledger-targets.json` (fit set +
   held-out check set) from real train rows; dev contributes nothing.
2. **Specs** (Claude Sonnet, public knowledge) → 19 YAMLs + `schema.md` (biz_class list, total category map,
   law catalogue with sharing table, business template list EN/FR). Opus review (G1), one fix pass, then frozen.
3. **Simulator** (Sol, parallel with step 2 once `schema.md` is frozen; can stub YAMLs) → `simulate.py`,
   `ledger_features.py`, `export.py`, `README.md`, `targets.default.json` (fictional). Streaming, deterministic,
   receipt. Crash/determinism test on 20 ledgers; Claude reads 3 full ledgers (B01, B03, I3) month by month.
4. **Independent business set** (Claude Sonnet, isolated brief, parallel with 3) → `v7/indep_biz/` 12 ledgers.
5. **Fit** (Claude): real fit targets → simulator; held-out KS and fingerprint checks; ≤ 2 parameter fixes.
6. **Full build** (Claude runs): shards, features, pairs, receipt. G3 integrity + shortcut ceiling.
7. **Usefulness checks** (Claude Sonnet, private): stage-2 S; rule on synthetic pairs; independent set; synthetic
   test slices. One run each, no sweeps beyond HGB default + one learning-rate/leaf grid (≤ 6 configs) on `val`.
8. **Report and publish**: `reports/v7-ledger-dataset.md` (aggregates only), plan results, journal, memory;
   commit and push to main. Holdout scoring handed to the user later.

## 7. Acceptance gates (dataset release)

- G1 specs: all 23 guide categories and all 22 biz_class values reachable; map total; every archetype has ≥ 1
  income stream; law-sharing table satisfies D7; holdout archetypes have no near-twin. Fail → one fix pass; if
  still failing, ship with the gap documented and the missing classes listed.
- G2 fidelity: §5 rows 1–2 within "falsified" bounds after ≤ 2 fixes. Shape-only misses ship documented;
  recurrence/gap structure KS > 0.35 stops the release (the core cue would be fiction).
- G3 integrity: split disjointness by canonical group key; no test group in PM synthetic tiers; determinism (20-
  ledger rebuild hash equal); Decimal-only amounts; every pair group balances within its recorded delta; card
  balances reconcile per period; feature function truth-blind; shortcut gap ≤ +0.10 (after ≤ 1 re-mix, else
  ship documented); matcher-rule row of §5 not falsified (else fix pair generation once).
- Usefulness (§5 rows 5–8) is **not** a release gate; it decides adoption of stage-2.

## 8. Deliverables

`experiments/v7/{archetypes/, schema.md, simulate.py, ledger_features.py, export.py, stage2.py,
README.md, targets.default.json}`; `v7/indep_biz/`; private `ledger-targets.json`, `stage2-dev.json`; v7 shards + receipt in `F:/projects/finance-models-data/v7/`; `reports/v7-ledger-dataset.md`;
this plan completed; journal entry; commits pushed to main.

---

## 9. Results (filled after execution)

(pending)

## 10. Expected vs actual

(pending)

## 11. Deviations and follow-ups

Round-1 review resolutions (pre-execution): in-sample PM prior → OOF priors (D14); truth leakage → truth-blind
features (D11); seen-vendor memorization → unseen headline, variant S (D14); unmatched precision → matched
precision + bootstrap CI (D14, §5); unrepresentable business flows → biz_class + total map (D3); T2125 dropped
(D3); cadence-defines-category → shared laws + shortcut ceiling (D7); fitted-stat fidelity → held-out stats (D13);
chain leakage across splits → canonical group key (D10); unnamed holdout archetypes → B11–B13 (D4); tidy pairs →
n:m, decoys, dropout, reversals, FX (D9); unfalsifiable matcher row → learned matcher (D15); unfailable G4 →
usefulness decides adoption only (§7); scope → 15+4 archetypes (D4); household templates → business templates (D8);
processor netting, remittance tied to revenue, payroll/owner modes, person pool, personal share, financing,
calendar, density (D5–D6); single-generator circularity → independent business set (D12).

Round-2 (Opus-high re-review) resolutions: synthetic priors OOF by payee-group folds (D14); matched precision
defined on real-train CV (D14); relative shortcut gap (D7); scope cut — S+R, USD/FX pairs and learned matcher moved
to follow-ups (D2, D9, D14, D15); bounded pair candidates (D9); unmappable rows excluded, `Other` = abstention
(D3); stopword-safe group merging (D10); independent author denied the law catalogue, CI-based pass (D12, §5);
KS on the unspread profile (D13).

Follow-ups: find public sample business bank statements to measure real business transfer; archetype expansion;
stage-2 S+R; USD accounts and FX pairs; learned matcher.
