<!-- descriptor-fix-current -->
# Current pilot: bounded final pass, published

Published `synthetic/v3-pilot`; backup: `synthetic/v3-pilot.before-world-r7-final-pass`.
User-approved release flag: ?marginal: n = 17 real account groups?. Gate 4 actually counts 4 real accounts, 17 combined full groups and 8 combined calibrated groups.
Calibrated templates select public merchant/bank text, end widths, padded fields, terminal references, processors and city suffixes against WORK-only aggregate histograms; every released bin has n >= 5.
No character corruption. Non-calibrated personas retain varied templates. Shape JS did not close and Gate 4 overall still fails.
world_verify PASS: zero failures/warnings. Independent realism PASS 32/32 after public-task rebuilding.
DESCRIPTOR-PLAUSIBLE: 65,691 rows, zero violations, uppercase letter share 100%. HARD-NEGATIVE-TIGHT: 4,098 pairs, max gap 10 days.
Gate 4 AUC (account-month / row): full 0.735953 / 0.812348; calibrated 0.752457 / 0.721173. Account-month uses the explicit marginal allowance.
Shape JS (card / chequing): full 0.675454 / 0.795194; calibrated 0.673658 / 0.739508; target <=0.10 remains failed.
Catalogue: 253/460 (55%) category-opaque identities; authored brands, surnames, numbered companies and short acronyms.
Matcher v6 adds visible billing-name correspondence, refund <= purchase and lag interactions. Train partial-refund positives: 28 -> 167; eval quota unchanged at two per household.
Render/verify PASS: 3,963 statements, 3,414 clean PDFs, 1,204 captures (30.38%), 4,285 CSVs, 652 packages; all text/CSV round trips, 809 Gate 5 checks and 20 rerenders pass.
Five parser kind mismatches fixed for payment keywords attached to numeric references; full verification rerun passes. Six tagged simulated OCR capture transcripts; ledger truth unchanged.
Public tasks rebuilt: categorizer 65,691; matcher 5,145; LLM 2,594. Split, registered-link, contradiction and hard-negative guards pass.
Categorizer test accuracy 98.48%; unseen merchants 76.17% (449 rows). Val/OOD unseen accuracy 25.41% / 60.00%.
Matcher test P/R/F1 98.75% / 98.75% / 98.75%; hard-negative FPR 0.34%. Partial refunds test P/R/F1 100% each, hard FPR 0/19; OOD recall 83.33%.
20 uniform reservoir samples (seed 20261030) and complete aggregate before/after metrics: reports/descriptor_samples.json and reports/final_pass_handoff.json.
No LLM retrain, new tests, commits, pushes or extra tuning passes. Insurance/government_taxes still lack training examples.
<!-- /descriptor-fix-current -->
# Dataset v3 household world (TK-117, round 6)

Round 6 completed locally on Humza-Desktop in WSL Ubuntu with Python 3.12.14.
Jobs ran sequentially. No tests were added, and no commit or push was made.
Private inputs were processed only by local scripts; cloud-visible output was
limited to IDs, counts, schema versions and pass/fail or in-band/out-of-band results.

**world_verify PASS (exit 0); independent realism checker: 30 PASS, 0 FAIL,
0 NOT EVALUABLE (exit 0).** Report: `synthetic/realism-reports/r6.json`.
PROFILE-FIT evaluates all seven calibrated households and every evaluated
metric is in band. Published/replayed account-month, daily-balance and cycle
mismatch counts are all zero.

The original pilot is preserved byte-for-byte at `synthetic/v3-pilot.before-world-r6`.
All 182 retained nonstatement files match that backup exactly.
The seed, 24 households, per-household histories and 6..60-month configuration
are unchanged. One additional household chequing account supplies the calibrated
budget-account role. No changes were made to `realism_gates.py` or its YAML;
both hashes match the pre-round-6 snapshot.

## Calibration and generator changes

`calibration-v3` uses complete WORK calendar months only. For monthly spend,
rows/month and monthly purchase medians, n >= 20 is `fit_quality=fitted`,
6 <= n < 20 is `small_n`, and n < 6 remains a null `prior` band.
`observations` retains n. Small-n empirical p05/p95 approach sample min/max
and are weak evidence, not reliable population-tail estimates. Payment-ratio
bands and distribution parameters retain the 20-observation threshold.
The holdout remains excluded. The profile rebuild and independent profile
checker passed; previous profiles are retained locally as `profiles.before-world-r6`.

| Account alias | Fitted | Small_n | Prior |
| --- | ---: | ---: | ---: |
| amex-credit-card | 3 | 0 | 1 |
| tangerine-credit-card | 0 | 3 | 1 |
| tangerine-chequing-01 | 0 | 2 | 2 |
| tangerine-chequing-02 | 0 | 3 | 1 |

The two original misses, h00024 and h00041, were both
`median_purchase_amount`; their spend and row-count metrics were in band.
Multiplying all category tickets by a median factor could not set the realized
median because monthly budget normalization cancelled that factor. Category
mixtures and the spread heuristic then determined a different median.
Capacity routing also used provisional card balances before cycle payments
were scheduled, diverting calibrated purchases to the funding account;
the low-limit breach fixture could further distort the selected card.

The generator now fits a bounded, stratified lognormal spread from joint
purchase-count, spend and median parameters before creating transactions,
including recurring purchases in that median. Income, discretionary budget
shares, purchase counts and transfer frequency are sampled consistently with
the calibrated account. Deposit profiles use a separate, no-fee budget account;
zero-spend months use reserve transfers without invented purchases or subscriptions.
Where available, calibration uses a card separate from the low-limit fixture.
Calibrated allocations are retained until actual cycle payments are priced;
the actual card-limit gate and independent world verification remain mandatory.
No realized transaction is clamped to a profile band.

The existing bounded 20-attempt household rejection loop additionally requires
at least one evaluable PROFILE-FIT metric and all evaluated metrics in band.
This stricter generator acceptance does not change the independent checker
or its soft-gate configuration. PROFILE-FIT audit additions contain metric counts,
never private bands or targets.

## Gate results

| Gate | Result | Violations / evaluated |
| --- | --- | ---: |
| SPEND-TO-INCOME | PASS | 0 / 24 |
| MONTHLY-SPEND-SWING | PASS | 0 / 24 |
| INCOME-REGULAR | PASS | 0 / 24 |
| INCOME-ONLY-CHEQUING | PASS | 0 / 1356 |
| CHQ-BALANCE-BOUND | PASS | 0 / 2060 |
| CHQ-NEGATIVE-RATE | PASS | 0 / 45 |
| CARD-LIMIT | PASS | 0 / 1993 |
| CARD-UTILIZATION | PASS | 0 / 37 |
| CREDIT-BALANCE-ON-CARD | PASS | 0 / 1191 |
| CARD-PAYMENT-FUNDED | PASS | 0 / 1573 |
| CARD-PAYMENT-MIX | PASS | 0 / 3 |
| MIN-PAYMENT | PASS | 0 / 1218 |
| INTEREST-FROM-BALANCE | PASS | 0 / 2744 |
| ROWS-PER-ACCOUNT-MONTH | PASS | 1 / 4206 |
| DATASET-VOLUME | PASS | 0 / 1 |
| ACCOUNT-TYPE-ACTIVITY | PASS | 0 / 64905 |
| CATEGORY-AMOUNT-BAND | PASS | 26 / 24666 |
| AMOUNT-DIGIT-REALISM | PASS | 0 / 1 |
| RECURRING-STABILITY | PASS | 0 / 61 |
| REFUND-SHARE | PASS | 0 / 4 |
| REFUND-CATEGORY | PASS | 0 / 1023 |
| DUPLICATE-RATE | PASS | 0 / 1 |
| LINK-COMPLETENESS | PASS | 0 / 10343 |
| LINK-LAG | PASS | 0 / 5720 |
| HARD-NEGATIVES | PASS | 0 / 1 |
| POSTING-BUSINESS-DAY | PASS | 0 / 64905 |
| POSTING-LAG-SHAPE | PASS | 0 / 1 |
| CALENDAR-VARIETY | PASS | 0 / 2 |
| PROFILE-FIT | PASS | 0 / 7 |
| EXEMPT-BUDGET | PASS | 0 / 8 |

## PROFILE-FIT by household

| Household | Result | Evaluated | In band | Skipped |
| --- | --- | ---: | ---: | ---: |
| h00024 | PASS | 3 | 3 | 1 |
| h00025 | PASS | 3 | 3 | 1 |
| h00026 | PASS | 2 | 2 | 2 |
| h00040 | PASS | 3 | 3 | 1 |
| h00041 | PASS | 3 | 3 | 1 |
| h00042 | PASS | 3 | 3 | 1 |
| h00047 | PASS | 2 | 2 | 2 |

Skipped metrics are null-prior or inapplicable/absent metrics, not failures.
Payment-ratio bands remain prior for all four profiles; the chequing-01
purchase-median band also remains prior.

## Counts

| Item | Count |
| --- | ---: |
| accounts | 144 |
| cuts | 4293 |
| households | 24 |
| months | 678 |
| statement_truths | 3963 |
| transactions | 64905 |
| account_months | 4226 |
| withheld | 8 |
| real_like_truths | 971 |
| csv_only_truths | 549 |
| Immutable manifest files | 4182 |
| Retained nonstatement files | 182 |
| Published account_months.jsonl records | 4226 |
| Published daily_balances.jsonl records | 126910 |
| Published cycles.jsonl records | 2050 |

| Split | Households | Accounts | Cuts | Truths |
| --- | ---: | ---: | ---: | ---: |
| train | 15 | 89 | 3392 | 3068 |
| val | 2 | 13 | 183 | 181 |
| test | 3 | 20 | 414 | 412 |
| ood_test | 4 | 22 | 304 | 302 |

| Link kind | Count |
| --- | ---: |
| balance_transfer | 8 |
| card_payment | 2347 |
| chargeback | 12 |
| duplicate | 31 |
| fx_transfer | 233 |
| refund | 1048 |
| transfer | 2072 |

| Matcher label | Count |
| --- | ---: |
| hard_negative | 1440 |
| negative | 2592 |
| positive | 288 |

## Attempts per household

The published run used 25 attempts for 24 households; maximum 2.
These counts exclude short diagnostic probes and an interrupted draft that
was stopped after repeated PROFILE-FIT rejections and published nothing.
The final receipt retains all acceptance-gate audits for the published run.

| Household | Attempts |
| --- | ---: |
| h00024 | 1 |
| h00025 | 1 |
| h00026 | 1 |
| h00027 | 1 |
| h00028 | 1 |
| h00029 | 1 |
| h00030 | 1 |
| h00031 | 1 |
| h00032 | 1 |
| h00033 | 1 |
| h00034 | 1 |
| h00035 | 1 |
| h00036 | 1 |
| h00037 | 1 |
| h00038 | 1 |
| h00039 | 1 |
| h00040 | 1 |
| h00041 | 1 |
| h00042 | 1 |
| h00043 | 1 |
| h00044 | 1 |
| h00045 | 2 |
| h00046 | 1 |
| h00047 | 1 |

## Commands and limits

Executed sequentially from `~/statement-trial`:

~~~sh
.venv/bin/python -I /mnt/f/projects/finance-models-lab/experiments/real-extract/profile.py --root /mnt/f/projects/finance-models-data/private/real-v1 --rebuild
.venv/bin/python -I /mnt/f/projects/finance-models-lab/experiments/real-extract/profile_check.py --root /mnt/f/projects/finance-models-data/private/real-v1
.venv/bin/python -I /mnt/f/projects/finance-models-lab/experiments/statement-trial/world.py /mnt/f/projects/finance-models-data/synthetic/v3-pilot --households 24 --seed 20261028 --months-min 6 --months-max 60 --profiles /mnt/f/projects/finance-models-data/private/real-v1/profiles
.venv/bin/python -I /mnt/f/projects/finance-models-lab/experiments/statement-trial/world_verify.py /mnt/f/projects/finance-models-data/synthetic/v3-pilot
.venv/bin/python -I /mnt/f/projects/finance-models-lab/experiments/statement-trial/realism_gates.py --root /mnt/f/projects/finance-models-data/synthetic/v3-pilot --profiles /mnt/f/projects/finance-models-data/private/real-v1/profiles --out /mnt/f/projects/finance-models-data/synthetic/realism-reports/r6.json
~~~

Verifier stdout was captured locally and only counts/statuses were surfaced.
No suspected checker bug remains from this run; the checker accepted the new
`fit_quality` field without modification. Small-n uncertainty and prior-skipped
metrics remain explicit. Deferred: PDF/HTML rendering, CSV wire checks, capture/OCR,
model evaluation, real-bank generalization and human review of gold. This
repeatedly inspected development pilot is not an untouched final holdout.

## Historical rounds

Earlier results and suspected bugs below are historical and superseded by the
round-6 report above.

<!-- r6-history -->
## Dataset v3 household world (TK-117, round 5)

Round 5 runs locally on Humza-Desktop in WSL Ubuntu, sequentially with one
Python process. No commit or push. The complete round-4 pilot is preserved at
`synthetic/v3-pilot.before-world-r5`; nonstatement file bytes are retained.
Private inputs are read only by local scripts. No real statement or profile
values are printed or opened in cloud tools.

The following commands were executed sequentially. The profile rebuild
preserves its previous directory locally as `profiles.before-world-r5`.
Private-profile command output is schema version, allowlisted account IDs,
counts and PASS/FAIL only.

~~~sh
cd ~/statement-trial
.venv/bin/python -I /mnt/f/projects/finance-models-lab/experiments/real-extract/profile.py \
  --root /mnt/f/projects/finance-models-data/private/real-v1 --rebuild
.venv/bin/python -I /mnt/f/projects/finance-models-lab/experiments/real-extract/profile_check.py \
  --root /mnt/f/projects/finance-models-data/private/real-v1
.venv/bin/python -I /mnt/f/projects/finance-models-lab/experiments/statement-trial/world.py \
  /mnt/f/projects/finance-models-data/synthetic/v3-pilot --households 24 --seed 20261028 \
  --profiles /mnt/f/projects/finance-models-data/private/real-v1/profiles
.venv/bin/python -I /mnt/f/projects/finance-models-lab/experiments/statement-trial/world_verify.py \
  /mnt/f/projects/finance-models-data/synthetic/v3-pilot
.venv/bin/python -I /mnt/f/projects/finance-models-lab/experiments/statement-trial/realism_gates.py \
  --root /mnt/f/projects/finance-models-data/synthetic/v3-pilot \
  --profiles /mnt/f/projects/finance-models-data/private/real-v1/profiles \
  --out /mnt/f/projects/finance-models-data/synthetic/realism-reports/r5.json
~~~

The profile contract is now `calibration-v2`. Empirical p05/p50/p95 bands use
only complete WORK calendar months and observed WORK due windows. Under 20
observations leaves null bands flagged prior; payment ratios are inapplicable
to chequing. The rebuilt profiles passed the independent profile checker.

| Account alias | Fitted bands | Prior bands |
| --- | ---: | ---: |
| amex-credit-card | 3 | 1 |
| tangerine-credit-card | 0 | 4 |
| tangerine-chequing-01 | 0 | 4 |
| tangerine-chequing-02 | 0 | 4 |

Generator corrections use actual cycle-close/due windows and rounded statement
minimums, reserve future refunds/fixed matcher credits without counting future
interest as debt, and schedule recurring series on stable calendar-month days.
Ordinary prices start with category log-normal distributions and receive .00,
.99, .49 or odd-cent endings. No leading-digit acceptance predicate is used in
sampling. The fixed round-4 duplicate/holiday checker exceptions are removed.
Credit-balance tags are no longer automatically assigned to incidental negative
card cuts; only accounts assigned that injected case can carry that context.

The generator draws central targets only from fitted empirical bands. Sparse
bands retain the existing authored distribution priors. Spend and row bands
guide account allocation; purchase-median and spend/row bands guide category
ticket scale/spread; a fitted payment-ratio band guides full/minimum/partial
intent. Affordability, cash reserves and credit limits still bound realized
transactions. This does not assert that every realized metric fits a band.
Published `world-gate-inputs-2` metrics describe the selected matching account,
complete calendar-month medians and observed payment/statement-balance ratios,
with null for absent/inapplicable metrics. Profile bounds/targets remain private
in-memory inputs, never published sidecar fields.

The world verifier now independently audits the versioned `statement-window-1`
payment contract against actual cycle balances, due windows, rounded statement
minimums, existing payments, future fixed credits and available source funds.
Its legacy assertions remain for older payment contracts. Neither
`realism_gates.py` nor `realism_gates.yaml` was edited.

The sections below retain historical round-3/4 evidence. Their checker-stub and
bug descriptions are superseded by the completed round-5 report above them.

## Round 5 published results

world_verify: **PASS**, 0 failures. Realism checker: **29 pass, 1 fail, 0 not evaluable**; exit code 1.

| Gate | Result | Violations / evaluated | Rate |
| --- | --- | ---: | ---: |
| SPEND-TO-INCOME | pass | 0 / 24 | 0.0000% |
| MONTHLY-SPEND-SWING | pass | 0 / 24 | 0.0000% |
| INCOME-REGULAR | pass | 0 / 24 | 0.0000% |
| INCOME-ONLY-CHEQUING | pass | 0 / 1356 | 0.0000% |
| CHQ-BALANCE-BOUND | pass | 0 / 2035 | 0.0000% |
| CHQ-NEGATIVE-RATE | pass | 0 / 44 | 0.0000% |
| CARD-LIMIT | pass | 0 / 1993 | 0.0000% |
| CARD-UTILIZATION | pass | 0 / 37 | 0.0000% |
| CREDIT-BALANCE-ON-CARD | pass | 0 / 1190 | 0.0000% |
| CARD-PAYMENT-FUNDED | pass | 0 / 1558 | 0.0000% |
| CARD-PAYMENT-MIX | pass | 0 / 3 | 0.0000% |
| MIN-PAYMENT | pass | 0 / 1217 | 0.0000% |
| INTEREST-FROM-BALANCE | pass | 0 / 2744 | 0.0000% |
| ROWS-PER-ACCOUNT-MONTH | pass | 1 / 4176 | 0.0239% |
| DATASET-VOLUME | pass | 0 / 1 | 0.0000% |
| ACCOUNT-TYPE-ACTIVITY | pass | 0 / 62831 | 0.0000% |
| CATEGORY-AMOUNT-BAND | pass | 19 / 22889 | 0.0830% |
| AMOUNT-DIGIT-REALISM | pass | 0 / 1 | 0.0000% |
| RECURRING-STABILITY | pass | 0 / 61 | 0.0000% |
| REFUND-SHARE | pass | 0 / 4 | 0.0000% |
| REFUND-CATEGORY | pass | 0 / 992 | 0.0000% |
| DUPLICATE-RATE | pass | 0 / 1 | 0.0000% |
| LINK-COMPLETENESS | pass | 0 / 8832 | 0.0000% |
| LINK-LAG | pass | 0 / 4949 | 0.0000% |
| HARD-NEGATIVES | pass | 0 / 1 | 0.0000% |
| POSTING-BUSINESS-DAY | pass | 0 / 62831 | 0.0000% |
| POSTING-LAG-SHAPE | pass | 0 / 1 | 0.0000% |
| CALENDAR-VARIETY | pass | 0 / 2 | 0.0000% |
| PROFILE-FIT | fail | 7 / 7 | 100.0000% |
| EXEMPT-BUDGET | pass | 0 / 8 | 0.0000% |

Published-versus-replayed balance mismatches: account_months 0, daily_balances 0, cycles 0.

### Counts

| Item | Count |
| --- | ---: |
| households | 24 |
| accounts | 143 |
| transactions | 62831 |
| cuts | 4270 |
| statement_truths | 3939 |
| months | 678 |
| account_months | 4201 |
| withheld | 8 |
| Published account_months.jsonl records | 4201 |
| Published daily_balances.jsonl records | 126167 |
| Published cycles.jsonl records | 2048 |
| real_like_truths | 972 |
| csv_only_truths | 617 |
| Immutable manifest files | 4158 |
| Preserved nonstatement files | 182 |

All preserved nonstatement file hashes match the original round-4 backup. The independent checker source and YAML hashes match the first round-5 draft.

| Link kind | Count |
| --- | ---: |
| balance_transfer | 8 |
| card_payment | 2349 |
| chargeback | 12 |
| duplicate | 31 |
| fx_transfer | 233 |
| refund | 1017 |
| transfer | 1330 |

| Matcher label | Count |
| --- | ---: |
| hard_negative | 1440 |
| negative | 2592 |
| positive | 288 |

| Activity | Account-months | Min | Median | Mean | P90 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| busy | 895 | 0 | 3.0 | 18.63 | 77 | 119 |
| ordinary | 1249 | 0 | 2 | 9.31 | 34 | 70 |
| quiet | 949 | 0 | 3.0 | 5.90 | 21 | 38 |
| very_busy | 1108 | 0 | 3.0 | 26.12 | 135 | 191 |

### Attempts per household

The published run has 24 households, 25 attempts total and maximum 2. Earlier
development/diagnostic builds are excluded from these totals. Household h00045
retried once after SPEND-TO-INCOME rejected its first draw. The receipt retains
every attempted seed and applicable hard household gate result for this run.

| Household | Attempts |
| --- | ---: |
| h00024 | 1 |
| h00025 | 1 |
| h00026 | 1 |
| h00027 | 1 |
| h00028 | 1 |
| h00029 | 1 |
| h00030 | 1 |
| h00031 | 1 |
| h00032 | 1 |
| h00033 | 1 |
| h00034 | 1 |
| h00035 | 1 |
| h00036 | 1 |
| h00037 | 1 |
| h00038 | 1 |
| h00039 | 1 |
| h00040 | 1 |
| h00041 | 1 |
| h00042 | 1 |
| h00043 | 1 |
| h00044 | 1 |
| h00045 | 2 |
| h00046 | 1 |
| h00047 | 1 |

### Suspected checker bugs

- **PROFILE-FIT alias matching:** `profile_fit()` compares profile `account` directly with world `profile_source`. The public profile contract stores `<alias>`, while the frozen world contract stores `real:<alias>`. Every calibrated household therefore fails before any metric comparison. The final report retains those failures; they do not establish seven numerical band violations.
- **PROFILE-FIT sparse/inapplicable bands:** `_metrics_within_profile()` unconditionally parses all four bounds and all four metrics. The required <20-observation fallback is null, and chequing payment ratios are inapplicable. The function neither consults `source` nor supports null priors; after the alias fix it would raise on these bands instead of distinguishing unsupported evidence. The band counts above show why four populated bands per account cannot honestly be provided from WORK.
- Round-4 duplicate-link, holiday and per-split exemption-budget bugs were fixed by the checker author and are no longer exceptions. Neither checker source nor YAML was edited in round 5.

### Deferred and limits

The all-30-pass/exit-0 target remains unmet while the unchanged PROFILE-FIT adapter has these contract mismatches. No holdout observations were borrowed and no prior bands were fabricated. Additional WORK support or a checker-author decision on sparse/inapplicable metrics is needed before claiming complete profile-fit evidence. PDF/HTML rendering, CSV-wire/capture/OCR evidence, human gold review and model evaluation remain deferred. This repeatedly inspected pilot is a development dataset, not an untouched final holdout.

## Historical round 4 design and evidence

This step publishes fictional ledgers, links, cuts, matcher examples and
statement-truth-3 sidecars. Windows/WSL generation and verification are explicitly
authorized on Humza-Desktop. One process runs at a time. No commits or pushes.

## Commands and privacy

~~~sh
cd ~/statement-trial
.venv/bin/python -I /mnt/f/projects/finance-models-lab/experiments/statement-trial/world.py \
  /mnt/f/projects/finance-models-data/synthetic/v3-pilot \
  --households 24 --seed 20261028 \
  --profiles /mnt/f/projects/finance-models-data/private/real-v1/profiles
.venv/bin/python -I /mnt/f/projects/finance-models-lab/experiments/statement-trial/world_verify.py \
  /mnt/f/projects/finance-models-data/synthetic/v3-pilot
.venv/bin/python -I /mnt/f/projects/finance-models-lab/experiments/statement-trial/realism_gates.py \
  --root /mnt/f/projects/finance-models-data/synthetic/v3-pilot \
  --profiles /mnt/f/projects/finance-models-data/private/real-v1/profiles \
  --out /mnt/f/projects/finance-models-data/synthetic/realism-reports/r4.json
~~~

Round 3 was backed up intact to synthetic/v3-pilot.before-world-r4 before rebuilding;
its nonstatement directories were copied back. The builder accepts an absent root
or the three allowlisted nonstatement directories only. Failed builds remain in
unpublished staging. Publication requires prepublication verification, followed by
a separate published-root verifier run.

The existing calibration loader opens only four fixed files in
private/real-v1/profiles and rehashes the same files before publication. No other
private path is listed or read. Profile parameters remain in memory and are never
printed or serialized. Exactly round(0.30 × households) use rotated profiles;
the rest use authored priors. Only hashes and opaque source labels are retained.
These counts-only inputs are not anonymity guarantees or reviewed gold.

## Round 4 generation and gate boundary

The independent realism_gates.py and realism_gates.yaml remain unchanged. After
each simulated household (including injected edges, matcher examples, repricing
and finalization), the generator calls the independent module's Context and GATES
on a temporary per-household published root. It selects hard gates with row,
account, account-month or household scope. Dataset gates run on the complete root.
No gate predicate is copied into the generator. Every attempt derives its world
RNG seed from the immutable household seed, the label household-gate-attempt,
and its one-based attempt number. Account/layout assignments, split, history,
profile selection and injected edge assignments remain fixed. At most 20 attempts
are allowed; exhaustion aborts before publication and writes a fictional-only
rejection audit. Receipt fields household_attempts and household_gate_audits retain
all attempted seeds, counts, statuses, missing inputs and sampled failing IDs.
world.json also publishes world_attempt_seed; layer_seeds/world remains the seed
for the fixed identity/account setup before the trial-specific financial draws.

The duplicate-link and holiday-calendar checker disagreements described in the
round-4 report are explicit exceptions to rejection, not passes. Duplicate failures
are retained only when every reported violation is an actual duplicate relation;
calendar failures are retained only when every generated row is on a generator
bank-calendar day. These failures remain in the unmodified checker report and
receipt. Not-evaluable gates are recorded as such and cannot reject a household.

Monthly regular spending uses seeded ratios 0.86 to 0.96. Payroll credits stay
within their intended calendar month; histories end in the last intended month.
Discretionary ticket sizes select compatible merchant category bands, with ten
percent rounded to whole dollars. No ordinary insurance/tax purchases or refunds
are sampled. Ordinary refund propensities are 1.7 percent, or 3.5 percent for
retail/travel/education. Injected low-limit cards use a limit of 0.60 base monthly
income, with a 1500-unit floor; the reversible breach purchase fills remaining
capacity plus a bounded case amount. Every assigned breach case remains present.
The floor is 1500 units, with ordinary purchases on that card capped at 25 percent
of its limit to reserve capacity for the other injected events. Breach pairs are
repriced in chronological order alongside payments and interest, using the actual
prior balance so a repriced payment cannot erase the intended breach.
FX fixture tickets are small but preserve integer JPY, three-place KWD and the
folded/separate fee cases. Negative-opening households hold one monthly income
in an existing home-currency reserve account and transfer half of it to primary
chequing after the first payroll. This is a funded internal transfer from an
explicit fictional opening asset. When cash requires postponing a purchase, its
transaction date moves with its posting date rather than creating a false lag.

Bank dates now use Canadian weekday holiday observance, including distinct
Christmas/Boxing substitute dates. Purchase lags use 0/1/2/3 bank days with
weights 32/30/24/14 percent. The older world verifier additionally retains its
weekday lag bound. Interest uses the nonnegative balance immediately before the
posting, an explicit actual/365 accrual interval, and APR percent divided by 100.
Card interest is waived if the latest completed due-date cycle was paid in full;
the cycle, owed basis, payments and due date are published on the interest row.
This remains an authored fictional product, not an issuer contract.

## Gate inputs

The checker contains sixteen unconditional not_evaluable stubs: there are no
existing file/field accessors to satisfy. The following clean additive contract,
world-gate-inputs-1, is published by world_gate_inputs.py and covered by the
immutable receipt manifest. Independent checker adapters are needed for all
sixteen gates. Publishing facts alone is not evidence that those gates pass.
Money and ratios are Decimal strings; counts/days are integers; no private
calibration bounds or sampled profile parameters appear in these artifacts.

All paths below are relative to households/<household-id>/.

| Gates requiring an adapter | Published source and fields |
| --- | --- |
| INCOME-ONLY-CHEQUING | ledger.jsonl: income_type (payroll, benefit, tax_refund or null), account; world.json/accounts: product. Benefit absence is distinguishable from an untyped benefit. |
| CHQ-BALANCE-BOUND | account_months.jsonl: id, account, month, currency, monthly_income_equivalent, observed_income, closing_balance, close_date, txn_ids, edge_ids. Capacity denominator is the month's household income converted at the account's declared income_fx_rate, including accounts not receiving payroll. |
| CHQ-NEGATIVE-RATE | daily_balances.jsonl: account, date, currency, closing_balance, txn_ids, edge_ids; ledger.jsonl: posting_sequence (row ID tie-breaker); world.json/accounts: opening and active dates. Daily records include zero-row days. |
| CARD-LIMIT | account_months.jsonl: closing_owed_balance (signed), credit_limit, available_credit, edge_ids. Negative owed balances retain their sign; available is max(0, limit minus signed owed). Product alias line_of_credit means loc in the YAML. |
| CARD-UTILIZATION; CREDIT-BALANCE-ON-CARD | cycles.jsonl: id (base cut ID), account, period_start/end, closing_owed_balance, credit_limit, edge_ids. Corrected/redownloaded/overlapping cuts do not duplicate cycle units. |
| CARD-PAYMENT-MIX | cycles.jsonl: due_date, payment_row_ids, payments_by_due, payment_outcome (full, minimum_only, partial, missed, no_balance, not_observed), outcome_observed. Outcomes derive from actual positive card_payment rows after close through due, not the requested payment_mode. Last incomplete due windows are explicitly censored. |
| MIN-PAYMENT | cycles.jsonl: minimum_due, minimum_floor, minimum_percent, minimum_rule; signed closing_owed_balance. The fictional product caps max(floor, percent times nonnegative owed) at nonnegative owed; no interest/fee add-on. |
| INTEREST-FROM-BALANCE | ledger.jsonl: interest_basis, interest_apr (percent), interest_apr_fraction, interest_days, interest_year_days, interest_day_count, interest_period_start/end, interest_charge, previous_cycle_paid_in_full, interest_previous_cycle_id, previous_cycle_closing_owed, previous_cycle_payments_by_due, previous_cycle_due_date. cycles.jsonl references interest_row_ids. First interest rows have no prior completed due cycle and a false waiver flag. |
| ACCOUNT-TYPE-ACTIVITY | ledger.jsonl: activity_type, purchase_type; world.json/accounts: product. Injected purchases remain purchases. Savings single-row fixtures are account-service fees. |
| AMOUNT-DIGIT-REALISM | ledger.jsonl: purchase_type (merchant/injected_fixture/null), amount_sample_scope (ordinary_merchant_purchase/null), amount, currency. All ordinary merchant purchases are in the sample; no amount-dependent sampling. |
| RECURRING-STABILITY | ledger.jsonl: recurring_series_id, recurring_expected_period (calendar_month), recurring_anchor_day, recurring_base_date, scheduled_date, amount, post_date. Rent and subscriptions have separate series per account; calendar scheduling and bank posting dates remain distinct. |
| REFUND-SHARE | ledger.jsonl: original_purchase_id, reversal_of_row_id, refund_classification (full/partial); links.jsonl retains kind=refund/chargeback and refund_mode; gate_inputs.json: split, purchase_row_count. Nonpurchase fee reversals have null original_purchase_id. |
| DUPLICATE-RATE | links.jsonl: kind=duplicate, duplicate_of_row_id, duplicate_row_id; gate_inputs.json: duplicate_relation_ids, matcher_row_denominator (all canonical ledger rows). Statement redownloads remain cuts, not duplicated canonical rows. |
| HARD-NEGATIVES | matcher_pairs.jsonl: left/right row IDs, label, hard, negative_hardness (hard/easy/null), reason for constructed hard negatives. Independently recompute hardness from the endpoints and link graph. |
| PROFILE-FIT | gate_inputs.json: profile_calibrated, profile_metrics (currency, monthly_spend, rows_per_month, median_purchase_amount, payment_ratio), metric_scope. Metrics derive solely from synthetic rows; monthly spend is converted to home currency. Profile bounds must be consumed locally by the independent adapter, never copied into reports. |

Additional ledger fields posting_date_basis=bank_posted and scheduled_date keep
posting semantics explicit. Existing world accounts, ledger balances, cuts, truth
minimum/due/available fields, refund links and matcher labels remain available.
Cycle outcomes, metrics and explicit tags expose facts, not precomputed gate
decisions. The independent checker must recompute arithmetic from the referenced
rows and treat not-observed windows and zero balances explicitly.

Adapter vocabulary also needs two explicit mappings: line_of_credit is the
published product named loc by the YAML, and CARD-LIMIT-BREACH is the canonical
injected edge named LIMIT-BREACH by CARD-LIMIT. Existing canonical IDs are retained
for world_verify and its frozen edge catalogue. CARD-LIMIT's nonnegative owed
condition also needs clarification alongside the separately permitted, tagged
card credit balances; the generator preserves signed balances rather than
clamping that evidence away.

The concrete checker disagreements are not threshold exceptions. LINK-LAG's
zero-sum branch also consumes kind=duplicate relations, whose two debits correctly
have the same sign and amount. POSTING-BUSINESS-DAY's observed() helper adds one
day to a Saturday fixed holiday and two to a Sunday, producing Sunday/Tuesday
rather than Monday observance. EXEMPT-BUDGET aggregates tagged units across all
splits but applies one min_pilot quota; the published catalogue's minima apply
per split. Its account-month counting can also differ from linked-case quota
units. The final report below retains the failing checker results and unit IDs.
An additional adapter correction is needed for ROWS-PER-ACCOUNT-MONTH: the
published activity band is assignment/activity; assignment/persona is the
life-stage/occupation axis and must remain intact. The current checker selects
persona first and silently skips the ordinary band when that key is not in
PERSONA_BANDS. It also needs the line_of_credit/loc vocabulary mapping. A reported
PASS for that implementation must not be read as full activity-band coverage.

## Round 3 financial and timing requirements (historical)

Each household has 2–7 accounts, 6–60 months, a seeded start date and fictional
income/rent. Purchases and software recurrence use chequing/business chequing or
cards; payroll uses chequing/business chequing. Savings have small reserve
transfers and interest. LOC/HELOC have payments and balance-derived interest,
with no ordinary purchases or card-member sections.

Monthly regular spending uses seeded net-income ratios within 0.84–1.02, inside
the accepted 0.70–1.05 envelope. Rent is a household-specific income fraction;
payroll varies by household and grows over longer histories. Profile category
weights and relative account allocation cannot multiply household spending or
transaction volume. Activity personas control bounded counts. The 24-household
requirement is about 60,000 transactions, with an acceptance range of 48,000–72,000.
Published counts are not treated as empirical realism evidence.
The authored household purchase means are 12/35/80/140 per month for quiet,
ordinary, busy and very_busy; payments, transfers and fixed postings add rows.

Payments mix full current balance, previous statement balance, minimum and partial.
Each instruction is limited by chequing funds after reserving committed future
outflows. This uses known fictional future commitments in an in-memory simulation;
it is not a production budgeting/forecasting algorithm. Minimum is capped by the
amount owed and otherwise is max(product floor, product percentage × balance).
Floors differ for cards, LOC and HELOC. Limits, member counts, APRs and fees vary
per account, and some accounts have no fee. Interest uses the actual balance just
before posting × annual percentage / 1200, rounded in account currency. This is
a fictional monthly rule, not an issuer's daily-average-balance contract.

Negative deposit balances fail outside an injected opening-overdraft interval.
Debt limit breaches fail outside a linked CARD-LIMIT-BREACH posting/reversal
interval. Closing deposit balances must be below 12 monthly incomes in magnitude.
Card credit balances are allowed. ACCOUNT-NEGATIVE counts explicitly injected
opening cases, never incidental negative cuts.
Closing/income ratios use base monthly income converted into each account's
currency at its declared fictional income_fx_rate, never a ratio of mixed units.

Postings land on weekdays. Ordinary purchase lags draw 32% same day, 30% next
business day, and a tail of 2–5 business days. Weekend transaction dates roll
forward as part of that lag. Observed same/next share must be 50–75%, allowing
calendar clipping around the 62% target. All links must be ordered and within
0–7 business days. This is a weekend-only calendar; holidays are not modeled.

Refund propensity varies by category and is near zero for housing, taxes,
insurance and fees. Purchase refunds include full and partial outcomes; partial
share must be 20–30%. Fee/NSF reversals are excluded from that statistic. Zero
amounts have neutral direction and never enter credit_count or refund buckets.

## Merchants, coverage and matching

Each merchant has a unique leading identity token and semantic merchant words.
Identity survives even the shortest 15-character crop with the longest channel
prefix. The catalogue's 15% holdout is recomputed from the public catalogue and
seed, with one evaluation-split owner per held-out merchant. No world contains the
full holdout list. The verifier compares held-out descriptors against every train
row after uppercase, accent stripping, whitespace collapse and truncation to 18
characters. Every merchant row's category seed must match its catalogue category.

Global coverage retains every value at least twice and five strict crosses:
language × product; language × currency; product × capture; renderer × capture;
product × dialect family. Other missing pairs are reported gaps. Per-split counts
record every axis value and require two distinct values per household axis; six
products, three dialect families, both renderers, five captures, at least three
layout families and four CSV dialects at account level. Font requires one value:
OOD fonts occur only in OOD, so font is confounded with OOD.
The plan configures real_like_target=0.30 and real_like_tolerance=0.10: the
document-share requirement is 30% ±10 percentage points. It is declared before
simulation and is not a gate fitted to the published observation. Whole-family
assignment and paired-account documents make the attainable share coarse.

Val has only two households and test three. Correlated rows/cuts do not increase
effective household sample size. Full crosses within those tiny splits are not
claimed. The plan searches bounded seeded assignments meeting the declared
diversity requirements. Edge sites are seed-shuffled within each split;
descriptors, amounts, dates and duplicate postings vary by household seed.

Every card-payment, transfer, FX-transfer, refund, chargeback and balance-transfer
posting requires a link. Only third_party_transfer may be transfer-like and
unlinked. matcher_pairs.jsonl has explicit endpoint labels at 1 positive : 9
negatives, with at least five lookalike unrelated payments per nine negatives.
Hardness is checked independently from unrelated link identity, opposite amounts,
different accounts and nearby dates. Labels must match the link graph. Deliberately
ambiguous fictional lookalikes are not adjudicated real matching gold.

## Freeze, hashes, schemas and limits of evidence

"Frozen" covers assignments only. Simulation and edge mutations happen in memory
before publication. frozen_at_ns records writing the completed assignment/document
plan before world/truth publication; it does not precede the simulation.

The receipt is written last among immutable world artifacts. files_sha256 covers
every plan, edge catalogue, summary, ledger, link, cut, matcher, world and truth
file; hashes and exact inventory are recomputed. The receipt cannot hash itself.
coverage.json is a mutable verification report, excluded from that manifest.
Preserved nonstatement files have separate exact hashes. code_sha256 records
generation-time source hashes: later repo edits produce recorded_code_mismatch
warnings, not failures of past publications. Seeds do not ensure bitwise
PDF/OCR/model reproducibility.

All newly published world JSON/JSONL and the verifier report reject parse_float
and non-finite constants. Money, rates and ratios are Decimal strings. The verifier
uses an independent ISO 4217 table: CAD/USD/MXN/EUR/GBP 2, JPY 0, KWD 3, and checks
the plan against it. The 182 retained nonstatement files remain opaque legacy
artifacts: 14 of their 88 JSON files contain floating-point metadata. They remain
byte-identical under the explicit preservation requirement and are outside this
new world Decimal-only gate.

Generator and coverage versions advance from 3.1 to 3.2; the build receipt
advances from 1 to 2 with its required manifest. statement-truth-3 remains version 3 with additive
balance_transfers and neutral zero direction. Consumers are world_truth,
reallike_render and layout; the real-like guard accepts neutral only at amount
zero. Canonical kinds survive renderer adaptation as ledger_kind.

Debt buckets are classified independently by row type. Balance-transfer credits
are other credits, not payments; balance-transfer debits are excluded from
purchases. For legacy renderer compatibility cash_advances contains cash plus
debt transfers; additive balance_transfers identifies the latter subset. The six
legacy buckets still partition the rows and reconcile exactly. Payments contains
actual payment credits only.

Multi-account documents retain component-cut IDs and per-account balances/rows.
CSV-only truths are also checked. Synthetic truths invoke layout.present,
present_ledger or present_combined with frozen family seeds. Real-like truths
invoke their schema guard after adaptation. This prepares input without rendering
PDFs/HTML. CSV wire output, OCR, model execution and media quality remain deferred.

Statement edges derive from period lengths/year boundaries, actual row/link
content, duplicate/overlap structure, missing published cycles and account
closures. Tags alone cannot establish cash advances, chargebacks, debt transfers,
split/wrong-card payments or cross-statement cases. DOC-PACKAGE and
SAFE-INJECT-TEXT remain recipes; media realization is deferred. This repeatedly
inspected development pilot is not an untouched final holdout and establishes
neither real-bank accuracy nor usefulness of a trained model.

## Round 3 published verification result (historical)

Seed 20261028; WSL Python 3.12.14; sequential, one generator/verifier process. Prepublication verification and the separate published-root run both pass. Final run: 2026-10-25T02:56:11.772825+00:00. 0 failures; 0 code-hash mismatch warnings. All 182 retained nonstatement files also match the named round-2 backup byte-for-byte.

Households: 24; accounts: 143; transactions: 63290; cuts: 4356; truths: 4019. Immutable files in the manifest: 4142.

| Split | Households | Accounts | Cuts | Truths | Axis gate |
| --- | ---: | ---: | ---: | ---: | --- |
| train | 15 | 88 | 3421 | 3090 | PASS |
| val | 2 | 13 | 192 | 190 | PASS |
| test | 3 | 20 | 427 | 425 | PASS |
| ood_test | 4 | 22 | 316 | 314 | PASS |

| Link kind | Count |
| --- | ---: |
| balance_transfer | 8 |
| card_payment | 2385 |
| chargeback | 12 |
| duplicate | 31 |
| fx_transfer | 233 |
| refund | 1442 |
| transfer | 1322 |

Purchase-refund share: 3.12%; partial-refund share: 24.70%; hard-negative share: 55.56%. Matcher counts: 288 positive, 2592 negative, 1440 independently evidenced hard negatives. Same/next-business-day purchase postings: 65.25%. Real-like truths: 983 (24.46%); CSV-only truths: 630.

Closing balance / account-currency-equivalent base monthly income:

| Product | Minimum | Maximum |
| --- | ---: | ---: |
| business_chequing | 0.0267 | 5.3304 |
| chequing | 0.0210 | 5.8398 |
| credit_card | -0.0311 | 0.2177 |
| heloc | 0.0000 | 0.0000 |
| line_of_credit | 0.0000 | 0.0000 |
| savings | 0.0637 | 0.2414 |

Transactions per live account calendar month, grouped by household activity persona. Includes quiet savings/debt accounts and partial calendar months; zero-activity months remain in the distribution.

| Activity | Account-months | Min | Median | Mean | P90 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| busy | 923 | 0 | 3.0 | 18.23 | 81 | 122 |
| ordinary | 1285 | 0 | 2 | 9.05 | 29 | 64 |
| quiet | 985 | 0 | 2 | 5.73 | 20 | 38 |
| very_busy | 1143 | 0 | 3.0 | 25.54 | 97 | 181 |

### Per-split axis counts

Household axes count households; account axes count accounts. Requirements and all observed counts are in coverage.json/per_split_coverage. These are diversity gates, not claims of full within-split crosses.

| Axis | Value | Train | Val | Test | OOD |
| --- | --- | ---: | ---: | ---: | ---: |
| account_mix | 0 | 1 | 0 | 0 | 1 |
| account_mix | 1 | 2 | 0 | 0 | 0 |
| account_mix | 2 | 8 | 0 | 1 | 1 |
| account_mix | 3 | 1 | 1 | 1 | 1 |
| account_mix | 4 | 2 | 0 | 0 | 0 |
| account_mix | 5 | 1 | 1 | 1 | 1 |
| activity | busy | 4 | 0 | 1 | 1 |
| activity | ordinary | 5 | 1 | 0 | 0 |
| activity | quiet | 3 | 0 | 1 | 2 |
| activity | very_busy | 3 | 1 | 1 | 1 |
| capture | fax | 19 | 2 | 1 | 6 |
| capture | none | 21 | 2 | 6 | 2 |
| capture | photo | 18 | 1 | 3 | 7 |
| capture | rotated | 12 | 6 | 4 | 3 |
| capture | scan | 18 | 2 | 6 | 4 |
| csv_dialect | csv00 | 7 | 0 | 0 | 1 |
| csv_dialect | csv01 | 8 | 0 | 2 | 2 |
| csv_dialect | csv02 | 5 | 0 | 0 | 2 |
| csv_dialect | csv03 | 4 | 1 | 1 | 1 |
| csv_dialect | csv04 | 8 | 3 | 0 | 1 |
| csv_dialect | csv05 | 4 | 0 | 1 | 2 |
| csv_dialect | csv06 | 5 | 1 | 1 | 0 |
| csv_dialect | csv07 | 6 | 0 | 3 | 3 |
| csv_dialect | csv08 | 5 | 0 | 2 | 0 |
| csv_dialect | csv09 | 27 | 5 | 5 | 8 |
| csv_dialect | csv10 | 6 | 2 | 4 | 0 |
| csv_dialect | csv11 | 3 | 1 | 1 | 2 |
| dialect_family | columns | 28 | 5 | 9 | 6 |
| dialect_family | mixed | 27 | 5 | 5 | 8 |
| dialect_family | signed | 33 | 3 | 6 | 8 |
| font | OOD | 0 | 0 | 0 | 22 |
| font | in-distribution | 88 | 13 | 20 | 0 |
| history_bucket | 13-24 | 2 | 1 | 1 | 0 |
| history_bucket | 25-36 | 4 | 0 | 1 | 1 |
| history_bucket | 37-60 | 8 | 0 | 0 | 0 |
| history_bucket | 6-12 | 1 | 1 | 1 | 3 |
| home_currency | CAD | 10 | 1 | 1 | 1 |
| home_currency | USD | 5 | 1 | 2 | 3 |
| language | EN | 9 | 0 | 0 | 1 |
| language | FR | 3 | 1 | 2 | 1 |
| language | bilingual | 3 | 1 | 1 | 2 |
| layout_family | amex_cc | 7 | 0 | 0 | 0 |
| layout_family | syn00 | 21 | 0 | 0 | 0 |
| layout_family | syn01 | 19 | 0 | 0 | 0 |
| layout_family | syn02 | 20 | 0 | 0 | 0 |
| layout_family | syn03 | 0 | 5 | 0 | 0 |
| layout_family | syn04 | 0 | 4 | 0 | 0 |
| layout_family | syn05 | 0 | 4 | 0 | 0 |
| layout_family | syn06 | 0 | 0 | 7 | 0 |
| layout_family | syn07 | 0 | 0 | 7 | 0 |
| layout_family | syn08 | 0 | 0 | 6 | 0 |
| layout_family | syn09 | 0 | 0 | 0 | 8 |
| layout_family | syn10 | 0 | 0 | 0 | 7 |
| layout_family | syn11 | 0 | 0 | 0 | 7 |
| layout_family | tangerine_cc | 7 | 0 | 0 | 0 |
| layout_family | tangerine_chq | 14 | 0 | 0 | 0 |
| persona | cross_border | 0 | 0 | 1 | 2 |
| persona | freelancer | 2 | 1 | 1 | 0 |
| persona | newcomer | 2 | 0 | 1 | 0 |
| persona | retiree | 3 | 0 | 0 | 0 |
| persona | salaried_family | 3 | 0 | 0 | 1 |
| persona | small_business | 2 | 0 | 0 | 1 |
| persona | student | 3 | 1 | 0 | 0 |
| product | business_chequing | 3 | 1 | 1 | 1 |
| product | chequing | 26 | 5 | 6 | 7 |
| product | credit_card | 25 | 3 | 4 | 5 |
| product | heloc | 9 | 1 | 2 | 2 |
| product | line_of_credit | 9 | 1 | 2 | 2 |
| product | savings | 16 | 2 | 5 | 5 |
| renderer | flow | 52 | 9 | 11 | 14 |
| renderer | ledger | 36 | 4 | 9 | 8 |

### Executed checks

Every new, changed and retained check is listed below. Counts are individual assertions, not independent samples. Removed self-referential merchant-list/code-equality checks are replaced by seed-derived catalogue ownership, descriptor disjointness and recorded-source warnings. payment_basis/posting_lag/link_lags are replaced by the stronger funds/statement/balance and business-calendar checks below.

| Check | Assertions | Failures | Result |
| --- | ---: | ---: | --- |
| account_axis_plan | 1 | 0 | PASS |
| account_closing | 143 | 0 | PASS |
| all_accounts_linked | 24 | 0 | PASS |
| budget_arithmetic | 678 | 0 | PASS |
| business_posting_lag | 63290 | 0 | PASS |
| calibration_fraction | 1 | 0 | PASS |
| catalogue_frozen | 1 | 0 | PASS |
| closing_income_plausibility | 78 | 0 | PASS |
| complete_history | 143 | 0 | PASS |
| currency_edge_case | 293 | 0 | PASS |
| cut_continuity | 4329 | 0 | PASS |
| cut_layout | 4356 | 0 | PASS |
| cut_ownership | 4356 | 0 | PASS |
| cut_reconciliation | 4356 | 0 | PASS |
| date_case | 33622 | 0 | PASS |
| debt_summary_terms | 2067 | 0 | PASS |
| decimal_only_json | 4048 | 0 | PASS |
| decimal_only_jsonl | 96 | 0 | PASS |
| document_components | 4019 | 0 | PASS |
| document_edge_recipe | 8038 | 0 | PASS |
| document_plan | 4019 | 0 | PASS |
| document_recipe_pdf_cycle | 8038 | 0 | PASS |
| document_recipe_quota | 8 | 0 | PASS |
| duplicate_cut | 18 | 0 | PASS |
| duplicate_rows | 31 | 0 | PASS |
| edge_quota | 148 | 0 | PASS |
| empty_cut_case | 8 | 0 | PASS |
| family_institution_plan | 1 | 0 | PASS |
| family_split_leak | 143 | 0 | PASS |
| frozen_plan_hash | 1 | 0 | PASS |
| frozen_plan_order | 1 | 0 | PASS |
| funds_limited_payment | 2005 | 0 | PASS |
| fx_case | 93 | 0 | PASS |
| fx_conversion | 47 | 0 | PASS |
| fx_link_amounts | 233 | 0 | PASS |
| fx_original_precision | 47 | 0 | PASS |
| heldout_catalogue_owner | 210 | 0 | PASS |
| heldout_descriptor_leak | 1 | 0 | PASS |
| heldout_merchant_leak | 69 | 0 | PASS |
| household_hash_split | 24 | 0 | PASS |
| household_payroll_rent_variation | 1 | 0 | PASS |
| in_transit_case | 14 | 0 | PASS |
| income_currency_basis | 143 | 0 | PASS |
| income_product | 1356 | 0 | PASS |
| income_spend_budget | 678 | 0 | PASS |
| independent_debt_bucket | 12402 | 0 | PASS |
| institution_split_leak | 143 | 0 | PASS |
| interest_balance_basis | 2744 | 0 | PASS |
| interest_case | 1367 | 0 | PASS |
| interest_formula | 2744 | 0 | PASS |
| interest_terms_present | 2744 | 0 | PASS |
| iso_minor_units | 1 | 0 | PASS |
| known_edge | 35402 | 0 | PASS |
| life_events | 24 | 0 | PASS |
| limit_breach_fixture | 12 | 0 | PASS |
| limit_breach_flag | 143 | 0 | PASS |
| link_endpoints | 5433 | 0 | PASS |
| link_lags_0_7_business_days | 5433 | 0 | PASS |
| link_sides | 5433 | 0 | PASS |
| link_symmetry | 5433 | 0 | PASS |
| loc_activity | 1654 | 0 | PASS |
| manifest_path_guard | 4142 | 0 | PASS |
| manifest_receipt_schema | 1 | 0 | PASS |
| matcher_1_to_9 | 1 | 0 | PASS |
| matcher_half_hard | 1 | 0 | PASS |
| matcher_hard_evidence | 1440 | 0 | PASS |
| matcher_label | 2880 | 0 | PASS |
| matcher_unique_pair | 2880 | 0 | PASS |
| merchant_category | 46625 | 0 | PASS |
| merchant_holdout_fraction | 1 | 0 | PASS |
| merchant_identity | 46625 | 0 | PASS |
| money_precision | 63290 | 0 | PASS |
| no_holdout_answer_in_world | 24 | 0 | PASS |
| no_uninjected_limit_breach | 65 | 0 | PASS |
| no_uninjected_negative_balance | 78 | 0 | PASS |
| non_document_cut | 337 | 0 | PASS |
| observed_spend_income | 678 | 0 | PASS |
| orphan_link | 9325 | 0 | PASS |
| overlap_cut | 9 | 0 | PASS |
| paired_amounts | 3715 | 0 | PASS |
| partial_refund_share | 1 | 0 | PASS |
| per_split_axis_coverage | 4 | 0 | PASS |
| pilot_pairwise_and_values | 1 | 0 | PASS |
| pilot_transaction_scale | 1 | 0 | PASS |
| planned_document_inventory | 1 | 0 | PASS |
| product_card_members | 2067 | 0 | PASS |
| product_edge_case | 1007 | 0 | PASS |
| published_file_hash | 4142 | 0 | PASS |
| published_manifest_inventory | 1 | 0 | PASS |
| real_like_share | 1 | 0 | PASS |
| reallike_input_contract | 983 | 0 | PASS |
| refund_amounts | 1454 | 0 | PASS |
| refund_before_cut | 14 | 0 | PASS |
| refund_mode | 1454 | 0 | PASS |
| retained_artifact_hash | 182 | 0 | PASS |
| retained_path_guard | 182 | 0 | PASS |
| reverse_link | 63290 | 0 | PASS |
| row_dates | 63290 | 0 | PASS |
| row_ownership | 63290 | 0 | PASS |
| running_balance | 63290 | 0 | PASS |
| same_next_posting_share | 1 | 0 | PASS |
| seeded_edge_variation | 1 | 0 | PASS |
| single_cut_case | 8 | 0 | PASS |
| spending_product | 48631 | 0 | PASS |
| statement_payment_basis | 585 | 0 | PASS |
| strict_credit_count | 4348 | 0 | PASS |
| synthetic_input_contract | 3036 | 0 | PASS |
| taxonomy_category | 63290 | 0 | PASS |
| truth_after_freeze | 4019 | 0 | PASS |
| truth_balances | 4348 | 0 | PASS |
| truth_debt_buckets | 2067 | 0 | PASS |
| truth_inventory | 1 | 0 | PASS |
| truth_ownership | 4019 | 0 | PASS |
| truth_row_content | 63942 | 0 | PASS |
| truth_row_inventory | 4348 | 0 | PASS |
| truth_totals | 4348 | 0 | PASS |
| unique_ids | 24 | 0 | PASS |
| world_bounds | 24 | 0 | PASS |
| world_plan | 24 | 0 | PASS |
| wrong_card_case | 9 | 0 | PASS |
| zero_case | 12 | 0 | PASS |

### Edge quotas from the published data

Units are linked cases for paired edges, rows for ordinary world events, and cuts for statement/product cases. ACCOUNT-NEGATIVE counts each injected account once, deduplicating repeated cuts. Package/injection quotas are recipe counts only.

| Edge | Train count/quota | Val count/quota | Test count/quota | OOD count/quota |
| --- | ---: | ---: | ---: | ---: |
| ACCOUNT-NEGATIVE | 2/2 | 2/2 | 2/2 | 2/2 |
| AMT-FX-FEE-FOLDED | 4/2 | 8/2 | 6/2 | 6/2 |
| AMT-FX-FEE-SEPARATE | 8/2 | 16/2 | 12/2 | 10/2 |
| AMT-FX-JPY | 2/2 | 4/2 | 3/2 | 2/2 |
| AMT-FX-KWD | 2/2 | 4/2 | 3/2 | 3/2 |
| AMT-MXN | 54/2 | 21/2 | 35/2 | 7/2 |
| AMT-ZERO | 2/2 | 4/2 | 3/2 | 3/2 |
| CARD-BALANCE-TRANSFER | 2/2 | 2/2 | 2/2 | 2/2 |
| CARD-CHARGEBACK | 2/2 | 4/2 | 4/2 | 2/2 |
| CARD-CREDIT-BALANCE | 132/2 | 4/2 | 18/2 | 6/2 |
| CARD-LIMIT-BREACH | 2/2 | 4/2 | 3/2 | 3/2 |
| DATE-LONG-CYCLE | 5/2 | 4/2 | 4/2 | 4/2 |
| DATE-SHORT-CYCLE | 171/2 | 29/2 | 40/2 | 48/2 |
| DATE-TXN-POST | 25413/2 | 2236/2 | 4277/2 | 1696/2 |
| DATE-YEAR-BOUNDARY | 149/2 | 12/2 | 16/2 | 12/2 |
| DOC-CORRECTED | 3/2 | 2/2 | 2/2 | 2/2 |
| DOC-PACKAGE | 258/258 | 16/16 | 36/36 | 27/27 |
| EVENT-CASH-ADVANCE | 2/2 | 4/2 | 3/2 | 4/2 |
| EVENT-FEE-REBATE | 6/2 | 12/2 | 9/2 | 9/2 |
| EVENT-INTEREST-CHARGED | 484/2 | 43/2 | 67/2 | 34/2 |
| EVENT-INTEREST-EARNED | 559/2 | 26/2 | 88/2 | 66/2 |
| EVENT-NSF-REVERSAL | 6/2 | 12/2 | 12/2 | 9/2 |
| LINK-IN-TRANSIT | 3/2 | 4/2 | 3/2 | 4/2 |
| LINK-PARTIAL-REFUND | 2/2 | 4/2 | 3/2 | 3/2 |
| LINK-REFUND-BEFORE-CUT | 2/2 | 4/2 | 4/2 | 4/2 |
| LINK-SPLIT-CARDS | 6/2 | 4/2 | 4/2 | 4/2 |
| LINK-THIRD-PARTY | 2/2 | 4/2 | 4/2 | 3/2 |
| LINK-WRONG-CARD | 3/2 | 2/2 | 2/2 | 2/2 |
| PROD-BUSINESS | 140/2 | 9/2 | 5/2 | 12/2 |
| PROD-HELOC | 324/2 | 7/2 | 29/2 | 41/2 |
| PROD-LOC | 324/2 | 21/2 | 57/2 | 38/2 |
| PROD-USD | 113/2 | 21/2 | 35/2 | 7/2 |
| SAFE-INJECT-TEXT | 248/248 | 16/16 | 34/34 | 26/26 |
| STMT-SINGLE | 4/2 | 4/2 | 4/2 | 4/2 |
| STMT-ZERO | 2/2 | 2/2 | 2/2 | 2/2 |
| XST-CLOSED | 2/2 | 2/2 | 2/2 | 2/2 |
| XST-DUPLICATE | 6/2 | 4/2 | 4/2 | 4/2 |
| XST-MISSING-STMT | 2/2 | 2/2 | 2/2 | 2/2 |
| XST-OVERLAP | 3/2 | 2/2 | 2/2 | 2/2 |

All 156 applicable split/edge obligations pass. The five global strict crosses pass; 506 other value pairs remain reported coverage gaps.

No world check remains failing. Deferred: PDF/HTML rendering, CSV wire verification, capture/OCR, model evaluation, real-bank transfer/realism distances, and rendered package/injection evidence. The 14 legacy nonstatement JSON float files remain preserved outside the new world Decimal-only gate. No schema-valid synthetic label is claimed as human-reviewed gold. No commits or pushes.

## Round 4 published result

Seed 20261028; WSL Python 3.12.14; sequential execution on Humza-Desktop. Both prepublication and separate published-root world_verify runs pass. The separate run records 0 failures and 0 source-hash warnings. The named round-3 backup is byte-identical to the former root, and all 182 retained nonstatement files match it exactly. No commits or pushes.

The unmodified realism checker exits 1: 11 PASS, 3 FAIL, 16 NOT EVALUABLE. Report: synthetic/realism-reports/r4.json. This is not an all-gates-pass result.

| Gate | Result | Violations / evaluated | Rate |
| --- | --- | ---: | ---: |
| SPEND-TO-INCOME | PASS | 0 / 24 | 0.000000% |
| MONTHLY-SPEND-SWING | PASS | 0 / 24 | 0.000000% |
| INCOME-REGULAR | PASS | 0 / 24 | 0.000000% |
| INCOME-ONLY-CHEQUING | NOT_EVALUABLE | 0 / 0 | not evaluated |
| CHQ-BALANCE-BOUND | NOT_EVALUABLE | 0 / 0 | not evaluated |
| CHQ-NEGATIVE-RATE | NOT_EVALUABLE | 0 / 0 | not evaluated |
| CARD-LIMIT | NOT_EVALUABLE | 0 / 0 | not evaluated |
| CARD-UTILIZATION | NOT_EVALUABLE | 0 / 0 | not evaluated |
| CREDIT-BALANCE-ON-CARD | NOT_EVALUABLE | 0 / 0 | not evaluated |
| CARD-PAYMENT-FUNDED | PASS | 0 / 1426 | 0.000000% |
| CARD-PAYMENT-MIX | NOT_EVALUABLE | 0 / 0 | not evaluated |
| MIN-PAYMENT | NOT_EVALUABLE | 0 / 0 | not evaluated |
| INTEREST-FROM-BALANCE | NOT_EVALUABLE | 0 / 0 | not evaluated |
| ROWS-PER-ACCOUNT-MONTH | PASS | 0 / 4108 | 0.000000% |
| DATASET-VOLUME | PASS | 0 / 1 | 0.000000% |
| ACCOUNT-TYPE-ACTIVITY | NOT_EVALUABLE | 0 / 0 | not evaluated |
| CATEGORY-AMOUNT-BAND | PASS | 14 / 24475 | 0.057201% |
| AMOUNT-DIGIT-REALISM | NOT_EVALUABLE | 0 / 0 | not evaluated |
| RECURRING-STABILITY | NOT_EVALUABLE | 0 / 0 | not evaluated |
| REFUND-SHARE | NOT_EVALUABLE | 0 / 0 | not evaluated |
| REFUND-CATEGORY | PASS | 0 / 939 | 0.000000% |
| DUPLICATE-RATE | NOT_EVALUABLE | 0 / 0 | not evaluated |
| LINK-COMPLETENESS | PASS | 0 / 8851 | 0.000000% |
| LINK-LAG | FAIL | 31 / 4963 | 0.624622% |
| HARD-NEGATIVES | NOT_EVALUABLE | 0 / 0 | not evaluated |
| POSTING-BUSINESS-DAY | FAIL | 85 / 62817 | 0.135314% |
| POSTING-LAG-SHAPE | PASS | 0 / 1 | 0.000000% |
| CALENDAR-VARIETY | PASS | 0 / 2 | 0.000000% |
| PROFILE-FIT | NOT_EVALUABLE | 0 / 0 | not evaluated |
| EXEMPT-BUDGET | FAIL | 1 / 1 | 100.000000% |

### Counts

| Split | Households | Accounts | Cuts | Truths | Axis gate |
| --- | ---: | ---: | ---: | ---: | --- |
| train | 15 | 88 | 3367 | 3042 | PASS |
| val | 2 | 13 | 185 | 183 | PASS |
| test | 3 | 20 | 414 | 412 | PASS |
| ood_test | 4 | 22 | 304 | 302 | PASS |

| Item | Count |
| --- | ---: |
| households | 24 |
| accounts | 143 |
| transactions | 62817 |
| cuts | 4270 |
| statement_truths | 3939 |
| months | 678 |
| account_months | 4201 |
| withheld | 8 |
| Published account_months.jsonl records | 4201 |
| Published daily_balances.jsonl records | 126167 |
| Published cycles.jsonl records | 2048 |
| real_like_truths | 972 |
| csv_only_truths | 617 |
| Immutable manifest files | 4158 |

| Link kind | Count |
| --- | ---: |
| balance_transfer | 8 |
| card_payment | 2385 |
| chargeback | 12 |
| duplicate | 31 |
| fx_transfer | 233 |
| refund | 964 |
| transfer | 1330 |

| Matcher label | Count |
| --- | ---: |
| hard_negative | 1440 |
| negative | 2592 |
| positive | 288 |

| Activity | Account-months | Min | Median | Mean | P90 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| busy | 895 | 0 | 3.0 | 18.61 | 79 | 165 |
| ordinary | 1249 | 0 | 2 | 9.25 | 33 | 87 |
| quiet | 949 | 0 | 3.0 | 5.93 | 21 | 40 |
| very_busy | 1108 | 0 | 3.0 | 26.16 | 130 | 278 |

### Attempts per household

24 households; 25 attempts total; maximum 2. The final receipt retains per-attempt hard-gate results, including unresolved checker disagreements and stubs.

| Household | Attempts |
| --- | ---: |
| h00024 | 1 |
| h00025 | 1 |
| h00026 | 1 |
| h00027 | 1 |
| h00028 | 1 |
| h00029 | 1 |
| h00030 | 1 |
| h00031 | 1 |
| h00032 | 1 |
| h00033 | 1 |
| h00034 | 1 |
| h00035 | 1 |
| h00036 | 1 |
| h00037 | 1 |
| h00038 | 1 |
| h00039 | 1 |
| h00040 | 1 |
| h00041 | 1 |
| h00042 | 1 |
| h00043 | 1 |
| h00044 | 1 |
| h00045 | 2 |
| h00046 | 1 |
| h00047 | 1 |

### Checker adapter needed

INCOME-ONLY-CHEQUING, CHQ-BALANCE-BOUND, CHQ-NEGATIVE-RATE, CARD-LIMIT, CARD-UTILIZATION, CREDIT-BALANCE-ON-CARD, CARD-PAYMENT-MIX, MIN-PAYMENT, INTEREST-FROM-BALANCE, ACCOUNT-TYPE-ACTIVITY, AMOUNT-DIGIT-REALISM, RECURRING-STABILITY, REFUND-SHARE, DUPLICATE-RATE, HARD-NEGATIVES, PROFILE-FIT.

All sixteen are unconditional stubs in the supplied checker. The Gate inputs table above names their published source fields. PROFILE-FIT remains a stub even when --profiles is supplied. No missing result is counted as a pass.

### Suspected checker bugs

- **LINK-LAG**: example units `h00024-l000435`, `h00025-l000314`, `h00026-l000203`, `h00027-l000046`, `h00028-l000349`.
  All 31 failures are kind=duplicate relations, not transfer pairs. For example, h00024-l000435 connects h00024-t0005945 and h00024-t0005946, two equal same-sign debits on the same account/date. The checker incorrectly requires their sum to be zero. world_verify independently passed the duplicate-row and link-date checks.
- **POSTING-BUSINESS-DAY**: example units `h00024-t0001899`, `h00024-t0001912`, `h00024-t0001916`, `h00024-t0001957`, `h00026-t0000534`.
  The 85 remaining disagreements are bank-calendar disagreements, not untagged weekend postings. All five sample rows post on 2023-01-03. New Year 2023 fell on Sunday, whose weekday observance is Monday 2023-01-02; the checker shifts it by two days to Tuesday 2023-01-03. Its Saturday branch similarly shifts to Sunday. The generator did not move valid dates to dodge this bug.
- **EXEMPT-BUDGET**: example units `h00024-a2`.
  CARD-CHARGEBACK has 13 tagged account-months: train 2, val 4, test 5, ood_test 2. The catalogue min_pilot=2 is per split. Each split is within the stated 3x quota (6), but the checker compares the global 13 with one split allowance of 6. It also counts account-months rather than linked edge cases. No tags or quotas were removed.

### Deferred

Independent adapters and re-evaluation for the sixteen stubbed gates; checker-author resolution and re-run of the suspected bugs; rendered PDF/HTML/CSV-wire/capture/OCR evidence; model evaluation. The published payment outcomes and profile metrics are observations, not inferred gate passes. Any additional violations revealed by adapters require a later generator correction. This repeatedly inspected development pilot is not an untouched final holdout or human-reviewed gold.


## Round 7: aggregate shape calibration
Local WSL trial venv, <=2 concurrent Python processes; 1,862 WORK rows / 678 excluded; all released bins n>=5; numeric hash provenance alongside shape-v1.json.
Fictional descriptor shapes and calibrated purchase draws retain budget/funding rules. Payment-category and card-sign gate bugs fixed; before values use that corrected gate; cells are card/chequing.

| Statistic | Full before ? after | Calibrated before ? after |
| --- | --- | --- |
| Shape JS | 0.875/0.825 ? 0.207/0.440 | 0.897/0.809 ? 0.070/0.074 |
| Rows/month KS | 0.672/0.501 ? 0.619/0.501 | 0.537/0.359 ? 0.385/0.376 |
| Category JS | 0.127/0.443 ? 0.057/0.345 | 0.108/0.385 ? 0.015/0.201 |
| Purchase KS | 0.149/0.579 ? 0.180/0.577 | 0.092/0.489 ? 0.144/0.488 |
| Credit KS | 0.272/0.332 ? 0.308/0.340 | 0.252/0.316 ? 0.341/0.335 |
| Payment KS | 0.660/0.548 ? 0.603/0.504 | 0.561/0.492 ? 0.410/0.341 |
| .00 share gap | 0.099/0.353 ? 0.059/0.303 | 0.061/0.335 ? 0.016/0.168 |
| .99 share gap | 0.138/0.070 ? 0.090/0.055 | 0.107/0.071 ? 0.039/0.023 |
| Length KS | 0.243/0.357 ? 0.099/0.265 | 0.218/0.360 ? 0.061/0.080 |
| Account-month AUC | 0.944 ? 0.713 | 0.959 ? 0.697 |
| Row AUC | 0.896 ? 0.717 | 0.902 ? 0.655 |
Calibrated AUC and shape-JS targets pass; overall Gate 4 still fails other marginals, with chequing posting lag not evaluable.
world_verify FAIL: 1,441 matcher hardness assertions. realism_gates: 29/30; HARD-NEGATIVES fails (679). Matcher functions were not edited.
Candidate: synthetic/v3-pilot.world-r7-candidate. Original: synthetic/v3-pilot.before-world-r7. Active pilot restored; no new tests, PDF renders, task rebuilds, commits or pushes.
Reports: synthetic/realism-reports/{r7,gate4-r7,gate4-r7-calibrated,world-r7-comparison}.json.
Top calibrated features: mean_posting_lag_days, share_amount_endswith_99, share_category_income, share_category_fees_interest, share_month_end; account_type_chequing, account_type_credit_card, posted_date_present, posting_lag_days, amount_is_zero.

## Round 7 publication and smoke
Published `synthetic/v3-pilot`; previous active root preserved as `v3-pilot.before-world-r7-publish`.
world_verify PASS: zero failures; realism_gates exit 0, 30/30. One recorded checker-source warning remains; exact verifier hash is recorded.
Matcher fixtures keep the 50% hard-negative floor and 5% / seven-calendar-day near-miss limits; Canadian bank holidays govern linked payment lags.
Calibrated Gate 4: account-month AUC 0.693364; row AUC 0.654793; shape JS card 0.070275 / chequing 0.073577. Other provisional marginals still fail.
Rendered 3,963 statements: 3,414 clean PDFs, 1,204 captures (30.38% of all statements), 4,285 CSVs, 652 packages; final render failures 0.
Seeded statement capture replaces account cycling. Long unbroken tokens use bounded condensation; multiline whitespace no longer causes false descriptor-loss errors.
Render verify PASS: every CSV and native-text round trip; Gate 5 809/809 statements, zero field mismatches; deterministic rerenders 20/20.
Tasks rebuilt: LLM 2,607; categorizer 65,516; matcher 5,928. All split, registered-link, contradictory-label and feature-ambiguity guards pass.
Categorizer accuracy: val 99.52%, test 99.66%, OOD 99.38%; unseen merchants 98.96% (n=96), 100% (n=436), 100% (n=113).
Two taxonomy categories have zero training examples: insurance and government_taxes.
Matcher test overall P/R/F1 95.12% / 97.50% / 96.30%; hard-negative FPR 1.02%.

| Test matcher scenario | P | R | F1 | Hard-negative FPR |
| --- | ---: | ---: | ---: | ---: |
| Ordinary transfer | 100.00% | 100.00% | 100.00% | 0.00% |
| Delayed payment | 100.00% | 100.00% | 100.00% | 0.00% |
| Repeated amount | 100.00% | 100.00% | 100.00% | 0.00% |
| Converted FX (2 positives) | 100.00% | 50.00% | 66.67% | 0.00% |
| Partial refund (6 positives) | 55.56% | 83.33% | 66.67% | 16.67% |
Test hard-negative FPR by negative pattern: adjacent cycle 0/53, refund-sized purchase 0/6, wrong account 0/4, near amount 4/329 (1.22%).
OOD converted FX recall is 0/2; full val/test/OOD scenario and negative-pattern metrics are in `reports/r7-handoff.json` and `reports/smoke_match.json`.
Tokenizer/LightGBM dependencies installed only in the local trial venv; all processing local, <=3 processes. No LLM retrain, new tests, commits or pushes.
