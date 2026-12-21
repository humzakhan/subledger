# ADR-004 Money as integer minor units

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner (`plans/planning-brief.md`, section 3, constraint 4)
- Serves: OUT-01, OUT-06
- Related: ADR-002, ADR-006, ADR-019, RISK-13

## Context

Accounting values must be exact. Floating point cannot represent 0.10 exactly,
and sums drift. Language models are poor at arithmetic and may emit amounts that
look right but are not. The scorer in earlier work missed the sign field, so a
sign error scored as correct. Budgets and costs are money too.

## Options considered

| Option | For | Against |
|---|---|---|
| A. Integer minor units plus an ISO 4217 currency code | Exact. Compact. Easy to compare and hash. Matches how ledgers and payment systems store money | Need the exponent per currency (JPY 0, USD 2, KWD 3). Conversion at the edges |
| B. Decimal strings | Exact, readable | Slower to compare, easy to mishandle by treating as float, needs scale rules everywhere |
| C. `Decimal` type | Exact in Python | Not JSON native. Not portable to the TypeScript UI without strings. Rounding modes hide in context |
| D. Float | Convenient | Inexact. Rejected |

## Decision

Represent every monetary amount as **an integer count of minor units plus an ISO
4217 currency code**. Floats are never used for money anywhere: not in storage,
contracts, models' output schemas, metrics, checks or logs.

- The JSON contract has no number with a fractional part for money. Field names
  and types are in SPEC-003 and SPEC-005. The minor-unit exponent comes from a
  pinned ISO 4217 table.
- A model never does arithmetic. Totals, balances, tax, conversions and rounding
  are code. A model may propose an amount. A check verifies it appears in the
  source and that balances reconcile.
- Parsing: amounts read from text use `Decimal` only inside the parser, with
  explicit rounding rules, and convert to integer minor units immediately. A value
  that does not convert exactly is a parse failure, not a rounded value.
- Signs are explicit. The sign of an amount is part of the value and the scorer
  scores it (it is a field like any other).
- Mixed currencies in one calculation are an error unless a rate source is
  named.
- **Costs and budgets** follow the same rule. The ledger stores USD as integer
  micro-USD. The envelope's `cost_usd` is a decimal string with exactly six places
  built from micro-USD (for example `"0.012300"`), as SPEC-002 fixes.

## Consequences

- Money bugs from float rounding are impossible by construction. A lint rule
  and a test scan contract models for `float` fields on money names.
- All importers need a currency and a locale-aware amount parser. This is
  explicit work in SPEC-006.
- The TypeScript UI must treat amounts as strings or `bigint` and never convert to
  `number` for arithmetic. Generated types enforce this.
- Models trained to emit amounts emit them as text in the output schema. The
  decoder converts to minor units, then the checks run.
- Open question for SPEC-002: how large amounts are serialised in JSON (as
  integers, which exceed 2^53 only for very large values, or as strings).

## Amendment (2026-12-21)

ADR-019 narrows the scope of the no-float rule to **money only**. Metrics (accuracy,
F1, confidence intervals) may be floats. Exact counts remain the recorded form.
