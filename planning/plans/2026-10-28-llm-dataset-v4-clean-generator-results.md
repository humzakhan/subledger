# v4 dataset build results

Training export ready; independent review pending. 5,000 statements, 30,000 examples. Every frozen batch passed the strict row-local universal gate with zero violations. No human accuracy pass, reviewed gold, real-bank coverage or trained model is claimed.

Final batch 005 attempted 500 statements and failed with one printed_literal_lost_native violation in native-PDF statement 5400 (full_extraction). It was never frozen and is excluded from every training split. No regeneration was started because it could not finish before 19:45. The remaining 500 target statements were not attempted. This unresolved native-literal failure remains a generator limitation; the exported subset consists solely of zero-gate batches.

Generation/export completed locally at 2026-10-28T19:42:21.294837-04:00. The 19:45 generation cutoff was enforced by an owned-process-group supervisor. The 6,000-statement target was reduced to the completed, gated set under the authorized time budget; no further generation starts.

| Batch | Statements | Examples | Gate violations | CPU render seconds | OCR/gate seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| 000 | 1000 | 6000 | 0 | 132.99 | 637.07 |
| 001 | 1000 | 6000 | 0 | 132.68 | 649.70 |
| 002 | 1000 | 6000 | 0 | 149.60 | 650.80 |
| 003 | 1000 | 6000 | 0 | 150.44 | 647.74 |
| 004 | 1000 | 6000 | 0 | 148.73 | 644.00 |



The first batch-001 attempt was interrupted and never frozen after a CSV quotation-escaping violation in training statement 1314 (layout 6). A clean-name quotation-mark guard was added without relaxing the gate. All 300 pilot statements were rendered/OCRed and gated again before full batching resumed. The entire failed batch was regenerated; no examples were filtered. Batch 000 remains immutable with its original source snapshot. Failed/earlier staging is excluded from training exports.

Frozen splits were assigned by seed before full generation. Layout 0 (FR) and 1 (EN) are excluded from train/val/test and reserved for test_unseen_layout. No split or template was changed after generation. The partial final batch retains its original seed assignments. Pilot seeds are excluded. Pool snapshots and per-batch source hashes remain local.

## Distributions

Counts below are example counts; statement format counts are in the batch table/report.

format: {"pdf": 12000, "capture": 7500, "csv": 10500}.

task: {"full_extraction": 5000, "summary_only": 5000, "qa": 10000, "reconciliation": 5000, "continuation": 5000}.

layout: {"0": 2502, "1": 2502, "2": 2502, "3": 2502, "4": 2502, "5": 2502, "6": 2502, "7": 2502, "8": 2496, "9": 2496, "10": 2496, "11": 2496}.

language: {"FR": 10002, "EN": 19998}.

split: {"test_unseen_layout": 5004, "val": 2496, "test": 2496, "train": 20004}.

Complete chat tokens (cl100k_base): minimum 496, median 959.0, p95 2803, maximum 4076; all below 8,192. The manifest also records the token histogram and SHA-256/count for each of four split files.

Full-set capture signs (unique full-extraction fields): 3947/14500 labelled (27.22%), 10553/14500 illegible (72.78%). Missing signs are not inferred from dates, other rows, amounts or balances.

Final corrected pilot: 300 statements, 1800 examples, 0 strict-gate violations. Capture signs 252/870 labelled (28.97%), 618/870 illegible (71.03%). Pilot runtime 230.48 seconds, mean 0.767 seconds/statement. Python source: 1634 lines including permitted OCR/capture reuse.

The support checker and gate independently require the exact literal in the OCR line bearing its printed row reference. Short literals (one or two characters) must match exact tokens. No punctuation, case, date or value is repaired. Ambiguous/lost row references and garbled values remain illegible, while intact values can survive garbled field labels.

Continuation state includes account, currency, product, date convention and start_index. Multi-account questions name the masked account. Every training task uses one canonical answer plus answer_reason. Legible printed closing balances answer QA/reconciliation even when operands are illegible; missing operands are never recovered from the balance. Non-overdraft deposit accounts cannot close below zero. Card/LOC credits use payment/refund descriptions.

Local dataset: F:/projects/finance-models-data/synthetic/llm-v4-full. Training files: export/{train,val,test,test_unseen_layout}.jsonl. Manifest: export/manifest.json. Final report: reports/final.json. Final review sample: reports/review_sample.md — 30 seeded input/answer pairs, ten captures, 20 non-CSV; no implementation self-grade. Prior pilot sample remains in llm-v4-pilot/reports/review_sample.md.

No private paths were opened and no raw dataset was uploaded. Only plan/results documents are published to main. Implementation remains uncommitted on experiment/statement-trial. No further generation or scale-up is authorized by this completion.

## Independent review (final, 2026-10-28)

The independent Sonnet reviewer, which did not author or grade its own data, reviewed the 30-example final sample (10 captures). Result: 29 OK, 0 MINOR, 1 WRONG.

The WRONG case is an omission. In capture id 4108, a U+2212 minus sign was labelled illegible. There are no arithmetic, hallucination or amount errors, so the sample meets the bar of at most 3 WRONG.

Verdict: **READY**. The dataset is 5,000 statements and 30,000 examples. The final 500-statement batch is excluded because it failed the gate.

Backlog:
- normalize Unicode minus and dash characters when deciding sign legibility;
- 73% of capture signs are illegible;
- card and line-of-credit constants are templated;
- continuation targets carry heavy null padding.

Categorizer v4.5 is also marked READY. Its 52 shard hashes were re-verified.
