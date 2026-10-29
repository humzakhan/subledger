# Realism gates

## Interpretation notes

- JSON floating-point tokens in published files are rejected. Monetary/rate
  inputs are decimal strings. The local profile loader converts profile numeric
  tokens directly to `Decimal`; profile contents and bounds never enter reports.
- A household ledger is read as one streaming unit. Balance audits sort ledger
  rows by bank post date and posting sequence, reconstruct the opening balance
  from the first row's balance less its amount, and replay each amount. They
  compare recomputed daily balances, calendar-month closings, and cycle owed
  balances with the published sidecars. Zero-row days carry the last balance.
- `INCOME-ONLY-CHEQUING` checks explicit `income_type` and payroll/benefit/tax
  refund row kinds. It does not infer benefit status from descriptions.
- `CHQ-BALANCE-BOUND` uses the account-month's published monthly household
  income equivalent, which is converted at the declared account income FX rate;
  its closing-balance operand is independently replayed from ledger amounts.
- Card cycle payment outcomes use positive card-payment ledger rows posted after
  cycle close through due date. Full means payments cover the signed owed amount;
  minimum-only means they cover exactly the computed minimum; partial covers
  neither; missed means none. Censored/unobserved due windows and cycles with
  no positive owed balance are excluded from the three payment-mix shares.
- The minimum-payment product contract is the published fixed floor and percent,
  capped at nonnegative owed, rounded half-up to the account currency's minor unit. The
  interest check recomputes basis × APR fraction × days / year days and applies
  the published prior-cycle paid-in-full waiver for credit cards.
- Purchase digit realism uses rows explicitly marked as ordinary merchant
  purchases, excludes zero amounts, computes the Benford first-digit chi-square
  tail with eight degrees of freedom, and counts whole-dollar amounts as `.00`.
- Refund share is measured independently within each published split. The
  denominator includes all merchant purchase rows; the partial share uses
  refunds linked to original purchase IDs. Nonpurchase reversals are excluded.
- Duplicate relations are evaluated only by `DUPLICATE-RATE`. They are not
  money-moving pairs and are excluded from `LINK-LAG`; otherwise a repeated
  debit would incorrectly be required to net to zero with its original.
- The LINK-LAG amount rule requires same-currency money-moving pairs to net to
  zero, except refund/chargeback links (which can be partial) and FX pairs
  (within one minor unit after conversion). Duplicate relation pairs do not
  belong to this gate.
- Canadian federal bank holidays observed on weekends move to the following
  Monday. If consecutive fixed holidays collide on an observed weekday, the
  second observed day advances to the next weekday. The gate checks only rows
  marked `posting_date_basis=bank_posted`; scheduled/nonbank dates are out of
  scope. The fixed-date set is New Year's Day, Canada Day, Truth and
  Reconciliation Day, Remembrance Day, Christmas Day and Boxing Day, plus Good
  Friday, Victoria Day, Labour Day and Thanksgiving. Provincial holidays are
  not excluded.
- The edge catalog's pilot quota applies per split, consistent with its quota
  policy. `EXEMPT-BUDGET` compares each split's distinct exempt units to three
  times that edge's per-split pilot quota. The canonical
  `CARD-LIMIT-BREACH` edge maps to the YAML's `LIMIT-BREACH` exemption name.
- `PROFILE-FIT` applies only to profile-calibrated households. Calibration-v2
  account files use the bare alias in `account`; published worlds prefix that
  alias with `real:` in `profile_source`. The checker removes that world marker
  when joining the records. Each fitted monthly spend, rows/month, median
  purchase amount, or payment-ratio band is checked against p05..p95 widened by
  25% of the band width, inclusively. A band marked `source=prior`, or with a
  null endpoint, is not calibrated: that metric is skipped and counted as
  `metric_not_evaluable`, not passed or violated. Per-household reports include
  only IDs, statuses and metric counts. A household with no evaluable metrics
  has status `not_evaluable`; it is excluded from the gate's household
  violation-rate denominator. The YAML's soft-gate violation threshold is
  unchanged. Profile values and bounds never enter reports.

## Recomputed comparisons

The report's `recomputed_mismatches` section records distinct unit IDs where
the published account-month, daily-balance or cycle closing balance disagrees
with a replay of that household's ledger. These reconciliation mismatches also
count as violations in the affected balance gates where applicable.
