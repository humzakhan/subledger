# bench-v1

Stub runs are plumbing evidence only and are excluded below. Empty leaderboard means no production results.

| Model | Set | Status | Completed | Errors | Test | Unseen layout | Headline split macro / cat L3 | Row recall | Row precision | Hallucination | Strict JSON | Extracted JSON | Mean seconds/example | USD |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| deepseek-v4.1-flash-openrouter | core300 | INCOMPLETE: unranked | 2/300 | 3 | 0.0 | 0.006863506863506863 | suppressed | 0.009900990099009901 | 0.009900990099009901 | 0.0 | 0.006666666666666667 | 0.006666666666666667 | 6.010 | 0.000871853 (unknown: 5) |
| gpt-6-luna-openrouter | cat-1k (subset) | complete | 1000/1000 | 0 | N/A | N/A | 0.831 | N/A | N/A | N/A | 1.0 | 1.0 | 2.688 | 0.0693233550 (unknown: 0) |
| gpt-6-luna-openrouter | core300 | complete | 300/300 | 0 | 0.8465398076351758 | 0.8566066942668769 | 0.8515732509510263 | 0.9801980198019802 | 0.9734473447344735 | 0.00033112582781456954 | 0.9966666666666667 | 0.9966666666666667 | 14.270 | 0.1306030125 (unknown: 1) |
| gpt-oss-120b-openrouter | cat-1k (subset) | INCOMPLETE: unranked | 600/1000 | 2 | N/A | N/A | suppressed | N/A | N/A | N/A | 0.6 | 0.6 | 3.805 | 0.22063095 (unknown: 12) |
| gpt-oss-120b-openrouter | core300 | complete | 300/300 | 0 | 0.8099020717467166 | 0.7903514235904824 | 0.8001267476685995 | 0.9665841584158416 | 0.9605760576057606 | 0.0007893546131380856 | 1.0 | 1.0 | 14.944 | 0.08158041 (unknown: 1) |
| gpt-oss-20b-openrouter | cat-1k (subset) | INCOMPLETE: unranked | 669/1000 | 0 | N/A | N/A | suppressed | N/A | N/A | N/A | 0.667 | 0.668 | 4.371 | 0.084508992 (unknown: 0) |
| gpt-oss-20b-openrouter | core300 | complete | 300/300 | 0 | 0.7924976672527178 | 0.8148381212695252 | 0.8036678942611215 | 0.759000900090009 | 0.7522502250225023 | 6.789327177676691e-05 | 1.0 | 1.0 | 12.136 | 0.032906664 (unknown: 0) |
| qwen3.5-4b-instruct | cat-1k (subset) | complete | 1000/1000 | 0 | N/A | N/A | 0.422 | N/A | N/A | N/A | 1.0 | 1.0 | 0.260 | 0 (unknown: 0) |
| qwen3.5-4b-instruct | full | complete | 1000/1000 | 0 | 0.4445199514698395 | 0.5308466451397623 | 0.48768329830480095 | 0.6872521082383468 | 0.681391128409477 | 0.003934542387431263 | 0.948 | 0.993 | 6.856 | 0 (unknown: 0) |
| qwen3.5-9b-instruct | full | INCOMPLETE: unranked | 104/1000 | 0 | 0.09578795432472884 | 0.07364776330377276 | suppressed | 0.08868501529051988 | 0.08493188768418126 | 0.0017647058823529412 | 0.101 | 0.103 | 12.372 | 0 (unknown: 0) |

## Recorded tokens per example

Endpoint-reported usage from returned responses, including malformed JSON. Unknown usage is excluded, never replaced with zero. Retry attempts without returned usage are not included. P95 uses nearest rank. Prompt usage includes the full prompt, even when local prefix caching accelerates processing. These are usage measurements, not API price estimates.

| Model | Set | Prompt known/missing | Prompt mean / median / P95 | Completion known/missing | Completion mean / median / P95 | Total known prompt / completion |
| --- | --- | --- | --- | --- | --- | --- |
| deepseek-v4.1-flash-openrouter | core300 | 2/3 | 4793.50 / 4793.50 / 4864.00 | 2/3 | 587.50 / 587.50 / 1135.00 | 9587 / 1175 |
| gpt-6-luna-openrouter | cat-1k (subset) | 1000/0 | 11459.51 / 11459.00 / 11467.00 | 1000/0 | 22.54 / 23.00 / 27.00 | 11459506 / 22535 |
| gpt-6-luna-openrouter | core300 | 300/0 | 4703.03 / 4699.50 / 5044.00 | 300/0 | 567.15 / 275.00 / 2104.00 | 1410908 / 170145 |
| gpt-oss-120b-openrouter | cat-1k (subset) | 600/2 | 11524.48 / 11524.00 / 11531.00 | 600/2 | 122.13 / 117.00 / 173.00 | 6914685 / 73280 |
| gpt-oss-120b-openrouter | core300 | 300/0 | 4771.39 / 4764.00 / 5108.00 | 300/0 | 715.52 / 433.00 / 2471.00 | 1431417 / 214655 |
| gpt-oss-20b-openrouter | cat-1k (subset) | 669/0 | 11524.27 / 11524.00 / 11531.00 | 669/0 | 124.09 / 96.00 / 252.00 | 7709737 / 83019 |
| gpt-oss-20b-openrouter | core300 | 300/0 | 4771.39 / 4764.00 / 5108.00 | 300/0 | 644.05 / 231.00 / 2472.00 | 1431417 / 193215 |
| qwen3.5-4b-instruct | cat-1k (subset) | 1000/0 | 11000.96 / 11000.00 / 11011.00 | 1000/0 | 19.51 / 20.00 / 24.00 | 11000956 / 19508 |
| qwen3.5-4b-instruct | full | 1000/0 | 5630.91 / 5616.00 / 6111.00 | 1000/0 | 858.89 / 496.00 / 2829.00 | 5630913 / 858894 |
| qwen3.5-9b-instruct | full | 104/0 | 5643.00 / 5621.00 / 6118.00 | 104/0 | 1090.94 / 378.50 / 3704.00 | 586872 / 113458 |

## OpenRouter campaign spend

Actual returned usage costs; unresolved attempts retain their full reservation. The shared admission cap is $9 including pending/unknown exposure.

| Model | Actual USD | Unresolved attempts | Reserved USD for unresolved attempts |
| --- | --- | --- | --- |
| deepseek-v4.1-flash-openrouter | 0.000871853 | 13 | 0.054533388 |
| gpt-6-luna-openrouter | 0.1999263675 | 1 | 0.003294125 |
| gpt-oss-120b-openrouter | 0.31358673 | 42 | 0.12842568 |
| gpt-oss-20b-openrouter | 0.122150394 | 6 | 0.010092726 |
| TOTAL | 0.6365353445 | | |

## deepseek-v4.1-flash-openrouter-core300

| Slice | Metric | Value | 95% CI | N |
| --- | --- | --- | --- | --- |
| all | json_valid | 0.0067 | [0.0, 0.016722408026755852] | 300 |
| all | field_exact | 0.0045 | [0.0, 0.013071895424836602] | 300 |
| all | abstention_correct | 0.0000 | [0.0, 0.0] | 149 |
| all | row_recall | 0.0099 | [0.0, 0.03] | 101 |
| all | row_precision | 0.0099 | [0.0, 0.03] | 101 |
| all | answer_reason_exact | 0.0000 | [0.0, 0.0] | 148 |
| all | balance_roll_pass | 0.0000 | [0.0, 0.0] | 39 |
| all | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| all | strict_json_valid | 0.0067 | [0.0, 0.016722408026755852] | 300 |
| all | extracted_json_valid | 0.0067 | [0.0, 0.016722408026755852] | 300 |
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
| task=continuation | json_valid | 0.0196 | [0.0, 0.0784313725490196] | 51 |
| task=continuation | field_exact | 0.0070 | [0.0, 0.02815485168426345] | 51 |
| task=continuation | row_recall | 0.0200 | [0.0, 0.06] | 50 |
| task=continuation | row_precision | 0.0200 | [0.0, 0.06] | 50 |
| task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| task=continuation | strict_json_valid | 0.0196 | [0.0, 0.0784313725490196] | 51 |
| task=continuation | extracted_json_valid | 0.0196 | [0.0, 0.0784313725490196] | 51 |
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
| language=EN | json_valid | 0.0116 | [0.0, 0.029585798816568046] | 173 |
| language=EN | field_exact | 0.0079 | [0.0, 0.023121387283236993] | 173 |
| language=EN | answer_reason_exact | 0.0000 | [0.0, 0.0] | 84 |
| language=EN | row_recall | 0.0169 | [0.0, 0.05263157894736842] | 59 |
| language=EN | row_precision | 0.0169 | [0.0, 0.05263157894736842] | 59 |
| language=EN | abstention_correct | 0.0000 | [0.0, 0.0] | 85 |
| language=EN | balance_roll_pass | 0.0000 | [0.0, 0.0] | 25 |
| language=EN | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| language=EN | strict_json_valid | 0.0116 | [0.0, 0.029585798816568046] | 173 |
| language=EN | extracted_json_valid | 0.0116 | [0.0, 0.029585798816568046] | 173 |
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
| format=capture | field_exact | 0.0047 | [0.0, 0.014553014553014554] | 77 |
| format=capture | row_recall | 0.0435 | [0.0, 0.13043478260869565] | 23 |
| format=capture | row_precision | 0.0435 | [0.0, 0.13043478260869565] | 23 |
| format=capture | abstention_correct | 0.0000 | [0.0, 0.0] | 37 |
| format=capture | answer_reason_exact | 0.0000 | [0.0, 0.0] | 41 |
| format=capture | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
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
| split=test_unseen_layout | json_valid | 0.0101 | [0.0, 0.025380710659898477] | 198 |
| split=test_unseen_layout | field_exact | 0.0069 | [0.0, 0.018315018315018316] | 198 |
| split=test_unseen_layout | answer_reason_exact | 0.0000 | [0.0, 0.0] | 99 |
| split=test_unseen_layout | row_recall | 0.0154 | [0.0, 0.046875] | 65 |
| split=test_unseen_layout | row_precision | 0.0154 | [0.0, 0.046875] | 65 |
| split=test_unseen_layout | abstention_correct | 0.0000 | [0.0, 0.0] | 99 |
| split=test_unseen_layout | balance_roll_pass | 0.0000 | [0.0, 0.0] | 23 |
| split=test_unseen_layout | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| split=test_unseen_layout | strict_json_valid | 0.0101 | [0.0, 0.025380710659898477] | 198 |
| split=test_unseen_layout | extracted_json_valid | 0.0101 | [0.0, 0.025380710659898477] | 198 |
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
| layout=1 | field_exact | 0.0135 | [0.0, 0.03920118343195266] | 101 |
| layout=1 | row_recall | 0.0303 | [0.0, 0.09090909090909091] | 33 |
| layout=1 | row_precision | 0.0303 | [0.0, 0.09090909090909091] | 33 |
| layout=1 | abstention_correct | 0.0000 | [0.0, 0.0] | 51 |
| layout=1 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 14 |
| layout=1 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 50 |
| layout=1 | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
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
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.1197 | [0.0, 0.358974358974359] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.3333 | [0.0, 1.0] | 3 |

## gpt-6-luna-openrouter-cat

| Slice | Metric | Value | 95% CI | N |
| --- | --- | --- | --- | --- |
| all | l2_accuracy | 0.9010 | [0.8660194174757282, 0.9322548028311426] | 1000 |
| all | l3_accuracy | 0.8310 | [0.7869822485207101, 0.8708708708708709] | 1000 |
| all | json_valid | 1.0000 | [1.0, 1.0] | 1000 |
| all | l2_macro_f1 | 0.9111 | [0.8615979972835569, 0.9365990572793962] | 1000 |
| all | l3_macro_f1 | 0.7923 | [0.7524744648821817, 0.8456577461326331] | 1000 |
| all | strict_json_valid | 1.0000 | [1.0, 1.0] | 1000 |
| all | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1000 |
| joint:split=not_in_db_control | l2_accuracy | 0.9280 | [0.8892988929889298, 0.9631147540983607] | 250 |
| joint:split=not_in_db_control | l3_accuracy | 0.8760 | [0.8185654008438819, 0.9311740890688259] | 250 |
| joint:split=not_in_db_control | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=not_in_db_control | l2_macro_f1 | 0.9121 | [0.8481055257396831, 0.9733393774183057] | 250 |
| joint:split=not_in_db_control | l3_macro_f1 | 0.8248 | [0.7391882703261068, 0.9018832002894906] | 250 |
| joint:split=not_in_db_control | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=not_in_db_control | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=not_in_db_control | l2_accuracy | 0.9280 | [0.8892988929889298, 0.9631147540983607] | 250 |
| split=not_in_db_control | l3_accuracy | 0.8760 | [0.8185654008438819, 0.9311740890688259] | 250 |
| split=not_in_db_control | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=not_in_db_control | l2_macro_f1 | 0.9121 | [0.8481055257396831, 0.9733393774183057] | 250 |
| split=not_in_db_control | l3_macro_f1 | 0.8248 | [0.7391882703261068, 0.9018832002894906] | 250 |
| split=not_in_db_control | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=not_in_db_control | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_fr_qc | l2_accuracy | 0.8920 | [0.8309859154929577, 0.9475982532751092] | 250 |
| joint:split=test_fr_qc | l3_accuracy | 0.8360 | [0.758893280632411, 0.9008264462809917] | 250 |
| joint:split=test_fr_qc | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_fr_qc | l2_macro_f1 | 0.9016 | [0.8155022144406899, 0.9613969267948507] | 250 |
| joint:split=test_fr_qc | l3_macro_f1 | 0.8505 | [0.7616057488667068, 0.9136816544845136] | 250 |
| joint:split=test_fr_qc | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_fr_qc | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_fr_qc | l2_accuracy | 0.8920 | [0.8309859154929577, 0.9475982532751092] | 250 |
| split=test_fr_qc | l3_accuracy | 0.8360 | [0.758893280632411, 0.9008264462809917] | 250 |
| split=test_fr_qc | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_fr_qc | l2_macro_f1 | 0.9016 | [0.8155022144406899, 0.9613969267948507] | 250 |
| split=test_fr_qc | l3_macro_f1 | 0.8505 | [0.7616057488667068, 0.9136816544845136] | 250 |
| split=test_fr_qc | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_fr_qc | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_unseen_chain | l2_accuracy | 0.8120 | [0.6827309236947792, 0.9140625] | 250 |
| joint:split=test_unseen_chain | l3_accuracy | 0.6960 | [0.5368852459016393, 0.8225255972696246] | 250 |
| joint:split=test_unseen_chain | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_unseen_chain | l2_macro_f1 | 0.6504 | [0.4649213791796912, 0.8100307258296465] | 250 |
| joint:split=test_unseen_chain | l3_macro_f1 | 0.5443 | [0.424499980083534, 0.71597361914104] | 250 |
| joint:split=test_unseen_chain | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_unseen_chain | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_unseen_chain | l2_accuracy | 0.8120 | [0.6827309236947792, 0.9140625] | 250 |
| split=test_unseen_chain | l3_accuracy | 0.6960 | [0.5368852459016393, 0.8225255972696246] | 250 |
| split=test_unseen_chain | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_unseen_chain | l2_macro_f1 | 0.6504 | [0.4649213791796912, 0.8100307258296465] | 250 |
| split=test_unseen_chain | l3_macro_f1 | 0.5443 | [0.424499980083534, 0.71597361914104] | 250 |
| split=test_unseen_chain | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_unseen_chain | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_unseen_city | l2_accuracy | 0.9720 | [0.94921875, 0.9920318725099602] | 250 |
| joint:split=test_unseen_city | l3_accuracy | 0.9160 | [0.8825910931174089, 0.94921875] | 250 |
| joint:split=test_unseen_city | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_unseen_city | l2_macro_f1 | 0.9792 | [0.9384690982737646, 0.994458948744663] | 250 |
| joint:split=test_unseen_city | l3_macro_f1 | 0.8496 | [0.8120245469309464, 0.9199264648054859] | 250 |
| joint:split=test_unseen_city | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_unseen_city | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_unseen_city | l2_accuracy | 0.9720 | [0.94921875, 0.9920318725099602] | 250 |
| split=test_unseen_city | l3_accuracy | 0.9160 | [0.8825910931174089, 0.94921875] | 250 |
| split=test_unseen_city | json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_unseen_city | l2_macro_f1 | 0.9792 | [0.9384690982737646, 0.994458948744663] | 250 |
| split=test_unseen_city | l3_macro_f1 | 0.8496 | [0.8120245469309464, 0.9199264648054859] | 250 |
| split=test_unseen_city | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_unseen_city | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |

## gpt-6-luna-openrouter-core300

| Slice | Metric | Value | 95% CI | N |
| --- | --- | --- | --- | --- |
| all | json_valid | 0.9967 | [0.98989898989899, 1.0] | 300 |
| all | field_exact | 0.8532 | [0.8233522617440063, 0.8851168011247356] | 300 |
| all | abstention_correct | 0.5436 | [0.45769237810760305, 0.6161958846522605] | 149 |
| all | hallucination_rate | 0.0003 | [0.0, 0.0010067114093959733] | 151 |
| all | row_recall | 0.9802 | [0.9504950495049505, 1.0] | 101 |
| all | row_precision | 0.9734 | [0.9436893203883495, 0.9962196219621963] | 101 |
| all | answer_reason_exact | 0.1757 | [0.11920529801324503, 0.22972972972972974] | 148 |
| all | balance_roll_pass | 0.9744 | [0.9230769230769231, 1.0] | 39 |
| all | strict_json_valid | 0.9967 | [0.98989898989899, 1.0] | 300 |
| all | extracted_json_valid | 0.9967 | [0.98989898989899, 1.0] | 300 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| format=pdf | json_valid | 0.9917 | [0.9743589743589743, 1.0] | 120 |
| format=pdf | field_exact | 0.8504 | [0.7946707635662368, 0.903071706187271] | 120 |
| format=pdf | abstention_correct | 0.6063 | [0.5027777777777778, 0.7241379310344828] | 58 |
| format=pdf | hallucination_rate | 0.0000 | [0.0, 0.0] | 61 |
| format=pdf | row_recall | 0.9762 | [0.926829268292683, 1.0] | 42 |
| format=pdf | row_precision | 0.9762 | [0.926829268292683, 1.0] | 42 |
| format=pdf | balance_roll_pass | 0.9524 | [0.8095238095238095, 1.0] | 21 |
| format=pdf | answer_reason_exact | 0.1379 | [0.05263157894736842, 0.22807017543859648] | 58 |
| format=pdf | strict_json_valid | 0.9917 | [0.9743589743589743, 1.0] | 120 |
| format=pdf | extracted_json_valid | 0.9917 | [0.9743589743589743, 1.0] | 120 |
| task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 50 |
| task=summary_only | field_exact | 0.9664 | [0.941010101010101, 0.9873737373737373] | 50 |
| task=summary_only | abstention_correct | 0.9107 | [0.8125, 0.9786706349206349] | 48 |
| task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 50 |
| task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 50 |
| task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 50 |
| language=FR | json_valid | 1.0000 | [1.0, 1.0] | 127 |
| language=FR | field_exact | 0.8573 | [0.808045137497546, 0.9013454044339455] | 127 |
| language=FR | abstention_correct | 0.5271 | [0.40898617511520735, 0.6450749771062271] | 64 |
| language=FR | hallucination_rate | 0.0008 | [0.0, 0.0025] | 63 |
| language=FR | row_recall | 1.0000 | [1.0, 1.0] | 42 |
| language=FR | row_precision | 0.9976 | [0.9926829268292683, 1.0] | 42 |
| language=FR | answer_reason_exact | 0.1250 | [0.06153846153846154, 0.2153846153846154] | 64 |
| language=FR | balance_roll_pass | 1.0000 | [1.0, 1.0] | 14 |
| language=FR | strict_json_valid | 1.0000 | [1.0, 1.0] | 127 |
| language=FR | extracted_json_valid | 1.0000 | [1.0, 1.0] | 127 |
| layout=3 | json_valid | 1.0000 | [1.0, 1.0] | 12 |
| layout=3 | field_exact | 0.8066 | [0.5641025641025641, 0.9560439560439561] | 12 |
| layout=3 | abstention_correct | 0.5714 | [0.16666666666666666, 0.875] | 7 |
| layout=3 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=3 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=3 | row_precision | 1.0000 | [1.0, 1.0] | 4 |
| layout=3 | answer_reason_exact | 0.3333 | [0.0, 0.6666666666666666] | 6 |
| layout=3 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=3 | strict_json_valid | 1.0000 | [1.0, 1.0] | 12 |
| layout=3 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 12 |
| split=test | json_valid | 0.9902 | [0.9696969696969697, 1.0] | 102 |
| split=test | field_exact | 0.8465 | [0.7909735025922318, 0.897206166919285] | 102 |
| split=test | abstention_correct | 0.5080 | [0.3711484593837535, 0.6343370681605975] | 50 |
| split=test | hallucination_rate | 0.0000 | [0.0, 0.0] | 52 |
| split=test | row_recall | 0.9722 | [0.9142857142857143, 1.0] | 36 |
| split=test | row_precision | 0.9561 | [0.8981818181818182, 0.995085995085995] | 36 |
| split=test | answer_reason_exact | 0.2449 | [0.14285714285714285, 0.3877551020408163] | 49 |
| split=test | balance_roll_pass | 0.9375 | [0.75, 1.0] | 16 |
| split=test | strict_json_valid | 0.9902 | [0.9696969696969697, 1.0] | 102 |
| split=test | extracted_json_valid | 0.9902 | [0.9696969696969697, 1.0] | 102 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | field_exact | 0.2857 | [0.2857142857142857, 0.2857142857142857] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=continuation | field_exact | 0.2649 | [0.23686001851605232, 0.2924964807252311] | 51 |
| task=continuation | row_recall | 0.9800 | [0.94, 1.0] | 50 |
| task=continuation | row_precision | 0.9760 | [0.928, 1.0] | 50 |
| task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | hallucination_rate | 0.0010 | [0.0, 0.0029411764705882353] | 51 |
| task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| layout=9 | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=9 | field_exact | 0.8400 | [0.6911878076261638, 0.9747474747474747] | 11 |
| layout=9 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=9 | row_precision | 1.0000 | [1.0, 1.0] | 4 |
| layout=9 | abstention_correct | 0.3611 | [0.027777777777777776, 0.6944444444444444] | 6 |
| layout=9 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=9 | answer_reason_exact | 0.2000 | [0.0, 0.6] | 5 |
| layout=9 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=9 | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=9 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| format=csv | json_valid | 1.0000 | [1.0, 1.0] | 103 |
| format=csv | field_exact | 0.8606 | [0.8035316679163517, 0.9073151873473654] | 103 |
| format=csv | answer_reason_exact | 0.3265 | [0.20833333333333334, 0.46808510638297873] | 49 |
| format=csv | abstention_correct | 0.5525 | [0.40522875816993464, 0.6755952380952381] | 54 |
| format=csv | hallucination_rate | 0.0000 | [0.0, 0.0] | 54 |
| format=csv | row_recall | 1.0000 | [1.0, 1.0] | 36 |
| format=csv | row_precision | 1.0000 | [1.0, 1.0] | 36 |
| format=csv | balance_roll_pass | 1.0000 | [1.0, 1.0] | 18 |
| format=csv | strict_json_valid | 1.0000 | [1.0, 1.0] | 103 |
| format=csv | extracted_json_valid | 1.0000 | [1.0, 1.0] | 103 |
| task=qa | json_valid | 1.0000 | [1.0, 1.0] | 97 |
| task=qa | field_exact | 0.9897 | [0.96875, 1.0] | 97 |
| task=qa | answer_reason_exact | 0.2680 | [0.1875, 0.3645833333333333] | 97 |
| task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| task=qa | hallucination_rate | N/A | None | 0 |
| task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 97 |
| task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 97 |
| language=EN | json_valid | 0.9942 | [0.9822485207100592, 1.0] | 173 |
| language=EN | field_exact | 0.8502 | [0.806348255458696, 0.8912326676687216] | 173 |
| language=EN | answer_reason_exact | 0.2143 | [0.13253012048192772, 0.3058823529411765] | 84 |
| language=EN | row_recall | 0.9661 | [0.9137931034482759, 1.0] | 59 |
| language=EN | row_precision | 0.9562 | [0.9040752351097179, 0.9966101694915255] | 59 |
| language=EN | abstention_correct | 0.5560 | [0.44761904761904764, 0.6597639055622249] | 85 |
| language=EN | hallucination_rate | 0.0000 | [0.0, 0.0] | 88 |
| language=EN | balance_roll_pass | 0.9600 | [0.88, 1.0] | 25 |
| language=EN | strict_json_valid | 0.9942 | [0.9822485207100592, 1.0] | 173 |
| language=EN | extracted_json_valid | 0.9942 | [0.9822485207100592, 1.0] | 173 |
| layout=5 | json_valid | 1.0000 | [1.0, 1.0] | 12 |
| layout=5 | field_exact | 0.8470 | [0.7244585479879597, 0.9917355371900827] | 12 |
| layout=5 | answer_reason_exact | 0.3333 | [0.0, 0.6666666666666666] | 6 |
| layout=5 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=5 | row_precision | 1.0000 | [1.0, 1.0] | 4 |
| layout=5 | abstention_correct | 0.5000 | [0.16666666666666666, 0.8333333333333334] | 6 |
| layout=5 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=5 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=5 | strict_json_valid | 1.0000 | [1.0, 1.0] | 12 |
| layout=5 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 12 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | field_exact | 0.8382 | [0.8382352941176471, 0.8382352941176471] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_precision | 0.8000 | [0.8, 0.8] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | abstention_correct | 0.3529 | [0.35294117647058826, 0.35294117647058826] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| format=capture | json_valid | 1.0000 | [1.0, 1.0] | 77 |
| format=capture | field_exact | 0.8476 | [0.7824969916423117, 0.9070610536686282] | 77 |
| format=capture | row_recall | 0.9565 | [0.8695652173913043, 1.0] | 23 |
| format=capture | row_precision | 0.9269 | [0.8363636363636364, 0.9877470355731225] | 23 |
| format=capture | abstention_correct | 0.4322 | [0.3216367628132334, 0.5556155660644825] | 37 |
| format=capture | hallucination_rate | 0.0014 | [0.0, 0.004285714285714286] | 36 |
| format=capture | answer_reason_exact | 0.0488 | [0.0, 0.12195121951219512] | 41 |
| format=capture | strict_json_valid | 1.0000 | [1.0, 1.0] | 77 |
| format=capture | extracted_json_valid | 1.0000 | [1.0, 1.0] | 77 |
| task=full_extraction | json_valid | 0.9804 | [0.9215686274509803, 1.0] | 51 |
| task=full_extraction | field_exact | 0.9436 | [0.8865637320036323, 0.9730137718760435] | 51 |
| task=full_extraction | row_recall | 0.9804 | [0.9215686274509803, 1.0] | 51 |
| task=full_extraction | row_precision | 0.9709 | [0.9121212121212121, 0.9980392156862745] | 51 |
| task=full_extraction | abstention_correct | 0.7608 | [0.6715037663417015, 0.8423083519121934] | 49 |
| task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 50 |
| task=full_extraction | balance_roll_pass | 0.9744 | [0.9230769230769231, 1.0] | 39 |
| task=full_extraction | strict_json_valid | 0.9804 | [0.9215686274509803, 1.0] | 51 |
| task=full_extraction | extracted_json_valid | 0.9804 | [0.9215686274509803, 1.0] | 51 |
| layout=8 | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=8 | field_exact | 0.8553 | [0.6598653159894095, 0.9841269841269841] | 7 |
| layout=8 | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| layout=8 | row_precision | 0.8000 | [0.8, 0.8] | 2 |
| layout=8 | abstention_correct | 0.3557 | [0.0, 0.7142857142857143] | 3 |
| layout=8 | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| layout=8 | answer_reason_exact | 0.2500 | [0.0, 0.75] | 4 |
| layout=8 | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=8 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | field_exact | 0.2941 | [0.29411764705882354, 0.29411764705882354] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=10 | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=10 | field_exact | 0.8761 | [0.7139403706688154, 1.0] | 11 |
| layout=10 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=10 | row_precision | 1.0000 | [1.0, 1.0] | 4 |
| layout=10 | abstention_correct | 0.5000 | [0.0, 1.0] | 4 |
| layout=10 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=10 | answer_reason_exact | 0.2000 | [0.0, 0.6] | 5 |
| layout=10 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=10 | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=10 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=7 | json_valid | 1.0000 | [1.0, 1.0] | 10 |
| layout=7 | field_exact | 0.8679 | [0.7266968325791855, 1.0] | 10 |
| layout=7 | abstention_correct | 0.6000 | [0.25, 1.0] | 5 |
| layout=7 | hallucination_rate | 0.0000 | [0.0, 0.0] | 5 |
| layout=7 | answer_reason_exact | 0.2000 | [0.0, 0.6] | 5 |
| layout=7 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=7 | row_precision | 1.0000 | [1.0, 1.0] | 4 |
| layout=7 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=7 | strict_json_valid | 1.0000 | [1.0, 1.0] | 10 |
| layout=7 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 10 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | field_exact | 0.3846 | [0.38461538461538464, 0.38461538461538464] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=2 | json_valid | 1.0000 | [1.0, 1.0] | 10 |
| layout=2 | field_exact | 0.8661 | [0.6613756613756614, 1.0] | 10 |
| layout=2 | abstention_correct | 0.5000 | [0.0, 1.0] | 4 |
| layout=2 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=2 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=2 | row_precision | 1.0000 | [1.0, 1.0] | 4 |
| layout=2 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=2 | answer_reason_exact | 0.5000 | [0.0, 1.0] | 4 |
| layout=2 | strict_json_valid | 1.0000 | [1.0, 1.0] | 10 |
| layout=2 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 10 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| layout=4 | json_valid | 0.9091 | [0.7, 1.0] | 11 |
| layout=4 | field_exact | 0.7722 | [0.5741929303573139, 0.9440559440559441] | 11 |
| layout=4 | row_recall | 0.7500 | [0.25, 1.0] | 4 |
| layout=4 | row_precision | 0.7045 | [0.25, 1.0] | 4 |
| layout=4 | abstention_correct | 0.3889 | [0.05555555555555555, 0.7222222222222222] | 6 |
| layout=4 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| layout=4 | answer_reason_exact | 0.2000 | [0.0, 0.6] | 5 |
| layout=4 | hallucination_rate | 0.0000 | [0.0, 0.0] | 5 |
| layout=4 | strict_json_valid | 0.9091 | [0.7, 1.0] | 11 |
| layout=4 | extracted_json_valid | 0.9091 | [0.7, 1.0] | 11 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=11 | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=11 | field_exact | 0.8566 | [0.7383925324281732, 1.0] | 11 |
| layout=11 | answer_reason_exact | 0.2000 | [0.0, 0.6] | 5 |
| layout=11 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=11 | row_precision | 1.0000 | [1.0, 1.0] | 4 |
| layout=11 | abstention_correct | 0.6389 | [0.3055555555555556, 0.9722222222222222] | 6 |
| layout=11 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=11 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=11 | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=11 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | field_exact | 0.3425 | [0.3424657534246575, 0.3424657534246575] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | field_exact | 0.2740 | [0.273972602739726, 0.273972602739726] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=reconciliation | field_exact | 0.9804 | [0.9411764705882353, 1.0] | 51 |
| task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 51 |
| task=reconciliation | hallucination_rate | N/A | None | 0 |
| task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=6 | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=6 | field_exact | 0.9121 | [0.7948717948717949, 1.0] | 7 |
| layout=6 | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| layout=6 | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| layout=6 | abstention_correct | 0.6667 | [0.0, 1.0] | 3 |
| layout=6 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| layout=6 | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| layout=6 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| layout=6 | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=6 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | field_exact | 0.8485 | [0.8484848484848485, 0.8484848484848485] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 0.1667 | [0.16666666666666666, 0.16666666666666666] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.8356 | [0.8356164383561644, 0.8356164383561644] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.8182 | [0.8181818181818182, 0.8181818181818182] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 0.3333 | [0.3333333333333333, 0.3333333333333333] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0885 | [0.08849557522123894, 0.08849557522123894] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | field_exact | 0.2941 | [0.29411764705882354, 0.29411764705882354] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | field_exact | 0.3846 | [0.38461538461538464, 0.38461538461538464] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | field_exact | 0.2603 | [0.2602739726027397, 0.2602739726027397] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_precision | 0.8000 | [0.8, 0.8] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | field_exact | 0.2381 | [0.23809523809523808, 0.23809523809523808] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | field_exact | 0.3425 | [0.3424657534246575, 0.3424657534246575] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | field_exact | 0.9091 | [0.9090909090909091, 0.9090909090909091] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | field_exact | 0.2941 | [0.29411764705882354, 0.29411764705882354] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | field_exact | 0.2941 | [0.29411764705882354, 0.29411764705882354] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | field_exact | 0.3846 | [0.38461538461538464, 0.38461538461538464] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | field_exact | 0.3836 | [0.3835616438356164, 0.3835616438356164] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | field_exact | 0.2381 | [0.23809523809523808, 0.23809523809523808] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | field_exact | 0.3846 | [0.38461538461538464, 0.38461538461538464] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | field_exact | 0.7222 | [0.7222222222222222, 0.7222222222222222] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | field_exact | 0.8889 | [0.8888888888888888, 0.8888888888888888] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | abstention_correct | 0.7143 | [0.7142857142857143, 0.7142857142857143] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.9912 | [0.9911504424778761, 0.9911504424778761] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.8333 | [0.8333333333333334, 0.8333333333333334] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | field_exact | 0.7222 | [0.7222222222222222, 0.7222222222222222] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | field_exact | 0.4231 | [0.4230769230769231, 0.4230769230769231] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.1538 | [0.0, 0.38461538461538464] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| layout=0 | json_valid | 1.0000 | [1.0, 1.0] | 97 |
| layout=0 | field_exact | 0.8615 | [0.80958124514037, 0.9154441800864277] | 97 |
| layout=0 | answer_reason_exact | 0.1020 | [0.02127659574468085, 0.1875] | 49 |
| layout=0 | row_recall | 1.0000 | [1.0, 1.0] | 32 |
| layout=0 | row_precision | 0.9969 | [0.9903225806451613, 1.0] | 32 |
| layout=0 | abstention_correct | 0.5326 | [0.41508318070818073, 0.6541447682752031] | 48 |
| layout=0 | hallucination_rate | 0.0010 | [0.0, 0.004081632653061225] | 48 |
| layout=0 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 9 |
| layout=0 | strict_json_valid | 1.0000 | [1.0, 1.0] | 97 |
| layout=0 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 97 |
| split=test_unseen_layout | json_valid | 1.0000 | [1.0, 1.0] | 198 |
| split=test_unseen_layout | field_exact | 0.8566 | [0.8152274000759936, 0.8958104518997085] | 198 |
| split=test_unseen_layout | answer_reason_exact | 0.1414 | [0.07291666666666667, 0.21] | 99 |
| split=test_unseen_layout | row_recall | 0.9846 | [0.953125, 1.0] | 65 |
| split=test_unseen_layout | row_precision | 0.9831 | [0.9484375, 1.0] | 65 |
| split=test_unseen_layout | abstention_correct | 0.5615 | [0.4889155982905983, 0.6529492843925834] | 99 |
| split=test_unseen_layout | balance_roll_pass | 1.0000 | [1.0, 1.0] | 23 |
| split=test_unseen_layout | hallucination_rate | 0.0005 | [0.0, 0.002] | 99 |
| split=test_unseen_layout | strict_json_valid | 1.0000 | [1.0, 1.0] | 198 |
| split=test_unseen_layout | extracted_json_valid | 1.0000 | [1.0, 1.0] | 198 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.9821 | [0.9464285714285714, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=1 | json_valid | 1.0000 | [1.0, 1.0] | 101 |
| layout=1 | field_exact | 0.8519 | [0.7905519920963031, 0.9065445014011028] | 101 |
| layout=1 | row_recall | 0.9697 | [0.9090909090909091, 1.0] | 33 |
| layout=1 | row_precision | 0.9697 | [0.9090909090909091, 1.0] | 33 |
| layout=1 | abstention_correct | 0.5887 | [0.4710550887021475, 0.7264239028944911] | 51 |
| layout=1 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 14 |
| layout=1 | hallucination_rate | 0.0000 | [0.0, 0.0] | 51 |
| layout=1 | answer_reason_exact | 0.1800 | [0.0625, 0.3137254901960784] | 50 |
| layout=1 | strict_json_valid | 1.0000 | [1.0, 1.0] | 101 |
| layout=1 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 101 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.2308 | [0.0, 0.46153846153846156] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.1312 | [0.08849557522123894, 0.17398109686352417] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.3846 | [0.08333333333333333, 0.6428571428571429] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.1429 | [0.0, 0.42857142857142855] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.9797 | [0.9503568550707954, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.7143 | [0.2857142857142857, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.4286 | [0.14285714285714285, 0.8571428571428571] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.8761 | [0.8717948717948718, 0.8846153846153846] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.3413 | [0.3333333333333333, 0.35714285714285715] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.2621 | [0.24907908368826984, 0.27627489351905143] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0071 | [0.0, 0.02142857142857143] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.3530 | [0.34004834810636586, 0.3712156095314838] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.9964 | [0.9919635428484986, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.8519 | [0.5555555555555556, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.9610 | [0.935064935064935, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.8571 | [0.5714285714285714, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.9921 | [0.9761904761904762, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.9762 | [0.9285714285714286, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.9735 | [0.9206349206349206, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.2381 | [0.23809523809523808, 0.23809523809523808] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.2366 | [0.08849557522123894, 0.3352620830496937] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.8857 | [0.8773454587314378, 0.8928571428571429] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.9857 | [0.9571428571428572, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.3905 | [0.3728414442700157, 0.40816326530612246] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.1875 | [0.08994708994708994, 0.32051282051282054] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |

## gpt-oss-120b-openrouter-cat

| Slice | Metric | Value | 95% CI | N |
| --- | --- | --- | --- | --- |
| all | l2_accuracy | 0.5070 | [0.455609756097561, 0.5579439252336449] | 1000 |
| all | l3_accuracy | 0.4610 | [0.4093686354378819, 0.5088819226750261] | 1000 |
| all | json_valid | 0.5960 | [0.5357492654260528, 0.6523143164693218] | 1000 |
| all | l2_macro_f1 | 0.4712 | [0.40079768425202983, 0.5127354752756452] | 1000 |
| all | l3_macro_f1 | 0.4122 | [0.3628664606989554, 0.4711959098761274] | 1000 |
| all | strict_json_valid | 0.6000 | [0.5428571428571428, 0.6557539682539683] | 1000 |
| all | extracted_json_valid | 0.6000 | [0.5428571428571428, 0.6557539682539683] | 1000 |
| joint:split=not_in_db_control | l2_accuracy | 0.9240 | [0.8893805309734514, 0.9534883720930233] | 250 |
| joint:split=not_in_db_control | l3_accuracy | 0.8560 | [0.8016877637130801, 0.914179104477612] | 250 |
| joint:split=not_in_db_control | json_valid | 0.9880 | [0.9741379310344828, 1.0] | 250 |
| joint:split=not_in_db_control | l2_macro_f1 | 0.8877 | [0.8149028006088354, 0.9581246582105688] | 250 |
| joint:split=not_in_db_control | l3_macro_f1 | 0.8084 | [0.7159609245354777, 0.873546364774858] | 250 |
| joint:split=not_in_db_control | strict_json_valid | 0.9920 | [0.9796747967479674, 1.0] | 250 |
| joint:split=not_in_db_control | extracted_json_valid | 0.9920 | [0.9796747967479674, 1.0] | 250 |
| split=not_in_db_control | l2_accuracy | 0.9240 | [0.8893805309734514, 0.9534883720930233] | 250 |
| split=not_in_db_control | l3_accuracy | 0.8560 | [0.8016877637130801, 0.914179104477612] | 250 |
| split=not_in_db_control | json_valid | 0.9880 | [0.9741379310344828, 1.0] | 250 |
| split=not_in_db_control | l2_macro_f1 | 0.8877 | [0.8149028006088354, 0.9581246582105688] | 250 |
| split=not_in_db_control | l3_macro_f1 | 0.8084 | [0.7159609245354777, 0.873546364774858] | 250 |
| split=not_in_db_control | strict_json_valid | 0.9920 | [0.9796747967479674, 1.0] | 250 |
| split=not_in_db_control | extracted_json_valid | 0.9920 | [0.9796747967479674, 1.0] | 250 |
| joint:split=test_fr_qc | l2_accuracy | 0.8640 | [0.7933579335793358, 0.9319148936170213] | 250 |
| joint:split=test_fr_qc | l3_accuracy | 0.8000 | [0.7109375, 0.8765957446808511] | 250 |
| joint:split=test_fr_qc | json_valid | 0.9960 | [0.9873417721518988, 1.0] | 250 |
| joint:split=test_fr_qc | l2_macro_f1 | 0.8700 | [0.7790843750988679, 0.937103577906989] | 250 |
| joint:split=test_fr_qc | l3_macro_f1 | 0.7348 | [0.6402834706212357, 0.8627130357490108] | 250 |
| joint:split=test_fr_qc | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_fr_qc | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_fr_qc | l2_accuracy | 0.8640 | [0.7933579335793358, 0.9319148936170213] | 250 |
| split=test_fr_qc | l3_accuracy | 0.8000 | [0.7109375, 0.8765957446808511] | 250 |
| split=test_fr_qc | json_valid | 0.9960 | [0.9873417721518988, 1.0] | 250 |
| split=test_fr_qc | l2_macro_f1 | 0.8700 | [0.7790843750988679, 0.937103577906989] | 250 |
| split=test_fr_qc | l3_macro_f1 | 0.7348 | [0.6402834706212357, 0.8627130357490108] | 250 |
| split=test_fr_qc | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=test_fr_qc | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_unseen_chain | l2_accuracy | 0.2400 | [0.1382488479262673, 0.3346456692913386] | 250 |
| joint:split=test_unseen_chain | l3_accuracy | 0.1880 | [0.09349593495934959, 0.2878228782287823] | 250 |
| joint:split=test_unseen_chain | json_valid | 0.4000 | [0.26666666666666666, 0.5486725663716814] | 250 |
| joint:split=test_unseen_chain | l2_macro_f1 | 0.2540 | [0.15232007832430666, 0.3925855607905335] | 250 |
| joint:split=test_unseen_chain | l3_macro_f1 | 0.1925 | [0.10875774204935656, 0.307179588070412] | 250 |
| joint:split=test_unseen_chain | strict_json_valid | 0.4080 | [0.2744360902255639, 0.5574468085106383] | 250 |
| joint:split=test_unseen_chain | extracted_json_valid | 0.4080 | [0.2744360902255639, 0.5574468085106383] | 250 |
| split=test_unseen_chain | l2_accuracy | 0.2400 | [0.1382488479262673, 0.3346456692913386] | 250 |
| split=test_unseen_chain | l3_accuracy | 0.1880 | [0.09349593495934959, 0.2878228782287823] | 250 |
| split=test_unseen_chain | json_valid | 0.4000 | [0.26666666666666666, 0.5486725663716814] | 250 |
| split=test_unseen_chain | l2_macro_f1 | 0.2540 | [0.15232007832430666, 0.3925855607905335] | 250 |
| split=test_unseen_chain | l3_macro_f1 | 0.1925 | [0.10875774204935656, 0.307179588070412] | 250 |
| split=test_unseen_chain | strict_json_valid | 0.4080 | [0.2744360902255639, 0.5574468085106383] | 250 |
| split=test_unseen_chain | extracted_json_valid | 0.4080 | [0.2744360902255639, 0.5574468085106383] | 250 |
| joint:split=test_unseen_city | l2_accuracy | 0.0000 | [0.0, 0.0] | 250 |
| joint:split=test_unseen_city | l3_accuracy | 0.0000 | [0.0, 0.0] | 250 |
| joint:split=test_unseen_city | json_valid | 0.0000 | [0.0, 0.0] | 250 |
| joint:split=test_unseen_city | l2_macro_f1 | 0.0000 | [0.0, 0.0] | 250 |
| joint:split=test_unseen_city | l3_macro_f1 | 0.0000 | [0.0, 0.0] | 250 |
| joint:split=test_unseen_city | strict_json_valid | 0.0000 | [0.0, 0.0] | 250 |
| joint:split=test_unseen_city | extracted_json_valid | 0.0000 | [0.0, 0.0] | 250 |
| split=test_unseen_city | l2_accuracy | 0.0000 | [0.0, 0.0] | 250 |
| split=test_unseen_city | l3_accuracy | 0.0000 | [0.0, 0.0] | 250 |
| split=test_unseen_city | json_valid | 0.0000 | [0.0, 0.0] | 250 |
| split=test_unseen_city | l2_macro_f1 | 0.0000 | [0.0, 0.0] | 250 |
| split=test_unseen_city | l3_macro_f1 | 0.0000 | [0.0, 0.0] | 250 |
| split=test_unseen_city | strict_json_valid | 0.0000 | [0.0, 0.0] | 250 |
| split=test_unseen_city | extracted_json_valid | 0.0000 | [0.0, 0.0] | 250 |

## gpt-oss-120b-openrouter-core300

| Slice | Metric | Value | 95% CI | N |
| --- | --- | --- | --- | --- |
| all | json_valid | 0.9967 | [0.9897959183673469, 1.0] | 300 |
| all | field_exact | 0.7970 | [0.7602705232775833, 0.8394252322211821] | 300 |
| all | abstention_correct | 0.5070 | [0.430883430295195, 0.5773436358670452] | 149 |
| all | hallucination_rate | 0.0008 | [0.0, 0.0018683563299845762] | 151 |
| all | row_recall | 0.9666 | [0.9311224489795918, 1.0] | 101 |
| all | row_precision | 0.9606 | [0.9244260789715335, 0.9931818181818182] | 101 |
| all | answer_reason_exact | 0.9865 | [0.9664429530201343, 1.0] | 148 |
| all | balance_roll_pass | 1.0000 | [1.0, 1.0] | 39 |
| all | strict_json_valid | 1.0000 | [1.0, 1.0] | 300 |
| all | extracted_json_valid | 1.0000 | [1.0, 1.0] | 300 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| format=pdf | json_valid | 1.0000 | [1.0, 1.0] | 120 |
| format=pdf | field_exact | 0.8022 | [0.7401486282107319, 0.8651874541352401] | 120 |
| format=pdf | abstention_correct | 0.5862 | [0.46551724137931033, 0.7] | 58 |
| format=pdf | hallucination_rate | 0.0000 | [0.0, 0.0] | 62 |
| format=pdf | row_recall | 0.9286 | [0.8536585365853658, 1.0] | 42 |
| format=pdf | row_precision | 0.9286 | [0.8536585365853658, 1.0] | 42 |
| format=pdf | balance_roll_pass | 1.0000 | [1.0, 1.0] | 21 |
| format=pdf | answer_reason_exact | 1.0000 | [1.0, 1.0] | 58 |
| format=pdf | strict_json_valid | 1.0000 | [1.0, 1.0] | 120 |
| format=pdf | extracted_json_valid | 1.0000 | [1.0, 1.0] | 120 |
| task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 50 |
| task=summary_only | field_exact | 0.9910 | [0.9841414141414141, 0.9966666666666667] | 50 |
| task=summary_only | abstention_correct | 0.9003 | [0.8159722222222222, 0.9756944444444444] | 48 |
| task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 50 |
| task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 50 |
| task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 50 |
| language=FR | json_valid | 0.9921 | [0.9758064516129032, 1.0] | 127 |
| language=FR | field_exact | 0.7771 | [0.7131050777205693, 0.8355373074709881] | 127 |
| language=FR | abstention_correct | 0.5089 | [0.4032967032967033, 0.6250218035932321] | 64 |
| language=FR | hallucination_rate | 0.0007 | [0.0, 0.002173913043478261] | 63 |
| language=FR | row_recall | 0.9762 | [0.926829268292683, 1.0] | 42 |
| language=FR | row_precision | 0.9738 | [0.9243902439024391, 1.0] | 42 |
| language=FR | answer_reason_exact | 0.9688 | [0.9206349206349206, 1.0] | 64 |
| language=FR | balance_roll_pass | 1.0000 | [1.0, 1.0] | 14 |
| language=FR | strict_json_valid | 1.0000 | [1.0, 1.0] | 127 |
| language=FR | extracted_json_valid | 1.0000 | [1.0, 1.0] | 127 |
| layout=3 | json_valid | 1.0000 | [1.0, 1.0] | 12 |
| layout=3 | field_exact | 0.8061 | [0.567132606782644, 0.9470655926352128] | 12 |
| layout=3 | abstention_correct | 0.1429 | [0.0, 0.5] | 7 |
| layout=3 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=3 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=3 | row_precision | 1.0000 | [1.0, 1.0] | 4 |
| layout=3 | answer_reason_exact | 0.8333 | [0.5, 1.0] | 6 |
| layout=3 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=3 | strict_json_valid | 1.0000 | [1.0, 1.0] | 12 |
| layout=3 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 12 |
| split=test | json_valid | 1.0000 | [1.0, 1.0] | 102 |
| split=test | field_exact | 0.8099 | [0.7419387977453995, 0.8709483016287032] | 102 |
| split=test | abstention_correct | 0.3191 | [0.19825072886297376, 0.45303835820042304] | 50 |
| split=test | hallucination_rate | 0.0014 | [0.0, 0.003624338624338624] | 53 |
| split=test | row_recall | 0.9618 | [0.8857142857142857, 1.0] | 36 |
| split=test | row_precision | 0.9477 | [0.8714285714285714, 0.9948051948051948] | 36 |
| split=test | answer_reason_exact | 0.9796 | [0.9387755102040817, 1.0] | 49 |
| split=test | balance_roll_pass | 1.0000 | [1.0, 1.0] | 16 |
| split=test | strict_json_valid | 1.0000 | [1.0, 1.0] | 102 |
| split=test | extracted_json_valid | 1.0000 | [1.0, 1.0] | 102 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | field_exact | 0.1429 | [0.14285714285714285, 0.14285714285714285] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=continuation | field_exact | 0.2709 | [0.23835829423270652, 0.3011644862903806] | 51 |
| task=continuation | row_recall | 0.9400 | [0.88, 1.0] | 50 |
| task=continuation | row_precision | 0.9360 | [0.872, 0.996] | 50 |
| task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 51 |
| task=continuation | hallucination_rate | 0.0024 | [0.0, 0.004922981366459627] | 50 |
| task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| layout=9 | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=9 | field_exact | 0.7629 | [0.5241357092519883, 0.943030303030303] | 11 |
| layout=9 | row_recall | 0.7500 | [0.25, 1.0] | 4 |
| layout=9 | row_precision | 0.7500 | [0.25, 1.0] | 4 |
| layout=9 | abstention_correct | 0.6667 | [0.3333333333333333, 1.0] | 6 |
| layout=9 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=9 | answer_reason_exact | 1.0000 | [1.0, 1.0] | 5 |
| layout=9 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=9 | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=9 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| format=csv | json_valid | 1.0000 | [1.0, 1.0] | 103 |
| format=csv | field_exact | 0.8494 | [0.7916574147719789, 0.903518681229121] | 103 |
| format=csv | answer_reason_exact | 1.0000 | [1.0, 1.0] | 49 |
| format=csv | abstention_correct | 0.4753 | [0.3273809523809524, 0.6198830409356725] | 54 |
| format=csv | hallucination_rate | 0.0000 | [0.0, 0.0] | 54 |
| format=csv | row_recall | 1.0000 | [1.0, 1.0] | 36 |
| format=csv | row_precision | 1.0000 | [1.0, 1.0] | 36 |
| format=csv | balance_roll_pass | 1.0000 | [1.0, 1.0] | 18 |
| format=csv | strict_json_valid | 1.0000 | [1.0, 1.0] | 103 |
| format=csv | extracted_json_valid | 1.0000 | [1.0, 1.0] | 103 |
| task=qa | json_valid | 0.9897 | [0.9587628865979382, 1.0] | 97 |
| task=qa | field_exact | 0.8660 | [0.7938144329896907, 0.9278350515463918] | 97 |
| task=qa | answer_reason_exact | 0.9794 | [0.9479166666666666, 1.0] | 97 |
| task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| task=qa | hallucination_rate | N/A | None | 0 |
| task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 97 |
| task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 97 |
| language=EN | json_valid | 1.0000 | [1.0, 1.0] | 173 |
| language=EN | field_exact | 0.8116 | [0.7557293851211487, 0.8663037031268703] | 173 |
| language=EN | answer_reason_exact | 1.0000 | [1.0, 1.0] | 84 |
| language=EN | row_recall | 0.9597 | [0.9116379310344828, 1.0] | 59 |
| language=EN | row_precision | 0.9512 | [0.8985893416927899, 0.9935483870967742] | 59 |
| language=EN | abstention_correct | 0.5056 | [0.4020042125377283, 0.615920786919419] | 85 |
| language=EN | hallucination_rate | 0.0009 | [0.0, 0.0021508828250401285] | 88 |
| language=EN | balance_roll_pass | 1.0000 | [1.0, 1.0] | 25 |
| language=EN | strict_json_valid | 1.0000 | [1.0, 1.0] | 173 |
| language=EN | extracted_json_valid | 1.0000 | [1.0, 1.0] | 173 |
| layout=5 | json_valid | 1.0000 | [1.0, 1.0] | 12 |
| layout=5 | field_exact | 0.8768 | [0.7433155080213903, 1.0] | 12 |
| layout=5 | answer_reason_exact | 1.0000 | [1.0, 1.0] | 6 |
| layout=5 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=5 | row_precision | 1.0000 | [1.0, 1.0] | 4 |
| layout=5 | abstention_correct | 0.6667 | [0.4, 1.0] | 6 |
| layout=5 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=5 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=5 | strict_json_valid | 1.0000 | [1.0, 1.0] | 12 |
| layout=5 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 12 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | field_exact | 0.7794 | [0.7794117647058824, 0.7794117647058824] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_recall | 0.6250 | [0.625, 0.625] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_precision | 0.5000 | [0.5, 0.5] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | abstention_correct | 0.2941 | [0.29411764705882354, 0.29411764705882354] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| format=capture | json_valid | 0.9870 | [0.9594594594594594, 1.0] | 77 |
| format=capture | field_exact | 0.7189 | [0.6325336135230533, 0.8005605072719063] | 77 |
| format=capture | row_recall | 0.9837 | [0.9510869565217391, 1.0] | 23 |
| format=capture | row_precision | 0.9573 | [0.9059288537549407, 0.9956521739130435] | 23 |
| format=capture | abstention_correct | 0.4291 | [0.31908168672874554, 0.5510576025281908] | 37 |
| format=capture | hallucination_rate | 0.0034 | [0.0, 0.007710489993098688] | 35 |
| format=capture | answer_reason_exact | 0.9512 | [0.8780487804878049, 1.0] | 41 |
| format=capture | strict_json_valid | 1.0000 | [1.0, 1.0] | 77 |
| format=capture | extracted_json_valid | 1.0000 | [1.0, 1.0] | 77 |
| task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=full_extraction | field_exact | 0.9556 | [0.9368940752652025, 0.9710332942548675] | 51 |
| task=full_extraction | row_recall | 0.9926 | [0.9779411764705882, 1.0] | 51 |
| task=full_extraction | row_precision | 0.9847 | [0.9579322638146167, 1.0] | 51 |
| task=full_extraction | abstention_correct | 0.6598 | [0.5370041789609616, 0.7656300615484289] | 49 |
| task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 51 |
| task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 39 |
| task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| layout=8 | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=8 | field_exact | 0.7041 | [0.38138725809958685, 0.9682539682539683] | 7 |
| layout=8 | row_recall | 0.8125 | [0.625, 1.0] | 2 |
| layout=8 | row_precision | 0.6500 | [0.5, 0.8] | 2 |
| layout=8 | abstention_correct | 0.3361 | [0.0, 0.7142857142857143] | 3 |
| layout=8 | hallucination_rate | 0.0133 | [0.0, 0.04] | 3 |
| layout=8 | answer_reason_exact | 1.0000 | [1.0, 1.0] | 4 |
| layout=8 | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=8 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | field_exact | 0.3194 | [0.3194444444444444, 0.3194444444444444] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=10 | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=10 | field_exact | 0.8759 | [0.7224917554540842, 0.9974358974358974] | 11 |
| layout=10 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=10 | row_precision | 1.0000 | [1.0, 1.0] | 4 |
| layout=10 | abstention_correct | 0.0000 | [0.0, 0.0] | 4 |
| layout=10 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=10 | answer_reason_exact | 1.0000 | [1.0, 1.0] | 5 |
| layout=10 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=10 | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=10 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | field_exact | 0.9394 | [0.9393939393939394, 0.9393939393939394] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | abstention_correct | 0.6667 | [0.6666666666666666, 0.6666666666666666] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=7 | json_valid | 1.0000 | [1.0, 1.0] | 10 |
| layout=7 | field_exact | 0.7592 | [0.5912363891815947, 0.9924242424242424] | 10 |
| layout=7 | abstention_correct | 0.1333 | [0.0, 0.5] | 5 |
| layout=7 | hallucination_rate | 0.0000 | [0.0, 0.0] | 5 |
| layout=7 | answer_reason_exact | 1.0000 | [1.0, 1.0] | 5 |
| layout=7 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=7 | row_precision | 1.0000 | [1.0, 1.0] | 4 |
| layout=7 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=7 | strict_json_valid | 1.0000 | [1.0, 1.0] | 10 |
| layout=7 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 10 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | field_exact | 0.4177 | [0.4177215189873418, 0.4177215189873418] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=2 | json_valid | 1.0000 | [1.0, 1.0] | 10 |
| layout=2 | field_exact | 0.8644 | [0.6685602069163713, 1.0] | 10 |
| layout=2 | abstention_correct | 0.2500 | [0.0, 0.75] | 4 |
| layout=2 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=2 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=2 | row_precision | 1.0000 | [1.0, 1.0] | 4 |
| layout=2 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=2 | answer_reason_exact | 1.0000 | [1.0, 1.0] | 4 |
| layout=2 | strict_json_valid | 1.0000 | [1.0, 1.0] | 10 |
| layout=2 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 10 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=4 | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=4 | field_exact | 0.7782 | [0.567726793754191, 0.9475524475524475] | 11 |
| layout=4 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=4 | row_precision | 0.9545 | [0.8636363636363636, 1.0] | 4 |
| layout=4 | abstention_correct | 0.5463 | [0.21296296296296297, 0.8796296296296297] | 6 |
| layout=4 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| layout=4 | hallucination_rate | 0.0060 | [0.0, 0.017857142857142856] | 6 |
| layout=4 | answer_reason_exact | 1.0000 | [1.0, 1.0] | 5 |
| layout=4 | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=4 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=11 | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=11 | field_exact | 0.8500 | [0.7360425972378937, 0.9923050904786065] | 11 |
| layout=11 | answer_reason_exact | 1.0000 | [1.0, 1.0] | 5 |
| layout=11 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=11 | row_precision | 1.0000 | [1.0, 1.0] | 4 |
| layout=11 | abstention_correct | 0.1667 | [0.0, 0.5] | 6 |
| layout=11 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=11 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=11 | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=11 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | field_exact | 0.3836 | [0.3835616438356164, 0.3835616438356164] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | field_exact | 0.3151 | [0.3150684931506849, 0.3150684931506849] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | hallucination_rate | 0.0357 | [0.03571428571428571, 0.03571428571428571] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=reconciliation | field_exact | 0.8431 | [0.7450980392156863, 0.9411764705882353] | 51 |
| task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 51 |
| task=reconciliation | hallucination_rate | N/A | None | 0 |
| task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | field_exact | 0.9863 | [0.9863013698630136, 0.9863013698630136] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=6 | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=6 | field_exact | 0.7593 | [0.453843552017068, 1.0] | 7 |
| layout=6 | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| layout=6 | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| layout=6 | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| layout=6 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| layout=6 | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| layout=6 | answer_reason_exact | 1.0000 | [1.0, 1.0] | 4 |
| layout=6 | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=6 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.8219 | [0.821917808219178, 0.821917808219178] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.8182 | [0.8181818181818182, 0.8181818181818182] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 0.2778 | [0.2777777777777778, 0.2777777777777778] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | field_exact | 0.9444 | [0.9444444444444444, 0.9444444444444444] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.9872 | [0.9871794871794872, 0.9871794871794872] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.9444 | [0.9444444444444444, 0.9444444444444444] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | field_exact | 0.9863 | [0.9863013698630136, 0.9863013698630136] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.9863 | [0.9863013698630136, 0.9863013698630136] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.9872 | [0.9871794871794872, 0.9871794871794872] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.9863 | [0.9863013698630136, 0.9863013698630136] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0885 | [0.08849557522123894, 0.08849557522123894] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | field_exact | 0.2941 | [0.29411764705882354, 0.29411764705882354] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.9872 | [0.9871794871794872, 0.9871794871794872] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | field_exact | 0.3846 | [0.38461538461538464, 0.38461538461538464] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | field_exact | 0.2603 | [0.2602739726027397, 0.2602739726027397] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_precision | 0.8000 | [0.8, 0.8] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | hallucination_rate | 0.0400 | [0.04, 0.04] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | field_exact | 0.2273 | [0.22727272727272727, 0.22727272727272727] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | field_exact | 0.3836 | [0.3835616438356164, 0.3835616438356164] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | field_exact | 0.8760 | [0.875968992248062, 0.875968992248062] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | field_exact | 0.3382 | [0.3382352941176471, 0.3382352941176471] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | field_exact | 0.2941 | [0.29411764705882354, 0.29411764705882354] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.9853 | [0.9852941176470589, 0.9852941176470589] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | field_exact | 0.4231 | [0.4230769230769231, 0.4230769230769231] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | field_exact | 0.3733 | [0.37333333333333335, 0.37333333333333335] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | field_exact | 0.2727 | [0.2727272727272727, 0.2727272727272727] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | field_exact | 0.3846 | [0.38461538461538464, 0.38461538461538464] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | field_exact | 0.8889 | [0.8888888888888888, 0.8888888888888888] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | abstention_correct | 0.7143 | [0.7142857142857143, 0.7142857142857143] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.9469 | [0.9469026548672567, 0.9469026548672567] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | field_exact | 0.3846 | [0.38461538461538464, 0.38461538461538464] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | field_exact | 0.9444 | [0.9444444444444444, 0.9444444444444444] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | field_exact | 0.9444 | [0.9444444444444444, 0.9444444444444444] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.7692 | [0.5384615384615384, 0.9230769230769231] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| layout=0 | json_valid | 0.9897 | [0.967741935483871, 1.0] | 97 |
| layout=0 | field_exact | 0.7765 | [0.7020533623185549, 0.8483000805180677] | 97 |
| layout=0 | answer_reason_exact | 0.9796 | [0.9375, 1.0] | 49 |
| layout=0 | row_recall | 1.0000 | [1.0, 1.0] | 32 |
| layout=0 | row_precision | 0.9969 | [0.9903225806451613, 1.0] | 32 |
| layout=0 | abstention_correct | 0.5743 | [0.4512454212454213, 0.6881770711557945] | 48 |
| layout=0 | hallucination_rate | 0.0009 | [0.0, 0.0035492457852706297] | 48 |
| layout=0 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 9 |
| layout=0 | strict_json_valid | 1.0000 | [1.0, 1.0] | 97 |
| layout=0 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 97 |
| split=test_unseen_layout | json_valid | 0.9949 | [0.9798994974874372, 1.0] | 198 |
| split=test_unseen_layout | field_exact | 0.7904 | [0.7343679363421545, 0.8408827959587676] | 198 |
| split=test_unseen_layout | answer_reason_exact | 0.9899 | [0.9693877551020408, 1.0] | 99 |
| split=test_unseen_layout | row_recall | 0.9692 | [0.921875, 1.0] | 65 |
| split=test_unseen_layout | row_precision | 0.9677 | [0.9203125, 1.0] | 65 |
| split=test_unseen_layout | abstention_correct | 0.6019 | [0.5228012728012728, 0.6940836940836941] | 99 |
| split=test_unseen_layout | balance_roll_pass | 1.0000 | [1.0, 1.0] | 23 |
| split=test_unseen_layout | hallucination_rate | 0.0004 | [0.0, 0.001358695652173913] | 98 |
| split=test_unseen_layout | strict_json_valid | 1.0000 | [1.0, 1.0] | 198 |
| split=test_unseen_layout | extracted_json_valid | 1.0000 | [1.0, 1.0] | 198 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.9643 | [0.9107142857142857, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=1 | json_valid | 1.0000 | [1.0, 1.0] | 101 |
| layout=1 | field_exact | 0.8037 | [0.7246348142327947, 0.8758834270987792] | 101 |
| layout=1 | row_recall | 0.9394 | [0.8484848484848485, 1.0] | 33 |
| layout=1 | row_precision | 0.9394 | [0.8484848484848485, 1.0] | 33 |
| layout=1 | abstention_correct | 0.6279 | [0.5009157509157509, 0.7556154537286612] | 51 |
| layout=1 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 14 |
| layout=1 | hallucination_rate | 0.0000 | [0.0, 0.0] | 50 |
| layout=1 | answer_reason_exact | 1.0000 | [1.0, 1.0] | 50 |
| layout=1 | strict_json_valid | 1.0000 | [1.0, 1.0] | 101 |
| layout=1 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 101 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.8462 | [0.6153846153846154, 1.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.9231 | [0.7692307692307693, 1.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.6923 | [0.46153846153846156, 0.9230769230769231] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.9231 | [0.7692307692307693, 1.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.1172 | [0.0721816083108888, 0.1671372106154715] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.7143 | [0.2857142857142857, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.7143 | [0.2857142857142857, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.8571 | [0.5714285714285714, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.8571 | [0.5714285714285714, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.8368 | [0.7666666666666667, 0.8717948717948718] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.3413 | [0.3333333333333333, 0.35714285714285715] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.2864 | [0.2668067226890756, 0.3068665822493381] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0062 | [0.0, 0.018633540372670808] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.3515 | [0.34004834810636586, 0.36476650934346344] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.8571 | [0.5714285714285714, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.8333 | [0.5, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.9928 | [0.9863663868088647, 0.9978632478632479] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.8571 | [0.5714285714285714, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.9921 | [0.9761904761904762, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.9762 | [0.9285714285714286, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.2381 | [0.23809523809523808, 0.23809523809523808] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.2494 | [0.08849557522123894, 0.36731336510097573] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.8857 | [0.8773454587314378, 0.8928571428571429] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.9857 | [0.9571428571428572, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.3905 | [0.3728414442700157, 0.40816326530612246] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.2103 | [0.0, 0.3333333333333333] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |

## gpt-oss-20b-openrouter-cat

| Slice | Metric | Value | 95% CI | N |
| --- | --- | --- | --- | --- |
| all | l2_accuracy | 0.1320 | [0.10922587486744433, 0.15784313725490196] | 1000 |
| all | l3_accuracy | 0.3380 | [0.29039070749736007, 0.38001958863858964] | 1000 |
| all | json_valid | 0.6270 | [0.5748194014447885, 0.6726190476190477] | 1000 |
| all | l2_macro_f1 | 0.1914 | [0.14087743344687717, 0.2318137783604562] | 1000 |
| all | l3_macro_f1 | 0.2932 | [0.25455714525179, 0.34204185733490683] | 1000 |
| all | strict_json_valid | 0.6670 | [0.6175609756097561, 0.7131931166347992] | 1000 |
| all | extracted_json_valid | 0.6680 | [0.6177062374245473, 0.7151051625239006] | 1000 |
| joint:split=not_in_db_control | l2_accuracy | 0.1800 | [0.12719298245614036, 0.23481781376518218] | 250 |
| joint:split=not_in_db_control | l3_accuracy | 0.5800 | [0.5038759689922481, 0.6627906976744186] | 250 |
| joint:split=not_in_db_control | json_valid | 0.9440 | [0.9169811320754717, 0.9705882352941176] | 250 |
| joint:split=not_in_db_control | l2_macro_f1 | 0.3430 | [0.22838320423121772, 0.41514836617885137] | 250 |
| joint:split=not_in_db_control | l3_macro_f1 | 0.6186 | [0.5285058703553834, 0.719982776638888] | 250 |
| joint:split=not_in_db_control | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=not_in_db_control | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=not_in_db_control | l2_accuracy | 0.1800 | [0.12719298245614036, 0.23481781376518218] | 250 |
| split=not_in_db_control | l3_accuracy | 0.5800 | [0.5038759689922481, 0.6627906976744186] | 250 |
| split=not_in_db_control | json_valid | 0.9440 | [0.9169811320754717, 0.9705882352941176] | 250 |
| split=not_in_db_control | l2_macro_f1 | 0.3430 | [0.22838320423121772, 0.41514836617885137] | 250 |
| split=not_in_db_control | l3_macro_f1 | 0.6186 | [0.5285058703553834, 0.719982776638888] | 250 |
| split=not_in_db_control | strict_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| split=not_in_db_control | extracted_json_valid | 1.0000 | [1.0, 1.0] | 250 |
| joint:split=test_fr_qc | l2_accuracy | 0.2280 | [0.17045454545454544, 0.29515418502202645] | 250 |
| joint:split=test_fr_qc | l3_accuracy | 0.5520 | [0.45384615384615384, 0.6535433070866141] | 250 |
| joint:split=test_fr_qc | json_valid | 0.9360 | [0.8974358974358975, 0.9646017699115044] | 250 |
| joint:split=test_fr_qc | l2_macro_f1 | 0.3103 | [0.2089299077884154, 0.40046250324219684] | 250 |
| joint:split=test_fr_qc | l3_macro_f1 | 0.5082 | [0.39907266417792736, 0.5909573398737485] | 250 |
| joint:split=test_fr_qc | strict_json_valid | 0.9920 | [0.9800796812749004, 1.0] | 250 |
| joint:split=test_fr_qc | extracted_json_valid | 0.9960 | [0.9862068965517241, 1.0] | 250 |
| split=test_fr_qc | l2_accuracy | 0.2280 | [0.17045454545454544, 0.29515418502202645] | 250 |
| split=test_fr_qc | l3_accuracy | 0.5520 | [0.45384615384615384, 0.6535433070866141] | 250 |
| split=test_fr_qc | json_valid | 0.9360 | [0.8974358974358975, 0.9646017699115044] | 250 |
| split=test_fr_qc | l2_macro_f1 | 0.3103 | [0.2089299077884154, 0.40046250324219684] | 250 |
| split=test_fr_qc | l3_macro_f1 | 0.5082 | [0.39907266417792736, 0.5909573398737485] | 250 |
| split=test_fr_qc | strict_json_valid | 0.9920 | [0.9800796812749004, 1.0] | 250 |
| split=test_fr_qc | extracted_json_valid | 0.9960 | [0.9862068965517241, 1.0] | 250 |
| joint:split=test_unseen_chain | l2_accuracy | 0.1200 | [0.06422018348623854, 0.1859504132231405] | 250 |
| joint:split=test_unseen_chain | l3_accuracy | 0.2200 | [0.11983471074380166, 0.33070866141732286] | 250 |
| joint:split=test_unseen_chain | json_valid | 0.6280 | [0.4927536231884058, 0.7631578947368421] | 250 |
| joint:split=test_unseen_chain | l2_macro_f1 | 0.2097 | [0.09985431235431236, 0.28092810698073856] | 250 |
| joint:split=test_unseen_chain | l3_macro_f1 | 0.2373 | [0.1322812285096768, 0.34287303027313587] | 250 |
| joint:split=test_unseen_chain | strict_json_valid | 0.6760 | [0.5333333333333333, 0.8232558139534883] | 250 |
| joint:split=test_unseen_chain | extracted_json_valid | 0.6760 | [0.5333333333333333, 0.8232558139534883] | 250 |
| split=test_unseen_chain | l2_accuracy | 0.1200 | [0.06422018348623854, 0.1859504132231405] | 250 |
| split=test_unseen_chain | l3_accuracy | 0.2200 | [0.11983471074380166, 0.33070866141732286] | 250 |
| split=test_unseen_chain | json_valid | 0.6280 | [0.4927536231884058, 0.7631578947368421] | 250 |
| split=test_unseen_chain | l2_macro_f1 | 0.2097 | [0.09985431235431236, 0.28092810698073856] | 250 |
| split=test_unseen_chain | l3_macro_f1 | 0.2373 | [0.1322812285096768, 0.34287303027313587] | 250 |
| split=test_unseen_chain | strict_json_valid | 0.6760 | [0.5333333333333333, 0.8232558139534883] | 250 |
| split=test_unseen_chain | extracted_json_valid | 0.6760 | [0.5333333333333333, 0.8232558139534883] | 250 |
| joint:split=test_unseen_city | l2_accuracy | 0.0000 | [0.0, 0.0] | 250 |
| joint:split=test_unseen_city | l3_accuracy | 0.0000 | [0.0, 0.0] | 250 |
| joint:split=test_unseen_city | json_valid | 0.0000 | [0.0, 0.0] | 250 |
| joint:split=test_unseen_city | l2_macro_f1 | 0.0000 | [0.0, 0.0] | 250 |
| joint:split=test_unseen_city | l3_macro_f1 | 0.0000 | [0.0, 0.0] | 250 |
| joint:split=test_unseen_city | strict_json_valid | 0.0000 | [0.0, 0.0] | 250 |
| joint:split=test_unseen_city | extracted_json_valid | 0.0000 | [0.0, 0.0] | 250 |
| split=test_unseen_city | l2_accuracy | 0.0000 | [0.0, 0.0] | 250 |
| split=test_unseen_city | l3_accuracy | 0.0000 | [0.0, 0.0] | 250 |
| split=test_unseen_city | json_valid | 0.0000 | [0.0, 0.0] | 250 |
| split=test_unseen_city | l2_macro_f1 | 0.0000 | [0.0, 0.0] | 250 |
| split=test_unseen_city | l3_macro_f1 | 0.0000 | [0.0, 0.0] | 250 |
| split=test_unseen_city | strict_json_valid | 0.0000 | [0.0, 0.0] | 250 |
| split=test_unseen_city | extracted_json_valid | 0.0000 | [0.0, 0.0] | 250 |

## gpt-oss-20b-openrouter-core300

| Slice | Metric | Value | 95% CI | N |
| --- | --- | --- | --- | --- |
| all | json_valid | 0.9967 | [0.9868852459016394, 1.0] | 300 |
| all | field_exact | 0.8072 | [0.7675098503202934, 0.8503963902129189] | 300 |
| all | abstention_correct | 0.3924 | [0.3178574340339046, 0.4612467376150664] | 149 |
| all | hallucination_rate | 0.0001 | [0.0, 0.00026968716289104636] | 143 |
| all | row_recall | 0.7590 | [0.678030303030303, 0.8283078307830783] | 101 |
| all | row_precision | 0.7523 | [0.6718636363636363, 0.8221818181818182] | 101 |
| all | answer_reason_exact | 0.6284 | [0.5540540540540541, 0.7027027027027027] | 148 |
| all | balance_roll_pass | 0.9744 | [0.9230769230769231, 1.0] | 39 |
| all | strict_json_valid | 1.0000 | [1.0, 1.0] | 300 |
| all | extracted_json_valid | 1.0000 | [1.0, 1.0] | 300 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.9444 | [0.9444444444444444, 0.9444444444444444] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| format=pdf | json_valid | 1.0000 | [1.0, 1.0] | 120 |
| format=pdf | field_exact | 0.8136 | [0.7419566084716499, 0.8737377530625507] | 120 |
| format=pdf | abstention_correct | 0.5103 | [0.3896551724137931, 0.6266666666666667] | 58 |
| format=pdf | hallucination_rate | 0.0002 | [0.0, 0.0004936646371564916] | 60 |
| format=pdf | row_recall | 0.7143 | [0.5609756097560976, 0.8536585365853658] | 42 |
| format=pdf | row_precision | 0.7143 | [0.5609756097560976, 0.8536585365853658] | 42 |
| format=pdf | balance_roll_pass | 0.9524 | [0.8571428571428571, 1.0] | 21 |
| format=pdf | answer_reason_exact | 0.6034 | [0.4827586206896552, 0.7241379310344828] | 58 |
| format=pdf | strict_json_valid | 1.0000 | [1.0, 1.0] | 120 |
| format=pdf | extracted_json_valid | 1.0000 | [1.0, 1.0] | 120 |
| task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 50 |
| task=summary_only | field_exact | 0.9816 | [0.9705050505050505, 0.991010101010101] | 50 |
| task=summary_only | abstention_correct | 0.8156 | [0.6989087301587301, 0.9048611111111111] | 48 |
| task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 50 |
| task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 50 |
| task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 50 |
| language=FR | json_valid | 0.9921 | [0.975609756097561, 1.0] | 127 |
| language=FR | field_exact | 0.7997 | [0.7346507600078586, 0.8538465434957191] | 127 |
| language=FR | abstention_correct | 0.4477 | [0.3442720530835285, 0.5787901912901913] | 64 |
| language=FR | hallucination_rate | 0.0000 | [0.0, 0.0] | 62 |
| language=FR | row_recall | 0.8728 | [0.753880266075388, 0.9642857142857143] | 42 |
| language=FR | row_precision | 0.8705 | [0.751219512195122, 0.9611471861471862] | 42 |
| language=FR | answer_reason_exact | 0.6250 | [0.5, 0.734375] | 64 |
| language=FR | balance_roll_pass | 0.9286 | [0.7142857142857143, 1.0] | 14 |
| language=FR | strict_json_valid | 1.0000 | [1.0, 1.0] | 127 |
| language=FR | extracted_json_valid | 1.0000 | [1.0, 1.0] | 127 |
| layout=3 | json_valid | 1.0000 | [1.0, 1.0] | 12 |
| layout=3 | field_exact | 0.7384 | [0.4494949494949495, 0.9128689937513467] | 12 |
| layout=3 | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| layout=3 | hallucination_rate | 0.0000 | [0.0, 0.0] | 5 |
| layout=3 | row_recall | 0.7500 | [0.25, 1.0] | 4 |
| layout=3 | row_precision | 0.7500 | [0.25, 1.0] | 4 |
| layout=3 | answer_reason_exact | 0.5000 | [0.0, 0.8333333333333334] | 6 |
| layout=3 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=3 | strict_json_valid | 1.0000 | [1.0, 1.0] | 12 |
| layout=3 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 12 |
| split=test | json_valid | 1.0000 | [1.0, 1.0] | 102 |
| split=test | field_exact | 0.7925 | [0.7311291336129143, 0.8562335205553991] | 102 |
| split=test | abstention_correct | 0.1959 | [0.0978105527925456, 0.31711017740429503] | 50 |
| split=test | hallucination_rate | 0.0002 | [0.0, 0.0005944125222904696] | 51 |
| split=test | row_recall | 0.8333 | [0.7027027027027027, 0.9428571428571428] | 36 |
| split=test | row_precision | 0.8172 | [0.6882352941176471, 0.9227272727272727] | 36 |
| split=test | answer_reason_exact | 0.6122 | [0.46938775510204084, 0.7551020408163265] | 49 |
| split=test | balance_roll_pass | 1.0000 | [1.0, 1.0] | 16 |
| split=test | strict_json_valid | 1.0000 | [1.0, 1.0] | 102 |
| split=test | extracted_json_valid | 1.0000 | [1.0, 1.0] | 102 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | field_exact | 0.1905 | [0.19047619047619047, 0.19047619047619047] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=continuation | field_exact | 0.0858 | [0.05201529949776146, 0.1240142924828098] | 51 |
| task=continuation | row_recall | 0.6150 | [0.48, 0.755] | 50 |
| task=continuation | row_precision | 0.6110 | [0.474, 0.747] | 50 |
| task=continuation | abstention_correct | 0.0028 | [0.0, 0.007064590542099193] | 51 |
| task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 42 |
| task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| layout=9 | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=9 | field_exact | 0.8023 | [0.6005823085469103, 0.9734513274336283] | 11 |
| layout=9 | row_recall | 0.7500 | [0.25, 1.0] | 4 |
| layout=9 | row_precision | 0.7500 | [0.25, 1.0] | 4 |
| layout=9 | abstention_correct | 0.5000 | [0.16666666666666666, 0.8333333333333334] | 6 |
| layout=9 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=9 | answer_reason_exact | 0.6000 | [0.2, 1.0] | 5 |
| layout=9 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=9 | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=9 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| format=csv | json_valid | 1.0000 | [1.0, 1.0] | 103 |
| format=csv | field_exact | 0.8261 | [0.7584578392135377, 0.8866913873372138] | 103 |
| format=csv | answer_reason_exact | 0.6327 | [0.52, 0.7659574468085106] | 49 |
| format=csv | abstention_correct | 0.2778 | [0.16363636363636364, 0.38461538461538464] | 54 |
| format=csv | hallucination_rate | 0.0000 | [0.0, 0.0] | 47 |
| format=csv | row_recall | 0.8056 | [0.6571428571428571, 0.9428571428571428] | 36 |
| format=csv | row_precision | 0.8056 | [0.6571428571428571, 0.9428571428571428] | 36 |
| format=csv | balance_roll_pass | 1.0000 | [1.0, 1.0] | 18 |
| format=csv | strict_json_valid | 1.0000 | [1.0, 1.0] | 103 |
| format=csv | extracted_json_valid | 1.0000 | [1.0, 1.0] | 103 |
| task=qa | json_valid | 0.9897 | [0.96875, 1.0] | 97 |
| task=qa | field_exact | 0.9691 | [0.9285714285714286, 1.0] | 97 |
| task=qa | answer_reason_exact | 0.9485 | [0.8969072164948454, 0.9895833333333334] | 97 |
| task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| task=qa | hallucination_rate | N/A | None | 0 |
| task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 97 |
| task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 97 |
| language=EN | json_valid | 1.0000 | [1.0, 1.0] | 173 |
| language=EN | field_exact | 0.8128 | [0.7561291468379489, 0.8643316041543816] | 173 |
| language=EN | answer_reason_exact | 0.6310 | [0.5301204819277109, 0.7380952380952381] | 84 |
| language=EN | row_recall | 0.6780 | [0.5573770491803278, 0.7966101694915254] | 59 |
| language=EN | row_precision | 0.6681 | [0.5460708782742681, 0.7866666666666666] | 59 |
| language=EN | abstention_correct | 0.3508 | [0.24526281100675565, 0.4575053550832098] | 85 |
| language=EN | hallucination_rate | 0.0001 | [0.0, 0.0003640776699029126] | 81 |
| language=EN | balance_roll_pass | 1.0000 | [1.0, 1.0] | 25 |
| language=EN | strict_json_valid | 1.0000 | [1.0, 1.0] | 173 |
| language=EN | extracted_json_valid | 1.0000 | [1.0, 1.0] | 173 |
| layout=5 | json_valid | 1.0000 | [1.0, 1.0] | 12 |
| layout=5 | field_exact | 0.8615 | [0.7405606870847513, 0.9917355371900827] | 12 |
| layout=5 | answer_reason_exact | 0.6667 | [0.3333333333333333, 1.0] | 6 |
| layout=5 | row_recall | 0.7500 | [0.5, 1.0] | 4 |
| layout=5 | row_precision | 0.7500 | [0.5, 1.0] | 4 |
| layout=5 | abstention_correct | 0.5000 | [0.16666666666666666, 0.8333333333333334] | 6 |
| layout=5 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=5 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=5 | strict_json_valid | 1.0000 | [1.0, 1.0] | 12 |
| layout=5 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 12 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | field_exact | 0.7500 | [0.75, 0.75] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_precision | 0.8000 | [0.8, 0.8] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| format=capture | json_valid | 0.9870 | [0.96, 1.0] | 77 |
| format=capture | field_exact | 0.7721 | [0.6933563984609997, 0.8457683671512715] | 77 |
| format=capture | row_recall | 0.7678 | [0.5978260869565217, 0.9298418972332015] | 23 |
| format=capture | row_precision | 0.7381 | [0.5794466403162055, 0.8980237154150198] | 23 |
| format=capture | abstention_correct | 0.3749 | [0.25415267602767605, 0.50811275927375] | 37 |
| format=capture | hallucination_rate | 0.0000 | [0.0, 0.0] | 36 |
| format=capture | answer_reason_exact | 0.6585 | [0.5121951219512195, 0.8048780487804879] | 41 |
| format=capture | strict_json_valid | 1.0000 | [1.0, 1.0] | 77 |
| format=capture | extracted_json_valid | 1.0000 | [1.0, 1.0] | 77 |
| task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=full_extraction | field_exact | 0.8964 | [0.8580012028192389, 0.9335579396530478] | 51 |
| task=full_extraction | row_recall | 0.9002 | [0.82174688057041, 0.9607843137254902] | 51 |
| task=full_extraction | row_precision | 0.8907 | [0.8101604278074866, 0.9550802139037433] | 51 |
| task=full_extraction | abstention_correct | 0.3915 | [0.2555879494655005, 0.5372467668386036] | 49 |
| task=full_extraction | hallucination_rate | 0.0002 | [0.0, 0.0007614696363982485] | 51 |
| task=full_extraction | balance_roll_pass | 0.9744 | [0.9230769230769231, 1.0] | 39 |
| task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| layout=8 | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=8 | field_exact | 0.6705 | [0.3013698630136986, 0.9682539682539683] | 7 |
| layout=8 | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| layout=8 | row_precision | 0.8000 | [0.8, 0.8] | 2 |
| layout=8 | abstention_correct | 0.2642 | [0.0, 0.7142857142857143] | 3 |
| layout=8 | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| layout=8 | answer_reason_exact | 0.7500 | [0.25, 1.0] | 4 |
| layout=8 | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=8 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | field_exact | 0.2941 | [0.29411764705882354, 0.29411764705882354] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=10 | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=10 | field_exact | 0.8259 | [0.6450249097307921, 0.9871794871794872] | 11 |
| layout=10 | row_recall | 0.7500 | [0.25, 1.0] | 4 |
| layout=10 | row_precision | 0.7500 | [0.25, 1.0] | 4 |
| layout=10 | abstention_correct | 0.0000 | [0.0, 0.0] | 4 |
| layout=10 | hallucination_rate | 0.0000 | [0.0, 0.0] | 5 |
| layout=10 | answer_reason_exact | 0.6000 | [0.2, 1.0] | 5 |
| layout=10 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=10 | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=10 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | field_exact | 0.8182 | [0.8181818181818182, 0.8181818181818182] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=7 | json_valid | 1.0000 | [1.0, 1.0] | 10 |
| layout=7 | field_exact | 0.8219 | [0.6166318270770326, 0.9772727272727273] | 10 |
| layout=7 | abstention_correct | 0.0000 | [0.0, 0.0] | 5 |
| layout=7 | hallucination_rate | 0.0000 | [0.0, 0.0] | 5 |
| layout=7 | answer_reason_exact | 0.6000 | [0.2, 1.0] | 5 |
| layout=7 | row_recall | 0.7500 | [0.0, 1.0] | 4 |
| layout=7 | row_precision | 0.7500 | [0.0, 1.0] | 4 |
| layout=7 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=7 | strict_json_valid | 1.0000 | [1.0, 1.0] | 10 |
| layout=7 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 10 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | field_exact | 0.9444 | [0.9444444444444444, 0.9444444444444444] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=2 | json_valid | 1.0000 | [1.0, 1.0] | 10 |
| layout=2 | field_exact | 0.6931 | [0.4352274649078302, 0.8930745814307458] | 10 |
| layout=2 | abstention_correct | 0.0000 | [0.0, 0.0] | 4 |
| layout=2 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=2 | row_recall | 0.7500 | [0.25, 1.0] | 4 |
| layout=2 | row_precision | 0.7500 | [0.25, 1.0] | 4 |
| layout=2 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=2 | answer_reason_exact | 0.5000 | [0.0, 1.0] | 4 |
| layout=2 | strict_json_valid | 1.0000 | [1.0, 1.0] | 10 |
| layout=2 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 10 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.9912 | [0.9911504424778761, 0.9911504424778761] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | 0.0097 | [0.009708737864077669, 0.009708737864077669] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=4 | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=4 | field_exact | 0.8299 | [0.6474358974358975, 0.9982300884955753] | 11 |
| layout=4 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=4 | row_precision | 0.9545 | [0.8636363636363636, 1.0] | 4 |
| layout=4 | abstention_correct | 0.5000 | [0.16666666666666666, 0.8333333333333334] | 6 |
| layout=4 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| layout=4 | hallucination_rate | 0.0016 | [0.0, 0.0048543689320388345] | 6 |
| layout=4 | answer_reason_exact | 0.6000 | [0.2, 1.0] | 5 |
| layout=4 | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=4 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=11 | json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=11 | field_exact | 0.8020 | [0.6752136752136753, 0.981754615972905] | 11 |
| layout=11 | answer_reason_exact | 0.6000 | [0.2, 1.0] | 5 |
| layout=11 | row_recall | 1.0000 | [1.0, 1.0] | 4 |
| layout=11 | row_precision | 1.0000 | [1.0, 1.0] | 4 |
| layout=11 | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| layout=11 | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| layout=11 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 2 |
| layout=11 | strict_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| layout=11 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 11 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=reconciliation | field_exact | 0.9608 | [0.9019607843137255, 1.0] | 51 |
| task=reconciliation | answer_reason_exact | 0.0196 | [0.0, 0.058823529411764705] | 51 |
| task=reconciliation | hallucination_rate | N/A | None | 0 |
| task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 51 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | field_exact | 0.9863 | [0.9863013698630136, 0.9863013698630136] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| layout=6 | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=6 | field_exact | 0.8472 | [0.6589717571452731, 1.0] | 7 |
| layout=6 | row_recall | 1.0000 | [1.0, 1.0] | 2 |
| layout=6 | row_precision | 1.0000 | [1.0, 1.0] | 2 |
| layout=6 | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| layout=6 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| layout=6 | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| layout=6 | answer_reason_exact | 0.7500 | [0.25, 1.0] | 4 |
| layout=6 | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=6 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | field_exact | 0.9444 | [0.9444444444444444, 0.9444444444444444] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.7534 | [0.7534246575342466, 0.7534246575342466] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.8182 | [0.8181818181818182, 0.8181818181818182] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | field_exact | 0.9444 | [0.9444444444444444, 0.9444444444444444] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.9872 | [0.9871794871794872, 0.9871794871794872] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.9444 | [0.9444444444444444, 0.9444444444444444] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | field_exact | 0.9863 | [0.9863013698630136, 0.9863013698630136] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | field_exact | 0.9315 | [0.9315068493150684, 0.9315068493150684] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.9863 | [0.9863013698630136, 0.9863013698630136] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.9744 | [0.9743589743589743, 0.9743589743589743] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.9863 | [0.9863013698630136, 0.9863013698630136] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | field_exact | 0.2941 | [0.29411764705882354, 0.29411764705882354] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | field_exact | 0.9265 | [0.9264705882352942, 0.9264705882352942] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.9872 | [0.9871794871794872, 0.9871794871794872] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | field_exact | 0.3846 | [0.38461538461538464, 0.38461538461538464] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | field_exact | 0.0548 | [0.0547945205479452, 0.0547945205479452] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_precision | 0.8000 | [0.8, 0.8] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | abstention_correct | 0.0784 | [0.0784313725490196, 0.0784313725490196] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.8718 | [0.8717948717948718, 0.8717948717948718] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | field_exact | 0.1429 | [0.14285714285714285, 0.14285714285714285] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | field_exact | 0.7080 | [0.7079646017699115, 0.7079646017699115] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | field_exact | 0.9697 | [0.9696969696969697, 0.9696969696969697] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | field_exact | 0.0429 | [0.04285714285714286, 0.04285714285714286] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.9853 | [0.9852941176470589, 0.9852941176470589] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | field_exact | 0.3846 | [0.38461538461538464, 0.38461538461538464] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | field_exact | 0.8889 | [0.8888888888888888, 0.8888888888888888] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | abstention_correct | 0.7143 | [0.7142857142857143, 0.7142857142857143] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.9469 | [0.9469026548672567, 0.9469026548672567] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | field_exact | 0.9444 | [0.9444444444444444, 0.9444444444444444] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | field_exact | 0.9444 | [0.9444444444444444, 0.9444444444444444] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.9231 | [0.7692307692307693, 1.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| layout=0 | json_valid | 0.9897 | [0.9591836734693877, 1.0] | 97 |
| layout=0 | field_exact | 0.8036 | [0.7316916991281673, 0.8704212565079138] | 97 |
| layout=0 | answer_reason_exact | 0.6327 | [0.4897959183673469, 0.76] | 49 |
| layout=0 | row_recall | 0.8956 | [0.7954545454545454, 0.9765625] | 32 |
| layout=0 | row_precision | 0.8925 | [0.7892961876832845, 0.9728739002932552] | 32 |
| layout=0 | abstention_correct | 0.5345 | [0.40465865833512893, 0.6529542920847269] | 48 |
| layout=0 | hallucination_rate | 0.0000 | [0.0, 0.0] | 48 |
| layout=0 | balance_roll_pass | 0.8889 | [0.6666666666666666, 1.0] | 9 |
| layout=0 | strict_json_valid | 1.0000 | [1.0, 1.0] | 97 |
| layout=0 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 97 |
| split=test_unseen_layout | json_valid | 0.9949 | [0.9847715736040609, 1.0] | 198 |
| split=test_unseen_layout | field_exact | 0.8148 | [0.766419161873866, 0.8651820041335078] | 198 |
| split=test_unseen_layout | answer_reason_exact | 0.6364 | [0.54, 0.7254901960784313] | 99 |
| split=test_unseen_layout | row_recall | 0.7178 | [0.5972027972027972, 0.8153846153846154] | 65 |
| split=test_unseen_layout | row_precision | 0.7163 | [0.5955244755244755, 0.8152892561983471] | 65 |
| split=test_unseen_layout | abstention_correct | 0.4917 | [0.4120970695970696, 0.5849583333333334] | 99 |
| split=test_unseen_layout | balance_roll_pass | 0.9565 | [0.8695652173913043, 1.0] | 23 |
| split=test_unseen_layout | hallucination_rate | 0.0000 | [0.0, 0.0] | 92 |
| split=test_unseen_layout | strict_json_valid | 1.0000 | [1.0, 1.0] | 198 |
| split=test_unseen_layout | extracted_json_valid | 1.0000 | [1.0, 1.0] | 198 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.9403 | [0.8586278169084743, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.8571 | [0.5714285714285714, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.8571 | [0.5714285714285714, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.7143 | [0.2857142857142857, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| layout=1 | json_valid | 1.0000 | [1.0, 1.0] | 101 |
| layout=1 | field_exact | 0.8257 | [0.7458154009342367, 0.8921716328206514] | 101 |
| layout=1 | row_recall | 0.5455 | [0.3939393939393939, 0.7272727272727273] | 33 |
| layout=1 | row_precision | 0.5455 | [0.3939393939393939, 0.7272727272727273] | 33 |
| layout=1 | abstention_correct | 0.4514 | [0.3272642390289449, 0.5833333333333334] | 51 |
| layout=1 | balance_roll_pass | 1.0000 | [1.0, 1.0] | 14 |
| layout=1 | hallucination_rate | 0.0000 | [0.0, 0.0] | 44 |
| layout=1 | answer_reason_exact | 0.6400 | [0.5102040816326531, 0.7843137254901961] | 50 |
| layout=1 | strict_json_valid | 1.0000 | [1.0, 1.0] | 101 |
| layout=1 | extracted_json_valid | 1.0000 | [1.0, 1.0] | 101 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.8462 | [0.6153846153846154, 1.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.9231 | [0.7692307692307693, 1.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.8462 | [0.6153846153846154, 1.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.9231 | [0.7692307692307693, 1.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.1429 | [0.0, 0.42857142857142855] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.1429 | [0.0, 0.42857142857142855] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 13 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.9301 | [0.9286289858409117, 0.9315068493150684] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.7735 | [0.5641025641025641, 0.8846153846153846] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.6667 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.3413 | [0.3333333333333333, 0.35714285714285715] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.1578 | [0.05370093242776563, 0.2586623690572119] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.8214 | [0.5, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.8214 | [0.5, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0089 | [0.0, 0.026785714285714284] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0909 | [0.0, 0.18878784390468514] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.2857 | [0.0, 0.5714285714285714] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.2857 | [0.0, 0.5714285714285714] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.1429 | [0.0, 0.42857142857142855] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.8799 | [0.6438809469782921, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.8333 | [0.5, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.8333 | [0.5, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.8333 | [0.5, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.9957 | [0.987012987012987, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.9921 | [0.9761904761904762, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.9762 | [0.9285714285714286, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.0791 | [0.008695652173913044, 0.20298247106875428] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.9798 | [0.9393939393939394, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.9333 | [0.8, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 6 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.7522 | [0.5882352941176471, 0.8529411764705882] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.8442 | [0.5714285714285714, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.8299 | [0.5584415584415584, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.1655 | [0.05102040816326531, 0.3185504971219257] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 1.0000 | [1.0, 1.0] | 7 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.1239 | [0.038461538461538464, 0.16666666666666666] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 3 |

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

## qwen3.5-9b-instruct-full

| Slice | Metric | Value | 95% CI | N |
| --- | --- | --- | --- | --- |
| all | json_valid | 0.1030 | [0.08537782139352307, 0.12287712287712288] | 1000 |
| all | field_exact | 0.0811 | [0.06546596248747431, 0.09813209837071442] | 1000 |
| all | row_recall | 0.0887 | [0.05740181268882175, 0.12312312312312312] | 327 |
| all | row_precision | 0.0849 | [0.05519480519480519, 0.11793611793611794] | 327 |
| all | abstention_correct | 0.0568 | [0.03727180527383367, 0.07625240376780418] | 486 |
| all | balance_roll_pass | 0.1441 | [0.0847457627118644, 0.19491525423728814] | 118 |
| all | answer_reason_exact | 0.0079 | [0.0, 0.01609657947686117] | 505 |
| all | hallucination_rate | 0.0018 | [0.0, 0.005294117647058824] | 50 |
| all | strict_json_valid | 0.1010 | [0.08341511285574092, 0.12091179385530228] | 1000 |
| all | extracted_json_valid | 0.1030 | [0.08537782139352307, 0.12287712287712288] | 1000 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| format=pdf | json_valid | 0.1000 | [0.07334963325183375, 0.12755102040816327] | 400 |
| format=pdf | field_exact | 0.0829 | [0.05949747234384978, 0.11033556107959067] | 400 |
| format=pdf | row_recall | 0.0682 | [0.030303030303030304, 0.11450381679389313] | 132 |
| format=pdf | row_precision | 0.0682 | [0.030303030303030304, 0.11450381679389313] | 132 |
| format=pdf | abstention_correct | 0.0699 | [0.03278688524590164, 0.10471204188481675] | 186 |
| format=pdf | balance_roll_pass | 0.1364 | [0.06060606060606061, 0.22727272727272727] | 66 |
| format=pdf | answer_reason_exact | 0.0050 | [0.0, 0.018779342723004695] | 202 |
| format=pdf | hallucination_rate | 0.0000 | [0.0, 0.0] | 20 |
| format=pdf | strict_json_valid | 0.0950 | [0.06835443037974684, 0.12239583333333333] | 400 |
| format=pdf | extracted_json_valid | 0.1000 | [0.07334963325183375, 0.12755102040816327] | 400 |
| task=full_extraction | json_valid | 0.1333 | [0.08484848484848485, 0.18181818181818182] | 165 |
| task=full_extraction | field_exact | 0.1252 | [0.07996067411861127, 0.17218293182032102] | 165 |
| task=full_extraction | row_recall | 0.1220 | [0.07317073170731707, 0.17073170731707318] | 164 |
| task=full_extraction | row_precision | 0.1175 | [0.06873614190687362, 0.16796008869179602] | 164 |
| task=full_extraction | abstention_correct | 0.0981 | [0.05372117400419287, 0.14526554856743537] | 159 |
| task=full_extraction | balance_roll_pass | 0.1441 | [0.0847457627118644, 0.19491525423728814] | 118 |
| task=full_extraction | hallucination_rate | 0.0040 | [0.0, 0.012032085561497327] | 22 |
| task=full_extraction | strict_json_valid | 0.1333 | [0.08484848484848485, 0.18181818181818182] | 165 |
| task=full_extraction | extracted_json_valid | 0.1333 | [0.08484848484848485, 0.18181818181818182] | 165 |
| language=FR | json_valid | 0.1121 | [0.08409090909090909, 0.14563106796116504] | 437 |
| language=FR | field_exact | 0.0881 | [0.06574597212210044, 0.11825809512891013] | 437 |
| language=FR | row_recall | 0.0833 | [0.0410958904109589, 0.1310344827586207] | 144 |
| language=FR | row_precision | 0.0799 | [0.03819444444444445, 0.125] | 144 |
| language=FR | abstention_correct | 0.0533 | [0.025193798449612403, 0.08665008291873963] | 214 |
| language=FR | balance_roll_pass | 0.1277 | [0.0425531914893617, 0.23404255319148937] | 47 |
| language=FR | answer_reason_exact | 0.0045 | [0.0, 0.013953488372093023] | 221 |
| language=FR | hallucination_rate | 0.0000 | [0.0, 0.0] | 18 |
| language=FR | strict_json_valid | 0.1076 | [0.08009153318077804, 0.1407766990291262] | 437 |
| language=FR | extracted_json_valid | 0.1121 | [0.08409090909090909, 0.14563106796116504] | 437 |
| layout=3 | json_valid | 0.2368 | [0.11764705882352941, 0.36363636363636365] | 38 |
| layout=3 | field_exact | 0.1842 | [0.07692307692307693, 0.3055555555555556] | 38 |
| layout=3 | row_recall | 0.0000 | [0.0, 0.0] | 12 |
| layout=3 | row_precision | 0.0000 | [0.0, 0.0] | 12 |
| layout=3 | abstention_correct | 0.0000 | [0.0, 0.0] | 19 |
| layout=3 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 5 |
| layout=3 | answer_reason_exact | 0.0500 | [0.0, 0.15789473684210525] | 20 |
| layout=3 | hallucination_rate | N/A | None | 0 |
| layout=3 | strict_json_valid | 0.1842 | [0.07692307692307693, 0.3055555555555556] | 38 |
| layout=3 | extracted_json_valid | 0.2368 | [0.11764705882352941, 0.36363636363636365] | 38 |
| split=test | json_valid | 0.1190 | [0.08722741433021806, 0.15644171779141106] | 336 |
| split=test | field_exact | 0.0958 | [0.06620288633719663, 0.129012731348368] | 336 |
| split=test | row_recall | 0.0818 | [0.03636363636363636, 0.13274336283185842] | 110 |
| split=test | row_precision | 0.0707 | [0.030303030303030304, 0.11818181818181818] | 110 |
| split=test | abstention_correct | 0.0288 | [0.00789760348583878, 0.055733618233618235] | 156 |
| split=test | balance_roll_pass | 0.0976 | [0.024390243902439025, 0.1951219512195122] | 41 |
| split=test | answer_reason_exact | 0.0058 | [0.0, 0.01818181818181818] | 171 |
| split=test | hallucination_rate | 0.0055 | [0.0, 0.016544117647058824] | 16 |
| split=test | strict_json_valid | 0.1131 | [0.08211143695014662, 0.14912280701754385] | 336 |
| split=test | extracted_json_valid | 0.1190 | [0.08722741433021806, 0.15644171779141106] | 336 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| task=summary_only | json_valid | 0.0909 | [0.048484848484848485, 0.1393939393939394] | 165 |
| task=summary_only | field_exact | 0.0525 | [0.02499527387606513, 0.08290773178852304] | 165 |
| task=summary_only | abstention_correct | 0.0759 | [0.0379746835443038, 0.12658227848101267] | 158 |
| task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 15 |
| task=summary_only | strict_json_valid | 0.0909 | [0.048484848484848485, 0.1393939393939394] | 165 |
| task=summary_only | extracted_json_valid | 0.0909 | [0.048484848484848485, 0.1393939393939394] | 165 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| task=continuation | json_valid | 0.0788 | [0.04242424242424243, 0.11515151515151516] | 165 |
| task=continuation | field_exact | 0.0168 | [0.008334627284517823, 0.025736173964479712] | 165 |
| task=continuation | row_recall | 0.0552 | [0.024539877300613498, 0.09202453987730061] | 163 |
| task=continuation | row_precision | 0.0521 | [0.02147239263803681, 0.08588957055214724] | 163 |
| task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 165 |
| task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 13 |
| task=continuation | strict_json_valid | 0.0788 | [0.04242424242424243, 0.11515151515151516] | 165 |
| task=continuation | extracted_json_valid | 0.0788 | [0.04242424242424243, 0.11515151515151516] | 165 |
| layout=9 | json_valid | 0.1714 | [0.06666666666666667, 0.2682926829268293] | 35 |
| layout=9 | field_exact | 0.1324 | [0.043067846607669616, 0.22855082912761354] | 35 |
| layout=9 | row_recall | 0.0833 | [0.0, 0.21428571428571427] | 12 |
| layout=9 | row_precision | 0.0833 | [0.0, 0.21428571428571427] | 12 |
| layout=9 | abstention_correct | 0.0526 | [0.0, 0.1875] | 19 |
| layout=9 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 17 |
| layout=9 | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| layout=9 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 5 |
| layout=9 | strict_json_valid | 0.1714 | [0.06666666666666667, 0.2682926829268293] | 35 |
| layout=9 | extracted_json_valid | 0.1714 | [0.06666666666666667, 0.2682926829268293] | 35 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | field_exact | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| task=reconciliation | json_valid | 0.1152 | [0.06666666666666667, 0.1696969696969697] | 165 |
| task=reconciliation | field_exact | 0.1152 | [0.06666666666666667, 0.1696969696969697] | 165 |
| task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 165 |
| task=reconciliation | hallucination_rate | N/A | None | 0 |
| task=reconciliation | strict_json_valid | 0.1152 | [0.06666666666666667, 0.1696969696969697] | 165 |
| task=reconciliation | extracted_json_valid | 0.1152 | [0.06666666666666667, 0.1696969696969697] | 165 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| format=csv | json_valid | 0.0952 | [0.06349206349206349, 0.13166144200626959] | 315 |
| format=csv | field_exact | 0.0756 | [0.04940308190295596, 0.1058126022908497] | 315 |
| format=csv | row_recall | 0.1058 | [0.049019607843137254, 0.16037735849056603] | 104 |
| format=csv | row_precision | 0.1058 | [0.049019607843137254, 0.16037735849056603] | 104 |
| format=csv | abstention_correct | 0.0705 | [0.03164556962025317, 0.11038961038961038] | 156 |
| format=csv | answer_reason_exact | 0.0063 | [0.0, 0.023121387283236993] | 159 |
| format=csv | balance_roll_pass | 0.1538 | [0.057692307692307696, 0.25] | 52 |
| format=csv | hallucination_rate | 0.0000 | [0.0, 0.0] | 15 |
| format=csv | strict_json_valid | 0.0952 | [0.06349206349206349, 0.13166144200626959] | 315 |
| format=csv | extracted_json_valid | 0.0952 | [0.06349206349206349, 0.13166144200626959] | 315 |
| language=EN | json_valid | 0.0959 | [0.070298769771529, 0.1183533447684391] | 563 |
| language=EN | field_exact | 0.0756 | [0.053758631828357946, 0.09471366525200874] | 563 |
| language=EN | row_recall | 0.0929 | [0.056179775280898875, 0.13333333333333333] | 183 |
| language=EN | row_precision | 0.0889 | [0.0533596837944664, 0.1257985257985258] | 183 |
| language=EN | abstention_correct | 0.0595 | [0.0341624149659864, 0.08715986394557823] | 272 |
| language=EN | answer_reason_exact | 0.0106 | [0.0, 0.023809523809523808] | 284 |
| language=EN | balance_roll_pass | 0.1549 | [0.07042253521126761, 0.2535211267605634] | 71 |
| language=EN | hallucination_rate | 0.0028 | [0.0, 0.011029411764705883] | 32 |
| language=EN | strict_json_valid | 0.0959 | [0.070298769771529, 0.1183533447684391] | 563 |
| language=EN | extracted_json_valid | 0.0959 | [0.070298769771529, 0.1183533447684391] | 563 |
| layout=7 | json_valid | 0.0667 | [0.0, 0.15151515151515152] | 30 |
| layout=7 | field_exact | 0.0662 | [0.0, 0.15026982150269821] | 30 |
| layout=7 | row_recall | 0.1000 | [0.0, 0.3333333333333333] | 10 |
| layout=7 | row_precision | 0.1000 | [0.0, 0.3333333333333333] | 10 |
| layout=7 | abstention_correct | 0.0000 | [0.0, 0.0] | 15 |
| layout=7 | balance_roll_pass | 0.2500 | [0.0, 0.75] | 4 |
| layout=7 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 15 |
| layout=7 | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| layout=7 | strict_json_valid | 0.0667 | [0.0, 0.15151515151515152] | 30 |
| layout=7 | extracted_json_valid | 0.0667 | [0.0, 0.15151515151515152] | 30 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | field_exact | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | json_valid | 0.1667 | [0.0, 0.5] | 6 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | field_exact | 0.1667 | [0.0, 0.5] | 6 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | strict_json_valid | 0.1667 | [0.0, 0.5] | 6 |
| joint:format=csv|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 0.1667 | [0.0, 0.5] | 6 |
| task=qa | json_valid | 0.1000 | [0.07079646017699115, 0.1317365269461078] | 340 |
| task=qa | field_exact | 0.0882 | [0.06006006006006006, 0.11830985915492957] | 340 |
| task=qa | answer_reason_exact | 0.0118 | [0.002890173410404624, 0.02373887240356083] | 340 |
| task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 4 |
| task=qa | hallucination_rate | N/A | None | 0 |
| task=qa | strict_json_valid | 0.0941 | [0.06432748538011696, 0.12427745664739884] | 340 |
| task=qa | extracted_json_valid | 0.1000 | [0.07079646017699115, 0.1317365269461078] | 340 |
| layout=5 | json_valid | 0.1081 | [0.02564102564102564, 0.21052631578947367] | 37 |
| layout=5 | field_exact | 0.0882 | [0.00696594427244582, 0.18518518518518517] | 37 |
| layout=5 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 19 |
| layout=5 | row_recall | 0.0000 | [0.0, 0.0] | 12 |
| layout=5 | row_precision | 0.0000 | [0.0, 0.0] | 12 |
| layout=5 | abstention_correct | 0.0556 | [0.0, 0.16666666666666666] | 18 |
| layout=5 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 5 |
| layout=5 | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| layout=5 | strict_json_valid | 0.1081 | [0.02564102564102564, 0.21052631578947367] | 37 |
| layout=5 | extracted_json_valid | 0.1081 | [0.02564102564102564, 0.21052631578947367] | 37 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | field_exact | 0.2466 | [0.0, 0.7397260273972602] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_recall | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | row_precision | 0.0909 | [0.0, 0.2727272727272727] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | abstention_correct | 0.0694 | [0.0, 0.20833333333333334] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | hallucination_rate | 0.0882 | [0.08823529411764706, 0.08823529411764706] | 1 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | strict_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=full_extraction | extracted_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| format=capture | json_valid | 0.1158 | [0.08191126279863481, 0.1541095890410959] | 285 |
| format=capture | field_exact | 0.0846 | [0.056908209402525965, 0.11641907260425488] | 285 |
| format=capture | row_recall | 0.0989 | [0.04395604395604396, 0.16483516483516483] | 91 |
| format=capture | row_precision | 0.0854 | [0.03557312252964427, 0.14657814096016344] | 91 |
| format=capture | abstention_correct | 0.0250 | [0.006226053639846744, 0.04896994258696386] | 144 |
| format=capture | answer_reason_exact | 0.0139 | [0.0, 0.03355704697986577] | 144 |
| format=capture | hallucination_rate | 0.0059 | [0.0, 0.01764705882352941] | 15 |
| format=capture | strict_json_valid | 0.1158 | [0.08191126279863481, 0.1541095890410959] | 285 |
| format=capture | extracted_json_valid | 0.1158 | [0.08191126279863481, 0.1541095890410959] | 285 |
| layout=8 | json_valid | 0.0857 | [0.0, 0.21875] | 35 |
| layout=8 | field_exact | 0.0783 | [0.0, 0.1982272360999194] | 35 |
| layout=8 | row_recall | 0.0833 | [0.0, 0.25] | 12 |
| layout=8 | row_precision | 0.0227 | [0.0, 0.06818181818181818] | 12 |
| layout=8 | abstention_correct | 0.0104 | [0.0, 0.034722222222222224] | 20 |
| layout=8 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 17 |
| layout=8 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 3 |
| layout=8 | hallucination_rate | 0.0882 | [0.08823529411764706, 0.08823529411764706] | 1 |
| layout=8 | strict_json_valid | 0.0857 | [0.0, 0.21875] | 35 |
| layout=8 | extracted_json_valid | 0.0857 | [0.0, 0.21875] | 35 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| layout=10 | json_valid | 0.0323 | [0.0, 0.10714285714285714] | 31 |
| layout=10 | field_exact | 0.0318 | [0.0, 0.10576923076923077] | 31 |
| layout=10 | row_recall | 0.1000 | [0.0, 0.3] | 10 |
| layout=10 | row_precision | 0.1000 | [0.0, 0.3] | 10 |
| layout=10 | abstention_correct | 0.0000 | [0.0, 0.0] | 10 |
| layout=10 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 16 |
| layout=10 | balance_roll_pass | 0.2500 | [0.0, 0.75] | 4 |
| layout=10 | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| layout=10 | strict_json_valid | 0.0323 | [0.0, 0.10714285714285714] | 31 |
| layout=10 | extracted_json_valid | 0.0323 | [0.0, 0.10714285714285714] | 31 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | json_valid | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | field_exact | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | strict_json_valid | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=pdf|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | json_valid | 0.2000 | [0.0, 0.75] | 5 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | field_exact | 0.2000 | [0.0, 0.75] | 5 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | strict_json_valid | 0.2000 | [0.0, 0.75] | 5 |
| joint:format=capture|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 0.2000 | [0.0, 0.75] | 5 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=csv|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 5 |
| layout=11 | json_valid | 0.0909 | [0.0, 0.18181818181818182] | 33 |
| layout=11 | field_exact | 0.0460 | [0.0, 0.12097881541593078] | 33 |
| layout=11 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 18 |
| layout=11 | row_recall | 0.2000 | [0.0, 0.4166666666666667] | 10 |
| layout=11 | row_precision | 0.2000 | [0.0, 0.4166666666666667] | 10 |
| layout=11 | abstention_correct | 0.0000 | [0.0, 0.0] | 15 |
| layout=11 | balance_roll_pass | 0.2500 | [0.0, 0.75] | 4 |
| layout=11 | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| layout=11 | strict_json_valid | 0.0909 | [0.0, 0.18181818181818182] | 33 |
| layout=11 | extracted_json_valid | 0.0909 | [0.0, 0.18181818181818182] | 33 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=capture|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 5 |
| layout=4 | json_valid | 0.1111 | [0.025, 0.2222222222222222] | 36 |
| layout=4 | field_exact | 0.0833 | [0.017039759438690277, 0.1724137931034483] | 36 |
| layout=4 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 18 |
| layout=4 | abstention_correct | 0.1265 | [0.01388888888888889, 0.30864197530864196] | 18 |
| layout=4 | row_recall | 0.1667 | [0.0, 0.36363636363636365] | 12 |
| layout=4 | row_precision | 0.1667 | [0.0, 0.36363636363636365] | 12 |
| layout=4 | balance_roll_pass | 0.3333 | [0.0, 1.0] | 3 |
| layout=4 | hallucination_rate | 0.0000 | [0.0, 0.0] | 4 |
| layout=4 | strict_json_valid | 0.1111 | [0.025, 0.2222222222222222] | 36 |
| layout=4 | extracted_json_valid | 0.1111 | [0.025, 0.2222222222222222] | 36 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | json_valid | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | field_exact | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | strict_json_valid | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=pdf|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| layout=2 | json_valid | 0.1379 | [0.037037037037037035, 0.25] | 29 |
| layout=2 | field_exact | 0.1379 | [0.037037037037037035, 0.25] | 29 |
| layout=2 | abstention_correct | 0.0000 | [0.0, 0.0] | 11 |
| layout=2 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 14 |
| layout=2 | row_recall | 0.0000 | [0.0, 0.0] | 10 |
| layout=2 | row_precision | 0.0000 | [0.0, 0.0] | 10 |
| layout=2 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 4 |
| layout=2 | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| layout=2 | strict_json_valid | 0.1379 | [0.037037037037037035, 0.25] | 29 |
| layout=2 | extracted_json_valid | 0.1379 | [0.037037037037037035, 0.25] | 29 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=4|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| layout=6 | json_valid | 0.1250 | [0.027777777777777776, 0.26666666666666666] | 32 |
| layout=6 | field_exact | 0.0954 | [0.0037926675094816687, 0.22751926919783044] | 32 |
| layout=6 | row_recall | 0.1000 | [0.0, 0.3] | 10 |
| layout=6 | row_precision | 0.0500 | [0.0, 0.15] | 10 |
| layout=6 | abstention_correct | 0.0000 | [0.0, 0.0] | 11 |
| layout=6 | balance_roll_pass | 0.0000 | [0.0, 0.0] | 4 |
| layout=6 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 17 |
| layout=6 | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| layout=6 | strict_json_valid | 0.1250 | [0.027777777777777776, 0.26666666666666666] | 32 |
| layout=6 | extracted_json_valid | 0.1250 | [0.027777777777777776, 0.26666666666666666] | 32 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_recall | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | balance_roll_pass | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | json_valid | 0.5000 | [0.16666666666666666, 0.8333333333333334] | 6 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | field_exact | 0.1667 | [0.0, 0.5] | 6 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 6 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | strict_json_valid | 0.1667 | [0.0, 0.5] | 6 |
| joint:format=pdf|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 0.5000 | [0.16666666666666666, 0.8333333333333334] | 6 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | field_exact | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.4932 | [0.0, 0.9863013698630136] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_recall | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | row_precision | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | json_valid | 0.4000 | [0.0, 0.8] | 5 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | field_exact | 0.4000 | [0.0, 0.8] | 5 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | strict_json_valid | 0.4000 | [0.0, 0.8] | 5 |
| joint:format=csv|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 0.4000 | [0.0, 0.8] | 5 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | field_exact | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | strict_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=FR|layout=3|split=test|task=qa | extracted_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=FR|layout=3|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | field_exact | 0.1005 | [0.0, 0.3013698630136986] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_recall | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | row_precision | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=7|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | json_valid | 0.5000 | [0.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | field_exact | 0.5000 | [0.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | strict_json_valid | 0.5000 | [0.0, 1.0] | 4 |
| joint:format=pdf|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 0.5000 | [0.0, 1.0] | 4 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=10|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=11|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=8|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | field_exact | 0.0973 | [0.0, 0.2920353982300885] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.2329 | [0.0, 0.6986301369863014] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 0.0926 | [0.0, 0.2777777777777778] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | field_exact | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=7|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=7|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | json_valid | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | field_exact | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | strict_json_valid | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=csv|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 0.2000 | [0.0, 0.6] | 5 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=2|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=2|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | json_valid | 0.2500 | [0.0, 0.75] | 4 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | field_exact | 0.2500 | [0.0, 0.75] | 4 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | strict_json_valid | 0.2500 | [0.0, 0.75] | 4 |
| joint:format=pdf|language=EN|layout=8|split=test|task=qa | extracted_json_valid | 0.2500 | [0.0, 0.75] | 4 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.4936 | [0.0, 0.9871794871794872] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_recall | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | row_precision | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=5|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | field_exact | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=reconciliation | extracted_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=pdf|language=EN|layout=4|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 5 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | field_exact | 0.0531 | [0.05309734513274336, 0.05309734513274336] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | row_recall | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | row_precision | 0.5000 | [0.5, 0.5] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=continuation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=10|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=10|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=8|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=3|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | field_exact | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | strict_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=csv|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.4932 | [0.0, 0.9863013698630136] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_recall | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | row_precision | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=capture|language=FR|layout=9|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | field_exact | 0.0442 | [0.0, 0.08849557522123894] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_recall | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | row_precision | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=continuation | extracted_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=FR|layout=9|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=5|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=6|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=8|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=8|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=8|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=8|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=8|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=2|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=7|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=2|split=test|task=qa | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=qa | field_exact | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=2|split=test|task=qa | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=qa | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | field_exact | 0.0882 | [0.0, 0.2647058823529412] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=csv|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 0.3333 | [0.0, 1.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=FR|layout=3|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=FR|layout=6|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=6|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=6|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | field_exact | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=EN|layout=7|split=test|task=reconciliation | extracted_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=2|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=7|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=7|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=summary_only | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=summary_only | field_exact | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=6|split=test|task=summary_only | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=FR|layout=6|split=test|task=summary_only | extracted_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=8|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=8|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | balance_roll_pass | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=EN|layout=5|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=9|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | field_exact | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | strict_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=3|split=test|task=reconciliation | extracted_json_valid | 1.0000 | [1.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=summary_only | json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=summary_only | field_exact | 0.4444 | [0.4444444444444444, 0.4444444444444444] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 1.0000 | [1.0, 1.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | field_exact | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=reconciliation | extracted_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=11|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=11|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=11|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=10|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=6|split=test|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=4|split=test|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=4|split=test|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=7|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | field_exact | 0.1712 | [0.0, 0.3424657534246575] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_recall | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | row_precision | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | strict_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=csv|language=FR|layout=9|split=test|task=continuation | extracted_json_valid | 0.5000 | [0.0, 1.0] | 2 |
| joint:format=capture|language=EN|layout=5|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=5|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=EN|layout=5|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=6|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=6|split=test|task=full_extraction | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=4|split=test|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=EN|layout=11|split=test|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| layout=0 | json_valid | 0.0904 | [0.0625, 0.12158054711246201] | 332 |
| layout=0 | field_exact | 0.0717 | [0.047058075969592265, 0.09827777888000044] | 332 |
| layout=0 | answer_reason_exact | 0.0000 | [0.0, 0.0] | 167 |
| layout=0 | row_recall | 0.0909 | [0.035398230088495575, 0.1509433962264151] | 110 |
| layout=0 | row_precision | 0.0909 | [0.035398230088495575, 0.1509433962264151] | 110 |
| layout=0 | abstention_correct | 0.0631 | [0.029940119760479042, 0.10308285163776493] | 165 |
| layout=0 | balance_roll_pass | 0.1818 | [0.06060606060606061, 0.30303030303030304] | 33 |
| layout=0 | hallucination_rate | 0.0000 | [0.0, 0.0] | 14 |
| layout=0 | strict_json_valid | 0.0904 | [0.0625, 0.12158054711246201] | 332 |
| layout=0 | extracted_json_valid | 0.0904 | [0.0625, 0.12158054711246201] | 332 |
| split=test_unseen_layout | json_valid | 0.0949 | [0.0703125, 0.12094395280235988] | 664 |
| split=test_unseen_layout | field_exact | 0.0736 | [0.05454377958153382, 0.09564353024142985] | 664 |
| split=test_unseen_layout | answer_reason_exact | 0.0090 | [0.0, 0.021341463414634148] | 334 |
| split=test_unseen_layout | row_recall | 0.0922 | [0.0593607305936073, 0.136986301369863] | 217 |
| split=test_unseen_layout | row_precision | 0.0922 | [0.0593607305936073, 0.136986301369863] | 217 |
| split=test_unseen_layout | abstention_correct | 0.0700 | [0.043043043043043044, 0.09927916120576671] | 330 |
| split=test_unseen_layout | balance_roll_pass | 0.1688 | [0.09090909090909091, 0.24675324675324675] | 77 |
| split=test_unseen_layout | hallucination_rate | 0.0000 | [0.0, 0.0] | 34 |
| split=test_unseen_layout | strict_json_valid | 0.0949 | [0.0703125, 0.12094395280235988] | 664 |
| split=test_unseen_layout | extracted_json_valid | 0.0949 | [0.0703125, 0.12094395280235988] | 664 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.0889 | [0.022222222222222223, 0.17391304347826086] | 45 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.0889 | [0.022222222222222223, 0.17391304347826086] | 45 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 45 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 0.0889 | [0.022222222222222223, 0.17391304347826086] | 45 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0889 | [0.022222222222222223, 0.17391304347826086] | 45 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.0408 | [0.0, 0.12232620320855615] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0189 | [0.0, 0.05681818181818182] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.0455 | [0.0, 0.18181818181818182] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0134 | [0.0, 0.053475935828877004] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.0455 | [0.0, 0.18181818181818182] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.0455 | [0.0, 0.18181818181818182] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0455 | [0.0, 0.18181818181818182] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0455 | [0.0, 0.18181818181818182] | 22 |
| layout=1 | json_valid | 0.0994 | [0.06784660766961652, 0.13125] | 332 |
| layout=1 | field_exact | 0.0755 | [0.04555135984252764, 0.10485188206357353] | 332 |
| layout=1 | row_recall | 0.0935 | [0.04716981132075472, 0.15454545454545454] | 107 |
| layout=1 | row_precision | 0.0935 | [0.04716981132075472, 0.15454545454545454] | 107 |
| layout=1 | abstention_correct | 0.0769 | [0.039337474120082816, 0.11536281179138322] | 165 |
| layout=1 | answer_reason_exact | 0.0180 | [0.0, 0.03773584905660377] | 167 |
| layout=1 | balance_roll_pass | 0.1591 | [0.045454545454545456, 0.2727272727272727] | 44 |
| layout=1 | hallucination_rate | 0.0000 | [0.0, 0.0] | 20 |
| layout=1 | strict_json_valid | 0.0994 | [0.06784660766961652, 0.13125] | 332 |
| layout=1 | extracted_json_valid | 0.0994 | [0.06784660766961652, 0.13125] | 332 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 0.3636 | [0.09090909090909091, 0.6363636363636364] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.3636 | [0.09090909090909091, 0.6363636363636364] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.3636 | [0.09090909090909091, 0.6363636363636364] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.3636 | [0.09090909090909091, 0.6363636363636364] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.3636 | [0.09090909090909091, 0.6363636363636364] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.3636 | [0.09090909090909091, 0.6363636363636364] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.3636 | [0.09090909090909091, 0.6363636363636364] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.3636 | [0.09090909090909091, 0.6363636363636364] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.0909 | [0.0, 0.2727272727272727] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.0909 | [0.0, 0.2727272727272727] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0909 | [0.0, 0.2727272727272727] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0909 | [0.0, 0.2727272727272727] | 11 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.0444 | [0.0, 0.1111111111111111] | 45 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.0444 | [0.0, 0.1111111111111111] | 45 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0222 | [0.0, 0.06818181818181818] | 45 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 0.0444 | [0.0, 0.1111111111111111] | 45 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0444 | [0.0, 0.1111111111111111] | 45 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.0112 | [0.0, 0.0336239103362391] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.0120 | [0.0, 0.03609625668449198] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.1364 | [0.0, 0.3181818181818182] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0154 | [0.0, 0.03896103896103896] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 0.1364 | [0.0, 0.3181818181818182] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.1364 | [0.0, 0.3181818181818182] | 22 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 0.1364 | [0.0, 0.2727272727272727] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.1364 | [0.0, 0.2727272727272727] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.1364 | [0.0, 0.2727272727272727] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.1364 | [0.0, 0.2727272727272727] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.1364 | [0.0, 0.2727272727272727] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.1364 | [0.0, 0.2727272727272727] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.1364 | [0.0, 0.2727272727272727] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.1364 | [0.0, 0.2727272727272727] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 0.1364 | [0.0, 0.3181818181818182] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.0375 | [0.0, 0.08810709838107098] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.1364 | [0.0, 0.3181818181818182] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.1364 | [0.0, 0.3181818181818182] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 3 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 0.1364 | [0.0, 0.3181818181818182] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.1364 | [0.0, 0.3181818181818182] | 22 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.2000 | [0.08888888888888889, 0.3181818181818182] | 45 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.1778 | [0.06666666666666667, 0.2826086956521739] | 45 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 45 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 0.2000 | [0.08888888888888889, 0.3181818181818182] | 45 |
| joint:format=capture|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 0.2000 | [0.08888888888888889, 0.3181818181818182] | 45 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | json_valid | 0.1818 | [0.0, 0.45454545454545453] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | field_exact | 0.1249 | [0.0, 0.29417249417249414] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_recall | 0.1000 | [0.0, 0.3] | 10 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | row_precision | 0.1000 | [0.0, 0.3] | 10 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0628 | [0.0, 0.15584415584415584] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.1818 | [0.0, 0.45454545454545453] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.1818 | [0.0, 0.45454545454545453] | 11 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | json_valid | 0.1364 | [0.0, 0.3181818181818182] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | field_exact | 0.1364 | [0.0, 0.3181818181818182] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.1364 | [0.0, 0.3181818181818182] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.1364 | [0.0, 0.3181818181818182] | 22 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | json_valid | 0.0222 | [0.0, 0.06976744186046512] | 45 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 45 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 45 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | strict_json_valid | 0.0222 | [0.0, 0.06976744186046512] | 45 |
| joint:format=csv|language=EN|layout=1|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0222 | [0.0, 0.06976744186046512] | 45 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | N/A | None | 0 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.0133 | [0.0, 0.03982300884955752] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 1 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | json_valid | 0.1818 | [0.0, 0.45454545454545453] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | field_exact | 0.0519 | [0.0, 0.12987012987012986] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | abstention_correct | 0.1818 | [0.0, 0.45454545454545453] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.1818 | [0.0, 0.45454545454545453] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.1818 | [0.0, 0.45454545454545453] | 11 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | json_valid | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | field_exact | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | answer_reason_exact | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | hallucination_rate | N/A | None | 0 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | strict_json_valid | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=csv|language=FR|layout=0|split=test_unseen_layout|task=qa | extracted_json_valid | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | json_valid | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | field_exact | 0.1494 | [0.012987012987012986, 0.2987012987012987] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | abstention_correct | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | hallucination_rate | 0.0000 | [0.0, 0.0] | 4 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | strict_json_valid | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=pdf|language=EN|layout=1|split=test_unseen_layout|task=summary_only | extracted_json_valid | 0.1818 | [0.045454545454545456, 0.36363636363636365] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | field_exact | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | answer_reason_exact | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | strict_json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=reconciliation | extracted_json_valid | 0.0455 | [0.0, 0.13636363636363635] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | json_valid | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | field_exact | 0.0903 | [0.0, 0.22494172494172496] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_recall | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | row_precision | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | abstention_correct | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | balance_roll_pass | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | strict_json_valid | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=full_extraction | extracted_json_valid | 0.0909 | [0.0, 0.22727272727272727] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | json_valid | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | field_exact | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_recall | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | row_precision | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | hallucination_rate | N/A | None | 0 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | strict_json_valid | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=pdf|language=FR|layout=0|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.0000 | [0.0, 0.0] | 22 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | json_valid | 0.1818 | [0.0, 0.36363636363636365] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | field_exact | 0.0478 | [0.0, 0.10606060606060606] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_recall | 0.1111 | [0.0, 0.3333333333333333] | 9 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | row_precision | 0.1111 | [0.0, 0.3333333333333333] | 9 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | abstention_correct | 0.0000 | [0.0, 0.0] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | hallucination_rate | 0.0000 | [0.0, 0.0] | 2 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | strict_json_valid | 0.1818 | [0.0, 0.36363636363636365] | 11 |
| joint:format=capture|language=EN|layout=1|split=test_unseen_layout|task=continuation | extracted_json_valid | 0.1818 | [0.0, 0.36363636363636365] | 11 |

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
