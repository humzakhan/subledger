# Benchmark index

Every benchmark number we have, in one place, with its population and source.
**Population matters:** "fictional" means our own generator family and
overstates real accuracy; "real" means the user's statements, measured locally,
aggregates only. Add a row whenever a run finishes; link the report.

## 1. Benchmarks we use

| Benchmark | Population | What it measures | Location |
| --- | --- | --- | --- |
| bench-v1 core300 / 1k | Fictional, same family as training | Extraction field accuracy (test + unseen layout), row recall/precision, strict JSON | `bench/`, [bench-v1 report](../bench/reports/bench-v1.md) |
| bench-v1 cat-1k | Fictional | Categorizer exact L3 accuracy | `bench/subsets/` |
| Matcher v3.1 test / OOD | Fictional pairs | Precision, recall, F1 | [cat/matcher status](../planning/reports/2026-10-29-cat-matcher-status.md) |
| Real work split | **Real**, user's non-holdout statements: 20 Amex + 7 Tangerine card + 6 Tangerine chequing | Row match vs code-parser output and Amex CSV exports; reconciliation | `experiments/real-extract/`; data in `private/` (never open) |
| Real holdout | **Real**, latest 6 Amex + latest 3 per Tangerine account | Final confirmation only | Never read or tune on |
| Public benchmarks | Public, mixed real/synthetic | Source and permission survey; no local runs | Section 4 |

## 2. Extraction results

| Date | System | Population | Headline | Row recall | Row precision | Other | Source |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| 2026-10-29 | DeepSeek V4.1 Flash (best open) | Fictional core300 | 0.867 | 1.000 | 0.993 | — | [baseline](../planning/reports/2026-10-29-bench-v1-baseline-targets.md) |
| 2026-10-29 | Claude Sonnet 5.5 | Fictional core300 | 0.863 | 1.000 | 0.993 | — | same |
| 2026-10-29 | Gemma 4 31B (best size peer) | Fictional core300 | 0.855 | 1.000 | 0.993 | — | same |
| 2026-10-29 | Qwen3.5-9B base | Fictional 1k | 0.741 | 0.879 | 0.863 | Strict JSON 0.978 | same |
| 2026-10-29 | Qwen3.5-4B base | Fictional 1k | 0.488 | 0.687 | 0.681 | Strict JSON 0.948 | same |
| 2026-10-29 | 4B pilot 3 (v5.3, no cat_full) | Fictional | Field-map 0.919 | — | — | Continuation 0.922, full extraction 0.853 | [v53 pilot](../planning/reports/2026-10-29-v53-pilot.md) |
| 2026-10-29 | **4B v5.3 full FT** | Fictional core300 | **0.981** [0.969, 0.991] | 0.930 | 0.927 | Strict JSON 100%; base 0.490 | [v53 full](../planning/reports/2026-10-29-v53-full-4b.md) |
| 2026-10-30 | **4B v5.3 full FT** | **Real** work, Amex CSV gold (1,112 rows) | — | **0.000** | **0.000** | 0 statements reconcile; strict JSON 0.733; length finish 0.267 | [real eval](../planning/reports/2026-10-30-real-eval-4b.md) |
| 2026-10-30 | Qwen3.5-4B base | **Real** work, same | — | 0.010 | 0.151 | 0 reconcile; strict JSON 0.267 | same |
| 2026-10-29 | **Code parser** (deterministic) | **Real** work 33 statements | — | Amex 1,112/1,112 vs CSV | — | Reconcile 33/33; holdout 12/12 | `experiments/real-extract/RESULTS.md` |

Note: the fictional row score does not check the separate sign field; the real
scorer requires a usable signed amount (branch `t3/fix-real-eval-harness`).

## 3. Categorizer and matcher results

| Date | System | Population | Score | Source |
| --- | --- | --- | --- | --- |
| 2026-10-29 | Claude Sonnet 5.5 | Fictional cat-1k | L3 0.861 | [baseline](../planning/reports/2026-10-29-bench-v1-baseline-targets.md) |
| 2026-10-29 | Qwen3.5-9B base / 4B base | Fictional cat-1k | L3 0.536 / 0.422 | same |
| 2026-10-29 | TF-IDF/logistic v4.5 | Fictional cat-1k | L3 0.702 | [status](../planning/reports/2026-10-29-cat-matcher-status.md) |
| 2026-10-29 | **e5-small v3-lite** | Fictional cat-1k | **L3 0.769** [0.718, 0.817]; at 85% coverage 0.847 | [v3-lite](../bench/reports/categorizer-v3-lite.md) |
| 2026-10-27 | Brand lookup + untrained 4B | External set | 71%; ~91% precision at 64% coverage | [models.md](models.md) |
| 2026-10-29 | **Matcher LightGBM v6** | Fictional test / OOD | F1 0.997 / 1.000 (no CI) | [status](../planning/reports/2026-10-29-cat-matcher-status.md) |
| — | Categorizer, matcher | **Real** | Not measured. Needs reviewed labels | — |

## 4. Public benchmarks and datasets

Researched **2026-10-30**, from `origin/main` at `fd2c4b7`. Metadata and
publisher pages only: no datasets downloaded, accounts created, private files
opened, inference run, or money spent. Numbers below are publisher-reported,
not independently reproduced. “Unknown” means this survey did not establish it.

**Recommendation:** start with Bankstatemently for external EN/FR statement
formats and RecBench for matching. Neither establishes real-statement accuracy.
Bank-published specimens offer real layouts, but permission and completeness
must be resolved before adding them to an evaluation corpus.

Permission notation: **E/T** = evaluation/training under the stated terms;
**research only** excludes assuming commercial Tickmark use; **neither yet**
means unknown or unresolved permission, not a claim that all use is prohibited.
Public page access is established for the links; dataset access may be gated.
Redistribution is a separate decision. Keep benchmark test splits out of training,
freeze merchant/layout/source groups, and record exact dataset and scorer versions
before any later acquisition. A repository's code license does not license its
underlying documents. Permission states here are conservative source assessments,
not legal advice.

### 4.1 Bank/card statement extraction

| Name / primary source | Licence and use state | Measures | Real bank/card statements? | Languages and size | Comparable published scores |
| --- | --- | --- | --- | --- | --- |
| [Bankstatemently Open Benchmark](https://github.com/bankstatemently/bank-statement-parsing-benchmark) | MIT; E/T and redistribution with notice. Reserve released examples for evaluation initially. Ground truth is server-side; offline gold availability unknown. | Raw-cell extraction versus normalized dates/amounts/directions; row alignment and integrity | **No**: fictional banks and synthetic customers | **5 released** of 15 advertised; released EN, NL/EN, FR. Includes US card and Canadian FR bank; Canadian bilingual card is **coming soon**. Full advertised collection: 12 countries, 8 languages. | 4B/9B or similar small-model score **unknown**; [results file](https://github.com/bankstatemently/bank-statement-parsing-benchmark/blob/main/RESULTS.md). Do not equate a vendor score with ours. |
| [Holofin Bank Statement Extraction Benchmark](https://holofin.ai/blog/the-bank-statement-extraction-benchmark/) | Dataset reuse licence **unknown**; neither yet. Public results/gallery, not an established openly licensed gold release. | Missing/invented/incorrect rows and wholly correct statements | Real-origin, anonymized; publisher says names and numbers made synthetic | 47 statements, 47 banks, 93 pages; French/German institutions included; complete language inventory **unknown** | Comparable small-model score **unknown**. Vendor reports 98% zero-error statements for its own pipeline; different evaluated subsets/configurations must be preserved, not treated as a universal model accuracy. |
| [Cash Flow Underwriting with Bank Transaction Data](https://arxiv.org/abs/2510.16066) | Dataset licence **unknown**; neither yet | Bank-PDF extraction feeding credit-underwriting models, not just KIE | Yes, Malaysian bank-statement study; release status not established | Malaysia; languages and released size **unknown** | Comparable extraction score **unknown**. Paper says it **intends** to release anonymized transactions; this is not proof of a downloadable permissioned benchmark. |

Pin a corrected Bankstatemently revision and establish human-reviewed offline
gold before local scoring. No online scoring calls are authorized here; never
submit private outputs to its API.

### 4.2 General document extraction and financial KIE

Scores use the original tasks. ANLS tolerates some text differences; a high ANLS
is not signed-amount exactness. Receipt KIE usually extracts a few fields, not
every bank transaction. Vision scores require page images and a vision-capable
pipeline; Tickmark's raw-text input, LoRA, quantization and prompts differ.

| Name / primary source | Licence and use state | Measures | Real bank/card statements? | Languages; size | Comparable published scores and source |
| --- | --- | --- | --- | --- | --- |
| [OmniDocBench](https://github.com/opendatalab/OmniDocBench), [dataset card](https://huggingface.co/datasets/opendatalab/OmniDocBench) | Code Apache-2.0; README restricts dataset to research, noncommercial use. Research evaluation only for this shortlist; commercial E/T unresolved. | Page-to-Markdown text, tables, formulas, reading order | No dedicated statement collection established | EN/ZH text evaluation; current README says 1,651 pages and 5 language types (complete language list unknown). **This current size is not asserted to be v1.5 size.** | **Qwen3.5-9B 87.7; 4B 86.2**, OmniDocBench **1.5**, [official model-card table](https://huggingface.co/Qwen/Qwen3.5-9B#evaluation). Version-specific overall score, higher better. |
| [DocVQA / single document](https://www.docvqa.org/datasets/docvqa) | Original data licence **unknown** on inspected landing page; neither yet. Mirror tags do not settle original image rights. | Questions answered from document images; ANLS | General industry documents; no dedicated bank/card corpus established | English; official page rounds to 50K questions, 12K images | **Qwen2.5-VL-7B 95.7**, test, [technical report Table 5](https://arxiv.org/html/2502.13923v1). 4B/9B scores for this task **unknown**. |
| [FUNSD](https://guillaumejaume.github.io/FUNSD/) | Dataset licence **unknown** on inspected author page; neither yet | Noisy-form OCR, semantic entities and relations | No dedicated bank/card collection | English forms; 199 fully annotated forms | Comparable 4–10B score **unknown** in checked primary source. Useful for evidence/layout diagnostics, not ledger reconciliation. |
| [CORD v2](https://github.com/clovaai/cord) | CC BY 4.0; E/T and redistribution with attribution | Receipt OCR and hierarchical parsing, including line grouping | No: retail receipts | Indonesian receipts; 1,000 public examples, 800/100/100 train/dev/test | Comparable 4–10B score **unknown** in checked primary source. Public release is smaller than the full corpus described as thousands. |
| [SROIE](https://arxiv.org/abs/2103.10213), [organizer portal](https://rrc.cvc.uab.es/?ch=13&com=downloads) | Original licence **unknown in this survey**: organizer fetch timed out. Do not promote a mirror's CC BY claim to verified original permission; neither yet. | Receipt OCR and company/date/address/total KIE | No: receipts | English Malaysian receipts; paper describes 1,000 scanned images; exact usable release count **unknown** (mirror counts differ) | Comparable 4–10B score **unknown**. |
| [Kleister NDA](https://github.com/applicaai/kleister-nda) / [Charity](https://github.com/applicaai/kleister-charity) | Dataset licence **unknown** in inspected READMEs; neither yet | Long-document value extraction; uppercased-value F1, decoy/missing keys | No: US EDGAR agreements / UK charity reports | English; exact original release sizes **unknown** here | Comparable 4–10B score **unknown**. PDFs plus several OCR/text versions allow input-pipeline comparisons. Charity income/spending fields are financial but not transaction rows. |
| [DUDE](https://github.com/duchallenge-team/dude), [paper](https://arxiv.org/html/2305.08455v3) | Tool code GPL-3.0; document/annotation reuse terms **unknown** here, RRC registration needed; neither yet | Multi-page QA, lists, unanswerable questions, confidence/calibration | Mixed documents; bank/card subset **unknown** | English; paper Table 1: 5,019 documents, 41,541 questions. Table 2 split counts differ; do not silently sum or substitute them. | Comparable 4–10B score **unknown** in inspected sources. |
| [DocILE](https://docile.rossum.ai/), [code/paper links](https://github.com/rossumai/docile) | Code MIT; data access by research request, dataset licence **unknown** here. Neither yet for Tickmark; research E/T contingent on accepted terms. | Key Information Localization/Extraction and **Line Item Recognition** | No dedicated statements: invoice/order-like business documents | Language inventory **unknown**; 6,680 annotated documents + 100K synthetic; almost 1M unlabelled | Comparable 4–10B score **unknown**. Baselines include LayoutLMv3, RoBERTa and Table Transformer; task is closer to row extraction than single-answer QA. |
| [RealKIE](https://indicodatasolutions.github.io/RealKIE/), [paper](https://arxiv.org/html/2403.20101v1), [archive](https://zenodo.org/records/13327077) | Dataset licence **unknown** (archive's licence value not exposed); neither yet. Paper CC BY is not data permission. | Span-based enterprise KIE: SEC S1, NDAs, charity reports, FCC invoices, resource contracts | No dedicated bank/card corpus | English-source collections; complete language inventory and total document count **unknown**; five datasets | Comparable 4–10B score **unknown**. Overlaps Kleister source families: do not count these as independent holdouts. |

The Qwen2.5-VL report also gives an older OmniDocBench **edit-distance** score
of **0.308/0.398 EN/ZH** for 7B (lower better). It must not be ranked against
the Qwen3.5 v1.5 overall scores ([Table 5](https://arxiv.org/html/2502.13923v1)).
Public benchmark pretraining contamination is unknown for our checkpoints.

### 4.3 Transaction categorization and MCC

| Name / primary source | Licence and use state | Measures | Real bank/card statements? | Languages; size | Published accuracy and limits |
| --- | --- | --- | --- | --- | --- |
| [mitulshah/transaction-categorization](https://huggingface.co/datasets/mitulshah/transaction-categorization) | Publisher MIT; E/T provisionally under that grant; external real-data source rights unresolved, so exclude unresolved records before training/release | Description to 10 broad financial categories, not MCC or Tickmark L3 | No PDFs; publisher says synthetic generation plus external real transactions | English; 4,501,043 records; USA/UK/Canada/Australia/India | **DFTS-en 95.3% accuracy, macro-F1 95.4%; BERT+LSTM 94.5% accuracy**, [paper section 4.9/Table 9](https://link.springer.com/article/10.1007/s44163-026-02025-1). Authors sampled 50,000, with 35,000/7,500/7,500 random stratified split. Merchant-group leakage unresolved. |
| [gbadedata transaction-classification](https://github.com/gbadedata/transaction-classification) | Data origin undocumented; dataset licence **unknown**; neither yet, metadata/results reference only | Open-Banking-style 31-category classification and confidence routing | No PDFs; project describes real-derived transaction text | English examples; 259K transactions (rounded publisher count) | TF-IDF linear SVM **88.0%** text-only; **90.7%** with amount; most-confident 80% reaches **98%** accuracy, author reported. Not comparable to our fine-grained taxonomy or independently reviewed gold. |
| [greggles/mcc-codes](https://github.com/greggles/mcc-codes) | Unlicense; reference reuse allowed under repository grant | MCC lookup/taxonomy only; **not a merchant classification benchmark** | No | English descriptions; entry count **unknown** | Accuracy **unknown/not applicable**: no transaction-label test set. Training on code descriptions alone cannot establish merchant categorization accuracy. |

No permission-verified, merchant-disjoint Canadian French MCC benchmark with
published small-model accuracy was established. Broad category accuracy cannot
be converted to cat-1k exact L3 accuracy. Future evaluation needs a reviewed
taxonomy crosswalk, unseen-merchant grouping, macro-F1, and precision-versus-
coverage curves; abstentions count toward coverage. MCC is a merchant business
type, not evidence of an individual purchase's tax treatment.

### 4.4 Matching, duplicates and reconciliation

| Name / primary source | Licence and use state | Measures | Real bank/card statements? | Languages; size | Published scores |
| --- | --- | --- | --- | --- | --- |
| [RecBench / End Close](https://huggingface.co/datasets/end-close/recbench) | Data CC BY 4.0; generator Apache-2.0; E/T and redistribution with obligations. Freeze evaluation separately from generated training. | Ledger/settlement/bank matching, duplicate lines, missing references, grouped deposits, exceptions | **No**: synthetic tables, not PDFs | English-like references; formal language inventory **unknown**. Small tier 1.0M ledger rows (~4.3M across tables); larger tiers available, unnecessary initially | Naive exact-rules baseline: ledger↔settlement **F1 0.996**, auto-match rate at precision ≥99.9% **0.000**, missing-reference recall **0.644**, deposit group-exact **0.000**. **LightGBM comparable score unknown**; baseline evaluation tier/version must be confirmed before reproduction. |
| [BenchRec / Operartis](https://www.operartis.com/benchrec) | Dataset licence **unknown**, sign-up/participation; neither yet pending terms | GL↔bank matching, match precision/rate and confidence calibration | Real-derived obfuscated production transactions from Tier 1 institution; PDF statements not established | Languages and size **unknown** | Comparable published accuracy/F1 **unknown**; page describes a forthcoming leaderboard, not established public model results. |

RecBench is the strongest permissioned matching lead, but processor payout
unbundling differs from matching an accountant's inter-account transfers and
card payments. Score pair precision/recall separately from group-exact recovery;
never treat two identical merchant/amount rows as duplicates without evidence.
Neither dataset proves Tickmark's statement-balance reconciliation rate.

### 4.5 Bank-published specimens and format gaps

These are discovery leads, **not acquired or labeled evaluation datasets**.
All have **unknown reuse licence**, unknown training and redistribution
permission, and **neither E nor T approved yet**. Public access to a sample or
permission to view one's own e-statement is not an ML reuse grant. Published
comparable model scores are **unknown for every entry**. Counts describe the
linked artifact, not a bank-wide sample inventory.

| Bank / URL | What it could measure | Actual customer statement? | Language; verified size | Limitation / permission evidence |
| --- | --- | --- | --- | --- |
| [RBC personal chequing specimen PDF](https://www.rbcroyalbank.com/banking-services/_assets-custom/pdf/eStatement.pdf) | Canadian debit/credit columns, wrapped descriptions, running balances | No: explicitly SAMPLE identity, bank-issued layout | EN; web parser reports **1 PDF page**, printed “1 of 2” | Partial specimen: cannot assume complete transaction list or require whole-period reconciliation. Historical format, not current bank coverage. No reuse grant located in PDF. |
| [CIBC French e-statement guide PDF](https://www.cibc.com/content/dam/personal_banking/ways_to_bank/pdfs/how-toguide-cibc-estatements-fr.pdf) | French Canadian banking terminology and annotated statement layout | Explanatory specimen/screenshots, not customer data established | FR; **11-page guide**, May 2021 | Annotations and screenshots may obstruct extraction; not 11 statements. No dataset licence located. |
| [Desjardins documents et relevés](https://www.desjardins.com/fr/comptes-services/documents-releves.html) | Quebec FR account-section/header layout | Public example illustration; no customer corpus established | FR; sample count/page count **unknown** | **HTML/image lead, not verified specimen PDF.** No public PDF confirmed here. Authenticated account links excluded. |
| [Crédit Agricole Nord de France specimen PDF](https://www.ca-norddefrance.fr/Vitrine/ObjCommun/Fic/NordDeFrance/comm_client/e_releve_pro.pdf) | FR professional account, operation/value dates, debit/credit columns | Specimen (“SAS Spécimen”), bank layout | FR; page count **unknown** | France, not Quebec; no reuse licence established. Useful language/format complement only. |

No openly licensed **real** Canadian/Quebec EN/FR statement corpus with reviewed
transaction-row gold and comparable 4B/9B results was verified in this bounded
survey. This is a search result, not proof none exists. Customer-upload sites,
Scribd and apparently personal statements were excluded from acquisition.

### 4.6 Top five for Tickmark

Ranking is a qualitative research priority, combining task proximity, permissions
and coverage; it is **not a ranking of model accuracy**.

| Rank | Candidate | Why useful / next gate | Tickmark metric mapping |
| --- | --- | --- | --- |
| 1 | **Bankstatemently** | Released external US card + Canadian FR synthetic PDFs; MIT. Establish offline human-reviewed gold and pin corrected version. | 4B/9B row recall/precision, exact signed amount/date/currency, strict JSON; code reconciliation where complete balance evidence exists. Original vendor scores remain separate. |
| 2 | **RecBench** | Clear data licence and labeled synthetic matching exceptions. Choose bounded subset/version later; no download now. | Matcher pair precision ≥0.99, recall ≥0.95 and F1; confidence coverage, duplicate false positives, group-exact matching as extra diagnostics. |
| 3 | **DocILE** | Line-item extraction is closer to statement rows than QA. Resolve research/commercial data terms first. | Row recall/precision analogue, field exactness and evidence localization. KILE/LIR scores stay separate; no statement reconciliation claim. |
| 4 | **mitulshah transaction categorization** | Canadian/US description coverage and published small-classifier comparisons; synthetic/external provenance and merchant grouping need resolution. | Categorizer precision at auto-coverage, exact category accuracy/macro-F1 after reviewed crosswalk; cannot substitute 10-category accuracy for Tickmark L3. |
| 5 | **OmniDocBench v1.5** | Direct published 4B/9B reference numbers; research-only data terms and vision-input mismatch limit adoption. | Extraction/OCR/table/reading-order diagnostic; no direct conversion to row recall, signed-amount exactness, strict JSON or reconciliation. |

For real-layout Canadian FR discovery, prioritize CIBC/Desjardins permission
clarification alongside the shortlist. Bank specimens need completeness checks
and independent row annotation before scoring. Public scores do not replace
the real work split or authorize opening the user's holdout.
