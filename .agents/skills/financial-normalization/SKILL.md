---
name: financial-normalization
description: Specify or review exact monetary, currency, date, sign, account-section, and reconciliation rules for extracted financial statement fields. Use for deterministic normalization and ambiguity handling; do not use for financial advice or model-generated arithmetic.
---

# Financial normalization

Orientation: read [NORTHSTAR](../../../NORTHSTAR.md) first, then [ROADMAP](../../../ROADMAP.md), [STATUS](../../../STATUS.md) and
[INDEX](../../../INDEX.md). Real-statement results decide; fictional
scores are smoke tests only.

Read [shared policy](../../../AGENTS.md) and
[financial boundaries](../../../docs/architecture.md). The archived v0.1 CAD
fixture is not a current contract. No normalization code is part of bootstrap.

## Procedure

1. Start with raw visible fields and their evidence IDs, account/section links,
   statement period, product, language, and explicit currency context. Missing
   context is a result state, not permission to guess from a bank's country.
2. Preserve raw lexemes including accents, signs, parentheses, debit/credit
   suffixes, blanks, explicit zeros, and ordinary/non-breaking spaces. Determine
   separators from documented field/statement evidence; language alone is not
   sufficient to resolve every ambiguous numeric string.
3. Parse exact monetary values with `Decimal` from strings; never pass through
   float. Serialize decimal strings with explicit currency and precision metadata.
   Use a local decimal context and documented scale/rounding policy; preserve
   original precision rather than silently quantizing all values to cents.
4. Use a versioned authoritative currency snapshot, including historical metadata
   where needed. `$` is ambiguous without context. Distinguish transaction/original
   versus posted/account amounts and currencies. Keep printed FX rates separate;
   no implicit conversion or invented rate. Non-ISO assets need an explicit
   separate representation or unresolved/unsupported status.
5. Resolve dates only with printed column meaning, locale/period evidence, and
   explicit year-rollover rules. Preserve ambiguous day/month and missing years
   until justified. Posting and value dates are different fields when printed.
6. Apply sign and balance rules per product/account contract. Chequing credit
   direction is not a universal rule for cards/loans/investments. Keep debit/credit
   columns separate; contradictory populated cells require review, not subtraction.
7. Reconcile only applicable balances using code and declared tolerances. Record
   failures without changing extracted values to force a match. A matching total
   does not prove row completeness or accuracy. Every inferred normalized value
   needs its rule/version and source context, separate from model predictions.

## Deliverable

A rule table or scoped deterministic change showing input evidence, result,
conversion/rounding rationale, and unresolved failure cases. Include fictional
EN/FR and multi-currency/product examples when behavior is implemented later.
Do not provide investment advice, manufacture missing values, or claim universal
currency/product support from a single successful case.

## References

Checked 2026-10-08. Product rules and unresolved-state policy need repository
contracts; ISO metadata alone cannot determine a statement's currency or signs.

- [Python 3.12 Decimal](https://docs.python.org/3.12/library/decimal.html)
- [SIX currency maintenance lists](https://www.six-group.com/en/products-services/financial-information/market-reference-data/data-standards.html)
- [Pydantic strict mode limits](https://docs.pydantic.dev/latest/concepts/strict_mode/)
- [Technology notes](../../../docs/technology.md)
