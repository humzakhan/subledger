# v3.3a implementation

Entry point: v33a_final.py (build, safety filters, inherited population audit, new gates, packaging). Documentation: v33a_document.py. The first draft filter was corrected to recognize full authored names and normal banking vocabulary before finalization. Frozen v3.3 was never modified.

# v3.3a 15-minute evidence patch

Completed 2026-10-28T20:42:26.893637+00:00. Frozen parent: v3.3-full. Processed 77,211; retained 34,277; excluded 42,934.

| Format | Retained examples |
| --- | ---: |
| csv | 34,149 |
| pdf | 106 |
| capture | 13 |
| package | 9 |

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

## Patch behavior

Period values require an explicitly printed range or paired start/end labels. Two transaction dates are not a statement period. Absent periods are null with a reason. Printed statement titles are used consistently as product labels.
Descriptor checks scan every input row, including rows absent from the target. Fallback GENERAL STORE additions, clipped merchant/category words, category-first artifacts and repeated/truncated repeated tokens are excluded. Full authored names (ELM/LAKE/OAK) and banking words (THANK YOU/PAIE/CARTE) are valid words. A trailing Canadian city abbreviation is allowed only after a complete business noun; clipped merchant names/categories are excluded.
Unsafe package/capture institution, section/account attribution, null transaction fields, null summary values or uncertified QA answers are excluded. A QA total is repaired only from a unique literal labelled amount. No monetary values were invented or recomputed.
All retained full chats were retokenized locally. Inputs, worlds, media and OCR were unchanged. Cached OCR alignments were re-aggregated for retained capture sources. No private profiles, originals, hosted inference or training were used.

## Exclusions

Classes overlap across affected rows; the unique excluded count is above.

| Initial exclusion class | Examples |
| --- | ---: |
| fallback_general_store_suffix | 27,855 |
| doubled_or_truncated_doubled_token | 14,593 |
| truncated_stem_or_suffix | 7,092 |
| account_label_conflicts_with_printed_section | 10 |
| boilerplate_institution_not_safely_repaired | 12 |
| unresolved_qa_not_safely_certified | 11 |
| unresolved_cross_section_account_attribution | 5 |
| unresolved_summary_account_attribution | 1 |
| unresolved_transaction_amount_description_or_account | 3 |
| unresolved_printed_summary_value | 1 |

Residual safety exclusions: `{"truncated_stem_or_suffix": 2109, "unique_examples": 2276, "category_before_appended_generated_alias": 189}`.
Matcher descriptor exclusions: `{"doubled_or_truncated_doubled_token": 1187, "unique_pairs": 3817, "truncated_stem_or_suffix": 930, "fallback_general_store_suffix": 1749, "category_before_appended_generated_alias": 14}`.
Label-repair counts: `{"period_fields_repaired": 42162, "product_labels_repaired": 35}`.

## Review and limitations

New review seed 2026102841; 30 examples selected by the same task/format strata, split coverage and hash-min method. Complete inputs/targets are printed. No self-grading. Missing strata: [].
Filtering substantially reduces and changes coverage. Failed inherited household/matcher targets are reported above without relaxing thresholds. The unchanged source-world 34/34 result is reused, not a re-certification of the filtered distribution.
These are deterministic policy checks, not independent acceptance. The prior v3.3 independent review was 17 WRONG/30, with no arithmetic/amount WRONG. Independent v3.3a review is pending. No synthetic holdout is claimed untouched after review-informed policy changes.
Code remains uncommitted on experiment/statement-trial. No renders/OCR or world regeneration ran for this patch.
