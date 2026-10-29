# WORK calibration profile contract

`profile.py` fits `calibration-v3` locally from WORK rows and WORK extraction
files. `profile_contract.py` owns the closed schema and the broad fictional
priors. `profile_check.py` independently checks profile structure, privacy
invariants and the receipt against the current inputs. All three use only the
Python standard library; there is no network, model, PDF, OCR or subprocess call.
One process runs at a time. No commits are part of this task.

The private destination is `private/real-v1/profiles/`:

- `<account>.json`: one aggregate profile per opaque account alias.
- `_schema.json`: fixed JSON Schema, generated without inspecting real values.
- `_receipt.json`: private input/code/output hashes and the WORK source,
  transaction and match IDs used. Per-account sections record IDs and counts
  of fitted/prior parameter objects. IDs and hashes never enter account profiles.

Profiles and the receipt are private. No real profile values belong in this
document, terminal diagnostics, cloud prompts or review attachments.
Categories and matches remain provisional unless human reviewed. Calibration
does not turn them into gold, provide anonymity or authorize publication.

## Common types and sampling rule

Every sampled numeric parameter has the same object type:

| Key | Type | Meaning |
| --- | --- | --- |
| `value` | finite JSON number | Distribution parameter or smoothed bin probability |
| `range` | array of two finite numbers | Inclusive generator sampling bounds |
| `observations` | nonnegative integer | Eligible observations for this statistic |
| `source` | `fitted` or `prior` | Whether WORK evidence met the support threshold |
| `reason` | `sufficient`, `missing`, `small_count`, `small_component` | Support/fallback flag |

For a fitted value **v**, the range is **v ± max(0.5 × abs(v), floor)**.
The floor is 0.10 for probabilities/rates, 1.0 for log means, 0.5 for log
standard deviations, 0.10 for recurring amount-jitter moments and 2.0 for
other moments. Clip probabilities to [0, 1], nonnegative moments to zero,
page/section/account/cycle means to one and log standard deviations to 0.2.
Numbers are rounded to eight decimal places after fitting/widening. Metadata
counts are not sampled parameters and do not themselves have ranges.

The generator samples within these bounds; it must normalize sampled
histogram/mixture weights to sum to one, with the stored probability vector
as a fallback if the sampled sum is zero. Count-valued outcomes are rounded
and clipped to their physical domain. Day histograms sample their named
bins, not arbitrary numeric days. Log mixtures sample a component and then
`exp(N(log_mean, log_sd))`; sign is supplied by the chosen sign cell. Ranges
are deliberate coverage expansion, not confidence intervals. No seed implies
bitwise reproducibility.

**Support threshold:** fewer than 20 eligible observations uses a broad prior
and `source=prior`. Zero observations has `reason=missing`; otherwise
`small_count`. Histogram support is the total number of events for that
distribution, not the count in each bin. Empty/rare bins are still smoothed.
Each two-component log mixture requires 20 observations **per component**;
20–39 total observations uses `small_component` for the complete mixture.
Missing/inapplicable statistics also use flagged priors; they never become
fabricated observations. Prior ranges below replace the fitted widening rule.

Finite histograms use a symmetric Dirichlet prior with alpha=1 per bin:
`(count + 1)/(n + number_of_bins)`. Below threshold the vector is uniform.
Bernoulli rates use Beta(1, 1): `(hits + 1)/(n + 2)` when supported. All
fallback probabilities/weights have the broad sampling range [0, 1].

## Profile keys

Top-level `schema`, `account`, `account_type`, `split` and `label_status` are
closed strings. `schema=calibration-v3`, `split=work`, and `account` must be
an allowlisted alias. `label_status=human` only if all included labels have
`method=human`; otherwise it is `provisional`. No free-form string metadata
or arbitrary dictionary keys are allowed. Scalar statistics in the distribution
groups below are parameter objects; `moments` means `{mean: parameter, sd: parameter}`.
The four empirical band objects have their separate version-3 type documented below.

| Group / key | Type | Meaning / eligible observations |
| --- | --- | --- |
| `statement_shape.rows_per_statement` | moments | Canonical ledger row counts per account/cycle, including empty cycles |
| `statement_shape.pages_per_statement` | moments | Printed PDF page count; CSV has no invented pages |
| `statement_shape.card_member_sections` | moments | Card transaction section count per PDF; an implicit main section counts as one |
| `statement_shape.accounts_per_pdf` | moments | Deposit account sections in the whole PDF; a card PDF has one account |
| `statement_shape.cycle_days` | moments | Inclusive printed period length; missing periods excluded |
| `statement_shape.closing_day` | histogram | `d01` through `d31`, one event per canonical cycle |
| `statement_shape.csv_only_rate` | parameter | Fraction of canonical cycles with no PDF |
| `statement_shape.summary_fields` | map of presence-rate parameters | One presence indicator per PDF for each allowlisted summary field; no raw labels or values |
| `amounts.by_category_sign` | closed category map → `positive`/`negative` → two components | Each component has `weight`, `log_mean`, `log_sd` parameters |
| `amounts.zero_rate` | parameter | Exact zero posted amounts / ledger rows; zeros excluded from log mixtures |
| `amounts.round_amount_rate` | parameter | Exact integral posted amounts / ledger rows, using Decimal, without assuming two currency decimals |
| `amounts.fx_rate` | parameter | Preserved `is_fx` indicators / ledger rows |
| `amounts.fx_currency_mix` | histogram | Distinct foreign currencies per FX row; missing currency is `unresolved` |
| `amounts.refund_rate` | parameter | Preserved provisional `is_refund` indicators / ledger rows |
| `amounts.interest_rate`, `fee_rate` | parameters | Explicit extracted kinds or generic rule IDs; unresolved joint fee/interest rows excluded from the denominator |
| `timing.day_of_week` | histogram | Transaction dates: `mon` … `sun` |
| `timing.day_of_month` | histogram | Transaction dates: `d01` … `d31` |
| `timing.posting_lag` | histogram | Printed posting date minus transaction date; missing posting dates excluded |
| `timing.posting_date_present_rate` | parameter | Rows with an actual posting date / ledger rows |
| `timing.payment_lag` | histogram | First payment in the following WORK cycle minus the preceding WORK closing date |
| `behaviour.category_mix` | histogram | Fixed taxonomy-v0 category keys / ledger rows |
| `behaviour.recurring_count_per_statement` | moments | Distinct recurring merchant/category groups active in each account/cycle |
| `behaviour.recurring_cadence` | histogram | One event per recurring group: weekly, fortnightly, monthly, quarterly, yearly, irregular |
| `behaviour.recurring_amount_jitter` | moments | One coefficient of variation of absolute posted amounts per recurring group |
| `behaviour.payment_behaviour` | histogram | Full, partial, minimum, overpayment, none, unresolved; one eligible following-cycle window per event |
| `behaviour.transfer_count_per_statement` | moments | Own-account transfer endpoints in unique WORK candidate pairs per cycle |
| `behaviour.transfer_row_rate` | parameter | Provisional Internal transfer labels / ledger rows, including unmatched transfers |
| `descriptor_grammar.token_ngrams` | `unigram`, `bigram`, `trigram` arrays | Shape/probability entries after rarity filtering |
| `descriptor_grammar.character_length` | histogram | Character-length bins: zero, 1–15, 16–30, 31–60, above 60 |
| `descriptor_grammar.token_length` | histogram | Token-count bins: zero, one, two, 3–4, 5–8, above 8 |
| `descriptor_grammar.casing` | histogram | Upper, lower, title, mixed, no letters |
| `descriptor_grammar.*_shapes` | arrays of shape/probability entries | Store number, city suffix, province suffix and channel prefix shapes |
| `descriptor_grammar.*_rate` | parameters | Matching shape-pattern presence / ledger rows for those four patterns |

Category keys are fixed snake-case identifiers corresponding to the 23
taxonomy-v0 labels. Fee and interest rows do not share an invented subtype.
FX currency keys are CAD, USD, EUR, GBP, JPY, CHF, AUD, NZD, MXN, CNY, HKD,
SGD, INR, BRL, KRW, `other`, `unresolved`; no currency is inferred from `$`.
Amounts are parsed as Decimal strings. The mixture uses natural logs of
absolute **posted** amounts within an account/category/sign cell; FX original
amounts are not mixed with posted amounts and no conversion is performed.
Currency resolution remains an upstream evidence limitation.

The mixture estimator partitions sorted log amounts at the median, computes
each half's population mean/standard deviation, floors log SD at 0.2, and
uses smoothed half weights `(component_count+1)/(total+2)`. This is a bounded
two-Gaussian approximation, not a maximum-likelihood fit or a quality claim.

Posting-lag bins are negative, zero, one, two, three, 4–7, 8–30, above 30
days. Payment-lag bins are same day, 1–7, 8–14, 15–21, 22–31, above 31.
Payment behaviour uses exact Decimal sums of card-payment credits in the
next canonical WORK cycle, after the previous close and through the next
close, compared with the previous closing balance and printed minimum.
Only consecutive closes 1–40 days apart and positive, known previous
balances qualify. CSV-only balances and the final WORK boundary do not
invent complete payment windows. Missing payment posting dates use the
documented transaction-date fallback. Full/overpayment are checked before
minimum; other nonzero below-balance sums are partial. This heuristic is
not human-verified payment intent.

Recurrence is recomputed from WORK only, grouping normalized merchants and
categories within an account. At least three distinct dates must form a run
with gaps of 5–9, 11–17, 26–35, 80–100 or 350–380 days. Unknown merchants,
transfers, card payments and cash/ATM are excluded. Only participating rows
contribute. Cadence is the most frequent qualifying cadence in the group;
ties use the documented weekly-to-yearly iteration order. Jitter is the
population standard deviation divided by the mean of absolute amounts.
Merchant identities and merchant-level measurements are discarded.

## Round 6 empirical bands

The four top-level objects are `monthly_spend`, `rows_per_month`,
`median_purchase_amount`, and `payment_ratio`. Each has `p05`, `p50`, `p95`,
`observations`, `source`, `reason`, and `fit_quality`. `observations` records n.
Quantiles are nonnegative Decimal
strings, calculated by linear interpolation at `(n - 1) * probability`.
The three monthly-aggregate metrics use empirical quantiles at n >= 6.
At 6 <= n < 20 they have `source=fitted`, `fit_quality=small_n`, and
`reason=small_count`. These are weak evidence: p05 and p95 approach the sample
minimum and maximum at small n, and are not reliable population-tail estimates.
At n >= 20 bands have `source=fitted`, `fit_quality=fitted`, and
`reason=sufficient`. Monthly metrics below six observations have null quantiles,
`source=prior`, `fit_quality=prior`, and `reason=missing` or `small_count`.
Payment ratios retain the 20-observation threshold; they never use `small_n`.
Inapplicable payment ratios on chequing
are null with zero observations and `reason=inapplicable`. No numerical prior
band is invented. These objects are counted separately from distribution
parameter objects in the receipt and counts-only console report, by fit_quality.
The 20-observation rule for distribution parameters is unchanged.

Monthly bands use complete calendar months covered entirely by WORK statement
periods. Partial or missing-coverage months are excluded; a covered empty month
contributes zero spend and rows, but no purchase median. Dates use posted date
when available, otherwise transaction date. Spend sums positive card charges
or negative deposit outflows, excluding Internal transfer and Credit card
payment labels. Purchase medians additionally exclude Income, Fees & interest,
Cash & ATM, and refund labels. Each month contributes at most one observation
to each monthly metric. Card payment ratios use positive known statement owed
balances and payment credits after close through the printed due date; every
day of that window must have WORK coverage. No following-close proxy is used
for this new ratio. Ambiguous or missing due dates are excluded.

The independent profile checker validates quantile ordering, support/fallback
flags, null priors, closed fields, decimal syntax, receipt counts and hashes.
`profile.py --rebuild` stages/checks the replacement before preserving the old
directory as `profiles.before-world-r6` and publishing by rename. An existing
backup blocks replacement. No output profile JSON is opened by a cloud agent.

## Broad fictional priors (distribution parameters)

These constants are authored before the real run and are not fitted numbers.
For moments, the two values are the prior mean and prior SD parameters;
the two ranges apply to those parameters respectively.

| Statistic | Prior mean / SD | Mean range / SD range |
| --- | --- | --- |
| Rows per statement | 40 / 30 | [0, 250] / [0, 150] |
| Pages per statement | 3 / 2 | [1, 20] / [0, 10] |
| Card member sections, accounts per PDF | 2 / 1 | [1, 8] / [0, 4] |
| Cycle days | 30 / 5 | [20, 40] / [0, 15] |
| Recurring groups per statement | 5 / 4 | [0, 30] / [0, 20] |
| Recurring amount jitter | 0.3 / 0.4 | [0, 2] / [0, 2] |
| Transfer endpoints per statement | 2 / 2 | [0, 20] / [0, 15] |

Fallback log-mixture weights are 0.5 each; log means are ln(20), ln(250)
with range [-3, 12]; log SDs are 1.2, 1.4 with range [0.2, 3].
Fallback rates: zero=0.01, round=0.25, FX=0.10, refund=0.05,
interest=0.05, fee=0.05, CSV-only=0.20, posting-date-present=0.70,
summary-field-presence=0.50, transfer=0.10 and shape-pattern-presence=0.10.
Finite-histogram priors are uniform across the declared bins.

## Shape encoding and rarity

Descriptor tokens are split on whitespace. Uppercase letters become `A`,
other Unicode letters/marks become `a`, digits become `9`. Only fixed ASCII
punctuation is retained; other symbols become `~`. Adjacent digit markers
are separated by `|`: fictional `0123` becomes `9|9|9|9`. The separator
resolves the requirement to preserve digit shapes while forbidding three
literal digits in any profile string. It is encoding, not a source character.
No source letters, digit identities, merchant/city/province names or raw
prefixes are preserved. A shape has at most three tokens and 200 characters.

Observed shape n-grams with fewer than five occurrences are removed. Retain
at most 1,024 entries per table, ordered by descending count then shape.
The probability denominator and support count include retained occurrences
only; excluded shapes never create an `other` raw-string bucket. If fewer
than 20 retained occurrences remain, discard all observed shapes and use
flagged fictional priors: unigram `AAAA`, `Aaaa`, `9|9`; bigram `AAAA AAAA`,
`Aaaa Aaaa`; trigram `AAAA AAAA AA`, `AAAA 9|9 AA`; store-number `9|9`;
other pattern tables `AAAA`. Generic prior shapes are not observed rare shapes.

Store numbers match a digit token with an optional `#`. Province suffixes
use the fixed Canadian province/territory abbreviation set. A preceding
alphabetic token is a **city-shape proxy**, not verified geography. Channel
prefix detection uses a fixed generic POS/ACH/ATM/ONLINE/DEBIT/INTERAC/BILL/
PAYMENT vocabulary, but stores only its shapes. Presence rates use all rows;
pattern-shape distributions use retained matching occurrences.

## Split, integrity and output guards

The manifest is authoritative. Mixed-split representations of the same
account/cycle fail. WORK rows must reference WORK sources, match source
hashes and account/cycle identity, and join only WORK category labels.
Only WORK extraction JSONs are opened. Multiple-account PDF sections use
the existing frozen opaque ledger alias mapping, including empty sections.
Paired PDF/CSV cycles contribute one canonical cycle and one merged ledger
row per transaction. Secondary source IDs remain in the global receipt.

Only match pairs with both endpoints in WORK can be used. Cross-split and
holdout pairs are excluded. Candidate degree is recomputed from WORK pairs;
stored status/ambiguity flags that may depend on holdout are ignored. Only
unique WORK pairs contribute transfer endpoint counts. Scores, merchant
agreement, amounts and candidate statuses are not copied into profiles.

The shared manifest, ledger, categories and matches files contain both splits;
their whole-file hashes are integrity metadata only. Holdout field values
do not enter fitting. `_receipt.json` lists only the WORK IDs actually used,
and the checker independently reconstructs the allowed sets from current
metadata and rejects holdout source/transaction/match IDs anywhere in it.

All inputs are hashed before use and rechecked before publication. The
checker checks the current hashes, schema equality, code identity and
per-account parameter totals. A root-level exclusive `.profile.lock`
serializes writers; a crash leaves a lock requiring explicit local recovery.
Existing `profiles/` is protected from replacement. Profiles, schema and
receipt are assembled in a sibling temporary directory and published by one
same-filesystem rename only after all checks pass.

The privacy scan applies to **account profile files**: all keys/strings are
closed enums or validated shapes, no literal digit sequence of length three
or more is allowed, and strings longer than two tokens must be shapes.
Numbers occur only in numeric parameter fields. The fixed schema is checked
against the authored contract; receipt hashes and opaque IDs are checked as
provenance rather than mistaken for descriptor strings.

Bounds: 1,000 manifest sources; 100,000 total ledger rows; 100,000 rows per
JSONL input; 256 MiB per input; 2 MiB per JSONL line; 1 GiB total WORK
extraction JSONs; 8,000 description/merchant characters; 256 tokens per
descriptor; 500,000 distinct candidate n-grams. Inputs must resolve inside
the selected local root. All exceptions print only type and a fixed stage ID.

## Local commands

```sh
PY=/home/humza/statement-trial/.venv/bin/python
CODE=/mnt/f/projects/finance-models-lab/experiments/real-extract
# Entirely fictional development exercise, temporary fixture and profile:
"$PY" -I "$CODE/fictional_profile.py"
# Authorized local WORK fitting, then independent checks:
"$PY" -I "$CODE/profile.py"
"$PY" -I "$CODE/profile_check.py"
```

Both real commands accept `--root` and default to
`/mnt/f/projects/finance-models-data/private/real-v1`. Console output is
restricted to parameter counts by allowlisted account alias and named
PASS/FAIL checks; no fitted values, real content or private file bodies.
Failures print only exception type and stage ID. Do not inspect a private
artifact in a cloud-connected tool to investigate a failure.
