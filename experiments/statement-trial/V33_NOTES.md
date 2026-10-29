# v3.3 full text-only implementation

The final user deadline scope supersedes the earlier 50-household pilot. Frozen v3.2-full remains unchanged. Earlier pilot files under batches/pilot-001 are unused preparation and are excluded from current exports.

Implemented deterministic input/state-based relabeling, schema tickmark-extract-3 with typed annual/daily/charged-interest summaries, CSV sign/date/descriptor/direction edits, native-input filtering, frozen-link matcher filtering/replenishment, zero-row-account example exclusion, QA rebinding after text changes and refreshed input hashes. No new media or OCR was needed for the final scope.

The exact final labels and inputs were tokenized locally. Both complete tokenizer/backend/template fingerprints match, allowing one exact encoding result to be recorded for both 4B and 9B. Stale input-only counts were removed.

Entry points (run in order on the local bounded environment):
1. v33_deadline_build.py: full source relabel/filter and initial exact tokenization.
2. v33_deadline_matcher.py: remove interchangeable rows/links; replenish from genuine existing links.
3. v33_deadline_clean.py: incremental text/label fixes and native filtering, preserving prior exclusion counts.
4. v33_deadline_matcher_text.py: normalize remaining matcher text and guard feature-label conflicts/hard share.
5. v33_deadline_freeze.py: final filters, QA binding, lineage hashes and selective exact token recount.
6. v33_deadline_audit.py: population gates.
7. v33_deadline_finish.py: messages-only exports, export guard, cached alignment aggregates, manifests, ungraded sample and report.

The intermediate `complete` wrapper was superseded by the final freeze/audit/finish sequence. Threads were bounded to one; no GPU process was used in this final build. No private profiles were needed. No project-wide tests or training were run. These runtime gates are distinct from independent review.

# v3.3 full text-only candidate

Completed 2026-10-28T20:21:32.437459+00:00. Retained **77,211 / 111,784** LLM examples across 1,000 frozen households; dropped 34,573.

No world generation, rendering or OCR was run for this final deadline build. The separate earlier pilot workspace is superseded and excluded from the release export. All media references resolve into the frozen v3.2 base. No categorizer data was copied into this LLM/matcher candidate.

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

## Exclusions

Class counts overlap when an example has several defects. Initial unique drops: 28463. Residual unique drops: 6110.

| Initial class | Examples |
| --- | ---: |
| unrepairable_descriptor | 25316 |
| unrepaired_csv_descriptor | 1515 |
| unmasked_full_card_number | 9668 |
| us_po_box_on_canadian_statement | 3854 |
| same_day_installment_rows | 605 |
| zero_interest_on_carried_balance | 897 |
| unresolved_summary_discriminator | 207 |
| conflicting_identical_input | 3 |

| Residual class | Examples |
| --- | ---: |
| unrepairable_input_transfer_direction | 720 |
| unique_examples | 6110 |
| zero_transit_in_input | 4455 |
| zero_row_generator_account | 378 |
| residual_unrepairable_descriptor | 600 |
| opaque_fused_descriptor_in_native_input | 462 |
| unrepairable_descriptor | 5 |

Matcher: 12,389 pairs dropped for same-day interchangeable rows; 1,013 genuine links replenished. Minimum genuine links is 10. No links were fabricated to satisfy coverage.

## Scope and limitations

The frozen base contains 6,026 declared accounts, including 64 with no posted rows over their declared life. Statement examples for these inert generator slots are excluded; original worlds remain frozen. See empty_accounts.json.
Input-only token counts inherited from v3.2 were removed because text changed. Full-chat lengths above were measured on the final targets using identical complete local 4B/9B tokenizer/template fingerprints.
The zero-violation gates are bounded deterministic policy checks, not a claim that every possible defect is absent. Independent review of review_sample.md is required. The pre-registered plan targets remain unchanged; a failed gate is a failed gate.
Retained distributions differ from v3.2 because filtering preferentially removes defective native/OCR inputs. The inherited source OCR/realism passes do not establish equivalent distributional coverage for this filtered release.
Code remains uncommitted on experiment/statement-trial. No upload or hosted inference was used.

## Final format coverage

| Format | Retained examples |
| --- | ---: |
| csv | 76,823 |
| pdf | 261 |
| capture | 83 |
| package | 44 |

Filtering removed most native/OCR examples; this candidate is overwhelmingly CSV. Review strata still include every task/format combination. It is not a replacement with equivalent format coverage to v3.2. Input designs and policies changed after review of v3.2 examples; the resulting synthetic holdouts are not untouched design holdouts.
