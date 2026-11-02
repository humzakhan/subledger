# v7 ledger schema (step 2 of `planning/plans/2026-11-02-v7-ledger-dataset.md`)

Status: spec for review (G1). Fictional and public knowledge only. Observable columns, truth columns and
splits are defined by plan D2/D10 and are not repeated here. Amounts are Decimal strings everywhere.
Guide = `docs/category-guide.md` @ a3b2d24 (23 categories). Vendor pools: Overture map `v6-map-2`
(raw taxonomy keys), lexicon `data/lexicon/merchants-na-v5.A.jsonl` (21 guide categories, brand + tokens),
gen.py `TEMPLATES` (referred to as `G:<Category>`), and the new templates in section 6.

## 1. `biz_class` (23 values, synthetic-only truth)

| value | definition |
|---|---|
| customer_receipt | money a customer/tenant/client/patient pays the entity directly (e-transfer, cheque, wire, cash or cheque deposit, invoice payment) |
| processor_payout | batched settlement from a card/online/delivery processor (net of fees, T+1/T+2) |
| cogs_inventory | goods bought for resale or as direct production input (food, stock, materials, parts) |
| wages_net | net pay to employees (per-employee deposit/e-transfer/cheque) |
| payroll_provider | lump debit to a payroll provider (Wagepoint, ADP, Ceridian, Payworks) funding a pay run |
| subcontractor | payment to a contractor/freelancer/instructor for delivered labour |
| payroll_remit | CRA / Revenu Quebec source deductions and employer share |
| sales_tax_remit | GST/HST/QST (and BC/MB/SK PST) remittance |
| income_tax_instalment | income tax instalments or balance owing (business or owner) |
| workers_comp | WSIB, CNESST, WorkSafeBC, WCB premiums |
| tax_refund | CRA/RQ refund credits (ITC or overpayment); never Income on the business layer |
| loan_payment | term-loan / mortgage / BDC payment (principal + interest in one debit) |
| loc_interest | line-of-credit interest charged at month end |
| loc_draw_repay | advance from, or repayment to, a line of credit |
| lease | premises rent, vehicle or equipment lease |
| owner_draw | owner pay out of the entity: draw, salary-to-self, dividend, cash taken |
| owner_contribution | owner puts money in |
| shareholder_loan | owner loan to/from a corporation (either sign) |
| capital_purchase | equipment, vehicle, renovation, large one-off asset |
| merchant_fees | processor fees (monthly fee debit, terminal rental, or fee netting) |
| operating_expense | every other business cost (utilities, insurance, software, bank fees, advertising, repairs, professional fees, interest earned netted as contra) |
| internal_transfer | both legs of a `transfer`, `card_payment`, `loc_draw` or `loc_repay` pair group (added 2026-11-02, plan deviation; maps to Internal transfer / Credit card payment by rules 1-2). `refund`, `chargeback`, `reversal` and `payout_fee` legs keep their own biz_class |
| personal | non-business use or an individual's own ledger (living costs, pay, benefits) |

## 2. Event types and vendor kinds

Event types (`ev`): `sale_in` (customer inflow), `payout` (processor settlement), `purchase` (card/debit
at a vendor), `bill_pad` (pre-authorised debit or bill payment), `payroll_out`, `remit` (government debit),
`gov_in` (government credit), `loan`, `owner`, `transfer` (own-account pair), `card_pay` (card settlement
pair), `cash`, `fee`, `interest` (charged or earned), `refund_in`, `reversal`, `benefit`.
Vendor kinds (`vk`): `ov` (Overture place), `lex` (lexicon brand), `person` (fictional name pool),
`processor`, `gov`, `bank`, `payprov`, `lender`, `benefit`. Slot attribute `purpose` (person/lender only):
`rent`, `mortgage`, `gift`, `unknown`, or absent.

## 3. Total map: (event, biz_class, vendor kind) to guide category

Rules are evaluated top to bottom, first match wins; rule 17 is the catch-all, so the map is total.
`U` = unmappable (`guide_mappable=false`: excluded from guide-layer training and scoring; a predicted
`Other` counts as abstention).

| # | condition | guide category |
|---|---|---|
| 1 | `pair_type` in {transfer, loc_draw, loc_repay} (whether or not the other leg is imported; matches real gold) | Internal transfer |
| 2 | `pair_type` = card_payment (whether or not the other leg is imported) | Credit card payment |
| 3 | `ev` = cash (ABM/branch/night deposit or withdrawal, any biz_class) | Cash & ATM |
| 4 | `ev` in {refund_in, reversal} with `refund_of`/`reversal_of` | category of the original row (U if original is U) |
| 5 | `ev` = fee, `vk` in {bank, processor} (plan, NSF, returned item, wire, terminal, merchant fees) | Fees & interest |
| 6 | `ev` = interest charged (loc_interest, overdraft, card purchase interest) | Fees & interest |
| 7 | `ev` = interest earned (savings), or `ev` = benefit (CCB, CPP/OAS, EI, student aid, childcare subsidy) | Income |
| 8 | `vk` = gov and biz in {payroll_remit, sales_tax_remit, income_tax_instalment, workers_comp, tax_refund}; also property tax and licences (operating_expense, personal) | Government & taxes |
| 9 | `ev` in {sale_in, payout} and biz in {customer_receipt, processor_payout}; personal paycheques | Income |
| 10 | biz = payroll_provider: lump debit -> U; provider service fee -> Professional services | U / Professional services |
| 11 | biz in {wages_net, owner_draw, owner_contribution, shareholder_loan, loc_draw_repay without pair} | U |
| 12 | biz = loan_payment: `purpose=mortgage` -> Housing, else U. biz = loc_interest -> Fees & interest | Housing / U |
| 13 | biz = lease: premises (`purpose=rent` or `ov` property_management / commercial_real_estate) -> Housing; vehicle/equipment -> U | Housing / U |
| 14 | biz = subcontractor: company (`ov`/`lex`) -> Professional services; `person` -> U | Professional services / U |
| 15 | `vk` = person (any other biz): `purpose=rent` -> Housing; `gift` -> Gifts & donations; `unknown` -> Other; none -> U | per purpose |
| 16 | `vk` in {ov, lex} (cogs_inventory, operating_expense, capital_purchase, personal, merchant fees at retail): slot `guide` if set, else the vendor's own category (Overture map v6-map-2 or lexicon). Overture `EXCLUDE` keys require an explicit slot `guide` (else U) | vendor category |
| 17 | anything else | U |

Conventions fixed here: food wholesalers/butchers/produce -> Groceries, other wholesale/supply ->
Shopping & retail; workers_comp premiums -> Government & taxes (government charge, not an insurer);
advertising platforms (Google/Meta Ads) -> U; business-account interest earned has biz_class
operating_expense (contra); owner e-transfers to the owner's own non-imported account -> U.

`guide_mappable=false` (U) set: wages_net, owner_draw, owner_contribution, shareholder_loan,
non-mortgage loan_payment, payroll_provider lump debits, person subcontractors, vehicle/equipment lease,
unpaired loc_draw_repay, person e-transfers without `purpose`, advertising platforms, unmapped
Overture `EXCLUDE` vendors without slot `guide`. Reachability of `Other`: person e-transfers/cheques with
`purpose: unknown` (some recurring on purpose, so recurrence alone never implies a purpose).

## 4. Cadence and amount law catalogue

A slot is `law: Lxx` plus `lp` (cadence parameters) and `amt` (amount law). Cadence laws:

| id | name | parameters (`lp` keys) | behaviour |
|---|---|---|---|
| L01 | monthly_fixed_day | day (1-28), shift (nbd/pbd), skip | one posting per month on a fixed day, weekend/holiday shifted; skip = P(missed month) default .01 |
| L02 | monthly_drift | day, jitter (days), skip | day wanders by +-jitter business days (utilities, insurance, card cycles) |
| L03 | monthly_eom | off (business days before end), jitter | last-business-day clustering |
| L04 | semimonthly | days (e.g. [15, eom]) | two postings per month |
| L05 | interval | every (days: 14 biweekly, 28, 56...), jitter | fixed interval from a random anchor |
| L06 | weekly | wd (weekday or random), skip | once a week |
| L07 | quarterly | months, day | four postings per year (calendar quarters or Mar/Jun/Sep/Dec) |
| L08 | annual | month, day, jit | once a year |
| L09 | poisson | rate (per month), wd (weekday profile) | memoryless arrivals scaled by seasonality |
| L10 | usage_based | day | monthly bill, amount = base + usage draw |
| L11 | irregular_fixed_bill | day, late_p, late_mean, skip_p, catchup_p | nominal monthly fixed amount, paid late (geometric days), sometimes skipped then doubled |
| L12 | invoice_lag | rate (invoices/mo), lag (median days), lag_sigma | invoice event then payment after lognormal lag (net-15/30) |
| L13 | batch_daily | lag (business days), days | business-day batches of the day's derived volume, T+lag |
| L14 | derived_period | period (month/quarter/year), due (day), base | amount and date derived from the period's ledger flows |

Seasonality curves (12 monthly multipliers, Jan-Dec, mean 1.0): flat; summer = .75 .75 .85 .95 1.1 1.25 1.35 1.3 1.05 .95 .85 .85;
winter = 1.3 1.25 1.1 .95 .85 .75 .7 .75 .9 1.0 1.15 1.3; q4_retail = .8 .75 .85 .9 .95 .95 .9 .95 .95 1.05 1.3 1.65;
school = 1.1 1.1 1.1 1.05 1.05 .9 .55 .6 1.1 1.15 1.15 1.0; construction = .45 .5 .7 1.0 1.25 1.3 1.3 1.3 1.25 1.1 .75 .5;
tax_season = 1.3 1.3 1.6 1.4 .9 .8 .75 .75 .8 .85 .9 .8; resto = .85 .85 .95 1.0 1.05 1.15 1.2 1.2 1.05 1.0 .95 .95;
holiday_dip = 1.05 1.0 1.05 1.05 1.05 1.0 .95 .9 1.05 1.05 1.0 .8.

Amount laws (`amt: {law, ...}`; all numbers are strings in CAD unless noted):

| law | parameters | behaviour |
|---|---|---|
| fixed | med, sd | stream amount drawn once from lognormal(med, sd across streams), then constant |
| drift | med, sd, step_p (per year), step_pct | fixed with occasional step price increases of step_pct |
| lognorm | med, sd, round | independent draws, lognormal within stream; `round` optional step (e.g. "5") |
| usage | med (base), usage_med, usage_sd | base + lognormal usage |
| hours | med (mean net pay), cv | pay with hour variation, cv small; employee-specific mean |
| derived | of | formula from ledger flows (`sales_card`, `sales_tax`, `payroll`, `loc_bal`, `proc_fee`, `inst`) |

Mechanics that apply to all slots: skipped months, step price changes and 1-3 one-off shocks per ledger are
drawn at ledger level; payee reuse is mandatory (a stream keeps its payee); seasonality scales rates and
`derived` volumes, not fixed bills. Sharing rule (plan D7): a (biz_class, law) or (guide category, law) pair
may be used only if listed below; the pairs below are the whole permitted set.

### 4.1 Sharing table

Law -> classes (each law serves >= 3 biz_classes; guide categories shown for reference, each law >= 2):

| law | #cls | biz_classes | #cat | guide categories |
|---|---|---|---|---|
| L01 monthly_fixed_day | 9 | customer_receipt, payroll_remit, loan_payment, lease, owner_draw, shareholder_loan, merchant_fees, operating_expense, personal | 16 | Income, Internal transfer, Credit card payment, Transportation, Housing, Utilities & telecom, Subscriptions & software, Entertainment, Health & pharmacy, Education, Insurance, Fees & interest, Government & taxes, Gifts & donations, Professional services, Other |
| L02 monthly_drift | 8 | customer_receipt, payroll_provider, workers_comp, loan_payment, loc_interest, lease, operating_expense, personal | 8 | Income, Transportation, Housing, Utilities & telecom, Subscriptions & software, Insurance, Fees & interest, Government & taxes |
| L03 monthly_eom | 8 | cogs_inventory, wages_net, income_tax_instalment, loc_interest, lease, merchant_fees, operating_expense, personal | 6 | Income, Housing, Utilities & telecom, Insurance, Fees & interest, Government & taxes |
| L04 semimonthly | 6 | wages_net, payroll_provider, payroll_remit, owner_draw, operating_expense, personal | 4 | Income, Credit card payment, Housing, Government & taxes |
| L05 interval | 9 | customer_receipt, wages_net, payroll_provider, subcontractor, loan_payment, lease, owner_draw, operating_expense, personal | 7 | Income, Internal transfer, Credit card payment, Groceries, Housing, Personal care, Professional services |
| L06 weekly | 7 | processor_payout, cogs_inventory, wages_net, payroll_provider, loan_payment, operating_expense, personal | 6 | Income, Groceries, Dining & coffee, Fuel, Shopping & retail, Cash & ATM |
| L07 quarterly | 9 | customer_receipt, sales_tax_remit, income_tax_instalment, workers_comp, tax_refund, owner_contribution, shareholder_loan, operating_expense, personal | 5 | Income, Education, Insurance, Government & taxes, Professional services |
| L08 annual | 7 | sales_tax_remit, income_tax_instalment, tax_refund, owner_contribution, capital_purchase, operating_expense, personal | 11 | Shopping & retail, Subscriptions & software, Entertainment, Travel, Health & pharmacy, Personal care, Education, Insurance, Government & taxes, Gifts & donations, Professional services |
| L09 poisson | 12 | customer_receipt, processor_payout, cogs_inventory, subcontractor, tax_refund, loc_draw_repay, owner_draw, owner_contribution, shareholder_loan, capital_purchase, operating_expense, personal | 18 | Income, Internal transfer, Groceries, Dining & coffee, Transportation, Fuel, Shopping & retail, Entertainment, Travel, Health & pharmacy, Personal care, Education, Fees & interest, Government & taxes, Gifts & donations, Professional services, Cash & ATM, Other |
| L10 usage_based | 4 | cogs_inventory, merchant_fees, operating_expense, personal | 4 | Utilities & telecom, Subscriptions & software, Fees & interest, Professional services |
| L11 irregular_fixed_bill | 8 | customer_receipt, subcontractor, payroll_remit, income_tax_instalment, loc_draw_repay, lease, operating_expense, personal | 8 | Income, Internal transfer, Credit card payment, Housing, Utilities & telecom, Insurance, Government & taxes, Professional services |
| L12 invoice_lag | 5 | customer_receipt, cogs_inventory, subcontractor, loc_draw_repay, capital_purchase | 4 | Income, Groceries, Shopping & retail, Professional services |
| L13 batch_daily | 3 | customer_receipt, processor_payout, merchant_fees | 3 | Income, Fees & interest, Cash & ATM |
| L14 derived_period | 9 | payroll_remit, sales_tax_remit, workers_comp, tax_refund, loc_interest, loc_draw_repay, merchant_fees, operating_expense, personal | 4 | Internal transfer, Credit card payment, Fees & interest, Government & taxes |

biz_class -> laws (each >= 2):

| biz_class | laws |
|---|---|
| customer_receipt | 8: L01 L02 L05 L07 L09 L11 L12 L13 |
| processor_payout | 3: L06 L09 L13 |
| cogs_inventory | 5: L03 L06 L09 L10 L12 |
| wages_net | 4: L03 L04 L05 L06 |
| payroll_provider | 4: L04 L05 L06 L02 |
| subcontractor | 4: L05 L09 L11 L12 |
| payroll_remit | 4: L01 L04 L11 L14 |
| sales_tax_remit | 3: L07 L08 L14 |
| income_tax_instalment | 4: L03 L07 L08 L11 |
| workers_comp | 3: L02 L07 L14 |
| tax_refund | 4: L07 L08 L09 L14 |
| loan_payment | 4: L01 L02 L05 L06 |
| loc_interest | 3: L02 L03 L14 |
| loc_draw_repay | 4: L09 L11 L12 L14 |
| lease | 5: L01 L02 L03 L05 L11 |
| owner_draw | 4: L01 L04 L05 L09 |
| owner_contribution | 3: L07 L08 L09 |
| shareholder_loan | 3: L01 L07 L09 |
| capital_purchase | 3: L08 L09 L12 |
| merchant_fees | 5: L01 L03 L10 L13 L14 |
| operating_expense | 12: L01 L02 L03 L04 L05 L06 L07 L08 L09 L10 L11 L14 |
| internal_transfer | 5: L01 L05 L09 L11 L14 |
| personal | 12: L01 L02 L03 L04 L05 L06 L07 L08 L09 L10 L11 L14 |

Guide category -> laws (each >= 2):

| guide category | laws |
|---|---|
| Income | 11: L01 L02 L03 L04 L05 L06 L07 L09 L11 L12 L13 |
| Internal transfer | 5: L01 L05 L09 L11 L14 |
| Credit card payment | 5: L01 L04 L05 L11 L14 |
| Groceries | 4: L05 L06 L09 L12 |
| Dining & coffee | 2: L06 L09 |
| Transportation | 3: L01 L02 L09 |
| Fuel | 2: L06 L09 |
| Shopping & retail | 4: L06 L08 L09 L12 |
| Housing | 6: L01 L02 L03 L04 L05 L11 |
| Utilities & telecom | 5: L01 L02 L03 L10 L11 |
| Subscriptions & software | 4: L01 L02 L08 L10 |
| Entertainment | 3: L01 L08 L09 |
| Travel | 2: L08 L09 |
| Health & pharmacy | 3: L01 L08 L09 |
| Personal care | 3: L05 L08 L09 |
| Education | 4: L01 L07 L08 L09 |
| Insurance | 6: L01 L02 L03 L07 L08 L11 |
| Fees & interest | 7: L01 L02 L03 L09 L10 L13 L14 |
| Government & taxes | 9: L01 L02 L03 L04 L07 L08 L09 L11 L14 |
| Gifts & donations | 3: L01 L08 L09 |
| Professional services | 8: L01 L05 L07 L08 L09 L10 L11 L12 |
| Cash & ATM | 3: L06 L09 L13 |
| Other | 2: L01 L09 |


## 5. Bank profiles and descriptor dialects

One profile per account, fixed for the ledger, assigned independently of archetype (plan D8). gen.py has
three: `chqA` (chequing), `cardA` and `cardB` (cards). For the template (non-merchant) lines v7 adds two
chequing dialects, `chqB` and `chqC`, as an extension of gen.py `render()` (decision: a single 25-char
chequing style would make the business lines trivially bank-identifying; `chqA` stays the default and keeps
the exact gen.py behaviour). Savings and LOC accounts use the chequing dialect of the same bank. Language:
QC ledgers draw the FR column 85%, NB 30%, other provinces 3%; a ledger fixes one language per bank.
All text is upper case, accent-folded (gen.py `folded`), no mixed case.

| profile | head cap (chars before tails) | template-line behaviour | merchant-line behaviour |
|---|---|---|---|
| chqA | 25 (`seller[:25]`) | terse tokens; no POS prefix; optional trailing `- ref` or 5-9 digit ref (`template_ref_share`) | gen.py unchanged: `POS PURCHASE`/`DEBIT PURCHASE`/`ACHAT DEBIT` prefix, city (13), province, store number |
| chqB (new) | 34 | verbose bank phrases (`INTERAC E-TRANSFER RECEIVED ...`), reference always numeric, no `- ` form | prefix `INTERAC PURCHASE` / `DEBIT MEMO PURCHASE`, city tail 85% |
| chqC (new) | 30 | bilingual-leaning, `NO REF nnnnnn` suffix on PAD/PRE-AUTH lines, `PRELEVEMENT`/`PAD` words | prefix `ACHAT`/`PURCHASE` by language, province tail 40% |
| cardA | `seller[:25]`; processor prefix `SQ *` + `seller[:20]`, `TST*`, `PAYPAL *` | statement-credit lines only (payment, fee, interest) | gen.py unchanged (city tail 65%, province tail 20%, store number 12%, FX tail only for foreign vendors) |
| cardB | store number first, two-space separators, no city | same | gen.py unchanged |

`{N}` is a fictional person name from the pool, upper case, truncated mid-name so the whole head fits the cap
(`E-TRANSFER SENT JEAN-FRANC`), written `FIRST LAST` (chqA/chqB) or `LAST FIRST` (chqC, FR). `{n6}` is a
six-digit zero-padded sequential cheque number (gaps allowed, cleared 3-10 days after issue). `{ref}` is a
random 4-9 digit reference. `{P}` is a provider/processor/agency name from the list in the same row.
Merchant-side prefix rule: small local vendors paid by business card get `SQ *` with P(.04 base, .14 for
B01/B06/B12/B13 vendors), restaurants `TST*` P(.06), online vendors `PAYPAL *` P(.03); this is a render
probability, not a label cue (guide labels never depend on it).

## 6. Business descriptor templates (EN | FR), profile `chqA` forms

Direction is carried by the amount sign. FR forms are for QC/NB ledgers. Lengths are checked against the
25-char cap with `{N}` truncated. Categories/biz are the truth labels from section 3.

| id | EN | FR | sign | biz_class / guide |
|---|---|---|---|---|
| T01 | MERCHANT DEPOSIT | DEPOT MARCHAND | + | processor_payout / Income |
| T02 | MONERIS DEPOSIT, PAYSAFE DEP | DEPOT MONERIS, DEPOT PAYSAFE | + | processor_payout / Income |
| T07 | GLOBAL PMT DEP, CHASE PAYMENTECH, CLOVER DEPOSIT | DEPOT GLOBAL PMT, DEPOT CLOVER | + | processor_payout / Income |
| T03 | SQUARE INC | DEPOT SQUARE INC | + | processor_payout / Income |
| T04 | STRIPE PAYOUT | VIREMENT STRIPE | + | processor_payout / Income |
| T05 | SHOPIFY PAYMENTS | PAIEMENTS SHOPIFY | + | processor_payout / Income |
| T06 | PAYPAL TRANSFER | VIREMENT PAYPAL | + | processor_payout / Income |
| T08 | UBER PAYOUT, DOORDASH PAYOUT, SKIP PAYOUT | VERSEMENT UBER, VERSEMENT DOORDASH | + | processor_payout / Income |
| T10 | E-TRANSFER {N} | VIR INTERAC {N} | + | customer_receipt / Income |
| T11 | E-TFR AUTODEP {N} | DEP AUTO INTERAC {N} | + | customer_receipt / Income |
| T12 | SEND E-TFR {N} | ENVOI VIR INTERAC {N} | - | per slot (staff, subcontractor, owner, supplier, rent) |
| T13 | CHQ DEPOSIT | DEPOT CHEQUE | + | customer_receipt / Income |
| T14 | MOBILE CHEQUE DEPOSIT | DEPOT CHEQUE MOBILE | + | customer_receipt / Income |
| T15 | ABM DEPOSIT, ATM CASH DEPOSIT | DEPOT GUICHET | + | customer_receipt / Cash & ATM |
| T16 | BRANCH DEPOSIT, NIGHT DEPOSIT | DEPOT SUCCURSALE, DEPOT DE NUIT | + | customer_receipt / Cash & ATM |
| T17 | ABM WITHDRAWAL, BRANCH WITHDRAWAL | RETRAIT GUICHET, RETRAIT SUCCURSALE | - | owner_draw or operating_expense / Cash & ATM |
| T18 | WIRE IN {ref} | VIREMENT ENTRANT {ref} | + | customer_receipt / Income |
| T19 | WIRE OUT {ref} | VIREMENT SORTANT {ref} | - | per slot |
| T20 | WIRE FEE | FRAIS VIREMENT | - | operating_expense / Fees & interest |
| T21 | CHQ {n6} | CHEQUE {n6} | - | per slot (rent, supplier, tax, subcontractor) |
| T22 | PAD CRA PAYROLL | PAD ARC RETENUES | - | payroll_remit / Government & taxes |
| T23 | PAD CRA GST/HST | PAD ARC TPS/TVH | - | sales_tax_remit / Government & taxes |
| T24 | PAD CRA INSTALMENT, CRA TXD | PAD ARC ACOMPTE | - | income_tax_instalment / Government & taxes |
| T25 | REVENU QUEBEC (also `REVENU QUEBEC TVQ`, `REVENU QUEBEC RETENUES`) | same strings | - | sales_tax_remit or payroll_remit / Government & taxes |
| T26 | RECEIVER GENERAL, CRA GST/HST REFUND | RECEVEUR GENERAL, REMB ARC TPS/TVH | + | tax_refund / Government & taxes |
| T27 | WSIB, CNESST, WORKSAFEBC, WCB ALBERTA, WORKERS COMP NS | CNESST, CSST | - | workers_comp / Government & taxes |
| T31 | WAGEPOINT PAYROLL, ADP CANADA PAYROLL, CERIDIAN PAYROLL, PAYWORKS PAYROLL | WAGEPOINT PAIE, ADP CANADA PAIE, CERIDIAN PAIE | - | payroll_provider / U |
| T32 | PAYROLL PAYMENT {N} | PAIE {N} | - | wages_net / U |
| T33 | WAGEPOINT SERVICE FEE, ADP FEE | FRAIS ADP | - | operating_expense / Professional services |
| T34 | BUSINESS PLAN FEE | FRAIS FORFAIT AFFAIRES | - | operating_expense / Fees & interest |
| T35 | EXCESS TRANSACTION FEE | FRAIS OPERATIONS EXCED | - | operating_expense / Fees & interest |
| T36 | RETURNED ITEM, NSF CHEQUE | ITEM RETOURNE, CHEQUE SANS PROVISION | +/- | reversal pair / category of original |
| T37 | NSF FEE | FRAIS SANS PROVISION | - | operating_expense / Fees & interest |
| T38 | MONERIS FEES, MERCHANT FEES, TERMINAL RENTAL | FRAIS MARCHAND, LOCATION TERMINAL | - | merchant_fees / Fees & interest |
| T39 | LOAN PMT {ref}, BUSINESS LOAN PAD | PAIEMENT PRET {ref} | - | loan_payment / U |
| T40 | BDC PAD, EQUIPMENT FINANCING PAD | PAD BDC | - | loan_payment / U |
| T41 | LOC INTEREST | INTERET MARGE | - | loc_interest / Fees & interest |
| T42 | LOC ADVANCE | AVANCE MARGE | + | loc_draw_repay / Internal transfer if paired |
| T43 | LOC PAYMENT | PAIEMENT MARGE | - | loc_draw_repay / Internal transfer if paired |
| T44 | LEASE PAD, EQUIPMENT LEASE PAD, VEHICLE LEASE PAD | PAD CREDIT-BAIL | - | lease / Housing only for premises, else U |
| T45 | TRANSFER TO/FROM {N} (owner) | VIREMENT A/DE {N} | +/- | owner_draw, owner_contribution, shareholder_loan / U |
| T46 | CHILD CARE SUBSIDY, CWELCC FUNDING | SUBVENTION GARDERIE, MIN FAMILLE | + | customer_receipt / Income |
| T47 | CANADA CHILD BENEFIT, GST CREDIT | ALLOCATION CANADIENNE ENFANTS | + | personal / Income |
| T48 | CPP RETIREMENT, OLD AGE SECURITY, RRIF PAYMENT | RRQ RENTE, SECURITE VIEILLESSE, PAIEMENT FERR | + | personal / Income |
| T49 | EI BENEFITS | PRESTATIONS AE | + | personal / Income |
| T50 | STUDENT AID DEPOSIT | AIDE FINANCIERE ETUDES | + | personal / Income |
| T51 | PREAUTH DEBIT {P}, BILL PMT {P} (vendor prefix replacing POS PURCHASE) | PRELEVEMENT {P}, PAIEMENT FACTURE {P} | - | per vendor |
| T52 | MORTGAGE PAD (G:Housing) | PRELEVEMENT HYPOTHEQUE | - | loan_payment purpose=mortgage / Housing |

`G:<Category>` pools from gen.py (`PAYROLL DEPOSIT`, `TRANSFER OWN ACCOUNTS`, `PAYMENT - THANK YOU`,
`MONTHLY ACCOUNT FEE`, `CRA TXD`, `INSURANCE PREMIUM PAD`, `HYDRO BILL PAYMENT`, `ATM CASH WITHDRAWAL`, ...)
stay available for individuals and household lines.

Dialect forms for the same template (B = `chqB`, C = `chqC`; caps 34 and 30):

| id | chqB EN | chqB FR | chqC EN | chqC FR |
|---|---|---|---|---|
| T10 | INTERAC E-TRANSFER RECEIVED {N} | VIREMENT INTERAC RECU {N} | E-TRANSFER FROM {N} | VIR INTERAC DE {N} |
| T11 | INTERAC E-TRANSFER AUTODEPOSIT {N} | DEPOT AUTO VIR INTERAC {N} | AUTODEPOSIT {N} | DEPOT AUTOMATIQUE {N} |
| T12 | INTERAC E-TRANSFER SENT {N} | VIREMENT INTERAC ENVOYE {N} | E-TRANSFER TO {N} | VIR INTERAC A {N} |
| T01 | MERCHANT DEPOSIT {ref} | DEPOT MARCHAND {ref} | CARD SETTLEMENT NO REF {ref} | REGLEMENT CARTES NO REF {ref} |
| T22 | PRE-AUTH DEBIT CRA PAYROLL | PRELEVEMENT ARC RETENUES SALAIRE | PAD CRA PAYROLL NO REF {ref} | PAD ARC RETENUES NO REF {ref} |
| T23 | PRE-AUTH DEBIT CRA GST/HST | PRELEVEMENT ARC TPS/TVH | PAD CRA GST/HST NO REF {ref} | PAD ARC TPS/TVH NO REF {ref} |
| T31 | PRE-AUTH DEBIT {P} PAYROLL | PRELEVEMENT {P} PAIE | {P} PAYROLL NO REF {ref} | {P} PAIE NO REF {ref} |
| T34 | BUSINESS PLAN MONTHLY FEE | FRAIS MENSUELS FORFAIT AFFAIRES | BUSINESS PLAN FEE | FRAIS FORFAIT AFFAIRES |
| T21 | CHEQUE NO. {n6} | CHEQUE NO {n6} | CHQ {n6} | CHEQUE {n6} |
| T39 | LOAN PAYMENT {ref} | PAIEMENT DE PRET {ref} | LOAN PMT NO REF {ref} | PAIEMENT PRET NO REF {ref} |

Card-side business lines (cardA/cardB): `PAYMENT - THANK YOU`, `ANNUAL FEE`, `PURCHASE INTEREST`,
`FOREIGN TRANSACTION FEE` (G: pools), vendor lines per `render()`; FX tails only for foreign vendors with
amounts derived from the row amount (plan D8).
The gen.py `FRENCH_TEMPLATE` regex only weights templates containing VIREMENT/PAIEMENT/PRELEVEMENT/DEPOT/
FRAIS/RETRAIT; in v7 template choice is archetype-driven, so that weighting is bypassed for T-ids.

## 7. Provincial tax and payroll constants (public knowledge; used by `derived` laws)

| province | sales tax | note |
|---|---|---|
| ON | 13% HST | |
| NS | 14% HST | (15% before 2025-04-01) |
| NB, NL, PE | 15% HST | |
| QC | 5% GST + 9.975% QST | QST to Revenu Quebec (T25), payroll provincial withholding to RQ |
| BC | 5% GST (+7% PST via eTaxBC) | |
| MB | 5% GST (+7% RST) | |
| SK | 5% GST (+6% PST) | |
| AB, NT, NU, YT | 5% GST | |

Filers: monthly (revenue > $6M), quarterly ($1.5-6M), annual (<= $1.5M, remit by instalments of 25% each
quarter or one balance owing): drawn per ledger from the archetype `tax` weights. ITC share of tax collected:
input costs / sales. Payroll: remittance due the 15th of the following month (regular), 25th/10th/3rd for
accelerated; employer share about 8-10% on top of withholding (CPP, EI, QPP/QPIP). Corporations pay income
tax instalments monthly (last business day); sole proprietors and individuals Mar/Jun/Sep/Dec 15.

## 8. Archetype YAML schema

One file per archetype in `experiments/v7/archetypes/<id>.yaml`. All numeric values that are amounts or
rates are strings. Top level keys:

```yaml
id: B01                       # B01-B15, I1-I4
name: ...
role: train | test_archetype  # B11, B12, B13 are test_archetype
kind: business | individual
months: [12, 24]             # window length range
entity: {corp: "0.6", sole_prop: "0.4"}      # individuals: {person: "1"}
provinces: {ON: "0.35", ...}                 # weights
revenue: {med: "52000", sd: "0.55", season: resto}   # monthly gross sales (business) or net monthly income (individual)
channels: {processor: "0.7", etransfer: "0.1", cheque: "0.0", cash: "0.1", invoice: "0.1"}   # share of revenue by inflow channel (business)
sales: {taxable: "0.95", refund_rate: "0.01", tip: "0.0"}
accounts: [{id: op, type: chequing|credit_card|savings|loc, p: "1", role: operating|business_card|reserve|credit_line|personal}]
payroll: {modes: {provider: w, deposit: w, etransfer: w, none: w}, employees: [lo, hi], gross_pct: [lo, hi], cycle: {biweekly: w, semimonthly: w, weekly: w, monthly: w}}
owner_pay: {modes: {draw: w, salary: w, dividend: w, none: w}, pct: [lo, hi]}   # share of revenue
tax: {gst_freq: {monthly: w, quarterly: w, annual: w, none: w}, instalment: {corp_monthly: w, quarterly: w, none: w}, wc: "p", itc_pct: [lo, hi]}
financing: {loan: "p", loc: "p", lease_premises: "p", lease_vehicle: "p", lease_equipment: "p"}
card_payoff: {full: w, partial: w, revolve: w, pays_per_cycle: [1, 2]}
personal_share: [lo, hi]      # fraction of card/chequing rows that are personal=true (sole_prop and business cards)
density: {op: [lo, hi], cc: [lo, hi], sv: [lo, hi], loc: [lo, hi]}   # median rows per account-month, per-ledger draw
slots: [ ... ]
```

Slot (one stream of rows; `n` distinct payees each follow the same law with own parameters):

```yaml
- {id: food, ev: purchase, src: {ov: [restaurant_wholesale]}, vk: ov, biz: cogs_inventory, guide: Groceries,
   law: L09, lp: {rate: "14"}, amt: {law: lognorm, med: "780", sd: "0.7"}, season: resto, n: [3, 5], acct: op, w: "1"}
```

Keys: `id`; `ev` (section 2); `src` one of `{ov: [overture keys]}`, `{lex: <guide category>, hint: [brands]}`,
`{tpl: [T-ids or G:<Category>]}`, `{person: <pool>, tpl: [T-ids]}` (the pool supplies `{N}`; pools: customers,
staff, contractors, landlords, family, tenants, owner), or `{personal_mix: true}` with `cats: [guide
categories]` (draws personal-use vendors from the individual vendor pools for those categories); `vk`; `biz`;
`guide` (guide category, `inherit` = vendor's own category, or `U`; for person slots it must agree with rule 15, e.g. `purpose: unknown` -> `Other`); optional `purpose`; `law` + `lp`; `amt`;
`season` (default flat); `n` payee count range; `acct` (account id); `w` inclusion probability (default 1);
`when` (conditional on a ledger draw: `{payroll: provider|deposit|etransfer}`, `{payroll_any: true}`, `{owner: draw|dividend}`,
`{loc: true}`, `{gst: monthly|quarterly|annual}`, `{corp: true}`, `{sole_prop: true}`); `fx: usd` (foreign vendor: FX tail derived from
the CAD row amount, plan D8); `pair` (`transfer` | `card_payment` | `loc_draw` | `loc_repay`: the row has an imported
counterpart leg and takes rule 1/2 of section 3; unpaired legs fall to rule 11/17); `personal: true`
for rows that carry `personal=true`. A slot is valid only if its (biz, law) and (guide, law) pairs are in
section 4.1 (`guide: U` is exempt from the guide check). Tax slots whose `ev` is `remit` use T25 instead of
T22/T23 for the provincial leg in QC ledgers.
