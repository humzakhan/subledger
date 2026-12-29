# Check of 09-existing-design.md (2026-12-28)

25 entries checked: 17 confirmed, 8 corrected, 0 not confirmed. Each source was refetched from arXiv (abs page and PDF).

| Key | Result | What was checked | What changed |
|---|---|---|---|
| 2306.05685 | corrected | Title, author, dates, licence, position bias, 60% and 80% figures, quote | Agreement table is Table 5, not Table 4 (also in conflicts). Quote is in Section 3.3, not 3.4 |
| 2404.13076 | confirmed | Title, author, date, licence, 25/58/89% and Figure 5 | none |
| 2410.02736 | confirmed | Metadata, 12 biases, six judges, Figure 5 and 6 text, quote in 4.2 | none |
| 2503.05061 | confirmed | Metadata, licence, 15 of 40 (37.5%), Figure 3, quote in Section 6 | none |
| 1506.02629 | corrected | Metadata, i.i.d. and sample-size conditions, quote | Quote restored the missing "n" |
| 1905.10360 | confirmed | Metadata, both bounds, quote in abstract | none |
| 1907.06902 | corrected | Metadata, 18 / 7 / 6 figures in abstract | Licence filled: arXiv non-exclusive |
| 2207.07048 | corrected | Metadata, 329 papers, Table 1, L3.2 quote, civil war result | Logistic regression result now limited to civil war prediction |
| 2211.14238 | confirmed | Metadata, selection criterion on performance drops, Eval-Fix and Eval-Stream | none |
| 2411.00640 | confirmed | Metadata, Table 4 caption quote and ratios, paired analysis in Section 4 | none |
| 1705.08500 | confirmed | Metadata, 2% / 99.9% / almost 60% figures, i.i.d. assumption | none |
| 2010.14134 | confirmed | Metadata, abstract finding, introduction quote | none |
| 2406.08660 | corrected | Metadata, licence, four studies, 200-label quote, few-shot footnote | Limits no longer says there was no few-shot large model (footnote 11 reports a check) |
| 2012.07805 | corrected | Metadata, 604 examples, Table 1, contact details, Section 7 text | Quote is a paragraph heading inside Section 7, not the section heading |
| 2311.17035 | confirmed | Metadata, $200 and over 10,000 examples | none |
| 2311.06062 | corrected | Title, metadata, models, datasets, abstract quote | Title was missing the word "Practical" |
| 2402.07841 | confirmed | Metadata, licence, 160M to 12B, 0.6 and GitHub exception, abstract quote | none |
| 2305.18654 | confirmed | Metadata, 55% and 59%, Section 3.1 quote | none |
| 2211.10435 | confirmed | Metadata, licence, Table 1 GSM-hard 61.2 vs 23.1 | No edit. The paper's own Section 5 text gives 61.5 vs 20.1 |
| 2302.12173 | confirmed | Metadata, abstract quote, demonstration-only evaluation and targets | none |
| 2404.13208 | confirmed | Metadata, 63% in Section 4, Section 6 quote | none |
| 2403.14720 | confirmed | Metadata, licence, delimiter and datamarking figures, abstract quote | none |
| 2406.10162 | confirmed | Metadata, 45 and 7 of 32,768, 1% quote, retraining result | none |
| 2503.11926 | confirmed | Metadata, 60% and 95% recall in Section 2 | none |
| 2310.07849 | corrected | Metadata, 10 tasks, 27.4%, section numbers | Section 4.4, not 5; figure is zero-shot, six tasks; "Use here" narrowed |

## Decision table against the ADRs and specs
All cited ADR, REQ and open-question IDs exist and say what the rows claim (14 rows; ADR amendments included).

| Row | Judgement | What changed |
|---|---|---|
| Code and labels decide | honest; counterpoint is stated | none |
| Sealed holdout, aggregates only | honest for the seal only; 1506.02629 does not treat exact aggregates as safe | note rewritten |
| Per-look quota | honest | none |
| Simple baselines | honest; evidence from other fields is stated | none |
| Time split | honest | none |
| Payee as sampling unit | honest, but the REQ covers only macro-F1 and increments, and 2207.07048 is not about intervals | note added |
| Lookup before model | honest | none |
| 9B cap | "mixed" implied conflicting tests; no paper tests 9B | now "no evidence found" |
| Local only | cherry-picked: no paper compares local with hosted, and one cited paper cuts the other way | "supports" now "mixed" |
| Models never do arithmetic | honest; age of models is stated | none |
| Document text placement | honest | none |
| Human-only promotion, scorer separation | honest for separation only; the note says so | none |
| Synthetic scores are smoke tests | overstated: the paper tests training data, not test scores | "supports" now "no evidence found" |
| Abstain at frozen dev threshold | honest | none |

## Other changes
- "The repo cites no papers" was false on this branch (plans/training-research/PLAN.md cites many). Now says the ADRs and specs cite none.
- Top section item 6 no longer lists synthetic-as-smoke-only as supported.
- Item 4 now notes that REQ-007-47 already splits comparisons by repeat and new payees.
