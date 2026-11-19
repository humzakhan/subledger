# 01 · Product

Back to [NORTHSTAR.md](../../NORTHSTAR.md).

## Who it is for

| User | Moment | Need |
| --- | --- | --- |
| Accountant or bookkeeper | Month or year end, many client statements | A complete, categorized, reconciled ledger without uploading client files |
| Small business owner | Doing their own books | Transactions filed to their own chart of accounts |
| Individual | Budgeting or tax time | Spending history they can query in plain language |
| Developer or researcher | Building finance tools | Open weights, open benchmarks and an offline harness they can reuse |

## The jobs, in order

1. **Read.** Turn a statement (native PDF text or OCR text) into rows: date,
   raw description, signed amount, balance. Code reconciles; the model never adds.
2. **Categorize.** Pick each row's category from the user's own list (any
   chart of accounts, any person or business, even merchants never seen before).
3. **Decide.** File silently when confident; otherwise ask with the top 3
   suggestions, and remember the answer.
4. **Understand history.** Answer questions ("what did I spend on fuel in Q3?",
   "why is March higher?") by calling tools over the ledger, not by mental arithmetic.
5. **Export.** Hand the ledger to the user's accounting tool.

## Why offline and small

- Client statements are private; for an accountant, cloud use is often a legal
  or trust problem. Everything runs on a normal PC (12 GB GPU class).
- A narrow model can match a large general one on one job. We must prove it on
  benchmarks, not assume it.

## Open v0 vs the private app

**Tickmark Open v0** is the public package (see [05-release](05-release.md)).
The user's private Tickmark install may keep using private real-trained models
(rc2.1 etc.) locally; those never ship. See [04-data-privacy](04-data-privacy.md).

## Scope of v0

North American statements (Canada first, US), English and French, CAD and USD.
Broader coverage is an aim, not a claim; see [06-non-goals](06-non-goals.md).
