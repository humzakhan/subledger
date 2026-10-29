# bench-v1

Stub runs are plumbing evidence only and are excluded below. Empty leaderboard means no production results.

| Model | Set | Status | Completed | Errors | Test | Unseen layout | Headline split macro / cat L3 | Row recall | Row precision | Hallucination | Strict JSON | Extracted JSON | Mean seconds/example | USD |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| deepseek-v4.1-flash-openrouter | core300 | INCOMPLETE: unranked | 1/300 | 4 | 0.0 | 0.005050505050505051 | suppressed | 0.0 | 0.0 | None | 0.0033333333333333335 | 0.0033333333333333335 | 5.396 | 0.000229336 (unknown: 5) |
| gpt-6-luna-openrouter | core300 | INCOMPLETE: unranked | 3/300 | 0 | 0.0 | 0.015151515151515152 | suppressed | 0.0 | 0.0 | None | 0.01 | 0.01 | 3.501 | 0.0009237000 (unknown: 0) |
| gpt-oss-20b-openrouter | core300 | INCOMPLETE: unranked | 3/300 | 0 | 0.0 | 0.015151515151515152 | suppressed | 0.0 | 0.0 | None | 0.01 | 0.01 | 5.639 | 0.000289080 (unknown: 0) |
| qwen3.5-4b-instruct | cat-1k (subset) | complete | 1000/1000 | 0 | N/A | N/A | 0.422 | N/A | N/A | N/A | 1.0 | 1.0 | 0.260 | 0 (unknown: 0) |
| qwen3.5-4b-instruct | full | complete | 1000/1000 | 0 | 0.4445199514698395 | 0.5308466451397623 | 0.48768329830480095 | 0.6872521082383468 | 0.681391128409477 | 0.003934542387431263 | 0.948 | 0.993 | 6.856 | 0 (unknown: 0) |

## Recorded tokens per example

Endpoint-reported usage from returned responses, including malformed JSON. Unknown usage is excluded, never replaced with zero. Retry attempts without returned usage are not included. P95 uses nearest rank. Prompt usage includes the full prompt, even when local prefix caching accelerates processing. These are usage measurements, not API price estimates.

| Model | Set | Prompt known/missing | Prompt mean / median / P95 | Completion known/missing | Completion mean / median / P95 | Total known prompt / completion |
| --- | --- | --- | --- | --- | --- | --- |
| deepseek-v4.1-flash-openrouter | core300 | 1/4 | 4864.00 / 4864.00 / 4864.00 | 1/4 | 40.00 / 40.00 / 40.00 | 4864 / 40 |
| gpt-6-luna-openrouter | core300 | 3/0 | 4811.00 / 4738.00 / 5045.00 | 3/0 | 29.00 / 33.00 / 38.00 | 14433 / 87 |
| gpt-oss-20b-openrouter | core300 | 3/0 | 4875.00 / 4802.00 / 5109.00 | 3/0 | 95.67 / 54.00 / 210.00 | 14625 / 287 |
| qwen3.5-4b-instruct | cat-1k (subset) | 1000/0 | 11000.96 / 11000.00 / 11011.00 | 1000/0 | 19.51 / 20.00 / 24.00 | 11000956 / 19508 |
| qwen3.5-4b-instruct | full | 1000/0 | 5630.91 / 5616.00 / 6111.00 | 1000/0 | 858.89 / 496.00 / 2829.00 | 5630913 / 858894 |

## OpenRouter campaign spend

Actual returned usage costs; unresolved attempts retain their full reservation. The shared admission cap is $9 including pending/unknown exposure.

| Model | Actual USD | Unresolved attempts | Reserved USD for unresolved attempts |
| --- | --- | --- | --- |
| deepseek-v4.1-flash-openrouter | 0.000229336 | 13 | 0.054533388 |
| gpt-6-luna-openrouter | 0.0014556000 | 1 | 0.0032405625 |
| gpt-oss-20b-openrouter | 0.000462960 | 1 | 0.00109917 |
| TOTAL | 0.0021478960 | | |

## deepseek-v4.1-flash-openrouter-core300

| Slice | Metric | Value | 95% CI | N |
| --- | --- | --- | --- | --- |
| all | json_valid | 0.0033 | [0.0, 0.012861736334405145] | 300 |
| all | field_exact | 0.0033 | [0.0, 0.012861736334405145] | 300 |
| all | abstention_correct | 0.0000 | [0.0, 0.0] | 149 |
| all | row_recall | 0.0000 | [0.0, 0.0] | 101 |
| all | row_precision | 0.0000 | [0.0, 0.0] | 101 |
| all | answer_reason_exact | 0.0000 | [0.0, 0.0] | 148 |
| all | balance_roll_pass | 0.0000 | [0.0, 0.0] | 39 |
| all | hallucination_rate | N/A | None | 0 |
| all | strict_json_valid | 0.0033 | [0.0, 0.012861736334405145] | 300 |
| all | extracted_json_valid | 0.0033 | [0.0, 0.012861736334405145] | 300 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| format=pdf | json_valid | 0.0083 | [0.0, 0.02564102564102564] | 120 |
| format=pdf | field_exact | 0.0083 | [0.0, 0.02564102564102564] | 120 |
| format=pdf | abstention_correct | 0.0000 | [0.0, 0.0] | 58 |
| format=pdf | row_recall | 0.0000 | [0.0, 0.0] | 42 |
| format=pdf | row_precision | 0.0000 | [0.0, 0.0] | 42 |
| format=pdf | balance_roll_pass | 0.0000 | [0.0, 0.0] | 21 |
| format=pdf | answer_reason_exact | 0.0000 | [0.0, 0.0] | 58 |
| format=pdf | hallucination_rate | N/A | None | 0 |
| format=pdf | strict_json_valid | 0.0083 | [0.0, 0.02564102564102564] | 120 |
| format=pdf | extracted_json_valid | 0.0083 | [0.0, 0.02564102564102564] | 120 |
| task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 50 |
| task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 50 |
| task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 48 |
| task=summary_only | hallucination_rate | N/A | None | 0 |
| task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 50 |
| task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 50 |
| language=FR | json_valid | 0.0000 | [0.0, 0.0] | 127 |
| language=FR | field_exact | 0.0000 | [0.0, 0.0] | 127 |
| language=FR | abstention_correct | 0.0000 | [0.0, 0.0] | 64 |
| language=FR | row_recall | 0.0000 | [0.0, 0.0] | 42 |
| language=FR | row_precision | 0.0000 | [0.0, 0.0] | 42 |
| language=FR | answer_reason_exact | 0.0000 | [0.0, 0.0] | 64 |
| language=FR | balance_roll_pass | 0.0000 | [0.0, 0.0] | 14 |
| language=FR | hallucination_rate | N/A | None | 0 |
| language=FR | strict_json_valid | 0.0000 | [0.0, 0.0] | 127 |
| language=FR | extracted_json_valid | 0.0000 | [0.0, 0.0] | 127 |
| layout=3 | json_valid | 0.0000 | [0.0, 0.0] | 12 |
| layout=3 | field_exact | 0.0000 | [0.0, 0.0] | 12 |
| layout=3 | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| layout=3 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=3 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=3 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 6 |
| layout=3 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=3 | hallucination_rate | N/A | None | 0 |
| layout=3 | strict_json_valid | 0.0000 | [0.0, 0.0] | 12 |
| layout=3 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 12 |
| split=test | json_valid | 0.0000 | [0.0, 0.0] | 102 |
| split=test | field_exact | 0.0000 | [0.0, 0.0] | 102 |
| split=test | abstention_correct | 0.0000 | [0.0, 0.0] | 50 |
| split=test | row_recall | 0.0000 | [0.0, 0.0] | 36 |
| split=test | row_precision | 0.0000 | [0.0, 0.0] | 36 |
| split=test | answer_reason_exact | 0.0000 | [0.0, 0.0] | 49 |
| split=test | balance_roll_pass | 0.0000 | [0.0, 0.0] | 16 |
| split=test | hallucination_rate | N/A | None | 0 |
| split=test | strict_json_valid | 0.0000 | [0.0, 0.0] | 102 |
| split=test | extracted_json_valid | 0.0000 | [0.0, 0.0] | 102 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 50 |
| task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 50 |
| task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | hallucination_rate | N/A | None | 0 |
| task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 51 |
| layout=9 | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=9 | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| layout=9 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=9 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=9 | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| layout=9 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=9 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=9 | hallucination_rate | N/A | None | 0 |
| layout=9 | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=9 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| format=csv | json_valid | 0.0000 | [0.0, 0.0] | 103 |
| format=csv | field_exact | 0.0000 | [0.0, 0.0] | 103 |
| format=csv | answer_reason_exact | 0.0000 | [0.0, 0.0] | 49 |
| format=csv | abstention_correct | 0.0000 | [0.0, 0.0] | 54 |
| format=csv | row_recall | 0.0000 | [0.0, 0.0] | 36 |
| format=csv | row_precision | 0.0000 | [0.0, 0.0] | 36 |
| format=csv | balance_roll_pass | 0.0000 | [0.0, 0.0] | 18 |
| format=csv | hallucination_rate | N/A | None | 0 |
| format=csv | strict_json_valid | 0.0000 | [0.0, 0.0] | 103 |
| format=csv | extracted_json_valid | 0.0000 | [0.0, 0.0] | 103 |
| task=qa | json_valid | 0.0103 | [0.0, 0.03125] | 97 |
| task=qa | field_exact | 0.0103 | [0.0, 0.03125] | 97 |
| task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 97 |
| task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| task=qa | hallucination_rate | N/A | None | 0 |
| task=qa | strict_json_valid | 0.0103 | [0.0, 0.03125] | 97 |
| task=qa | extracted_json_valid | 0.0103 | [0.0, 0.03125] | 97 |
| language=EN | json_valid | 0.0058 | [0.0, 0.017857142857142856] | 173 |
| language=EN | field_exact | 0.0058 | [0.0, 0.017857142857142856] | 173 |
| language=EN | answer_reason_exact | 0.0000 | [0.0, 0.0] | 84 |
| language=EN | row_recall | 0.0000 | [0.0, 0.0] | 59 |
| language=EN | row_precision | 0.0000 | [0.0, 0.0] | 59 |
| language=EN | abstention_correct | 0.0000 | [0.0, 0.0] | 85 |
| language=EN | balance_roll_pass | 0.0000 | [0.0, 0.0] | 25 |
| language=EN | hallucination_rate | N/A | None | 0 |
| language=EN | strict_json_valid | 0.0058 | [0.0, 0.017857142857142856] | 173 |
| language=EN | extracted_json_valid | 0.0058 | [0.0, 0.017857142857142856] | 173 |
| layout=5 | json_valid | 0.0000 | [0.0, 0.0] | 12 |
| layout=5 | field_exact | 0.0000 | [0.0, 0.0] | 12 |
| layout=5 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 6 |
| layout=5 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=5 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=5 | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| layout=5 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=5 | hallucination_rate | N/A | None | 0 |
| layout=5 | strict_json_valid | 0.0000 | [0.0, 0.0] | 12 |
| layout=5 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 12 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| format=capture | json_valid | 0.0000 | [0.0, 0.0] | 77 |
| format=capture | field_exact | 0.0000 | [0.0, 0.0] | 77 |
| format=capture | row_recall | 0.0000 | [0.0, 0.0] | 23 |
| format=capture | row_precision | 0.0000 | [0.0, 0.0] | 23 |
| format=capture | abstention_correct | 0.0000 | [0.0, 0.0] | 37 |
| format=capture | answer_reason_exact | 0.0000 | [0.0, 0.0] | 41 |
| format=capture | hallucination_rate | N/A | None | 0 |
| format=capture | strict_json_valid | 0.0000 | [0.0, 0.0] | 77 |
| format=capture | extracted_json_valid | 0.0000 | [0.0, 0.0] | 77 |
| task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 49 |
| task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 39 |
| task=full_extraction | hallucination_rate | N/A | None | 0 |
| task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 51 |
| layout=8 | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=8 | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| layout=8 | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| layout=8 | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| layout=8 | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| layout=8 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| layout=8 | hallucination_rate | N/A | None | 0 |
| layout=8 | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=8 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=10 | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=10 | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| layout=10 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=10 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=10 | abstention_correct | 0.0000 | [0.0, 0.0] | 4 |
| layout=10 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=10 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=10 | hallucination_rate | N/A | None | 0 |
| layout=10 | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=10 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=7 | json_valid | 0.0000 | [0.0, 0.0] | 10 |
| layout=7 | field_exact | 0.0000 | [0.0, 0.0] | 10 |
| layout=7 | abstention_correct | 0.0000 | [0.0, 0.0] | 5 |
| layout=7 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=7 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=7 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=7 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=7 | hallucination_rate | N/A | None | 0 |
| layout=7 | strict_json_valid | 0.0000 | [0.0, 0.0] | 10 |
| layout=7 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 10 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=2 | json_valid | 0.0000 | [0.0, 0.0] | 10 |
| layout=2 | field_exact | 0.0000 | [0.0, 0.0] | 10 |
| layout=2 | abstention_correct | 0.0000 | [0.0, 0.0] | 4 |
| layout=2 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=2 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=2 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=2 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| layout=2 | hallucination_rate | N/A | None | 0 |
| layout=2 | strict_json_valid | 0.0000 | [0.0, 0.0] | 10 |
| layout=2 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 10 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=4 | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=4 | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| layout=4 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=4 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=4 | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| layout=4 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| layout=4 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=4 | hallucination_rate | N/A | None | 0 |
| layout=4 | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=4 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=11 | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=11 | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| layout=11 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=11 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=11 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=11 | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| layout=11 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=11 | hallucination_rate | N/A | None | 0 |
| layout=11 | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=11 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 51 |
| task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 51 |
| task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 51 |
| task=reconciliation | hallucination_rate | N/A | None | 0 |
| task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 51 |
| task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 51 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=6 | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=6 | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| layout=6 | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| layout=6 | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| layout=6 | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| layout=6 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| layout=6 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| layout=6 | hallucination_rate | N/A | None | 0 |
| layout=6 | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=6 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| layout=0 | json_valid | 0.0000 | [0.0, 0.0] | 97 |
| layout=0 | field_exact | 0.0000 | [0.0, 0.0] | 97 |
| layout=0 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 49 |
| layout=0 | row_recall | 0.0000 | [0.0, 0.0] | 32 |
| layout=0 | row_precision | 0.0000 | [0.0, 0.0] | 32 |
| layout=0 | abstention_correct | 0.0000 | [0.0, 0.0] | 48 |
| layout=0 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 9 |
| layout=0 | hallucination_rate | N/A | None | 0 |
| layout=0 | strict_json_valid | 0.0000 | [0.0, 0.0] | 97 |
| layout=0 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 97 |
| split=test_unseen_layout | json_valid | 0.0051 | [0.0, 0.015306122448979591] | 198 |
| split=test_unseen_layout | field_exact | 0.0051 | [0.0, 0.015306122448979591] | 198 |
| split=test_unseen_layout | answer_reason_exact | 0.0000 | [0.0, 0.0] | 99 |
| split=test_unseen_layout | row_recall | 0.0000 | [0.0, 0.0] | 65 |
| split=test_unseen_layout | row_precision | 0.0000 | [0.0, 0.0] | 65 |
| split=test_unseen_layout | abstention_correct | 0.0000 | [0.0, 0.0] | 99 |
| split=test_unseen_layout | balance_roll_pass | 0.0000 | [0.0, 0.0] | 23 |
| split=test_unseen_layout | hallucination_rate | N/A | None | 0 |
| split=test_unseen_layout | strict_json_valid | 0.0051 | [0.0, 0.015306122448979591] | 198 |
| split=test_unseen_layout | extracted_json_valid | 0.0051 | [0.0, 0.015306122448979591] | 198 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=1 | json_valid | 0.0099 | [0.0, 0.03] | 101 |
| layout=1 | field_exact | 0.0099 | [0.0, 0.03] | 101 |
| layout=1 | row_recall | 0.0000 | [0.0, 0.0] | 33 |
| layout=1 | row_precision | 0.0000 | [0.0, 0.0] | 33 |
| layout=1 | abstention_correct | 0.0000 | [0.0, 0.0] | 51 |
| layout=1 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 14 |
| layout=1 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 50 |
| layout=1 | hallucination_rate | N/A | None | 0 |
| layout=1 | strict_json_valid | 0.0099 | [0.0, 0.03] | 101 |
| layout=1 | extracted_json_valid | 0.0099 | [0.0, 0.03] | 101 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.0769 | [0.0, 0.3076923076923077] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.0769 | [0.0, 0.3076923076923077] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 0.0769 | [0.0, 0.3076923076923077] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0769 | [0.0, 0.3076923076923077] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |

## gpt-6-luna-openrouter-core300

| Slice | Metric | Value | 95% CI | N |
| --- | --- | --- | --- | --- |
| all | json_valid | 0.0100 | [0.0, 0.022508038585209004] | 300 |
| all | field_exact | 0.0100 | [0.0, 0.022508038585209004] | 300 |
| all | abstention_correct | 0.0000 | [0.0, 0.0] | 149 |
| all | row_recall | 0.0000 | [0.0, 0.0] | 101 |
| all | row_precision | 0.0000 | [0.0, 0.0] | 101 |
| all | answer_reason_exact | 0.0068 | [0.0, 0.020689655172413793] | 148 |
| all | balance_roll_pass | 0.0000 | [0.0, 0.0] | 39 |
| all | hallucination_rate | N/A | None | 0 |
| all | strict_json_valid | 0.0100 | [0.0, 0.022508038585209004] | 300 |
| all | extracted_json_valid | 0.0100 | [0.0, 0.022508038585209004] | 300 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| format=pdf | json_valid | 0.0167 | [0.0, 0.04065040650406504] | 120 |
| format=pdf | field_exact | 0.0167 | [0.0, 0.04065040650406504] | 120 |
| format=pdf | abstention_correct | 0.0000 | [0.0, 0.0] | 58 |
| format=pdf | row_recall | 0.0000 | [0.0, 0.0] | 42 |
| format=pdf | row_precision | 0.0000 | [0.0, 0.0] | 42 |
| format=pdf | balance_roll_pass | 0.0000 | [0.0, 0.0] | 21 |
| format=pdf | answer_reason_exact | 0.0000 | [0.0, 0.0] | 58 |
| format=pdf | hallucination_rate | N/A | None | 0 |
| format=pdf | strict_json_valid | 0.0167 | [0.0, 0.04065040650406504] | 120 |
| format=pdf | extracted_json_valid | 0.0167 | [0.0, 0.04065040650406504] | 120 |
| task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 50 |
| task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 50 |
| task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 48 |
| task=summary_only | hallucination_rate | N/A | None | 0 |
| task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 50 |
| task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 50 |
| language=FR | json_valid | 0.0079 | [0.0, 0.024390243902439025] | 127 |
| language=FR | field_exact | 0.0079 | [0.0, 0.024390243902439025] | 127 |
| language=FR | abstention_correct | 0.0000 | [0.0, 0.0] | 64 |
| language=FR | row_recall | 0.0000 | [0.0, 0.0] | 42 |
| language=FR | row_precision | 0.0000 | [0.0, 0.0] | 42 |
| language=FR | answer_reason_exact | 0.0000 | [0.0, 0.0] | 64 |
| language=FR | balance_roll_pass | 0.0000 | [0.0, 0.0] | 14 |
| language=FR | hallucination_rate | N/A | None | 0 |
| language=FR | strict_json_valid | 0.0079 | [0.0, 0.024390243902439025] | 127 |
| language=FR | extracted_json_valid | 0.0079 | [0.0, 0.024390243902439025] | 127 |
| layout=3 | json_valid | 0.0000 | [0.0, 0.0] | 12 |
| layout=3 | field_exact | 0.0000 | [0.0, 0.0] | 12 |
| layout=3 | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| layout=3 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=3 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=3 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 6 |
| layout=3 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=3 | hallucination_rate | N/A | None | 0 |
| layout=3 | strict_json_valid | 0.0000 | [0.0, 0.0] | 12 |
| layout=3 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 12 |
| split=test | json_valid | 0.0000 | [0.0, 0.0] | 102 |
| split=test | field_exact | 0.0000 | [0.0, 0.0] | 102 |
| split=test | abstention_correct | 0.0000 | [0.0, 0.0] | 50 |
| split=test | row_recall | 0.0000 | [0.0, 0.0] | 36 |
| split=test | row_precision | 0.0000 | [0.0, 0.0] | 36 |
| split=test | answer_reason_exact | 0.0000 | [0.0, 0.0] | 49 |
| split=test | balance_roll_pass | 0.0000 | [0.0, 0.0] | 16 |
| split=test | hallucination_rate | N/A | None | 0 |
| split=test | strict_json_valid | 0.0000 | [0.0, 0.0] | 102 |
| split=test | extracted_json_valid | 0.0000 | [0.0, 0.0] | 102 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 50 |
| task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 50 |
| task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | hallucination_rate | N/A | None | 0 |
| task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 51 |
| layout=9 | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=9 | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| layout=9 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=9 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=9 | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| layout=9 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=9 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=9 | hallucination_rate | N/A | None | 0 |
| layout=9 | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=9 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| format=csv | json_valid | 0.0000 | [0.0, 0.0] | 103 |
| format=csv | field_exact | 0.0000 | [0.0, 0.0] | 103 |
| format=csv | answer_reason_exact | 0.0000 | [0.0, 0.0] | 49 |
| format=csv | abstention_correct | 0.0000 | [0.0, 0.0] | 54 |
| format=csv | row_recall | 0.0000 | [0.0, 0.0] | 36 |
| format=csv | row_precision | 0.0000 | [0.0, 0.0] | 36 |
| format=csv | balance_roll_pass | 0.0000 | [0.0, 0.0] | 18 |
| format=csv | hallucination_rate | N/A | None | 0 |
| format=csv | strict_json_valid | 0.0000 | [0.0, 0.0] | 103 |
| format=csv | extracted_json_valid | 0.0000 | [0.0, 0.0] | 103 |
| task=qa | json_valid | 0.0206 | [0.0, 0.052083333333333336] | 97 |
| task=qa | field_exact | 0.0206 | [0.0, 0.052083333333333336] | 97 |
| task=qa | answer_reason_exact | 0.0103 | [0.0, 0.03125] | 97 |
| task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| task=qa | hallucination_rate | N/A | None | 0 |
| task=qa | strict_json_valid | 0.0206 | [0.0, 0.052083333333333336] | 97 |
| task=qa | extracted_json_valid | 0.0206 | [0.0, 0.052083333333333336] | 97 |
| language=EN | json_valid | 0.0116 | [0.0, 0.029239766081871343] | 173 |
| language=EN | field_exact | 0.0116 | [0.0, 0.029239766081871343] | 173 |
| language=EN | answer_reason_exact | 0.0119 | [0.0, 0.03614457831325301] | 84 |
| language=EN | row_recall | 0.0000 | [0.0, 0.0] | 59 |
| language=EN | row_precision | 0.0000 | [0.0, 0.0] | 59 |
| language=EN | abstention_correct | 0.0000 | [0.0, 0.0] | 85 |
| language=EN | balance_roll_pass | 0.0000 | [0.0, 0.0] | 25 |
| language=EN | hallucination_rate | N/A | None | 0 |
| language=EN | strict_json_valid | 0.0116 | [0.0, 0.029239766081871343] | 173 |
| language=EN | extracted_json_valid | 0.0116 | [0.0, 0.029239766081871343] | 173 |
| layout=5 | json_valid | 0.0000 | [0.0, 0.0] | 12 |
| layout=5 | field_exact | 0.0000 | [0.0, 0.0] | 12 |
| layout=5 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 6 |
| layout=5 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=5 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=5 | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| layout=5 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=5 | hallucination_rate | N/A | None | 0 |
| layout=5 | strict_json_valid | 0.0000 | [0.0, 0.0] | 12 |
| layout=5 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 12 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| format=capture | json_valid | 0.0130 | [0.0, 0.04054054054054054] | 77 |
| format=capture | field_exact | 0.0130 | [0.0, 0.04054054054054054] | 77 |
| format=capture | row_recall | 0.0000 | [0.0, 0.0] | 23 |
| format=capture | row_precision | 0.0000 | [0.0, 0.0] | 23 |
| format=capture | abstention_correct | 0.0000 | [0.0, 0.0] | 37 |
| format=capture | answer_reason_exact | 0.0244 | [0.0, 0.07317073170731707] | 41 |
| format=capture | hallucination_rate | N/A | None | 0 |
| format=capture | strict_json_valid | 0.0130 | [0.0, 0.04054054054054054] | 77 |
| format=capture | extracted_json_valid | 0.0130 | [0.0, 0.04054054054054054] | 77 |
| task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 49 |
| task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 39 |
| task=full_extraction | hallucination_rate | N/A | None | 0 |
| task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 51 |
| layout=8 | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=8 | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| layout=8 | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| layout=8 | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| layout=8 | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| layout=8 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| layout=8 | hallucination_rate | N/A | None | 0 |
| layout=8 | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=8 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=10 | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=10 | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| layout=10 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=10 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=10 | abstention_correct | 0.0000 | [0.0, 0.0] | 4 |
| layout=10 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=10 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=10 | hallucination_rate | N/A | None | 0 |
| layout=10 | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=10 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=7 | json_valid | 0.0000 | [0.0, 0.0] | 10 |
| layout=7 | field_exact | 0.0000 | [0.0, 0.0] | 10 |
| layout=7 | abstention_correct | 0.0000 | [0.0, 0.0] | 5 |
| layout=7 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=7 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=7 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=7 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=7 | hallucination_rate | N/A | None | 0 |
| layout=7 | strict_json_valid | 0.0000 | [0.0, 0.0] | 10 |
| layout=7 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 10 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=2 | json_valid | 0.0000 | [0.0, 0.0] | 10 |
| layout=2 | field_exact | 0.0000 | [0.0, 0.0] | 10 |
| layout=2 | abstention_correct | 0.0000 | [0.0, 0.0] | 4 |
| layout=2 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=2 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=2 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=2 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| layout=2 | hallucination_rate | N/A | None | 0 |
| layout=2 | strict_json_valid | 0.0000 | [0.0, 0.0] | 10 |
| layout=2 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 10 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=4 | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=4 | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| layout=4 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=4 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=4 | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| layout=4 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| layout=4 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=4 | hallucination_rate | N/A | None | 0 |
| layout=4 | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=4 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=11 | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=11 | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| layout=11 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=11 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=11 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=11 | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| layout=11 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=11 | hallucination_rate | N/A | None | 0 |
| layout=11 | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=11 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| task=reconciliation | json_valid | 0.0196 | [0.0, 0.058823529411764705] | 51 |
| task=reconciliation | field_exact | 0.0196 | [0.0, 0.058823529411764705] | 51 |
| task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 51 |
| task=reconciliation | hallucination_rate | N/A | None | 0 |
| task=reconciliation | strict_json_valid | 0.0196 | [0.0, 0.058823529411764705] | 51 |
| task=reconciliation | extracted_json_valid | 0.0196 | [0.0, 0.058823529411764705] | 51 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=6 | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=6 | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| layout=6 | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| layout=6 | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| layout=6 | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| layout=6 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| layout=6 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| layout=6 | hallucination_rate | N/A | None | 0 |
| layout=6 | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=6 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| layout=0 | json_valid | 0.0103 | [0.0, 0.030927835051546393] | 97 |
| layout=0 | field_exact | 0.0103 | [0.0, 0.030927835051546393] | 97 |
| layout=0 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 49 |
| layout=0 | row_recall | 0.0000 | [0.0, 0.0] | 32 |
| layout=0 | row_precision | 0.0000 | [0.0, 0.0] | 32 |
| layout=0 | abstention_correct | 0.0000 | [0.0, 0.0] | 48 |
| layout=0 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 9 |
| layout=0 | hallucination_rate | N/A | None | 0 |
| layout=0 | strict_json_valid | 0.0103 | [0.0, 0.030927835051546393] | 97 |
| layout=0 | extracted_json_valid | 0.0103 | [0.0, 0.030927835051546393] | 97 |
| split=test_unseen_layout | json_valid | 0.0152 | [0.0, 0.03571428571428571] | 198 |
| split=test_unseen_layout | field_exact | 0.0152 | [0.0, 0.03571428571428571] | 198 |
| split=test_unseen_layout | answer_reason_exact | 0.0101 | [0.0, 0.03125] | 99 |
| split=test_unseen_layout | row_recall | 0.0000 | [0.0, 0.0] | 65 |
| split=test_unseen_layout | row_precision | 0.0000 | [0.0, 0.0] | 65 |
| split=test_unseen_layout | abstention_correct | 0.0000 | [0.0, 0.0] | 99 |
| split=test_unseen_layout | balance_roll_pass | 0.0000 | [0.0, 0.0] | 23 |
| split=test_unseen_layout | hallucination_rate | N/A | None | 0 |
| split=test_unseen_layout | strict_json_valid | 0.0152 | [0.0, 0.03571428571428571] | 198 |
| split=test_unseen_layout | extracted_json_valid | 0.0152 | [0.0, 0.03571428571428571] | 198 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=1 | json_valid | 0.0198 | [0.0, 0.05102040816326531] | 101 |
| layout=1 | field_exact | 0.0198 | [0.0, 0.05102040816326531] | 101 |
| layout=1 | row_recall | 0.0000 | [0.0, 0.0] | 33 |
| layout=1 | row_precision | 0.0000 | [0.0, 0.0] | 33 |
| layout=1 | abstention_correct | 0.0000 | [0.0, 0.0] | 51 |
| layout=1 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 14 |
| layout=1 | answer_reason_exact | 0.0200 | [0.0, 0.061224489795918366] | 50 |
| layout=1 | hallucination_rate | N/A | None | 0 |
| layout=1 | strict_json_valid | 0.0198 | [0.0, 0.05102040816326531] | 101 |
| layout=1 | extracted_json_valid | 0.0198 | [0.0, 0.05102040816326531] | 101 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.0769 | [0.0, 0.3076923076923077] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.0769 | [0.0, 0.3076923076923077] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 0.0769 | [0.0, 0.3076923076923077] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0769 | [0.0, 0.3076923076923077] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.1429 | [0.0, 0.42857142857142855] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.1429 | [0.0, 0.42857142857142855] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.1429 | [0.0, 0.42857142857142855] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 0.1429 | [0.0, 0.42857142857142855] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 0.1429 | [0.0, 0.42857142857142855] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.1667 | [0.0, 0.5] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.1667 | [0.0, 0.5] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.1667 | [0.0, 0.5] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.1667 | [0.0, 0.5] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |

## gpt-oss-20b-openrouter-core300

| Slice | Metric | Value | 95% CI | N |
| --- | --- | --- | --- | --- |
| all | json_valid | 0.0100 | [0.0, 0.022508038585209004] | 300 |
| all | field_exact | 0.0100 | [0.0, 0.022508038585209004] | 300 |
| all | abstention_correct | 0.0000 | [0.0, 0.0] | 149 |
| all | row_recall | 0.0000 | [0.0, 0.0] | 101 |
| all | row_precision | 0.0000 | [0.0, 0.0] | 101 |
| all | answer_reason_exact | 0.0068 | [0.0, 0.020689655172413793] | 148 |
| all | balance_roll_pass | 0.0000 | [0.0, 0.0] | 39 |
| all | hallucination_rate | N/A | None | 0 |
| all | strict_json_valid | 0.0100 | [0.0, 0.022508038585209004] | 300 |
| all | extracted_json_valid | 0.0100 | [0.0, 0.022508038585209004] | 300 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| format=pdf | json_valid | 0.0167 | [0.0, 0.04065040650406504] | 120 |
| format=pdf | field_exact | 0.0167 | [0.0, 0.04065040650406504] | 120 |
| format=pdf | abstention_correct | 0.0000 | [0.0, 0.0] | 58 |
| format=pdf | row_recall | 0.0000 | [0.0, 0.0] | 42 |
| format=pdf | row_precision | 0.0000 | [0.0, 0.0] | 42 |
| format=pdf | balance_roll_pass | 0.0000 | [0.0, 0.0] | 21 |
| format=pdf | answer_reason_exact | 0.0000 | [0.0, 0.0] | 58 |
| format=pdf | hallucination_rate | N/A | None | 0 |
| format=pdf | strict_json_valid | 0.0167 | [0.0, 0.04065040650406504] | 120 |
| format=pdf | extracted_json_valid | 0.0167 | [0.0, 0.04065040650406504] | 120 |
| task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 50 |
| task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 50 |
| task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 48 |
| task=summary_only | hallucination_rate | N/A | None | 0 |
| task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 50 |
| task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 50 |
| language=FR | json_valid | 0.0079 | [0.0, 0.024390243902439025] | 127 |
| language=FR | field_exact | 0.0079 | [0.0, 0.024390243902439025] | 127 |
| language=FR | abstention_correct | 0.0000 | [0.0, 0.0] | 64 |
| language=FR | row_recall | 0.0000 | [0.0, 0.0] | 42 |
| language=FR | row_precision | 0.0000 | [0.0, 0.0] | 42 |
| language=FR | answer_reason_exact | 0.0000 | [0.0, 0.0] | 64 |
| language=FR | balance_roll_pass | 0.0000 | [0.0, 0.0] | 14 |
| language=FR | hallucination_rate | N/A | None | 0 |
| language=FR | strict_json_valid | 0.0079 | [0.0, 0.024390243902439025] | 127 |
| language=FR | extracted_json_valid | 0.0079 | [0.0, 0.024390243902439025] | 127 |
| layout=3 | json_valid | 0.0000 | [0.0, 0.0] | 12 |
| layout=3 | field_exact | 0.0000 | [0.0, 0.0] | 12 |
| layout=3 | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| layout=3 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=3 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=3 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 6 |
| layout=3 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=3 | hallucination_rate | N/A | None | 0 |
| layout=3 | strict_json_valid | 0.0000 | [0.0, 0.0] | 12 |
| layout=3 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 12 |
| split=test | json_valid | 0.0000 | [0.0, 0.0] | 102 |
| split=test | field_exact | 0.0000 | [0.0, 0.0] | 102 |
| split=test | abstention_correct | 0.0000 | [0.0, 0.0] | 50 |
| split=test | row_recall | 0.0000 | [0.0, 0.0] | 36 |
| split=test | row_precision | 0.0000 | [0.0, 0.0] | 36 |
| split=test | answer_reason_exact | 0.0000 | [0.0, 0.0] | 49 |
| split=test | balance_roll_pass | 0.0000 | [0.0, 0.0] | 16 |
| split=test | hallucination_rate | N/A | None | 0 |
| split=test | strict_json_valid | 0.0000 | [0.0, 0.0] | 102 |
| split=test | extracted_json_valid | 0.0000 | [0.0, 0.0] | 102 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 50 |
| task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 50 |
| task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | hallucination_rate | N/A | None | 0 |
| task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 51 |
| layout=9 | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=9 | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| layout=9 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=9 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=9 | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| layout=9 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=9 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=9 | hallucination_rate | N/A | None | 0 |
| layout=9 | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=9 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| format=csv | json_valid | 0.0000 | [0.0, 0.0] | 103 |
| format=csv | field_exact | 0.0000 | [0.0, 0.0] | 103 |
| format=csv | answer_reason_exact | 0.0000 | [0.0, 0.0] | 49 |
| format=csv | abstention_correct | 0.0000 | [0.0, 0.0] | 54 |
| format=csv | row_recall | 0.0000 | [0.0, 0.0] | 36 |
| format=csv | row_precision | 0.0000 | [0.0, 0.0] | 36 |
| format=csv | balance_roll_pass | 0.0000 | [0.0, 0.0] | 18 |
| format=csv | hallucination_rate | N/A | None | 0 |
| format=csv | strict_json_valid | 0.0000 | [0.0, 0.0] | 103 |
| format=csv | extracted_json_valid | 0.0000 | [0.0, 0.0] | 103 |
| task=qa | json_valid | 0.0206 | [0.0, 0.052083333333333336] | 97 |
| task=qa | field_exact | 0.0206 | [0.0, 0.052083333333333336] | 97 |
| task=qa | answer_reason_exact | 0.0103 | [0.0, 0.03125] | 97 |
| task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| task=qa | hallucination_rate | N/A | None | 0 |
| task=qa | strict_json_valid | 0.0206 | [0.0, 0.052083333333333336] | 97 |
| task=qa | extracted_json_valid | 0.0206 | [0.0, 0.052083333333333336] | 97 |
| language=EN | json_valid | 0.0116 | [0.0, 0.029239766081871343] | 173 |
| language=EN | field_exact | 0.0116 | [0.0, 0.029239766081871343] | 173 |
| language=EN | answer_reason_exact | 0.0119 | [0.0, 0.03614457831325301] | 84 |
| language=EN | row_recall | 0.0000 | [0.0, 0.0] | 59 |
| language=EN | row_precision | 0.0000 | [0.0, 0.0] | 59 |
| language=EN | abstention_correct | 0.0000 | [0.0, 0.0] | 85 |
| language=EN | balance_roll_pass | 0.0000 | [0.0, 0.0] | 25 |
| language=EN | hallucination_rate | N/A | None | 0 |
| language=EN | strict_json_valid | 0.0116 | [0.0, 0.029239766081871343] | 173 |
| language=EN | extracted_json_valid | 0.0116 | [0.0, 0.029239766081871343] | 173 |
| layout=5 | json_valid | 0.0000 | [0.0, 0.0] | 12 |
| layout=5 | field_exact | 0.0000 | [0.0, 0.0] | 12 |
| layout=5 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 6 |
| layout=5 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=5 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=5 | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| layout=5 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=5 | hallucination_rate | N/A | None | 0 |
| layout=5 | strict_json_valid | 0.0000 | [0.0, 0.0] | 12 |
| layout=5 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 12 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| format=capture | json_valid | 0.0130 | [0.0, 0.04054054054054054] | 77 |
| format=capture | field_exact | 0.0130 | [0.0, 0.04054054054054054] | 77 |
| format=capture | row_recall | 0.0000 | [0.0, 0.0] | 23 |
| format=capture | row_precision | 0.0000 | [0.0, 0.0] | 23 |
| format=capture | abstention_correct | 0.0000 | [0.0, 0.0] | 37 |
| format=capture | answer_reason_exact | 0.0244 | [0.0, 0.07317073170731707] | 41 |
| format=capture | hallucination_rate | N/A | None | 0 |
| format=capture | strict_json_valid | 0.0130 | [0.0, 0.04054054054054054] | 77 |
| format=capture | extracted_json_valid | 0.0130 | [0.0, 0.04054054054054054] | 77 |
| task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 49 |
| task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 39 |
| task=full_extraction | hallucination_rate | N/A | None | 0 |
| task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 51 |
| layout=8 | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=8 | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| layout=8 | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| layout=8 | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| layout=8 | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| layout=8 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| layout=8 | hallucination_rate | N/A | None | 0 |
| layout=8 | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=8 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=10 | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=10 | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| layout=10 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=10 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=10 | abstention_correct | 0.0000 | [0.0, 0.0] | 4 |
| layout=10 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=10 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=10 | hallucination_rate | N/A | None | 0 |
| layout=10 | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=10 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=7 | json_valid | 0.0000 | [0.0, 0.0] | 10 |
| layout=7 | field_exact | 0.0000 | [0.0, 0.0] | 10 |
| layout=7 | abstention_correct | 0.0000 | [0.0, 0.0] | 5 |
| layout=7 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=7 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=7 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=7 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=7 | hallucination_rate | N/A | None | 0 |
| layout=7 | strict_json_valid | 0.0000 | [0.0, 0.0] | 10 |
| layout=7 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 10 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=2 | json_valid | 0.0000 | [0.0, 0.0] | 10 |
| layout=2 | field_exact | 0.0000 | [0.0, 0.0] | 10 |
| layout=2 | abstention_correct | 0.0000 | [0.0, 0.0] | 4 |
| layout=2 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=2 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=2 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=2 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| layout=2 | hallucination_rate | N/A | None | 0 |
| layout=2 | strict_json_valid | 0.0000 | [0.0, 0.0] | 10 |
| layout=2 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 10 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=4 | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=4 | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| layout=4 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=4 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=4 | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| layout=4 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| layout=4 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=4 | hallucination_rate | N/A | None | 0 |
| layout=4 | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=4 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=11 | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=11 | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| layout=11 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| layout=11 | row_recall | 0.0000 | [0.0, 0.0] | 4 |
| layout=11 | row_precision | 0.0000 | [0.0, 0.0] | 4 |
| layout=11 | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| layout=11 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| layout=11 | hallucination_rate | N/A | None | 0 |
| layout=11 | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| layout=11 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| task=reconciliation | json_valid | 0.0196 | [0.0, 0.058823529411764705] | 51 |
| task=reconciliation | field_exact | 0.0196 | [0.0, 0.058823529411764705] | 51 |
| task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 51 |
| task=reconciliation | hallucination_rate | N/A | None | 0 |
| task=reconciliation | strict_json_valid | 0.0196 | [0.0, 0.058823529411764705] | 51 |
| task=reconciliation | extracted_json_valid | 0.0196 | [0.0, 0.058823529411764705] | 51 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=6 | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=6 | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| layout=6 | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| layout=6 | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| layout=6 | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| layout=6 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| layout=6 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| layout=6 | hallucination_rate | N/A | None | 0 |
| layout=6 | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=6 | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| layout=0 | json_valid | 0.0103 | [0.0, 0.030927835051546393] | 97 |
| layout=0 | field_exact | 0.0103 | [0.0, 0.030927835051546393] | 97 |
| layout=0 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 49 |
| layout=0 | row_recall | 0.0000 | [0.0, 0.0] | 32 |
| layout=0 | row_precision | 0.0000 | [0.0, 0.0] | 32 |
| layout=0 | abstention_correct | 0.0000 | [0.0, 0.0] | 48 |
| layout=0 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 9 |
| layout=0 | hallucination_rate | N/A | None | 0 |
| layout=0 | strict_json_valid | 0.0103 | [0.0, 0.030927835051546393] | 97 |
| layout=0 | extracted_json_valid | 0.0103 | [0.0, 0.030927835051546393] | 97 |
| split=test_unseen_layout | json_valid | 0.0152 | [0.0, 0.03571428571428571] | 198 |
| split=test_unseen_layout | field_exact | 0.0152 | [0.0, 0.03571428571428571] | 198 |
| split=test_unseen_layout | answer_reason_exact | 0.0101 | [0.0, 0.03125] | 99 |
| split=test_unseen_layout | row_recall | 0.0000 | [0.0, 0.0] | 65 |
| split=test_unseen_layout | row_precision | 0.0000 | [0.0, 0.0] | 65 |
| split=test_unseen_layout | abstention_correct | 0.0000 | [0.0, 0.0] | 99 |
| split=test_unseen_layout | balance_roll_pass | 0.0000 | [0.0, 0.0] | 23 |
| split=test_unseen_layout | hallucination_rate | N/A | None | 0 |
| split=test_unseen_layout | strict_json_valid | 0.0152 | [0.0, 0.03571428571428571] | 198 |
| split=test_unseen_layout | extracted_json_valid | 0.0152 | [0.0, 0.03571428571428571] | 198 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| layout=1 | json_valid | 0.0198 | [0.0, 0.05102040816326531] | 101 |
| layout=1 | field_exact | 0.0198 | [0.0, 0.05102040816326531] | 101 |
| layout=1 | row_recall | 0.0000 | [0.0, 0.0] | 33 |
| layout=1 | row_precision | 0.0000 | [0.0, 0.0] | 33 |
| layout=1 | abstention_correct | 0.0000 | [0.0, 0.0] | 51 |
| layout=1 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 14 |
| layout=1 | answer_reason_exact | 0.0200 | [0.0, 0.061224489795918366] | 50 |
| layout=1 | hallucination_rate | N/A | None | 0 |
| layout=1 | strict_json_valid | 0.0198 | [0.0, 0.05102040816326531] | 101 |
| layout=1 | extracted_json_valid | 0.0198 | [0.0, 0.05102040816326531] | 101 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.0769 | [0.0, 0.3076923076923077] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.0769 | [0.0, 0.3076923076923077] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 0.0769 | [0.0, 0.3076923076923077] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0769 | [0.0, 0.3076923076923077] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.1429 | [0.0, 0.42857142857142855] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.1429 | [0.0, 0.42857142857142855] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.1429 | [0.0, 0.42857142857142855] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 0.1429 | [0.0, 0.42857142857142855] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 0.1429 | [0.0, 0.42857142857142855] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.1667 | [0.0, 0.5] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.1667 | [0.0, 0.5] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.1667 | [0.0, 0.5] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.1667 | [0.0, 0.5] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |

## qwen3.5-4b-instruct-cat

| Slice | Metric | Value | 95% CI | N |
| --- | --- | --- | --- | --- |
| all | l2_accuracy | 0.6530 | [0.5975855130784709, 0.704772475027747] | 1000 |
| all | l3_accuracy | 0.4220 | [0.36528758829465185, 0.47305389221556887] | 1000 |
| all | json_valid | 1.0000 | [1.0, 1.0] | 1000 |
| all | l2_macro_f1 | 0.6194 | [0.5722842374428894, 0.6769291503951891] | 1000 |
| all | l3_macro_f1 | 0.4604 | [0.41144150389201545, 0.5064353431355861] | 1000 |
| all | strict_json_valid | 1.0000 | [1.0, 1.0] | 1000 |
| all | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1000 |
| joint:split=not_in_db_control | l2_accuracy | 0.8200 | [0.74822695035461, 0.8888888888888888] | 250 |
| joint:split=not_in_db_control | l3_accuracy | 0.5040 | [0.41947565543071164, 0.6048387096774194] | 250 |
| joint:split=not_in_db_control | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=not_in_db_control | l2_macro_f1 | 0.7356 | [0.6458974565510504, 0.850703169588381] | 250 |
| joint:split=not_in_db_control | l3_macro_f1 | 0.5465 | [0.47008735514407785, 0.6454002031733124] | 250 |
| joint:split=not_in_db_control | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=not_in_db_control | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=not_in_db_control | l2_accuracy | 0.8200 | [0.74822695035461, 0.8888888888888888] | 250 |
| split=not_in_db_control | l3_accuracy | 0.5040 | [0.41947565543071164, 0.6048387096774194] | 250 |
| split=not_in_db_control | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=not_in_db_control | l2_macro_f1 | 0.7356 | [0.6458974565510504, 0.850703169588381] | 250 |
| split=not_in_db_control | l3_macro_f1 | 0.5465 | [0.47008735514407785, 0.6454002031733124] | 250 |
| split=not_in_db_control | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=not_in_db_control | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_fr_qc | l2_accuracy | 0.4920 | [0.39080459770114945, 0.601593625498008] | 250 |
| joint:split=test_fr_qc | l3_accuracy | 0.4080 | [0.31010452961672474, 0.5109170305676856] | 250 |
| joint:split=test_fr_qc | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_fr_qc | l2_macro_f1 | 0.4671 | [0.3889413901424765, 0.5775510419685116] | 250 |
| joint:split=test_fr_qc | l3_macro_f1 | 0.3593 | [0.29994276094276096, 0.4651278230575722] | 250 |
| joint:split=test_fr_qc | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_fr_qc | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_fr_qc | l2_accuracy | 0.4920 | [0.39080459770114945, 0.601593625498008] | 250 |
| split=test_fr_qc | l3_accuracy | 0.4080 | [0.31010452961672474, 0.5109170305676856] | 250 |
| split=test_fr_qc | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_fr_qc | l2_macro_f1 | 0.4671 | [0.3889413901424765, 0.5775510419685116] | 250 |
| split=test_fr_qc | l3_macro_f1 | 0.3593 | [0.29994276094276096, 0.4651278230575722] | 250 |
| split=test_fr_qc | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_fr_qc | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_unseen_chain | l2_accuracy | 0.5600 | [0.41509433962264153, 0.70995670995671] | 250 |
| joint:split=test_unseen_chain | l3_accuracy | 0.3280 | [0.21120689655172414, 0.4641350210970464] | 250 |
| joint:split=test_unseen_chain | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_unseen_chain | l2_macro_f1 | 0.3612 | [0.29358464208190227, 0.5731134524844053] | 250 |
| joint:split=test_unseen_chain | l3_macro_f1 | 0.3009 | [0.22944359090749777, 0.422574540798766] | 250 |
| joint:split=test_unseen_chain | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_unseen_chain | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_unseen_chain | l2_accuracy | 0.5600 | [0.41509433962264153, 0.70995670995671] | 250 |
| split=test_unseen_chain | l3_accuracy | 0.3280 | [0.21120689655172414, 0.4641350210970464] | 250 |
| split=test_unseen_chain | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_unseen_chain | l2_macro_f1 | 0.3612 | [0.29358464208190227, 0.5731134524844053] | 250 |
| split=test_unseen_chain | l3_macro_f1 | 0.3009 | [0.22944359090749777, 0.422574540798766] | 250 |
| split=test_unseen_chain | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_unseen_chain | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_unseen_city | l2_accuracy | 0.7400 | [0.6867469879518072, 0.7991967871485943] | 250 |
| joint:split=test_unseen_city | l3_accuracy | 0.4480 | [0.391304347826087, 0.512] | 250 |
| joint:split=test_unseen_city | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_unseen_city | l2_macro_f1 | 0.7598 | [0.6688859241748819, 0.8155631169764772] | 250 |
| joint:split=test_unseen_city | l3_macro_f1 | 0.4870 | [0.42438637323267375, 0.558438990505984] | 250 |
| joint:split=test_unseen_city | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_unseen_city | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_unseen_city | l2_accuracy | 0.7400 | [0.6867469879518072, 0.7991967871485943] | 250 |
| split=test_unseen_city | l3_accuracy | 0.4480 | [0.391304347826087, 0.512] | 250 |
| split=test_unseen_city | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_unseen_city | l2_macro_f1 | 0.7598 | [0.6688859241748819, 0.8155631169764772] | 250 |
| split=test_unseen_city | l3_macro_f1 | 0.4870 | [0.42438637323267375, 0.558438990505984] | 250 |
| split=test_unseen_city | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_unseen_city | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |

## qwen3.5-4b-instruct-full

| Slice | Metric | Value | 95% CI | N |
| --- | --- | --- | --- | --- |
| all | json_valid | 0.7930 | [0.7680311890838206, 0.8142023346303502] | 1000 |
| all | field_exact | 0.5018 | [0.474365191841962, 0.5314343293275081] | 1000 |
| all | row_recall | 0.6873 | [0.6342564102564102, 0.7337448559670782] | 327 |
| all | row_precision | 0.6814 | [0.6281588406588406, 0.7265650425224893] | 327 |
| all | abstention_correct | 0.4990 | [0.4623325482047283, 0.5372573507318791] | 486 |
| all | balance_roll_pass | 0.8390 | [0.7542372881355932, 0.9067796610169492] | 118 |
| all | hallucination_rate | 0.0039 | [0.002257748666468597, 0.006126842898862872] | 438 |
| all | answer_reason_exact | 0.0891 | [0.0637065637065637, 0.11646586345381527] | 505 |
| all | strict_json_valid | 0.9480 | [0.9329329329329329, 0.9641434262948207] | 1000 |
| all | extracted_json_valid | 0.9930 | [0.9878296146044625, 0.997078870496592] | 1000 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| format=pdf | json_valid | 0.7750 | [0.736318407960199, 0.8181818181818182] | 400 |
| format=pdf | field_exact | 0.5589 | [0.5155595894724974, 0.605875568075616] | 400 |
| format=pdf | row_recall | 0.5182 | [0.43669250645994834, 0.5937810945273632] | 132 |
| format=pdf | row_precision | 0.5182 | [0.43669250645994834, 0.5937810945273632] | 132 |
| format=pdf | abstention_correct | 0.5532 | [0.4804681647940075, 0.619144385026738] | 186 |
| format=pdf | balance_roll_pass | 0.7121 | [0.6060606060606061, 0.8181818181818182] | 66 |
| format=pdf | hallucination_rate | 0.0066 | [0.002956608675173808, 0.014212436029264025] | 162 |
| format=pdf | answer_reason_exact | 0.0248 | [0.0049261083743842365, 0.04878048780487805] | 202 |
| format=pdf | strict_json_valid | 0.9400 | [0.9136690647482014, 0.9643765903307888] | 400 |
| format=pdf | extracted_json_valid | 0.9950 | [0.9875311720698254, 1.0] | 400 |
| task=full_extraction | json_valid | 0.9818 | [0.9636363636363636, 1.0] | 165 |
| task=full_extraction | field_exact | 0.7722 | [0.7280435650730652, 0.8232638534204499] | 165 |
| task=full_extraction | row_recall | 0.6589 | [0.5851510532150777, 0.724390243902439] | 164 |
| task=full_extraction | row_precision | 0.6472 | [0.573370904163587, 0.7149390243902439] | 164 |
| task=full_extraction | abstention_correct | 0.6941 | [0.6195498324175762, 0.7575620287278809] | 159 |
| task=full_extraction | balance_roll_pass | 0.8390 | [0.7542372881355932, 0.9067796610169492] | 118 |
| task=full_extraction | hallucination_rate | 0.0009 | [0.00015070753220382003, 0.002354128733239532] | 162 |
| task=full_extraction | strict_json_valid | 0.8970 | [0.8545454545454545, 0.9393939393939394] | 165 |
| task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 165 |
| language=FR | json_valid | 0.8215 | [0.7865429234338747, 0.8558352402745996] | 437 |
| language=FR | field_exact | 0.5358 | [0.4971403831874904, 0.5795381304132865] | 437 |
| language=FR | row_recall | 0.8067 | [0.7409722222222223, 0.8752678571428572] | 144 |
| language=FR | row_precision | 0.8017 | [0.7345439189189189, 0.8716991341991343] | 144 |
| language=FR | abstention_correct | 0.5399 | [0.48735180238198345, 0.5989410606005291] | 214 |
| language=FR | balance_roll_pass | 0.8085 | [0.6808510638297872, 0.9148936170212766] | 47 |
| language=FR | hallucination_rate | 0.0080 | [0.0046068182838488935, 0.012744251063619254] | 202 |
| language=FR | answer_reason_exact | 0.1041 | [0.06140350877192982, 0.1504424778761062] | 221 |
| language=FR | strict_json_valid | 0.9886 | [0.9768518518518519, 0.9977011494252873] | 437 |
| language=FR | extracted_json_valid | 0.9977 | [0.9928741092636579, 1.0] | 437 |
| layout=3 | json_valid | 0.8158 | [0.7, 0.926829268292683] | 38 |
| layout=3 | field_exact | 0.3638 | [0.25317287849800424, 0.5044913167816343] | 38 |
| layout=3 | row_recall | 0.7500 | [0.5384615384615384, 1.0] | 12 |
| layout=3 | row_precision | 0.7500 | [0.5384615384615384, 1.0] | 12 |
| layout=3 | abstention_correct | 0.2632 | [0.0625, 0.45454545454545453] | 19 |
| layout=3 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 5 |
| layout=3 | hallucination_rate | 0.0000 | [0.0, 0.0] | 15 |
| layout=3 | answer_reason_exact | 0.1500 | [0.0, 0.35] | 20 |
| layout=3 | strict_json_valid | 0.9737 | [0.9166666666666666, 1.0] | 38 |
| layout=3 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 38 |
| split=test | json_valid | 0.8185 | [0.7774390243902439, 0.8601823708206687] | 336 |
| split=test | field_exact | 0.4445 | [0.3970829586533979, 0.4881579355142151] | 336 |
| split=test | row_recall | 0.6824 | [0.5909090909090909, 0.7678899082568807] | 110 |
| split=test | row_precision | 0.6695 | [0.5751388888888889, 0.7510299756827534] | 110 |
| split=test | abstention_correct | 0.3484 | [0.28179596341847996, 0.42293109472827983] | 156 |
| split=test | balance_roll_pass | 0.8293 | [0.7073170731707317, 0.926829268292683] | 41 |
| split=test | hallucination_rate | 0.0012 | [0.00042078108966737575, 0.0021981241753281965] | 140 |
| split=test | answer_reason_exact | 0.1520 | [0.10285714285714286, 0.20930232558139536] | 171 |
| split=test | strict_json_valid | 0.9315 | [0.899135446685879, 0.961764705882353] | 336 |
| split=test | extracted_json_valid | 0.9940 | [0.9820359281437125, 1.0] | 336 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.2477 | [0.2465753424657534, 0.25] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| task=summary_only | json_valid | 0.9212 | [0.8787878787878788, 0.9575757575757575] | 165 |
| task=summary_only | field_exact | 0.6629 | [0.5994521366213479, 0.7236339057418975] | 165 |
| task=summary_only | abstention_correct | 0.8101 | [0.7485432991762105, 0.872664255575648] | 158 |
| task=summary_only | hallucination_rate | 0.0002 | [0.0, 0.000538930761369443] | 152 |
| task=summary_only | strict_json_valid | 0.8848 | [0.8363636363636363, 0.9333333333333333] | 165 |
| task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 165 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| task=continuation | json_valid | 0.7515 | [0.6909090909090909, 0.8181818181818182] | 165 |
| task=continuation | field_exact | 0.1094 | [0.09245693860009424, 0.12693125449994688] | 165 |
| task=continuation | row_recall | 0.7157 | [0.6462167689161554, 0.7852760736196319] | 163 |
| task=continuation | row_precision | 0.7157 | [0.6462167689161554, 0.7852760736196319] | 163 |
| task=continuation | abstention_correct | 0.0250 | [0.015680004060149338, 0.03520762042190614] | 165 |
| task=continuation | hallucination_rate | 0.0124 | [0.007279294190446789, 0.019605912610442207] | 124 |
| task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 165 |
| task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 165 |
| layout=9 | json_valid | 0.7429 | [0.6, 0.8888888888888888] | 35 |
| layout=9 | field_exact | 0.4333 | [0.28691756136416513, 0.5911749519015955] | 35 |
| layout=9 | row_recall | 0.5000 | [0.18181818181818182, 0.7692307692307693] | 12 |
| layout=9 | row_precision | 0.5000 | [0.18181818181818182, 0.7692307692307693] | 12 |
| layout=9 | abstention_correct | 0.6071 | [0.3965747702589808, 0.7941520467836257] | 19 |
| layout=9 | answer_reason_exact | 0.1176 | [0.0, 0.29411764705882354] | 17 |
| layout=9 | hallucination_rate | 0.0000 | [0.0, 0.0] | 14 |
| layout=9 | balance_roll_pass | 0.6000 | [0.2, 1.0] | 5 |
| layout=9 | strict_json_valid | 0.9429 | [0.8484848484848485, 1.0] | 35 |
| layout=9 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 35 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| task=reconciliation | json_valid | 0.2606 | [0.19393939393939394, 0.3333333333333333] | 165 |
| task=reconciliation | field_exact | 0.0303 | [0.006060606060606061, 0.06060606060606061] | 165 |
| task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 165 |
| task=reconciliation | hallucination_rate | N/A | None | 0 |
| task=reconciliation | strict_json_valid | 0.9091 | [0.8606060606060606, 0.9515151515151515] | 165 |
| task=reconciliation | extracted_json_valid | 0.9576 | [0.9212121212121213, 0.9878787878787879] | 165 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | field_exact | 0.2220 | [0.02631578947368421, 0.4177215189873418] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| format=csv | json_valid | 0.8190 | [0.7770897832817337, 0.8562300319488818] | 315 |
| format=csv | field_exact | 0.4358 | [0.38903920614333704, 0.4868571961933226] | 315 |
| format=csv | row_recall | 0.9904 | [0.9619047619047619, 1.0] | 104 |
| format=csv | row_precision | 0.9904 | [0.9619047619047619, 1.0] | 104 |
| format=csv | abstention_correct | 0.5272 | [0.4496156533892383, 0.59957805907173] | 156 |
| format=csv | hallucination_rate | 0.0000 | [0.0, 0.0] | 155 |
| format=csv | answer_reason_exact | 0.1950 | [0.1375, 0.2654320987654321] | 159 |
| format=csv | balance_roll_pass | 1.0000 | [1.0, 1.0] | 52 |
| format=csv | strict_json_valid | 0.9397 | [0.9111111111111111, 0.9658385093167702] | 315 |
| format=csv | extracted_json_valid | 0.9873 | [0.9746835443037974, 0.9968944099378882] | 315 |
| language=EN | json_valid | 0.7709 | [0.7359154929577465, 0.8063380281690141] | 563 |
| language=EN | field_exact | 0.4755 | [0.44252188161087563, 0.5111123114117243] | 563 |
| language=EN | row_recall | 0.5933 | [0.5240437158469945, 0.6556776556776557] | 183 |
| language=EN | row_precision | 0.5867 | [0.5198765432098765, 0.6497376543209876] | 183 |
| language=EN | abstention_correct | 0.4667 | [0.41246727814549394, 0.5229340242354777] | 272 |
| language=EN | hallucination_rate | 0.0004 | [0.0, 0.0011175616903332248] | 236 |
| language=EN | answer_reason_exact | 0.0775 | [0.047619047619047616, 0.11418685121107267] | 284 |
| language=EN | balance_roll_pass | 0.8592 | [0.7746478873239436, 0.9295774647887324] | 71 |
| language=EN | strict_json_valid | 0.9165 | [0.8886894075403949, 0.9404553415061296] | 563 |
| language=EN | extracted_json_valid | 0.9893 | [0.979890310786106, 0.9964601769911504] | 563 |
| layout=7 | json_valid | 0.8000 | [0.6428571428571429, 0.9310344827586207] | 30 |
| layout=7 | field_exact | 0.4675 | [0.29265306378885003, 0.6535534146703884] | 30 |
| layout=7 | row_recall | 0.7000 | [0.3333333333333333, 1.0] | 10 |
| layout=7 | row_precision | 0.7000 | [0.3333333333333333, 1.0] | 10 |
| layout=7 | abstention_correct | 0.3111 | [0.07142857142857142, 0.5714285714285714] | 15 |
| layout=7 | hallucination_rate | 0.0000 | [0.0, 0.0] | 12 |
| layout=7 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 4 |
| layout=7 | answer_reason_exact | 0.1333 | [0.0, 0.3333333333333333] | 15 |
| layout=7 | strict_json_valid | 0.9667 | [0.8928571428571429, 1.0] | 30 |
| layout=7 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 30 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | json_valid | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | field_exact | 0.8333 | [0.5, 1.0] | 6 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.1667 | [0.0, 0.5] | 6 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| task=qa | json_valid | 0.9176 | [0.8847262247838616, 0.9442815249266863] | 340 |
| task=qa | field_exact | 0.7118 | [0.6695906432748538, 0.7627627627627628] | 340 |
| task=qa | answer_reason_exact | 0.1324 | [0.09329446064139942, 0.1636904761904762] | 340 |
| task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 4 |
| task=qa | hallucination_rate | N/A | None | 0 |
| task=qa | strict_json_valid | 0.9971 | [0.9911504424778761, 1.0] | 340 |
| task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 340 |
| layout=5 | json_valid | 0.7838 | [0.6363636363636364, 0.918918918918919] | 37 |
| layout=5 | field_exact | 0.5585 | [0.4103521393768911, 0.6940098752598752] | 37 |
| layout=5 | answer_reason_exact | 0.0526 | [0.0, 0.16666666666666666] | 19 |
| layout=5 | row_recall | 0.6389 | [0.358974358974359, 0.9166666666666666] | 12 |
| layout=5 | row_precision | 0.6389 | [0.358974358974359, 0.9166666666666666] | 12 |
| layout=5 | abstention_correct | 0.5132 | [0.3306878306878307, 0.7333333333333333] | 18 |
| layout=5 | hallucination_rate | 0.0000 | [0.0, 0.0] | 15 |
| layout=5 | balance_roll_pass | 0.8000 | [0.4, 1.0] | 5 |
| layout=5 | strict_json_valid | 0.8108 | [0.6666666666666666, 0.9393939393939394] | 37 |
| layout=5 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 37 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | field_exact | 0.4116 | [0.2054794520547945, 0.7794117647058824] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_recall | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_precision | 0.3000 | [0.0, 0.9] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | abstention_correct | 0.2508 | [0.20833333333333334, 0.29411764705882354] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| format=capture | json_valid | 0.7895 | [0.7419354838709677, 0.8285714285714286] | 285 |
| format=capture | field_exact | 0.4946 | [0.44392063934272613, 0.5471556638806442] | 285 |
| format=capture | row_recall | 0.5860 | [0.4808510638297872, 0.6873563218390805] | 91 |
| format=capture | row_precision | 0.5650 | [0.46464646464646464, 0.6539885699096225] | 91 |
| format=capture | abstention_correct | 0.3984 | [0.3420592564994065, 0.4606513108697056] | 144 |
| format=capture | hallucination_rate | 0.0054 | [0.00277057720555016, 0.008023933392733065] | 121 |
| format=capture | answer_reason_exact | 0.0625 | [0.02666666666666667, 0.10638297872340426] | 144 |
| format=capture | strict_json_valid | 0.9684 | [0.9448529411764706, 0.9888475836431226] | 285 |
| format=capture | extracted_json_valid | 0.9965 | [0.9890909090909091, 1.0] | 285 |
| layout=8 | json_valid | 0.7714 | [0.631578947368421, 0.9117647058823529] | 35 |
| layout=8 | field_exact | 0.4474 | [0.313467213369366, 0.5717745816275228] | 35 |
| layout=8 | row_recall | 0.4167 | [0.16666666666666666, 0.6666666666666666] | 12 |
| layout=8 | row_precision | 0.4083 | [0.15833333333333333, 0.6583333333333333] | 12 |
| layout=8 | abstention_correct | 0.4261 | [0.22759103641456582, 0.6435185185185185] | 20 |
| layout=8 | hallucination_rate | 0.0000 | [0.0, 0.0] | 15 |
| layout=8 | answer_reason_exact | 0.0588 | [0.0, 0.25] | 17 |
| layout=8 | balance_roll_pass | 0.3333 | [0.0, 1.0] | 3 |
| layout=8 | strict_json_valid | 1.0000 | [1.0, 1.0] | 35 |
| layout=8 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 35 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | field_exact | 0.0462 | [0.0, 0.09230769230769231] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_recall | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_precision | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0333 | [0.0, 0.06666666666666667] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| layout=10 | json_valid | 0.8065 | [0.6666666666666666, 0.9333333333333333] | 31 |
| layout=10 | field_exact | 0.3237 | [0.17060843830255595, 0.4588274315593114] | 31 |
| layout=10 | row_recall | 0.7900 | [0.49, 1.0] | 10 |
| layout=10 | row_precision | 0.7588 | [0.46875, 0.96875] | 10 |
| layout=10 | abstention_correct | 0.0067 | [0.0, 0.02] | 10 |
| layout=10 | answer_reason_exact | 0.4375 | [0.2, 0.7333333333333333] | 16 |
| layout=10 | hallucination_rate | 0.0012 | [0.0, 0.004010695187165775] | 12 |
| layout=10 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 4 |
| layout=10 | strict_json_valid | 0.9355 | [0.84375, 1.0] | 31 |
| layout=10 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 31 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | json_valid | 0.8000 | [0.4, 1.0] | 5 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | field_exact | 0.8000 | [0.4, 1.0] | 5 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | field_exact | 0.6000 | [0.2, 1.0] | 5 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | field_exact | 0.8000 | [0.4, 1.0] | 5 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | strict_json_valid | 0.8000 | [0.4, 1.0] | 5 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| layout=11 | json_valid | 0.8788 | [0.7741935483870968, 0.9705882352941176] | 33 |
| layout=11 | field_exact | 0.5261 | [0.377620225274851, 0.6733979037848805] | 33 |
| layout=11 | answer_reason_exact | 0.0556 | [0.0, 0.17647058823529413] | 18 |
| layout=11 | row_recall | 0.8000 | [0.5555555555555556, 1.0] | 10 |
| layout=11 | row_precision | 0.7778 | [0.5061728395061729, 1.0] | 10 |
| layout=11 | abstention_correct | 0.3333 | [0.11904761904761904, 0.5641025641025641] | 15 |
| layout=11 | hallucination_rate | 0.0000 | [0.0, 0.0] | 13 |
| layout=11 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 4 |
| layout=11 | strict_json_valid | 0.8485 | [0.6666666666666666, 1.0] | 33 |
| layout=11 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 33 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | json_valid | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | field_exact | 0.8000 | [0.25, 1.0] | 5 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.2000 | [0.0, 0.75] | 5 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| layout=4 | json_valid | 0.8611 | [0.7777777777777778, 0.9666666666666667] | 36 |
| layout=4 | field_exact | 0.5543 | [0.425179523176843, 0.7111652371746116] | 36 |
| layout=4 | answer_reason_exact | 0.0556 | [0.0, 0.16666666666666666] | 18 |
| layout=4 | abstention_correct | 0.5700 | [0.38125, 0.7810457516339869] | 18 |
| layout=4 | hallucination_rate | 0.0000 | [0.0, 0.0] | 17 |
| layout=4 | row_recall | 0.6667 | [0.4, 0.9230769230769231] | 12 |
| layout=4 | row_precision | 0.6515 | [0.4, 0.9] | 12 |
| layout=4 | balance_roll_pass | 0.3333 | [0.0, 1.0] | 3 |
| layout=4 | strict_json_valid | 0.9444 | [0.875, 1.0] | 36 |
| layout=4 | extracted_json_valid | 0.9444 | [0.875, 1.0] | 36 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | field_exact | 0.2461 | [0.21794871794871795, 0.2743362831858407] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | abstention_correct | 0.3333 | [0.0, 0.6666666666666666] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | field_exact | 0.2113 | [0.0379746835443038, 0.38461538461538464] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | field_exact | 0.2254 | [0.21794871794871795, 0.2328767123287671] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| layout=2 | json_valid | 0.9310 | [0.8260869565217391, 1.0] | 29 |
| layout=2 | field_exact | 0.4352 | [0.281566496206986, 0.6156732491892175] | 29 |
| layout=2 | abstention_correct | 0.0061 | [0.0, 0.02] | 11 |
| layout=2 | hallucination_rate | 0.0021 | [0.0, 0.006169162695711368] | 14 |
| layout=2 | answer_reason_exact | 0.1429 | [0.0, 0.3333333333333333] | 14 |
| layout=2 | row_recall | 0.9000 | [0.7, 1.0] | 10 |
| layout=2 | row_precision | 0.8625 | [0.625, 1.0] | 10 |
| layout=2 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 4 |
| layout=2 | strict_json_valid | 0.8966 | [0.76, 1.0] | 29 |
| layout=2 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 29 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=csv|language=EN|layout=4|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=summary_only | field_exact | 0.2857 | [0.2857142857142857, 0.2857142857142857] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | field_exact | 0.0452 | [0.043478260869565216, 0.046875] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | hallucination_rate | 0.0412 | [0.037037037037037035, 0.045454545454545456] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| layout=6 | json_valid | 0.8125 | [0.6785714285714286, 0.9375] | 32 |
| layout=6 | field_exact | 0.3139 | [0.16589521381268302, 0.48057991791684507] | 32 |
| layout=6 | row_recall | 0.7500 | [0.49, 0.98] | 10 |
| layout=6 | row_precision | 0.7275 | [0.48, 0.98] | 10 |
| layout=6 | abstention_correct | 0.0000 | [0.0, 0.0] | 11 |
| layout=6 | hallucination_rate | 0.0090 | [0.0016594016247275607, 0.017644078323689975] | 13 |
| layout=6 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 4 |
| layout=6 | answer_reason_exact | 0.3529 | [0.125, 0.5625] | 17 |
| layout=6 | strict_json_valid | 1.0000 | [1.0, 1.0] | 32 |
| layout=6 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 32 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.2614 | [0.23076923076923078, 0.2920353982300885] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | field_exact | 0.6667 | [0.3333333333333333, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | field_exact | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | field_exact | 0.9815 | [0.9629629629629629, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 0.9444 | [0.888888888888889, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | json_valid | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | field_exact | 0.0187 | [0.0, 0.0375] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | row_recall | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | row_precision | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | field_exact | 0.2179 | [0.21794871794871795, 0.21794871794871795] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.9932 | [0.9863013698630136, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | field_exact | 0.4000 | [0.0, 0.8] | 5 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.6000 | [0.2, 1.0] | 5 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.9872 | [0.9871794871794872, 0.9871794871794872] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=FR|layout=3|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.2698 | [0.2698412698412698, 0.2698412698412698] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0203 | [0.0, 0.04054054054054054] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_recall | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_precision | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | json_valid | 0.6667 | [0.3333333333333333, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | field_exact | 0.2026 | [0.0958904109589041, 0.32] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_recall | 0.6667 | [0.3333333333333333, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_precision | 0.6667 | [0.3333333333333333, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.1250 | [0.0, 0.375] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | field_exact | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=7|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | field_exact | 0.2500 | [0.0, 0.75] | 4 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 0.2500 | [0.0, 0.75] | 4 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | field_exact | 0.3759 | [0.37333333333333335, 0.3783783783783784] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=10|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | field_exact | 0.3333 | [0.0, 0.5] | 3 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | field_exact | 0.4872 | [0.48717948717948717, 0.48717948717948717] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 0.2381 | [0.23809523809523808, 0.23809523809523808] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | field_exact | 0.9867 | [0.9863013698630136, 0.9871794871794872] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=8|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | field_exact | 0.0462 | [0.046153846153846156, 0.046153846153846156] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_recall | 0.8333 | [0.6666666666666666, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_precision | 0.8333 | [0.6666666666666666, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | field_exact | 0.5000 | [0.0, 1.0] | 4 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.5000 | [0.0, 1.0] | 4 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.6484 | [0.2465753424657534, 0.8767123287671232] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_recall | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.6061 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 0.3505 | [0.2777777777777778, 0.4166666666666667] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | field_exact | 0.7963 | [0.7222222222222222, 0.8888888888888888] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | abstention_correct | 0.5899 | [0.5, 0.7142857142857143] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | field_exact | 0.0784 | [0.0, 0.23529411764705882] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_recall | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_precision | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=7|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=summary_only | field_exact | 0.2857 | [0.2857142857142857, 0.2857142857142857] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | json_valid | 0.8000 | [0.4, 1.0] | 5 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | field_exact | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.4000 | [0.0, 0.8] | 5 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | field_exact | 0.2500 | [0.0, 1.0] | 4 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.5000 | [0.25, 1.0] | 4 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.2179 | [0.21794871794871795, 0.21794871794871795] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=2|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=summary_only | field_exact | 0.2478 | [0.24778761061946902, 0.24778761061946902] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | 0.0208 | [0.020833333333333332, 0.020833333333333332] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | field_exact | 0.2254 | [0.21794871794871795, 0.2328767123287671] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | field_exact | 0.7500 | [0.25, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.2500 | [0.0, 0.75] | 4 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.9872 | [0.9871794871794872, 0.9871794871794872] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | field_exact | 0.2381 | [0.23809523809523808, 0.23809523809523808] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.9872 | [0.9871794871794872, 0.9871794871794872] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | json_valid | 0.8000 | [0.5714285714285714, 1.0] | 5 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | field_exact | 0.8000 | [0.5714285714285714, 1.0] | 5 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 5 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | field_exact | 0.9867 | [0.9863013698630136, 0.9871794871794872] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.9926 | [0.9852941176470589, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_recall | 0.9500 | [0.9, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_precision | 0.9500 | [0.9, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | 0.0074 | [0.0, 0.014705882352941176] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | field_exact | 0.5000 | [0.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.2500 | [0.0, 0.75] | 4 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | field_exact | 0.8846 | [0.8846153846153846, 0.8846153846153846] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 0.3571 | [0.35714285714285715, 0.35714285714285715] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.9365 | [0.9365079365079365, 0.9365079365079365] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | field_exact | 0.0679 | [0.043478260869565216, 0.09230769230769231] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0333 | [0.0, 0.06666666666666667] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | json_valid | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | field_exact | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.8413 | [0.8412698412698413, 0.8412698412698413] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | field_exact | 0.0415 | [0.04054054054054054, 0.043478260869565216] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.9858 | [0.9852941176470589, 0.9863013698630136] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=FR|layout=9|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0263 | [0.02631578947368421, 0.02631578947368421] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | field_exact | 0.5272 | [0.2766884531590414, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_recall | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_precision | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.9823 | [0.9823008849557522, 0.9823008849557522] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.6667 | [0.6666666666666666, 0.6666666666666666] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=FR|layout=9|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | field_exact | 0.0190 | [0.0, 0.0379746835443038] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_recall | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_precision | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=8|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | field_exact | 0.2614 | [0.23076923076923078, 0.2920353982300885] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=8|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=8|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | field_exact | 0.2556 | [0.2465753424657534, 0.2647058823529412] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | field_exact | 0.0393 | [0.0379746835443038, 0.04054054054054054] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=2|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=2|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | field_exact | 0.7489 | [0.2465753424657534, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | field_exact | 0.0145 | [0.0, 0.043478260869565216] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_recall | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_precision | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=FR|layout=6|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=6|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=6|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | field_exact | 0.7345 | [0.7345132743362832, 0.7345132743362832] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | row_precision | 0.6250 | [0.625, 0.625] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | 0.0088 | [0.008849557522123894, 0.008849557522123894] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | field_exact | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | field_exact | 0.2054 | [0.02608695652173913, 0.38461538461538464] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | field_exact | 0.9926 | [0.9852941176470589, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | row_recall | 0.9500 | [0.9, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | row_precision | 0.9500 | [0.9, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | hallucination_rate | 0.0074 | [0.0, 0.014705882352941176] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | field_exact | 0.3571 | [0.0, 0.7142857142857143] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | field_exact | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.7143 | [0.7142857142857143, 0.7142857142857143] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | row_precision | 0.7778 | [0.7777777777777778, 0.7777777777777778] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=summary_only | field_exact | 0.1270 | [0.12698412698412698, 0.12698412698412698] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=11|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.7965 | [0.7964601769911505, 0.7964601769911505] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | row_precision | 0.6875 | [0.6875, 0.6875] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | json_valid | 0.6667 | [0.5, 1.0] | 3 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.6667 | [0.5, 1.0] | 3 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=4|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | field_exact | 0.0946 | [0.0945945945945946, 0.0945945945945946] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0889 | [0.08888888888888889, 0.08888888888888889] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=5|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=summary_only | field_exact | 0.2655 | [0.26548672566371684, 0.26548672566371684] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=summary_only | hallucination_rate | 0.0097 | [0.009708737864077669, 0.009708737864077669] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | field_exact | 0.2418 | [0.24183006535947713, 0.24183006535947713] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | row_recall | 0.6000 | [0.6, 0.6] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | row_precision | 0.3750 | [0.375, 0.375] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | hallucination_rate | 0.0102 | [0.01020408163265306, 0.01020408163265306] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | field_exact | 0.2381 | [0.23809523809523808, 0.23809523809523808] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | field_exact | 0.2461 | [0.21794871794871795, 0.2743362831858407] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 0.3333 | [0.0, 0.6666666666666666] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.1818 | [0.045454545454545456, 0.3181818181818182] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| layout=0 | json_valid | 0.8313 | [0.7901234567901234, 0.8698224852071006] | 332 |
| layout=0 | field_exact | 0.5877 | [0.5386949040276225, 0.6385926200543804] | 332 |
| layout=0 | answer_reason_exact | 0.0719 | [0.03067484662576687, 0.11695906432748537] | 167 |
| layout=0 | row_recall | 0.8515 | [0.7702479338842976, 0.9180194805194806] | 110 |
| layout=0 | row_precision | 0.8470 | [0.76, 0.9123051948051948] | 110 |
| layout=0 | abstention_correct | 0.6001 | [0.5415818746351364, 0.656297598029404] | 165 |
| layout=0 | hallucination_rate | 0.0094 | [0.004921741162571113, 0.014799430758745761] | 160 |
| layout=0 | balance_roll_pass | 0.7879 | [0.6363636363636364, 0.9090909090909091] | 33 |
| layout=0 | strict_json_valid | 0.9940 | [0.9845679012345679, 1.0] | 332 |
| layout=0 | extracted_json_valid | 0.9970 | [0.9882697947214076, 1.0] | 332 |
| split=test_unseen_layout | json_valid | 0.7801 | [0.75, 0.8126888217522659] | 664 |
| split=test_unseen_layout | field_exact | 0.5308 | [0.4994065257816964, 0.563138549235434] | 664 |
| split=test_unseen_layout | answer_reason_exact | 0.0569 | [0.030211480362537766, 0.08357348703170028] | 334 |
| split=test_unseen_layout | row_recall | 0.6897 | [0.625, 0.7507558381984988] | 217 |
| split=test_unseen_layout | row_precision | 0.6874 | [0.6241094842657343, 0.7479965532098234] | 217 |
| split=test_unseen_layout | abstention_correct | 0.5701 | [0.5261415443577367, 0.6164584244785841] | 330 |
| split=test_unseen_layout | hallucination_rate | 0.0052 | [0.0028926946862118303, 0.008701612018388444] | 298 |
| split=test_unseen_layout | balance_roll_pass | 0.8442 | [0.7662337662337663, 0.922077922077922] | 77 |
| split=test_unseen_layout | strict_json_valid | 0.9563 | [0.9402092675635276, 0.9703264094955489] | 664 |
| split=test_unseen_layout | extracted_json_valid | 0.9925 | [0.9861325115562404, 0.9984848484848485] | 664 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.9556 | [0.8888888888888888, 1.0] | 45 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.9333 | [0.851063829787234, 1.0] | 45 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 45 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 45 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 45 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.7667 | [0.646573511098088, 0.861008351036554] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.8058 | [0.6115702479338843, 0.9545454545454546] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.7831 | [0.5888429752066116, 0.937603305785124] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.3795 | [0.35663831118376577, 0.3978975569884661] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0043 | [0.0, 0.012987012987012986] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0852 | [0.042142933447281275, 0.1435566000783392] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| layout=1 | json_valid | 0.7289 | [0.6878612716763006, 0.7758620689655172] | 332 |
| layout=1 | field_exact | 0.4740 | [0.42485280001713166, 0.5239136230957384] | 332 |
| layout=1 | row_recall | 0.5234 | [0.4392523364485981, 0.6226415094339622] | 107 |
| layout=1 | row_precision | 0.5234 | [0.4392523364485981, 0.6226415094339622] | 107 |
| layout=1 | abstention_correct | 0.5402 | [0.47212404474351344, 0.601605335891256] | 165 |
| layout=1 | hallucination_rate | 0.0004 | [0.0, 0.0013774104683195593] | 138 |
| layout=1 | answer_reason_exact | 0.0419 | [0.01744186046511628, 0.07692307692307693] | 167 |
| layout=1 | balance_roll_pass | 0.8864 | [0.7954545454545454, 0.9772727272727273] | 44 |
| layout=1 | strict_json_valid | 0.9187 | [0.8866279069767442, 0.9451219512195121] | 332 |
| layout=1 | extracted_json_valid | 0.9880 | [0.975975975975976, 0.9972067039106145] | 332 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.9545 | [0.8636363636363636, 1.0] | 22 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.9545 | [0.8636363636363636, 1.0] | 22 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.1818 | [0.0, 0.36363636363636365] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.9091 | [0.7272727272727273, 1.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 0.9091 | [0.8181818181818182, 1.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.5947 | [0.5145840516415737, 0.6811956480098074] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.9091 | [0.8181818181818182, 1.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.7727 | [0.5909090909090909, 0.9545454545454546] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 20 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.6818 | [0.5, 0.8636363636363636] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.8889 | [0.7954545454545454, 0.9772727272727273] | 45 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.8889 | [0.7954545454545454, 0.9772727272727273] | 45 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 45 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 45 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 45 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.9949 | [0.9873737373737373, 1.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.9848 | [0.9621212121212122, 1.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.2529 | [0.246135814226064, 0.2587173100871731] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 0.9727 | [0.9181818181818182, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.6364 | [0.45454545454545453, 0.8181818181818182] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0258 | [0.017330495591365156, 0.034212051535421104] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.4091 | [0.22727272727272727, 0.5909090909090909] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.4091 | [0.22727272727272727, 0.5909090909090909] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 14 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.2538 | [0.24201839826839824, 0.2655573593073593] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.9994 | [0.99813200498132, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.9545 | [0.8636363636363636, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.1364 | [0.0, 0.2727272727272727] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.8636 | [0.6818181818181818, 1.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.8636 | [0.6818181818181818, 1.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 0.9091 | [0.7727272727272727, 1.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.2150 | [0.18182733865650869, 0.24218006006885942] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.9091 | [0.7727272727272727, 1.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.9091 | [0.7727272727272727, 1.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.1018 | [0.05589053803339517, 0.15866573902288186] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0221 | [0.013261786600496279, 0.03132133995037221] | 20 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.9111 | [0.8297872340425532, 0.9777777777777777] | 45 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.6889 | [0.5454545454545454, 0.8292682926829268] | 45 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0444 | [0.0, 0.12244897959183673] | 45 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 45 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 45 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.3472 | [0.2619637672269251, 0.4327117327117327] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 10 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 10 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.2981 | [0.24145818313096376, 0.34271284271284275] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.8182 | [0.5454545454545454, 1.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.1364 | [0.0, 0.3181818181818182] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.0455 | [0.0, 0.18181818181818182] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.9545 | [0.8636363636363636, 1.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.9545 | [0.8636363636363636, 1.0] | 22 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.0909 | [0.0, 0.2727272727272727] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.8182 | [0.5454545454545454, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.9091 | [0.7272727272727273, 1.0] | 11 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.7778 | [0.6382978723404256, 0.8888888888888888] | 45 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.5778 | [0.4318181818181818, 0.7111111111111111] | 45 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.1556 | [0.06521739130434782, 0.27906976744186046] | 45 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 45 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 45 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.3506 | [0.2857142857142857, 0.4805194805194805] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.6818 | [0.5, 0.85] | 22 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.4545 | [0.23809523809523808, 0.6818181818181818] | 22 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 0.5000 | [0.3181818181818182, 0.7272727272727273] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.5000 | [0.3181818181818182, 0.7272727272727273] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 0.5000 | [0.3181818181818182, 0.7272727272727273] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.4545 | [0.2727272727272727, 0.6818181818181818] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.2273 | [0.09090909090909091, 0.4090909090909091] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.7604 | [0.5943437093879572, 0.8978897208985704] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.6790 | [0.45454545454545453, 0.8636363636363636] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.6790 | [0.45454545454545453, 0.8636363636363636] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.6818 | [0.45454545454545453, 0.8636363636363636] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0004 | [0.0, 0.0013239187996469549] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 0.8636 | [0.7272727272727273, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.1474 | [0.08540243128343815, 0.21379718679489848] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.8636 | [0.7272727272727273, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.8636 | [0.7272727272727273, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0344 | [0.012121212121212121, 0.06863636363636363] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0502 | [0.02502579979360165, 0.09104870018182712] | 19 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 22 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.4545 | [0.18181818181818182, 0.7272727272727273] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0436 | [0.016324564455268017, 0.07530976530093399] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.3333 | [0.1111111111111111, 0.6666666666666666] | 9 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.3333 | [0.1111111111111111, 0.6666666666666666] | 9 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0409 | [0.013583027142349177, 0.07442218798151001] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0121 | [0.0, 0.03636363636363636] | 5 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |

## Frozen strata

| Set | Joint stratum | Count |
| --- | --- | --- |
| full | pdf|FR|3|test|full_extraction | 3 |
| full | pdf|FR|3|test|summary_only | 3 |
| full | pdf|FR|9|test|continuation | 3 |
| full | pdf|FR|3|test|reconciliation | 3 |
| full | csv|EN|7|test|continuation | 2 |
| full | pdf|FR|9|test|reconciliation | 3 |
| full | csv|EN|5|test|qa | 6 |
| full | capture|EN|8|test|full_extraction | 3 |
| full | pdf|EN|10|test|continuation | 2 |
| full | pdf|FR|9|test|qa | 5 |
| full | capture|EN|8|test|qa | 5 |
| full | csv|EN|11|test|qa | 5 |
| full | capture|EN|10|test|qa | 3 |
| full | capture|EN|4|test|qa | 5 |
| full | csv|EN|7|test|summary_only | 2 |
| full | csv|FR|3|test|continuation | 2 |
| full | pdf|EN|5|test|qa | 5 |
| full | csv|EN|2|test|summary_only | 2 |
| full | csv|EN|2|test|qa | 4 |
| full | csv|EN|4|test|summary_only | 1 |
| full | csv|EN|11|test|reconciliation | 2 |
| full | pdf|FR|6|test|continuation | 2 |
| full | pdf|EN|10|test|summary_only | 2 |
| full | pdf|EN|4|test|full_extraction | 2 |
| full | pdf|FR|3|test|qa | 6 |
| full | csv|EN|8|test|qa | 2 |
| full | capture|EN|4|test|summary_only | 3 |
| full | capture|EN|4|test|reconciliation | 3 |
| full | capture|FR|9|test|continuation | 1 |
| full | pdf|EN|8|test|continuation | 2 |
| full | csv|EN|10|test|summary_only | 2 |
| full | pdf|EN|7|test|full_extraction | 2 |
| full | csv|FR|3|test|qa | 5 |
| full | csv|EN|7|test|full_extraction | 2 |
| full | capture|FR|3|test|qa | 3 |
| full | pdf|EN|2|test|full_extraction | 2 |
| full | capture|FR|3|test|summary_only | 1 |
| full | capture|FR|3|test|reconciliation | 1 |
| full | pdf|EN|11|test|qa | 5 |
| full | pdf|EN|11|test|continuation | 2 |
| full | capture|EN|4|test|continuation | 3 |
| full | capture|EN|7|test|qa | 2 |
| full | capture|EN|7|test|reconciliation | 1 |
| full | pdf|EN|2|test|qa | 4 |
| full | csv|EN|4|test|qa | 2 |
| full | csv|EN|10|test|reconciliation | 2 |
| full | csv|EN|10|test|continuation | 2 |
| full | capture|EN|10|test|reconciliation | 1 |
| full | capture|EN|10|test|continuation | 1 |
| full | capture|EN|11|test|qa | 3 |
| full | capture|EN|5|test|full_extraction | 1 |
| full | capture|EN|5|test|continuation | 1 |
| full | csv|EN|8|test|full_extraction | 1 |
| full | csv|FR|6|test|full_extraction | 2 |
| full | pdf|EN|8|test|reconciliation | 2 |
| full | pdf|EN|5|test|continuation | 2 |
| full | pdf|EN|11|test|summary_only | 2 |
| full | pdf|FR|6|test|qa | 4 |
| full | csv|EN|2|test|reconciliation | 2 |
| full | pdf|FR|9|test|summary_only | 3 |
| full | csv|EN|10|test|qa | 4 |
| full | capture|EN|4|test|full_extraction | 3 |
| full | capture|EN|8|test|summary_only | 3 |
| full | capture|EN|8|test|continuation | 3 |
| full | pdf|EN|2|test|summary_only | 2 |
| full | capture|EN|7|test|summary_only | 1 |
| full | pdf|EN|7|test|continuation | 2 |
| full | csv|FR|6|test|qa | 5 |
| full | capture|EN|11|test|continuation | 1 |
| full | capture|FR|3|test|continuation | 1 |
| full | csv|EN|7|test|qa | 4 |
| full | csv|FR|3|test|summary_only | 2 |
| full | csv|EN|5|test|reconciliation | 3 |
| full | csv|EN|4|test|full_extraction | 1 |
| full | csv|EN|5|test|full_extraction | 3 |
| full | capture|EN|2|test|summary_only | 1 |
| full | capture|EN|2|test|reconciliation | 1 |
| full | csv|FR|6|test|summary_only | 2 |
| full | pdf|EN|8|test|qa | 4 |
| full | pdf|EN|5|test|reconciliation | 2 |
| full | csv|EN|10|test|full_extraction | 2 |
| full | csv|EN|8|test|continuation | 1 |
| full | capture|EN|5|test|reconciliation | 1 |
| full | csv|FR|6|test|reconciliation | 2 |
| full | csv|FR|3|test|full_extraction | 2 |
| full | pdf|EN|4|test|qa | 5 |
| full | capture|FR|6|test|continuation | 1 |
| full | csv|EN|2|test|full_extraction | 2 |
| full | pdf|EN|10|test|full_extraction | 2 |
| full | pdf|EN|10|test|qa | 4 |
| full | pdf|EN|10|test|reconciliation | 2 |
| full | capture|EN|8|test|reconciliation | 3 |
| full | capture|EN|2|test|continuation | 1 |
| full | capture|FR|9|test|full_extraction | 1 |
| full | capture|FR|3|test|full_extraction | 1 |
| full | capture|EN|10|test|summary_only | 1 |
| full | pdf|EN|2|test|reconciliation | 2 |
| full | pdf|EN|2|test|continuation | 2 |
| full | csv|FR|9|test|qa | 3 |
| full | capture|EN|7|test|full_extraction | 1 |
| full | csv|EN|5|test|continuation | 3 |
| full | pdf|EN|11|test|full_extraction | 2 |
| full | capture|FR|9|test|reconciliation | 1 |
| full | csv|EN|11|test|continuation | 2 |
| full | pdf|FR|9|test|full_extraction | 3 |
| full | csv|EN|11|test|full_extraction | 2 |
| full | capture|FR|9|test|summary_only | 1 |
| full | capture|EN|5|test|qa | 2 |
| full | csv|FR|6|test|continuation | 2 |
| full | csv|EN|8|test|summary_only | 1 |
| full | pdf|EN|8|test|full_extraction | 2 |
| full | csv|EN|8|test|reconciliation | 1 |
| full | pdf|EN|11|test|reconciliation | 2 |
| full | csv|FR|9|test|summary_only | 2 |
| full | csv|EN|2|test|continuation | 2 |
| full | pdf|EN|7|test|qa | 4 |
| full | pdf|EN|4|test|summary_only | 2 |
| full | capture|EN|2|test|qa | 1 |
| full | csv|EN|5|test|summary_only | 3 |
| full | pdf|FR|3|test|continuation | 3 |
| full | pdf|EN|7|test|reconciliation | 2 |
| full | csv|FR|9|test|full_extraction | 2 |
| full | capture|FR|6|test|reconciliation | 1 |
| full | pdf|FR|6|test|reconciliation | 2 |
| full | csv|EN|7|test|reconciliation | 2 |
| full | capture|EN|2|test|full_extraction | 1 |
| full | pdf|EN|5|test|summary_only | 2 |
| full | pdf|EN|4|test|reconciliation | 2 |
| full | pdf|EN|4|test|continuation | 2 |
| full | pdf|EN|7|test|summary_only | 2 |
| full | pdf|FR|6|test|full_extraction | 2 |
| full | pdf|FR|6|test|summary_only | 2 |
| full | pdf|EN|8|test|summary_only | 2 |
| full | pdf|EN|5|test|full_extraction | 2 |
| full | capture|FR|9|test|qa | 3 |
| full | csv|FR|3|test|reconciliation | 2 |
| full | capture|EN|11|test|full_extraction | 1 |
| full | capture|EN|11|test|summary_only | 1 |
| full | csv|FR|9|test|reconciliation | 2 |
| full | capture|EN|11|test|reconciliation | 1 |
| full | capture|EN|10|test|full_extraction | 1 |
| full | capture|FR|6|test|qa | 3 |
| full | csv|EN|4|test|reconciliation | 1 |
| full | capture|EN|7|test|continuation | 1 |
| full | csv|FR|9|test|continuation | 2 |
| full | capture|EN|5|test|summary_only | 1 |
| full | capture|FR|6|test|summary_only | 1 |
| full | capture|FR|6|test|full_extraction | 1 |
| full | csv|EN|4|test|continuation | 1 |
| full | csv|EN|11|test|summary_only | 2 |
| full | capture|FR|0|test_unseen_layout|reconciliation | 22 |
| full | pdf|FR|0|test_unseen_layout|qa | 45 |
| full | capture|FR|0|test_unseen_layout|full_extraction | 22 |
| full | csv|EN|1|test_unseen_layout|continuation | 22 |
| full | csv|FR|0|test_unseen_layout|full_extraction | 11 |
| full | capture|EN|1|test_unseen_layout|qa | 22 |
| full | capture|EN|1|test_unseen_layout|reconciliation | 11 |
| full | pdf|EN|1|test_unseen_layout|full_extraction | 22 |
| full | pdf|EN|1|test_unseen_layout|qa | 45 |
| full | capture|FR|0|test_unseen_layout|summary_only | 22 |
| full | csv|EN|1|test_unseen_layout|summary_only | 22 |
| full | pdf|EN|1|test_unseen_layout|continuation | 22 |
| full | csv|FR|0|test_unseen_layout|continuation | 11 |
| full | csv|EN|1|test_unseen_layout|full_extraction | 22 |
| full | csv|EN|1|test_unseen_layout|reconciliation | 22 |
| full | capture|FR|0|test_unseen_layout|continuation | 22 |
| full | capture|FR|0|test_unseen_layout|qa | 45 |
| full | capture|EN|1|test_unseen_layout|full_extraction | 11 |
| full | pdf|EN|1|test_unseen_layout|reconciliation | 22 |
| full | csv|FR|0|test_unseen_layout|reconciliation | 11 |
| full | csv|EN|1|test_unseen_layout|qa | 45 |
| full | capture|EN|1|test_unseen_layout|summary_only | 11 |
| full | pdf|FR|0|test_unseen_layout|summary_only | 22 |
| full | csv|FR|0|test_unseen_layout|summary_only | 11 |
| full | csv|FR|0|test_unseen_layout|qa | 22 |
| full | pdf|EN|1|test_unseen_layout|summary_only | 22 |
| full | pdf|FR|0|test_unseen_layout|reconciliation | 22 |
| full | pdf|FR|0|test_unseen_layout|full_extraction | 22 |
| full | pdf|FR|0|test_unseen_layout|continuation | 22 |
| full | capture|EN|1|test_unseen_layout|continuation | 11 |
| core300 | pdf|FR|3|test|summary_only | 1 |
| core300 | pdf|FR|9|test|continuation | 1 |
| core300 | csv|EN|5|test|qa | 2 |
| core300 | capture|EN|8|test|full_extraction | 1 |
| core300 | pdf|EN|10|test|continuation | 1 |
| core300 | csv|EN|7|test|summary_only | 1 |
| core300 | csv|FR|3|test|continuation | 1 |
| core300 | csv|EN|2|test|summary_only | 1 |
| core300 | pdf|EN|10|test|summary_only | 1 |
| core300 | pdf|EN|4|test|full_extraction | 1 |
| core300 | capture|EN|4|test|qa | 1 |
| core300 | pdf|EN|2|test|full_extraction | 1 |
| core300 | pdf|EN|11|test|qa | 1 |
| core300 | pdf|EN|11|test|continuation | 1 |
| core300 | capture|EN|4|test|continuation | 1 |
| core300 | pdf|EN|5|test|qa | 1 |
| core300 | capture|FR|3|test|qa | 1 |
| core300 | csv|EN|10|test|reconciliation | 1 |
| core300 | capture|EN|11|test|qa | 1 |
| core300 | csv|EN|2|test|qa | 1 |
| core300 | csv|FR|6|test|full_extraction | 1 |
| core300 | pdf|EN|11|test|summary_only | 1 |
| core300 | csv|EN|11|test|qa | 1 |
| core300 | capture|EN|4|test|summary_only | 1 |
| core300 | csv|EN|2|test|reconciliation | 1 |
| core300 | pdf|FR|9|test|summary_only | 1 |
| core300 | capture|EN|4|test|full_extraction | 1 |
| core300 | csv|EN|7|test|qa | 1 |
| core300 | capture|EN|4|test|reconciliation | 1 |
| core300 | csv|EN|4|test|qa | 1 |
| core300 | csv|FR|6|test|summary_only | 1 |
| core300 | pdf|FR|6|test|qa | 1 |
| core300 | pdf|EN|5|test|reconciliation | 1 |
| core300 | csv|FR|6|test|reconciliation | 1 |
| core300 | csv|FR|3|test|full_extraction | 1 |
| core300 | csv|FR|3|test|summary_only | 1 |
| core300 | csv|EN|2|test|full_extraction | 1 |
| core300 | pdf|EN|10|test|reconciliation | 1 |
| core300 | pdf|FR|3|test|qa | 2 |
| core300 | pdf|FR|9|test|qa | 1 |
| core300 | pdf|FR|3|test|reconciliation | 1 |
| core300 | pdf|EN|2|test|summary_only | 1 |
| core300 | pdf|EN|2|test|reconciliation | 1 |
| core300 | pdf|EN|4|test|qa | 1 |
| core300 | csv|EN|5|test|full_extraction | 1 |
| core300 | csv|EN|8|test|qa | 1 |
| core300 | capture|EN|8|test|qa | 1 |
| core300 | pdf|EN|11|test|full_extraction | 1 |
| core300 | csv|EN|10|test|full_extraction | 1 |
| core300 | pdf|EN|7|test|full_extraction | 1 |
| core300 | csv|EN|11|test|reconciliation | 1 |
| core300 | csv|EN|11|test|continuation | 1 |
| core300 | pdf|EN|2|test|qa | 1 |
| core300 | capture|EN|5|test|qa | 1 |
| core300 | pdf|EN|10|test|qa | 1 |
| core300 | pdf|EN|11|test|reconciliation | 1 |
| core300 | csv|FR|9|test|qa | 1 |
| core300 | pdf|EN|4|test|summary_only | 1 |
| core300 | csv|EN|5|test|continuation | 1 |
| core300 | csv|FR|9|test|full_extraction | 1 |
| core300 | csv|EN|7|test|full_extraction | 1 |
| core300 | csv|EN|7|test|reconciliation | 1 |
| core300 | csv|EN|7|test|continuation | 1 |
| core300 | pdf|FR|9|test|reconciliation | 1 |
| core300 | capture|EN|8|test|continuation | 1 |
| core300 | pdf|EN|10|test|full_extraction | 1 |
| core300 | pdf|EN|7|test|reconciliation | 1 |
| core300 | pdf|EN|5|test|full_extraction | 1 |
| core300 | pdf|EN|5|test|continuation | 1 |
| core300 | csv|EN|10|test|qa | 1 |
| core300 | csv|EN|10|test|continuation | 1 |
| core300 | csv|FR|3|test|reconciliation | 1 |
| core300 | capture|EN|8|test|reconciliation | 1 |
| core300 | pdf|FR|9|test|full_extraction | 1 |
| core300 | pdf|EN|5|test|summary_only | 1 |
| core300 | pdf|FR|3|test|continuation | 1 |
| core300 | pdf|EN|7|test|qa | 1 |
| core300 | csv|FR|3|test|qa | 1 |
| core300 | pdf|EN|7|test|continuation | 1 |
| core300 | pdf|FR|3|test|full_extraction | 1 |
| core300 | pdf|EN|8|test|qa | 1 |
| core300 | pdf|EN|4|test|reconciliation | 1 |
| core300 | pdf|EN|4|test|continuation | 1 |
| core300 | csv|FR|9|test|continuation | 1 |
| core300 | csv|EN|5|test|reconciliation | 1 |
| core300 | capture|EN|7|test|qa | 1 |
| core300 | capture|FR|6|test|qa | 1 |
| core300 | pdf|EN|2|test|continuation | 1 |
| core300 | capture|FR|9|test|qa | 1 |
| core300 | csv|FR|6|test|qa | 1 |
| core300 | csv|FR|6|test|continuation | 1 |
| core300 | capture|EN|10|test|qa | 1 |
| core300 | csv|FR|9|test|summary_only | 1 |
| core300 | capture|EN|8|test|summary_only | 1 |
| core300 | csv|EN|11|test|full_extraction | 1 |
| core300 | csv|EN|5|test|summary_only | 1 |
| core300 | csv|FR|9|test|reconciliation | 1 |
| core300 | csv|EN|2|test|continuation | 1 |
| core300 | csv|EN|10|test|summary_only | 1 |
| core300 | csv|EN|11|test|summary_only | 1 |
| core300 | pdf|FR|0|test_unseen_layout|qa | 13 |
| core300 | pdf|EN|1|test_unseen_layout|full_extraction | 7 |
| core300 | pdf|EN|1|test_unseen_layout|qa | 13 |
| core300 | csv|EN|1|test_unseen_layout|summary_only | 7 |
| core300 | capture|FR|0|test_unseen_layout|qa | 13 |
| core300 | pdf|EN|1|test_unseen_layout|continuation | 7 |
| core300 | capture|FR|0|test_unseen_layout|reconciliation | 7 |
| core300 | csv|FR|0|test_unseen_layout|reconciliation | 3 |
| core300 | csv|EN|1|test_unseen_layout|qa | 13 |
| core300 | capture|EN|1|test_unseen_layout|qa | 7 |
| core300 | csv|EN|1|test_unseen_layout|full_extraction | 7 |
| core300 | csv|FR|0|test_unseen_layout|qa | 7 |
| core300 | capture|EN|1|test_unseen_layout|full_extraction | 3 |
| core300 | capture|FR|0|test_unseen_layout|continuation | 7 |
| core300 | csv|EN|1|test_unseen_layout|continuation | 7 |
| core300 | pdf|EN|1|test_unseen_layout|reconciliation | 7 |
| core300 | capture|EN|1|test_unseen_layout|reconciliation | 3 |
| core300 | pdf|FR|0|test_unseen_layout|reconciliation | 6 |
| core300 | pdf|FR|0|test_unseen_layout|full_extraction | 6 |
| core300 | csv|FR|0|test_unseen_layout|summary_only | 3 |
| core300 | pdf|EN|1|test_unseen_layout|summary_only | 7 |
| core300 | capture|EN|1|test_unseen_layout|summary_only | 3 |
| core300 | csv|EN|1|test_unseen_layout|reconciliation | 7 |
| core300 | capture|FR|0|test_unseen_layout|summary_only | 7 |
| core300 | csv|FR|0|test_unseen_layout|full_extraction | 3 |
| core300 | csv|FR|0|test_unseen_layout|continuation | 3 |
| core300 | pdf|FR|0|test_unseen_layout|continuation | 6 |
| core300 | pdf|FR|0|test_unseen_layout|summary_only | 6 |
| core300 | capture|FR|0|test_unseen_layout|full_extraction | 7 |
| core300 | capture|EN|1|test_unseen_layout|continuation | 3 |
| cat | test_unseen_city | 1250 |
| cat | test_unseen_chain | 1250 |
| cat | test_fr_qc | 1250 |
| cat | not_in_db_control | 1250 |

## Sanity check

```json
{
  "full": {
    "gold": {
      "json_valid": 1.0,
      "field_exact": 1.0,
      "row_recall": 1.0,
      "row_precision": 1.0,
      "abstention_correct": 1.0,
      "balance_roll_pass": 1.0,
      "hallucination_rate": 0.0,
      "answer_reason_exact": 1.0
    },
    "empty": {
      "json_valid": 0.0,
      "field_exact": 0.0,
      "row_recall": 0.0,
      "row_precision": 0.0,
      "abstention_correct": 0.0,
      "balance_roll_pass": 0.0,
      "answer_reason_exact": 0.0,
      "hallucination_rate": null
    },
    "null_everywhere": {
      "json_valid": 1.0,
      "field_exact": 0.004,
      "row_recall": 0.0,
      "row_precision": 0.0,
      "abstention_correct": 0.0,
      "balance_roll_pass": 0.0,
      "answer_reason_exact": 0.9920792079207921,
      "hallucination_rate": null
    }
  },
  "core300": {
    "gold": {
      "json_valid": 1.0,
      "field_exact": 1.0,
      "abstention_correct": 1.0,
      "hallucination_rate": 0.0,
      "row_recall": 1.0,
      "row_precision": 1.0,
      "answer_reason_exact": 1.0,
      "balance_roll_pass": 1.0
    },
    "empty": {
      "json_valid": 0.0,
      "field_exact": 0.0,
      "abstention_correct": 0.0,
      "row_recall": 0.0,
      "row_precision": 0.0,
      "answer_reason_exact": 0.0,
      "balance_roll_pass": 0.0,
      "hallucination_rate": null
    },
    "null_everywhere": {
      "json_valid": 1.0,
      "field_exact": 0.0033333333333333335,
      "abstention_correct": 0.0,
      "row_recall": 0.0,
      "row_precision": 0.0,
      "answer_reason_exact": 0.9932432432432432,
      "balance_roll_pass": 0.0,
      "hallucination_rate": null
    }
  },
  "cat": {
    "gold": {
      "l2_accuracy": 1.0,
      "l3_accuracy": 1.0,
      "json_valid": 1.0,
      "hallucination_rate": null,
      "l2_macro_f1": 1.0,
      "l3_macro_f1": 1.0
    },
    "empty": {
      "l2_accuracy": 0.0,
      "l3_accuracy": 0.0,
      "json_valid": 0.0,
      "hallucination_rate": null,
      "l2_macro_f1": 0.0,
      "l3_macro_f1": 0.0
    },
    "null_everywhere": {
      "l2_accuracy": 0.0,
      "l3_accuracy": 0.0,
      "json_valid": 0.0,
      "hallucination_rate": null,
      "l2_macro_f1": 0.0,
      "l3_macro_f1": 0.0
    }
  },
  "accuracy_endpoints_pass": true
}
```

## Limitations

All inputs are synthetic. The benchmark uses the same generator as future fine-tune training data. It measures generator agreement, not real-bank performance. The categorizer labels use weak supervision and prior review informed its test slices. LLM release review found one omission in 30 examples; capture signs are often illegible. Unseen-layout evidence comes from only two families. Both extraction few-shots come from one EN PDF layout; categorization uses no few-shots. Layout and language are correlated. Correlated examples are grouped by statement or repetition group for bootstrap intervals. Intervals use 400 clustered percentile resamples (200 for macro-F1); small groups yield unstable intervals. Unavailable hallucination metrics have null values and zero eligible examples, never passes. Hallucination is a normalized value substring diagnostic, not semantic entailment; QA and reconciliation answers are excluded. Null-everywhere baseline is reported above; hallucination is unavailable when no non-null values are emitted, including invalid JSON. Strict JSON validity is separate from extracted-object schema validity. Non-streaming adapters cannot measure time to first token. Anthropic has no seed setting. Provider schema support is configured explicitly; prompt mode uses the same schema in the prompt. Registry identity/license/price evidence is recorded in bench/models.yaml; OpenRouter calls, when present, are recorded separately from local runs. Local tuning and run caveats are in bench/LOCAL_RUNTIME.md.
