# LLM statement dataset v3.3

- Status: full text-only candidate delivered; independent review pending
- Written: 2026-10-28
- Executor: Humza-Desktop

## 1. Problem
v3.2 passed eight automated gates, but independent review found 9 OK, 6 MINOR and 15 WRONG among 30 samples. Arithmetic was sound; evidence policy and realism failed.

## 2. First principles
Resolve every field evidenced in the actual input, including carried state. Never use hidden truth to repair OCR. Synthetic labels are not reviewed gold. Preserve the baseline read-only and disclose holdout-informed synthetic changes.

## 3. Decisions
Derive v3.3-full from v3.2-full. Fork necessary v33 modules; reuse media and OCR only when source world and rendering are unchanged. Distinguish annual rate, daily periodic rate and interest charged. Audit population-wide rather than fixing sample identities.

## 4. Scope and constraints
Local Python/render/GPU OCR authorized. At most two heavy processes total and one GPU OCR process; share resources with categorizer v4.6, native threads one. No private paths, uploads or hosted AI. Code remains uncommitted on experiment/statement-trial. Publish only this plan through a temporary origin/main worktree with the requested attribution.

## 5. Expected outcomes (pre-registered, do not edit after start)
All v3.2 gates pass: capture CER <=5%, amount exact >=78.4862957%, zero wrong-resolved amounts; realism 34/34 PASS; 1000/1000 original households; >=12 genuine eligible emitted matcher links per household; >=99% <=8192 tokens under both existing tokenizers; zero split leakage and zero private references; 30 fixed-seed stratified review examples without self-grading. New population-wide gates each require zero violations: (1) null fields resolvable from literal input/state, including dates/currencies/headers/accounts; (2) package/FICTIVA/capture evidence omission, wrapped-row omission or inaccurate reason codes; (3) undiscriminated rate/interest summary entries, contaminated product names or unmasked card numbers; (4) mixed sign dialect within an export file; (5) provenance/placeholder merchant descriptors, transfer direction mismatch, zero transit or French-header/date-convention mismatch; (6) implausible installment schedules or interchangeable same-day matcher tranches; (7) interest inconsistent with card terms or foreign mailing address on Canadian statements. Report all declared zero-row accounts and causes; remove generator artifacts. Missing measurements fail; no threshold relaxation.

## 6. Procedure

v3.3a patch registration (2026-10-28, due 16:45 local): independent v3.3 review found 17/30 WRONG, with zero arithmetic/amount WRONG. Derive v3.3a-full from frozen v3.3-full. Remove periods unsupported by explicitly printed ranges; label printed product titles consistently; filter fallback, doubled and truncated descriptors across complete inputs. Repair directly bound QA totals; drop unsafe package/capture attribution or unresolved visible fields. Run inherited/new gates and sample 30 examples with a new seed, preserving available task/format strata. No world/render/OCR execution. New unsupported-period, descriptor, title and package-safety gates target zero violations. Section 5 is unchanged.

Latest user deadline amendment (2026-10-28, due 16:25 America/Toronto): supersedes the earlier pilot-only execution scope. Relabel every v3.2 LLM example; repair CSV and plain matcher text; filter native/PDF/OCR examples whose defects cannot be repaired without changing media. No further world generation, rendering or OCR. Preserve v3.2 frozen. Report failed or unmeasured gates honestly by the deadline. Matcher shortfalls must be disclosed. This changes procedure only; section 5 targets remain unchanged. Earlier pilot preparation is superseded and excluded from the final export.

User amendment: incremental batches, frozen v3.2 base. First pilot has 50 seeded households (30 train, 8 val, 8 test, 4 OOD). Deterministically relabel existing examples; regenerate only affected households/media. Run every gate on the pilot and write 30 fixed-seed examples, then STOP for independent review. Scale only after approval; freeze passing batches and repair failing batches independently. Independent acceptance: at most 3 WRONG of 30, with zero arithmetic, hallucination or wrong-amount WRONG; log MINOR backlog and stop polishing once accepted. This updates procedure/acceptance, not the immutable section 5 targets.
Register before implementation. Inspect source and saved fictional evidence. Implement generic fixes and source-aware reuse. Run bounded population build and all registered audits. Produce fresh 30-example sample with v3.2 seed/stratification. Publish measured results in sections 9–11 without editing section 5.

## 7. Acceptance gates
Existing G1–G8 unchanged; additional G9–G15 correspond to items 1–7 in section 5, each zero population violations. Empty-account inventory is required. Independent review remains pending regardless of automated outcomes.

## 8. Deliverables
F:/projects/finance-models-data/synthetic/v3.3-full; v33_*.py and V33_NOTES.md; audit receipts, media reuse identities, empty-account inventory, reports/review_sample.md and publication SHAs.

## 9. Results
Completed 2026-10-28T20:21:32.437459+00:00. Processed all 111,784 frozen-source examples; retained 77,211, dropped 34,573. Format counts: {'csv': 76823, 'pdf': 261, 'capture': 83, 'package': 44}.

| Gate | Result | Measurement |
| --- | --- | --- |
| G1 OCR | PASS | 83 retained source captures; cached CER 4.4660%; amount exact 93.3596%; wrong-resolved 0 |
| G2 realism | REUSED | 34/34 v3.2 world gates on the unchanged frozen source; filtered release distribution not re-certified by those world metrics. |
| G3 households | PASS | 1000/1000 retained |
| G4 matcher coverage | FAIL | Minimum 10; shortfalls {'h00942': 10} |
| G5 split leakage | PASS | 0 violations; export guard True |
| G6 reference scan | PASS | 0 violations; export guard True |
| G7 sequence length | PASS | Exact {'exact': 77211}; max 3489; within 8192 100.0000% |
| G8 review artifact | PASS | 30 fixed-seed stratified examples written; independent acceptance PENDING |
| schema | PASS | 0 violations |
| evidenced_but_null | PASS | 0 violations |
| sign_dialect | PASS | 0 violations |
| descriptor | PASS | 0 violations |
| french_dates | PASS | 0 violations |
| transfer_direction | PASS | 0 violations |
| summary_schema | PASS | 0 violations |
| installment_same_day | PASS | 0 violations |
| unmasked_full_card_number | PASS | 0 violations |
| zero_interest_on_carried_balance | PASS | 0 violations |
| us_po_box_on_canadian_statement | PASS | 0 violations |
| same_day_installment_rows | PASS | 0 violations |
| identical_input_labels | PASS | 0 violations |
| matcher_conflicting_features | PASS | 0 violations |
| qa_binding | PASS | 0 violations |
| input_lineage | PASS | 0 violations |
| Matcher hard-negative share | PASS | 50.0000% |
| Independent acceptance | PENDING | At most 3 WRONG/30, with no arithmetic/hallucination/wrong-amount WRONG; no implementation self-grade |

Exclusion class counts overlap; unique totals are above.

- unrepairable_descriptor: 25,316
- unrepaired_csv_descriptor: 1,515
- unmasked_full_card_number: 9,668
- us_po_box_on_canadian_statement: 3,854
- same_day_installment_rows: 605
- zero_interest_on_carried_balance: 897
- unresolved_summary_discriminator: 207
- conflicting_identical_input: 3
- residual unrepairable_input_transfer_direction: 720
- residual unique_examples: 6,110
- residual zero_transit_in_input: 4,455
- residual zero_row_generator_account: 378
- residual residual_unrepairable_descriptor: 600
- residual opaque_fused_descriptor_in_native_input: 462
- residual unrepairable_descriptor: 5

The fresh 30-example review sample uses v3.2's seed 2026102830, task/format strata, split coverage and hash-min fill. Complete input/target text is included. No self-grading was performed. Sample SHA256: 4e05811c7fe9bd5a3d0f056b723f67c2a8155dc7b3c4dda3f98ca291ed662332.


### v3.3a patch results

Retained 34,277/77,211 parent examples; excluded 42,934. Formats: {'csv': 34149, 'pdf': 106, 'capture': 13, 'package': 9}. New seed 2026102841; 30 ungraded examples.

| Gate | Result | Measurement |
| --- | --- | --- |
| G1 OCR | PASS | 13 retained source captures; cached CER 4.1353%; amount exact 95.9759%; wrong-resolved 0 |
| G2 realism | REUSED | 34/34 v3.2 world gates on the unchanged frozen source; filtered release distribution not re-certified by those world metrics. |
| G3 households | FAIL | 999/1000 retained |
| G4 matcher coverage | FAIL | Minimum 9; 196/1000 households below 12. Full household counts: population_gates.json. |
| G5 split leakage | PASS | 0 violations; export guard True |
| G6 reference scan | PASS | 0 violations; export guard True |
| G7 sequence length | PASS | Exact {'exact': 34277}; max 3493; within 8192 100.0000% |
| G8 review artifact | PASS | 30 fixed-seed stratified examples written; independent acceptance PENDING |
| schema | PASS | 0 violations |
| evidenced_but_null | PASS | 0 violations |
| sign_dialect | PASS | 0 violations |
| descriptor | PASS | 0 violations |
| french_dates | PASS | 0 violations |
| transfer_direction | PASS | 0 violations |
| summary_schema | PASS | 0 violations |
| installment_same_day | PASS | 0 violations |
| unmasked_full_card_number | PASS | 0 violations |
| zero_interest_on_carried_balance | PASS | 0 violations |
| us_po_box_on_canadian_statement | PASS | 0 violations |
| same_day_installment_rows | PASS | 0 violations |
| identical_input_labels | PASS | 0 violations |
| matcher_conflicting_features | PASS | 0 violations |
| qa_binding | PASS | 0 violations |
| input_lineage | PASS | 0 violations |
| unsupported_period | PASS | 0 violations |
| printed_period_but_null | PASS | 0 violations |
| period_null_reason | PASS | 0 violations |
| descriptor_v33a | PASS | 0 violations |
| product_title_consistency | PASS | 0 violations |
| boilerplate_institution | PASS | 0 violations |
| package_capture_safety | PASS | 0 violations |
| Matcher hard-negative share | PASS | 50.2623% |
| Independent acceptance | PENDING | At most 3 WRONG/30, with no arithmetic/hallucination/wrong-amount WRONG; no implementation self-grade |
| Review strata coverage | PASS | All parent task/format strata covered |

Patch class counts: {"fallback_general_store_suffix": 27855, "doubled_or_truncated_doubled_token": 14593, "truncated_stem_or_suffix": 7092, "account_label_conflicts_with_printed_section": 10, "boilerplate_institution_not_safely_repaired": 12, "unresolved_qa_not_safely_certified": 11, "unresolved_cross_section_account_attribution": 5, "unresolved_summary_account_attribution": 1, "unresolved_transaction_amount_description_or_account": 3, "unresolved_printed_summary_value": 1}. Residual exclusions: {"truncated_stem_or_suffix": 2109, "unique_examples": 2276, "category_before_appended_generated_alias": 189}. Native unsafe cases were excluded when deterministic attribution or values could not be certified. No arithmetic/amount changes. Full report and new review sample are under F:/projects/finance-models-data/synthetic/v3.3a-full/reports.

## 10. Limitations
The >=12 genuine matcher-link target fails for h00942 (10). No genuine eligible replacement links exist under the inherited contract; none were invented. Independent acceptance is pending: at most 3 WRONG/30 and no arithmetic, hallucination or wrong-amount WRONG.

The unchanged v3.2 source-world realism result (34/34) is reused, not re-run on the filtered release distribution. Cached OCR alignment metrics were aggregated for retained capture sources without OCR execution. Filtering changes format/descriptor distributions and removes most native/OCR examples. Holdout inputs/policies changed after v3.2 sample review; resulting synthetic holdouts are not untouched design holdouts. The 64 zero-row source account slots have no posted activity over their full declared life; their statement examples are excluded, while source worlds remain frozen. No private aggregate profiles or originals were accessed by this final text-only build. Earlier pilot preparation is superseded and excluded from the current export.

## 11. Handoff
Artifact: F:/projects/finance-models-data/synthetic/v3.3-full. Current release directories: tasks/llm, tasks/matcher, export/llm, reports. Review: reports/review_sample.md. Gate table: reports/full_report.md. Machine-readable counts: reports/v33_results.json, population_gates.json, filter_receipt.json, residual_filter.json and matcher_filter.json.

No world regeneration, rendering or OCR was executed for this final deadline build. No hosted inference, training or dataset upload. Code and V33_NOTES.md remain uncommitted on experiment/statement-trial. Only this plan is published through the temporary origin/main worktree with the required attribution. Stop for independent review.

Final v3.3a handoff: F:/projects/finance-models-data/synthetic/v3.3a-full; independent review pending. Code remains uncommitted. Stop after the patch; no world/render/OCR work.
