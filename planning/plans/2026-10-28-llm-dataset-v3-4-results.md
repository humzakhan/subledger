# v3.4 pilot results

Pilot only: 50 registered households. Frozen v3.3b parent hashes verified.
No later batch has started. Independent review is pending.

Examples: 2859. Format counts: {'csv': 1324, 'pdf': 1044, 'package': 216, 'capture': 275}.
Minimum exported genuine matcher links: 12.
Non-CSV share: pilot 53.6901%; v3.2 baseline 29.6071%; PASS on pilot denominator.
The 1000-household and final format-share targets are not pilot-denominator claims.

| Gate | Violations | Result |
| --- | ---: | --- |
| schema | 0 | PASS |
| evidenced_but_null | 429 | FAIL |
| sign_dialect | 7 | FAIL |
| descriptor | 14238 | FAIL |
| french_dates | 0 | PASS |
| transfer_direction | 0 | PASS |
| summary_schema | 0 | PASS |
| installment_same_day | 0 | PASS |
| unmasked_full_card_number | 0 | PASS |
| zero_interest_on_carried_balance | 6 | FAIL |
| us_po_box_on_canadian_statement | 0 | PASS |
| same_day_installment_rows | 3 | FAIL |
| identical_input_labels | 0 | PASS |
| private_references | 0 | PASS |
| split_leakage | 0 | PASS |
| matcher_conflicting_features | 0 | PASS |
| qa_binding | 37 | FAIL |
| input_lineage | 0 | PASS |
| unsupported_period | 0 | PASS |
| printed_period_but_null | 0 | PASS |
| period_null_reason | 0 | PASS |
| descriptor_v33a | 1127 | FAIL |
| product_title_consistency | 0 | PASS |
| boilerplate_institution | 0 | PASS |
| package_capture_safety | 373 | FAIL |
| multiple_store_numbers_in_description | 0 | PASS |
| carried_account_header_mismatch | 67 | FAIL |
| positive_purchase_without_credit_marker | 0 | PASS |

Fresh local capture OCR: 139 captures; CER 3.1944%.
CER gate: PASS.

World realism details and failures: reports/realism.json. Thresholds unchanged.
Review: reports/review_sample.md; <=3 WRONG/30 and no arithmetic, hallucination or amount WRONG required.
No implementation self-grade. Failed gates remain failures; this batch is not accepted or frozen.

## Final pilot disposition

FAILED automated acceptance; independent review pending. No later batch started. No examples were filtered. Violation counters can overlap and can count multiple fields per example.

All complete chats are within 8192 tokens. Export guard passed. Fifty of fifty pilot households have LLM examples; the minimum exported matcher coverage is 12 genuine links. The full 1000-household release is not assembled.

World realism: {'pass': 32, 'warning': 0, 'fail': 2, 'not_evaluable': 0}.

- DESCRIPTOR-PLAUSIBLE: fail, 1 violations.
- POSTING-BUSINESS-DAY: fail, 216 violations.

Review sample SHA256: 40996d5641f2c118e3b3840f5f1ee31c84b6e2fb6791719efde6f8ad5976903a. Thirty complete examples; 11 PDF, 3 capture, 1 package, 15 CSV. No implementation self-grade.

All 37 accepted-parent file hashes remain unchanged. Parent tasks remain at v3.3b-full; no final cumulative v3.4 release is claimed.

Local WSL environment repair: installed jsonschema 4.26.0. No repository dependency files changed. No new tests, hosted inference, data uploads, or commits on experiment/statement-trial. Only the existing PROFILE-FIT checker read the four authorized aggregate profiles, without printing bounds.

Local artifacts: F:/projects/finance-models-data/synthetic/v3.4-full/batches/pilot-001/reports/. Implementation notes: experiments/statement-trial/V34_NOTES.md.
