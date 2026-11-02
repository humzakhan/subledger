# Datasets and sources

Append new sources at the end of the relevant section. Use `unknown` for any missing fact.
"Use" is one of: train, test-only, lookup, reference, rejected, not-acquired.
`DATA/` = `F:/projects/finance-models-data/` (local, not in repo).

## A. Our own fictional datasets (built locally; not published)

| Dataset | Contents | Use | Notes and source |
| --- | --- | --- | --- |
| v1 | 1,999 fictional statements | train (merged) | 44% have fewer than 10 rows. Commit `ad30016` (local branch only). `DATA/synthetic/v1`. Claude memory `synthetic-dataset-v1` |
| v2 | 3,000 statements plus 917 captures; six products; train 2,334 / val 228 / test 285 / ood_test 153 (by institution); OOD fonts Lato, Caladea, Cantarell, FreeMono | train (merged), eval splits | Commit `2b78244` (local branch only). Merged train = v1 + v2 train = 4,096 statements; 237 v1 statements dropped for held-out-bank name overlap. `DATA/synthetic/v2`, `DATA/synthetic/merged/manifest.jsonl` |
| v3-pilot | 24 households, 144 accounts, 65,691 transactions, 3,963 statement truths; 3,414 PDFs, 1,204 captures | smoke tests | `ET/PILOT_REVIEW.md`. Not used for final training |
| v3-full | 1,000 households; 1,725,321 ledger rows; 93,191 statement truths; up to 10,000 clean PDFs | baseline for categorizer/matcher comparisons | Categorizer macro-F1 0.977920 and matcher F1 0.998875 on it (93.66% merchant-name overlap, so the categorizer figure is inflated). `ET/FULL_BUILD.md`; kept as a read-only backup |
| v3.1-full | 999/1,000 households accepted (792/103/101/3 train/val/test/ood_test); 120,829 LLM examples; 1,798,619 categorizer rows (train 1,413,868, val 190,863, test 191,525, ood 2,363); 49,444 matcher pairs; 10,000 PDFs, 2,987 captures, 99,884 CSVs, 1,976 packages | LLM export for cloud fine-tune (not yet used); categorizer and matcher retrains | Known gaps: OCR CER 9.4367%, realism 29 pass / 1 warn / 4 fail, one OOD household rejected, 4 households under 12 matcher links. Recommended training sequence length 8,192. `DATA/synthetic/v3.1-full/reports/full_report.md` |
| v3.1-catpatch1/2/3, v3.1-llm-fallback | Patched categorizer rows (same 1,798,619 rows; 334,122 nonmerchant rows byte-identical to v3.1-full) and probe/eval artifacts | categorizer experiments only | These rows do not match PDF text and must never join LLM tasks. Plans in `planning/plans/` |
| v3.2-full | 1,000 households; 111,784 LLM examples; 1,615,717 categorizer rows; 62,710 matcher pairs; 10,000 PDFs; 2,986 captures | train, eval splits (parent review pending) | G1-G8 automated PASS; CER 3.004911%; amount exact 105328/110314 (95.480175%); realism 34 PASS / 0 WARN / 0 FAIL; minimum eligible/emitted matcher links 16/12; zero split leakage/export forbidden matches; capture flags 874/2986, dropped 0. Sequence length 8192. `DATA/synthetic/v3.2-full/reports/full_report.md`; [plan](../planning/plans/2026-10-28-llm-dataset-v3-2.md). |

Rules that apply to all fictional sets: splits are frozen per household/layout family/merchant family before augmentation; private and real-derived data never goes to the cloud fine-tune; the real holdout is never used for tuning.

## B. Real data (private; aggregates only)

| Source | Contents (aggregate) | Use | Notes |
| --- | --- | --- | --- |
| User's own statements (Amex, Tangerine) | 26 Amex PDFs + 30 CSVs (May 2024 to Oct 2026); 10 Tangerine credit-card PDFs; 9 Tangerine chequing PDFs; 1,497 / 781 / 262 ledger rows; holdout = latest 6 Amex cycles and latest 3 cycles per Tangerine account | calibration profiles and real-like templates (work split only); holdout is test-only | Content stays under `DATA/private/`; never in repo, Notion or cloud-agent prompts. Holdout never read or tuned on. Real-holdout scores: unknown. Source: `ET/V3_PLAN_REAL.md` |

## C. Public sources used

| Source | URL | Licence | Version | Contents | Use | Access notes |
| --- | --- | --- | --- | --- | --- | --- |
| Name Suggestion Index (OSM) | https://github.com/osmlab/name-suggestion-index | BSD-3-Clause | commit `c4d1e8aa2ecfff47a41bba346cfbfe69ba1f770d` | Brand names with tags/Wikidata IDs; 3,559 eligible mapped records in catpatch2; 3,235 unambiguous brand groups | lookup (catpatch2, catpatch3, chain layer in the places DB) | Fetched by tarball; trailing-comma JSON broke the first parse. Plan `2026-10-27-categorizer-patch-2.md` |
| Wikidata structured data | https://query.wikidata.org/sparql | CC0-1.0 | queried 2026-10-27 (no dump version) | 994 new brand entities and aliases (EN/FR) in catpatch3 | lookup | 81 SPARQL batches, single stream, 1.1 s minimum delay, per-class caps of 250 results limit coverage. Plan `2026-10-27-categorizer-patch-3.md` |
| DoDataThings/us-bank-transaction-categories | https://huggingface.co/datasets/DoDataThings/us-bank-transaction-categories | MIT (dataset card) | revision `52c743e136de9fe7749183541c8e1260786c6df7` | 16,000 synthetic transactions; 10,000 mapped and retained, 6,000 excluded (ambiguous mapping) | test-only (never train or tune) | Category map to our taxonomy is one agent's review, not human gold. Missing context defaulted (negative / 10_50 / credit_card). Plan `2026-10-27-categorizer-patch-2.md` |
| intfloat/multilingual-e5-small | https://huggingface.co/intfloat/multilingual-e5-small | MIT | revision `614241f622f53c4eeff9890bdc4f31cfecc418b3` | Frozen sentence encoder; weights 470,641,600 bytes, snapshot 493,292,184 bytes | feature extractor (catpatch3; failed) | Offline load, `local_files_only`. Pretraining corpus overlap unknown. Plan `2026-10-27-categorizer-patch-3.md` |
| Qwen/Qwen3.5-4B | https://huggingface.co/Qwen/Qwen3.5-4B | Apache-2.0 | revision `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a` | Official post-trained 4B model (no "-Instruct" suffix) | zero-shot categorizer fallback test | Plan `2026-10-27-categorizer-llm-fallback.md` |
| Qwen3.5-9B tokenizer files | `unknown` (Hugging Face; exact URL and revision not in the files read) | `unknown` | `unknown` | Tokenizer-only files, hashed; identical vocabulary and chat template to the 4B | token-length counting | `ET/V31_RESUME.md` |
| Qwen3.5-9B (Q4_K_M, llama.cpp) | `unknown` | `unknown` | `unknown` | Local open-weight model used to extract and provisionally categorize the user's real statements | local analysis only | `ET/V3_PLAN_REAL.md` |
| Overture Maps places | https://docs.overturemaps.org/guides/places/ (data via the Overture S3 release) | Record-level unions of CDLA-Permissive-2.0, Apache-2.0 and CC0-1.0 (13,607,724 records list CDLA-Permissive-2.0 only; full counts in `sources.json`) | release `2026-10-21.0` | 88,418,121 world rows; 20,083,362 CA/US rows materialized (2,475,504,026-byte parquet, SHA-256 `ca0b6596...157e42`); 14,623,567 retained after the Canada fix (US 12,991,427; CA 1,632,140) | reference + lookup + categorizer-data source | Attribution and NOTICE kept in `sources.json`. CA/US only; no world objects downloaded. Includes Foursquare-derived records under Apache-2.0 with NOTICE. Operating status is optional; unknown status is retained for Canada and excluded for the US. `DATA/reference/places/sources.json` |
| Overture category taxonomy | https://docs.overturemaps.org/taxonomy/2026-09-23.0/taxonomy.csv | see Overture attribution page | 2026-09-23.0 (September 2026 snapshot; places are October) | 2,302 primary categories mapped to taxonomy v2; unknown or new labels stay unmapped | mapping reference | |
| Foursquare category metadata | https://docs.foursquare.com/data-products/docs/access-fsq-os-places | Apache-2.0 | `unknown` | 1,279 category IDs recorded: 450 exact-label, 828 ancestor-backoff, 1 explicit-insurance mappings | mapping reference | Public category metadata only |
| Visa merchant data standards manual | https://usa.visa.com/content/dam/VCOM/download/merchants/visa-merchant-data-standards-manual.pdf | `unknown` | October 2026 | MCCs as compatible examples only | reference | Downloaded and hashed (SHA-256 `62839c2c...a61d70`). Not redistributed |
| IRS Rev. Proc. 2004-43 (MCC list) | https://www.irs.gov/pub/irs-drop/rp-04-43.pdf | US government publication (terms `unknown`) | 2004-43 | MCC examples | reference | Downloaded and hashed (SHA-256 `20c1369c...460e4`) |
| CRA T2125 / T776 guidance | https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/sole-proprietorships-partnerships/report-business-income-expenses/completing-form-t2125/expenses-section-form-t2125.html and https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/rental-income/completing-form-t776-statement-real-estate-rentals/rental-expenses-you-deduct.html | Crown copyright (terms `unknown`) | `unknown` | Expense categories for the bookkeeping view | design reference | Direct downloads timed out; official pages read via web retrieval. No tax arithmetic is implemented |
| Mastercard quick reference booklet (merchant) | https://www.mastercard.com/content/dam/public/mastercardcom/na/global-site/documents/quick-reference-booklet-merchant.pdf | `unknown` | April 2024 | MCC examples | design reference only | Local download returned HTTP 403; readable via web retrieval; nothing redistributed |
| RapidOCR PP-OCRv5 Latin (mobile) | `unknown` | `unknown` | RapidOCR 3.10.0 with ONNX Runtime GPU 1.31.0 | OCR engine for captures | pipeline tool | Model files prefetched and hashed under the OCR prefetch directory. `ET/V31_NOTES_OCR.md` |

## D. Sources found but not used

| Source | Status | Reason | Source file |
| --- | --- | --- | --- |
| Foursquare OS Places, latest official release (HF advertises 2026-10-15; Apache-2.0) | not-acquired | Gated: needs an HF account, a form and accepted conditions plus a read token, or Places Portal signup and token. We did not create an account, accept terms or request a token. Overture already carries Foursquare-derived records | `DATA/reference/places/sources.json`; plan section 12 |
| do-me/foursquare_places_100M (HF mirror, release 2024-11-19, Apache-2.0, not gated) | rejected | Third-party legacy mirror, older than the official release; metadata only was inspected; not used to fetch current gated files | plan section 12 |
| Public sample bank statements (38 PDFs: 20 Canada, 18 US; folders for about 19 Canadian and 10 US issuers) | `unknown` use | Retrieved 2026-10-19 per `SOURCES.csv`; licence/terms recorded as `unknown` for every file (permission state unknown, so treat as access only, not for training or redistribution). Whether and how they were used (e.g. in the layout-fidelity trial) is not recorded in the files read; the PDFs were not opened for this journal | `DATA/public-samples/SOURCES.csv` (local) |
| World-wide Overture download | rejected | Out of scope; only CA/US slice is needed | plan section 3 |
| EasyOCR 1.7.2 | rejected as default | CER 44.8% and amount exact 7.9% at first; kept as fallback only | `ET/V31_RESUME.md`, `ET/V31_NOTES_OCR.md` |

## 2026-10-27: categorizer dataset v4

Derived local root `F:/projects/finance-models-data/synthetic/categorizer-v4/` (local, not in repo): 1,677,436 rows, 140,585 observed source places, 462 recognized chain components. Inputs: repaired Overture 2026-10-21.0 CA/US snapshot; catpatch3 NSI/Wikidata lookup; 272,360 crosswalked v3.1-full fictional nonmerchant rows. Overture record licenses CDLA-Permissive-2.0 / Apache-2.0 / CC0-1.0; NSI BSD-3-Clause; Wikidata CC0-1.0. Sources/hash/attribution receipts: local sources.json and licenses/. Weak labels, not reviewed transaction gold. Overall done; [v4 plan](../planning/plans/2026-10-27-categorizer-dataset-v4.md); `F:/projects/finance-models-data/synthetic/categorizer-v4/reports/quality.json` (local, not in repo).

## 2026-10-29 — Public multilingual encoder

`intfloat/multilingual-e5-small`, MIT, public model card:
https://huggingface.co/intfloat/multilingual-e5-small . Download authorized by the
user for the local fictional categorizer experiment. Exact resolved revision and
artifact hashes are recorded in the experiment result manifest. The base license
does not establish the correctness or independent human review of v4.5 labels.
No private statement data was accessed.


## 2026-10-30 — Public benchmarks: metadata-only source register

Publisher/source pages consulted for the [survey](../docs/benchmarks.md#4-public-benchmarks-and-datasets). No dataset files acquired. Per-source licences, evaluation/training gates, sizes, scores and uncertainties are recorded there. Public access does not imply redistribution permission; unknown stays unknown. The SROIE organizer page timed out; it is retained as the canonical unresolved permission lead.

- <https://github.com/bankstatemently/bank-statement-parsing-benchmark>
- <https://github.com/bankstatemently/bank-statement-parsing-benchmark/blob/main/RESULTS.md>
- <https://holofin.ai/blog/the-bank-statement-extraction-benchmark/>
- <https://arxiv.org/abs/2510.16066>
- <https://github.com/bankstatemently/bank-statement-parsing-benchmark#statements>
- <https://github.com/opendatalab/OmniDocBench>
- <https://huggingface.co/datasets/opendatalab/OmniDocBench>
- <https://huggingface.co/Qwen/Qwen3.5-9B#evaluation>
- <https://www.docvqa.org/datasets/docvqa>
- <https://arxiv.org/html/2502.13923v1>
- <https://guillaumejaume.github.io/FUNSD/>
- <https://github.com/clovaai/cord>
- <https://arxiv.org/abs/2103.10213>
- <https://rrc.cvc.uab.es/?ch=13&com=downloads>
- <https://github.com/applicaai/kleister-nda>
- <https://github.com/applicaai/kleister-charity>
- <https://github.com/duchallenge-team/dude>
- <https://arxiv.org/html/2305.08455v3>
- <https://docile.rossum.ai/>
- <https://github.com/rossumai/docile>
- <https://indicodatasolutions.github.io/RealKIE/>
- <https://arxiv.org/html/2403.20101v1>
- <https://zenodo.org/records/13327077>
- <https://huggingface.co/datasets/mitulshah/transaction-categorization>
- <https://link.springer.com/article/10.1007/s44163-026-02025-1>
- <https://github.com/gbadedata/transaction-classification>
- <https://github.com/greggles/mcc-codes>
- <https://huggingface.co/datasets/end-close/recbench>
- <https://www.operartis.com/benchrec>
- <https://www.rbcroyalbank.com/banking-services/_assets-custom/pdf/eStatement.pdf>
- <https://www.cibc.com/content/dam/personal_banking/ways_to_bank/pdfs/how-toguide-cibc-estatements-fr.pdf>
- <https://www.desjardins.com/fr/comptes-services/documents-releves.html>
- <https://www.ca-norddefrance.fr/Vitrine/ObjCommun/Fic/NordDeFrance/comm_client/e_releve_pro.pdf>

## Public p-card transactions (Delaware, DC), retrieved 2026-11-02
- **Delaware:** State Employee Credit Card Transactions, <https://data.delaware.gov/resource/nurt-5rqw.json>, Public Domain; 2,251,316 rows total, 574,941 in the 2023-10-01..2026-09-30 window; fields merchant, MCC-style category, date, amount, department. Used as train/dev/test by payee group.
- **DC:** Purchase Card Transactions (Office of Contracting and Procurement), ArcGIS MapServer 50 on maps2.dcgis.dc.gov, CC BY 4.0; 647,494 rows total, 107,105 in the window; vendor name capped at 50 characters. Used as a test set only, aggregates only, with attribution.
- Failed the source gate or not found: New Brunswick p-card (empty records), NYC p-card (2021, no licence), Denver checkbook (AP, not card), Indiana, GoC and Canadian city portals; BC p-card deferred (aggregated, no date); Oklahoma excluded (licence unstated, cardholder names).
- Data local, not in repo: `F:/projects/finance-models-data/v7/public_ledgers/`. See [plan](../planning/plans/2026-11-02-public-business-ledgers.md).
