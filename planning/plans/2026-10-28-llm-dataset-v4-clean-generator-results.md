# Corrected v4 pilot — fix round 1

The initial independent review failed 6/30, all captures, from global substring support fabricating signs. This is the single authorized fix round. The fresh 300-statement run and independent gate implementation report **0 violations** over **1,800 examples**. No examples were filtered; the previous pilot is preserved in the sibling before-fix1 directory. Independent review of the corrected sample remains pending.

Capture sign coverage (unique fields in full-extraction examples): **265/870 labelled (30.46%)**, **605/870 illegible (69.54%)**. Exact row-local support is required. Lost/ambiguous row references and absent or attached sign tokens remain unresolved. A sign is never inferred from a date, another row, a balance, or the amount. Amounts and signs survive independently. NFC/whitespace normalization preserves punctuation and case; altered dates and other garbled literals remain null. Field labels may be garbled when the row reference and value survive.

Every HTML row now emits a printed reference recorded by the manifest. Capture support and the gate independently bind each field to the single OCR line containing its exact reference token. One- or two-character values must be exact whitespace-delimited tokens. Prior-state values are supported only by the explicit state line. This is a synthetic row-reference convention, not a claim of authentic bank formatting.

Continuations include account, currency, product, date convention and start_index. QA/reconciliation names the masked account. All training tasks now use one canonical answer field plus answer_reason; target maps are internal evidence diagnostics. A legible printed closing balance answers QA/reconciliation even when other operands are illegible. Missing operands are never filled from that balance. Deposit accounts without overdraft have sufficient opening balances and a nonnegative-roll assertion. Debt-reducing credits use payment/refund descriptors.

Formats: 120 native PDF, 75 capture/OCR, 105 CSV. Layouts: 12, 25 statements each. Languages: EN 200, FR 100. Account currencies: CAD 180, USD 180. Products: chequing, savings, credit card and LOC, 90 accounts each. Tasks: 300 full, 300 summary, 600 QA, 300 reconciliation, 300 continuation. Captures: scan 19, photo 19, fax 19, rotated 18.

Generation: 234.28 seconds, mean 0.779 seconds per statement, maximum 6.613 seconds. Python source: 1,632 lines including permitted reused OCR/capture code and full-build preparation. Complete training chats: cl100k_base minimum 498, median 951, maximum 4,030, below 8,192. Gate and source hashes: reports/pilot.json. No human accuracy score is inferred from these automated results.

Review sample: F:/projects/finance-models-data/synthetic/llm-v4-pilot/reports/review_sample.md — 30 seeded examples (seed 20261029), ten per format including ten captures; no self-grade.

The latest instruction authorizes immediate full batching after the strict corrected pilot gate while the user reviews. The batch build has started. Frozen splits remain unchanged. Only zero-gate batches are frozen. A process-group deadline stops generation at 19:45 Toronto, then exports completed batches and creates the final sample. Full-set readiness remains pending independent review. No commits are made on experiment/statement-trial.
