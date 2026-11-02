# v7 archetype coverage check

Generated from the archetype YAMLs by a throwaway script (slot -> guide category via explicit `guide`, `inherit` from Overture map v6-map-2 or lexicon, or `cats`). `U` slots reach no guide category. Slot (biz, law) and (guide, law) pairs were verified against schema 4.1.

Archetypes: 19; slots: 741.

## biz_class coverage

| biz_class | # | archetypes | laws used |
|---|---|---|---|
| customer_receipt | 15 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B14 B15 | L01 L02 L05 L07 L09 L11 L12 L13 |
| processor_payout | 11 | B01 B02 B05 B06 B08 B09 B11 B12 B13 B14 B15 | L06 L09 L13 |
| cogs_inventory | 7 | B01 B02 B03 B06 B08 B12 B13 | L06 L09 L12 |
| wages_net | 13 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 | L03 L04 L05 L06 |
| payroll_provider | 11 | B01 B02 B03 B04 B05 B06 B08 B09 B11 B12 B13 | L02 L04 L05 L06 |
| subcontractor | 10 | B03 B04 B05 B06 B07 B08 B09 B12 B13 B15 | L05 L09 L11 L12 |
| payroll_remit | 12 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B11 B12 B13 | L01 L04 L11 L14 |
| sales_tax_remit | 13 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B12 B13 B14 B15 | L07 L08 L14 |
| income_tax_instalment | 15 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B14 B15 | L03 L07 L08 L11 |
| workers_comp | 11 | B01 B03 B04 B05 B06 B07 B09 B11 B12 B13 B14 | L02 L07 L14 |
| tax_refund | 8 | B03 B04 B07 B08 B09 B10 B14 B15 | L07 L08 L09 L14 |
| loan_payment | 13 | B01 B02 B03 B05 B06 B07 B08 B10 B11 B12 B13 B14 B15 | L01 L02 L05 L06 |
| loc_interest | 12 | B01 B02 B03 B04 B05 B07 B08 B09 B10 B11 B12 B13 | L02 L03 L14 |
| loc_draw_repay | 11 | B01 B02 B03 B04 B05 B07 B08 B09 B10 B12 B13 | L09 L11 L14 |
| lease | 14 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B11 B12 B13 B14 B15 | L01 L02 L03 L05 L11 |
| owner_draw | 15 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B14 B15 | L01 L04 L05 L09 |
| owner_contribution | 9 | B02 B05 B06 B08 B09 B10 B12 B14 B15 | L07 L08 L09 |
| shareholder_loan | 9 | B01 B02 B03 B04 B07 B09 B10 B11 B13 | L01 L07 L09 |
| capital_purchase | 11 | B01 B02 B03 B05 B06 B07 B09 B10 B11 B12 B13 | L08 L09 |
| merchant_fees | 7 | B01 B02 B05 B06 B08 B12 B13 | L01 L03 L10 L13 L14 |
| operating_expense | 15 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B14 B15 | L01 L02 L03 L04 L05 L06 L07 L08 L09 L10 L11 L14 |
| personal | 17 | B01 B02 B03 B05 B06 B07 B08 B10 B11 B12 B13 B14 B15 I1 I2 I3 I4 | L01 L02 L03 L04 L05 L06 L07 L08 L09 L10 L11 L14 |

## Guide category coverage

| guide category | # | archetypes | laws used |
|---|---|---|---|
| Income | 19 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B14 B15 I1 I2 I3 I4 | L01 L02 L03 L04 L05 L06 L07 L09 L11 L12 L13 |
| Internal transfer | 19 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B14 B15 I1 I2 I3 I4 | L01 L05 L09 L11 L14 |
| Credit card payment | 19 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B14 B15 I1 I2 I3 I4 | L01 L04 L05 L11 L14 |
| Groceries | 17 | B01 B02 B03 B05 B06 B07 B08 B10 B11 B12 B13 B14 B15 I1 I2 I3 I4 | L05 L06 L09 |
| Dining & coffee | 19 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B14 B15 I1 I2 I3 I4 | L06 L09 |
| Transportation | 5 | B07 B14 B15 I1 I2 | L01 L09 |
| Fuel | 13 | B01 B03 B05 B06 B07 B10 B11 B13 B14 B15 I2 I3 I4 | L06 L09 |
| Shopping & retail | 18 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B14 B15 I1 I2 I3 | L06 L08 L09 L12 |
| Housing | 19 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B14 B15 I1 I2 I3 I4 | L01 L02 L03 L05 L11 |
| Utilities & telecom | 19 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B14 B15 I1 I2 I3 I4 | L01 L02 L03 L10 L11 |
| Subscriptions & software | 16 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B12 B13 B14 B15 I1 I2 I3 | L01 L02 L08 L10 |
| Entertainment | 14 | B01 B02 B06 B07 B08 B09 B11 B13 B14 B15 I1 I2 I3 I4 | L01 L08 L09 |
| Travel | 12 | B02 B04 B07 B08 B09 B10 B14 B15 I1 I2 I3 I4 | L08 L09 |
| Health & pharmacy | 14 | B02 B05 B06 B07 B08 B10 B11 B12 B14 B15 I1 I2 I3 I4 | L01 L08 L09 |
| Personal care | 11 | B02 B05 B06 B11 B12 B14 B15 I1 I2 I3 I4 | L05 L09 |
| Education | 12 | B04 B05 B06 B08 B09 B11 B12 B15 I1 I2 I3 I4 | L01 L07 L08 L09 |
| Insurance | 19 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B14 B15 I1 I2 I3 I4 | L01 L02 L03 L07 L08 L11 |
| Fees & interest | 19 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B14 B15 I1 I2 I3 I4 | L01 L02 L03 L09 L10 L13 L14 |
| Government & taxes | 19 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B14 B15 I1 I2 I3 I4 | L01 L02 L03 L04 L07 L08 L09 L11 L14 |
| Gifts & donations | 10 | B04 B09 B10 B12 B14 B15 I1 I2 I3 I4 | L01 L08 L09 |
| Professional services | 16 | B01 B02 B03 B04 B05 B06 B07 B08 B09 B10 B11 B12 B13 B15 I2 I4 | L01 L05 L07 L08 L09 L10 L11 L12 |
| Cash & ATM | 14 | B01 B02 B03 B05 B06 B10 B12 B13 B14 B15 I1 I2 I3 I4 | L06 L09 L13 |
| Other | 6 | B14 B15 I1 I2 I3 I4 | L01 L09 |

## Law usage in the archetypes

| law | biz_classes used (>=3 required) | count |
|---|---|---|
| L01 | customer_receipt lease loan_payment merchant_fees operating_expense owner_draw payroll_remit personal shareholder_loan | 9 |
| L02 | customer_receipt lease loan_payment loc_interest operating_expense payroll_provider personal workers_comp | 8 |
| L03 | income_tax_instalment lease loc_interest merchant_fees operating_expense personal wages_net | 7 |
| L04 | operating_expense owner_draw payroll_provider payroll_remit personal wages_net | 6 |
| L05 | customer_receipt lease loan_payment operating_expense owner_draw payroll_provider personal subcontractor wages_net | 9 |
| L06 | cogs_inventory loan_payment operating_expense payroll_provider personal processor_payout wages_net | 7 |
| L07 | customer_receipt income_tax_instalment operating_expense owner_contribution personal sales_tax_remit shareholder_loan tax_refund workers_comp | 9 |
| L08 | capital_purchase income_tax_instalment operating_expense owner_contribution personal sales_tax_remit tax_refund | 7 |
| L09 | capital_purchase cogs_inventory customer_receipt loc_draw_repay operating_expense owner_contribution owner_draw personal processor_payout shareholder_loan subcontractor tax_refund | 12 |
| L10 | merchant_fees operating_expense personal | 3 |
| L11 | customer_receipt income_tax_instalment lease loc_draw_repay operating_expense payroll_remit personal subcontractor | 8 |
| L12 | cogs_inventory customer_receipt subcontractor | 3 |
| L13 | customer_receipt merchant_fees processor_payout | 3 |
| L14 | loc_draw_repay loc_interest merchant_fees operating_expense payroll_remit personal sales_tax_remit tax_refund workers_comp | 9 |

## Gaps

Unreached biz_class: none

Unreached guide categories: none

Classes/categories with <2 laws actually used in archetypes: none

Laws used by <3 classes in archetypes: none

## Held-out archetypes: nearest train archetypes

Jaccard overlap of Overture vendor keys (OV), (biz_class, law) pairs (SIG) and template ids (TPL) against the train business archetypes; the two closest per held-out archetype.

| held-out | nearest | OV | SIG | TPL |
|---|---|---|---|---|
| B11 daycare | B05 | 0.26 | 0.39 | 0.60 |
| B11 daycare | B01 | 0.12 | 0.41 | 0.48 |
| B12 fitness | B05 | 0.23 | 0.48 | 0.70 |
| B12 fitness | B06 | 0.28 | 0.36 | 0.62 |
| B13 auto repair | B03 | 0.10 | 0.61 | 0.65 |
| B13 auto repair | B02 | 0.29 | 0.30 | 0.63 |

No held-out archetype has OV overlap above 0.29 with any train archetype, and none shares an industry (no other childcare, membership-gym or vehicle-repair archetype; B07 trucking has truck repair as a cost, not as revenue). SIG/TPL overlap is high by design: remittances, payroll, loans, card payments and bank fees use the shared laws (plan D7), so it is not a type twin. Held-out inflow signatures are deliberately distinct: B11 = weekly/biweekly parent e-transfers + provincial subsidy (B10, the only other e-transfer-rent archetype, collects monthly on the 1st); B12 = recurring-billing payouts + per-class instructors; B13 = insurer claim payments + fleet invoices + parts accounts. The held-out archetypes draw train-group vendors only (plan D4), so OV overlap measures vendor-pool reuse, not leakage.

## Gaps and weak spots

- No unreached biz_class and no unreached guide category (Other is reached only by `purpose: unknown` person lines in B14, B15 and I1-I4).
- Thinly covered (reached by <= 8 archetypes in the table above): Transportation (5), Other (6), cogs_inventory (7), merchant_fees (7), tax_refund (8). The simulator should raise sampling weight for these archetypes' slots or a follow-up should add slots.
- Not exercised by any archetype: USD chequing accounts (plan follow-up), FX pairs, negative-sign shareholder-loan repayments (simulator draws both signs from the same slot), accelerated payroll remitters (simulator `tax` draw only).
- Per-law minimum (>= 3 classes) holds in the archetypes themselves; L13 and L12 are the narrowest (3 classes each).
