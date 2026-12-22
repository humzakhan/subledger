# Paper exercise: statement to transactions

Gate part 4 of M0 (REQ-004-24, [SPEC-004](../spec/SPEC-004-shapes-and-recipes.md) section 1.6). This task is
written against the M0 contracts to find what they cannot express. Nothing here is built or run. The gaps feed the
M1 specs. All content is fictional.

## Task

One row is one page of one bank statement. The input is the page text. The output is the page's opening balance,
closing balance and transactions in reading order.

## Draft task.yaml

The gate numbers are example values to fill the contract. They are not targets or benchmarks.

```yaml
spec_version: 1
name: statement-extraction
version: 1
shape: extract
description: Extract the transactions on one bank statement page.
shape_config: {}
input_schema:
  type: object
  additionalProperties: false
  required: [document_id, page_text]
  properties:
    document_id: {type: string, minLength: 1}
    page_text: {type: string, minLength: 1}
output_schema:
  type: object
  additionalProperties: false
  required: [opening_balance, closing_balance, transactions]
  properties:
    opening_balance: {$ref: "#/$defs/money"}
    closing_balance: {$ref: "#/$defs/money"}
    transactions:
      type: array
      items:
        type: object
        additionalProperties: false
        required: [date, description, amount, direction]
        properties:
          date: {type: string, format: date}
          description: {type: string, minLength: 1}
          amount: {$ref: "#/$defs/money"}
          direction: {type: string, enum: [debit, credit]}
context: []
checks: []
metric:
  primary: field_exact_match
  secondary: [record_exact_match, reconciliation_rate]
  scored_fields: [opening_balance, closing_balance, transactions]
  ignore_fields: []
gate:
  floors: {field_exact_match: 0.9, reconciliation_rate: 0.9}
  baseline_margin: 0.0
  coverage: 0.5
  max_accepted_error: 0.02
  min_holdout_rows: 100
  min_units: 20
split: {method: group, train: 70, dev: 15, holdout: 15, group_by: [document_id]}
limits: {max_params: 9000000000, max_latency_ms: 5000, max_memory_mb: 8192}
privacy: {class: local_only}
teacher: null
```

`amount` is a non-negative magnitude and `direction` carries the sign. Money is integer minor units plus an ISO
4217 code. The model proposes values. Code does every sum.

## Metric definitions

The metric names are the Extract names of SPEC-004 section 1.3. Each value is in [0, 1] and keeps its exact counts.

- `field_exact_match`: correct fields divided by all truth fields. The fields are `opening_balance`,
  `closing_balance` and each transaction's `date`, `description`, `amount` and `direction`. Transactions pair by
  position in reading order. A missing or extra transaction counts all four of its fields as wrong and adds them to
  the denominator when extra.
- `record_exact_match`: pages whose whole output equals the truth, divided by all pages.
- `reconciliation_rate`: pages where opening balance plus credits minus debits, computed by code in integer minor
  units with one currency, equals the closing balance, divided by all pages.

## Gaps

1. No run is possible: `extract` raises `E_SHAPE_NOT_IMPLEMENTED` in the loader and `eval run` (REQ-004-04).
2. There is no Extract descriptor, ladder check or `shape_config` contract, so `shape_config` is empty
   (REQ-004-02, REQ-004-03, REQ-004-05).
3. A carve reads one CSV or Parquet table. It cannot take PDF or image documents, and no contract turns a document
   into page text in the same way for training and production (SPEC-006, REQ-006-03).
4. The import mapping reads one column per property. It cannot load a nested array of transactions, and it parses
   money from a column only for input properties, not for label fields (SPEC-006).
5. The `scored_fields` rule is defined for Classify only. It cannot say how nested array items are scored or
   ignored (REQ-003-20, SPEC-003).
6. No contract defines how predicted transactions align with true ones, or how an extra or missing one counts. The
   position pairing above is a choice of this draft (SPEC-004, SPEC-007).
7. The scorer computes Classify metrics only. It cannot compute the three metrics above or their intervals, and
   `floors` on them cannot be judged (SPEC-007).
8. `checks` must be empty, so the running-balance reconciliation cannot be a deterministic check that routes a page
   to review (REQ-003-02, SPEC-005).
9. A predictor returns one `label` and one `confidence`, and `predict run` returns `label: str`. Neither can return
   a structured page or a confidence per field or page (SPEC-009, SPEC-013).
10. The accept-or-review rule uses one confidence per row and has no definition of an accepted error for a partly
    correct page (REQ-007-37).
11. The sampling unit is the payee key. A statement needs the document or the issuing bank as its unit
    (REQ-007-40).
12. The comparators and the increment are Classify baselines and the recurring-payee lookup. Extract has no
    baseline comparator, such as a code parser (REQ-007-38).
13. A time split needs a date property of the input, and the statement date is not known before extraction. The
    draft uses a group split, which does not measure future statements (REQ-003-16).
14. A group split on `document_id` cannot keep all statements of one bank layout on one side, because no input
    property names the layout before extraction (SPEC-006).
15. M0 has the `local-cpu` backend only. The OCR and LoRA rungs have no backend and no registry entry that records
    a model's licence and total parameters (SPEC-009, SPEC-010).
16. Page text is untrusted and M0 has no prompt contract that keeps it out of instruction position for a
    generative model (SPEC-009, REQ-013-30).
