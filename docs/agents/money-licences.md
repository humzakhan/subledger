# Money and licences

Full text of AGENTS.md sections 9, 10, moved here so the always-loaded file stays short. The rules are unchanged. [AGENTS.md](../../AGENTS.md) wins if the two ever disagree.

Read this file when: you touch an amount, currency, cost or metric field, an error code, a dependency, a model, a PDF library or the licence scan.

## 9. Money rules (short form)

- Store and pass money as `{amount_minor: int, currency: "USD"}` style values
  (exact field names are in the SPECs). The number of minor-unit digits comes
  from ISO 4217 (JPY has 0, USD has 2, KWD has 3).
- No `float`, no JSON number with a fractional part, no `Decimal` in storage.
  `Decimal` is allowed only inside parsing, with explicit rounding rules,
  before conversion to integer minor units.
- The no-float rule is for money only. Metrics may be floats (the record keeps
  exact counts). Costs are integer micro-USD, and `cost_usd` in the envelope is a
  decimal string with exactly six places, for example `"0.012300"` (SPEC-002).
- Names: error codes are UPPER_SNAKE with an `E_` prefix. Exit code 1 is an internal
  error. Splits are `train | dev | holdout`.
- Never ask a model to add, subtract, convert or round. Code computes totals,
  balances and tax. A model may propose a value. A check verifies it.
- Currency conversion is not implicit. Mixed currencies are an error unless a
  rate source is explicit.

## 10. Licences and dependencies

- Project licence: Apache-2.0. Every new file inherits it. Do not copy code with
  an incompatible licence.
- No AGPL dependency, direct or transitive. PyMuPDF is banned. Use pypdfium2
  and pdfplumber for PDFs.
- A CI dependency licence scan denies AGPL and GPL and unknown licences. A GPL
  exception needs an ADR first.
- Adding a dependency means checking its licence and recording it. Adding a
  model means adding its licence, parameter count (total) and memory needs to
  the registry. Verify the model name and licence at the source on the day you
  add it. Names in the docs are candidates.
- ML dependencies are optional extras (`subledger[train]`, `[mlx]`, `[cuda]`).
  The core must install and run its tests without torch.
