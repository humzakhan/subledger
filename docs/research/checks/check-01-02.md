# Check of 01-measurement.md and 02-accept-rule.md (2026-12-28)

35 entries: 27 confirmed, 8 corrected, 0 not confirmed. Every source was downloaded again; the binomial table was recomputed by code.

Method: title, first author, date and licence against the arXiv abs page (or the PDF for the three non-arXiv papers). Quotes matched against the extracted PDF text. Numbers and locations read in that text; figures were read through their captions and body text, not as images. "All matched" means no error was found in what is listed.

| Key | Result | What was checked | What changed |
|---|---|---|---|
| 2411.00640 | confirmed | 3.05x, 1.10x, 1.88x, Eq. 7 to 10, 969, quote | nothing |
| 2010.06595 | confirmed | Table 2 numbers, Figure 3, quote | nothing |
| dietterich1998 | confirmed | abstract claims, preprint date, quote | nothing |
| P18-1128 | confirmed | 180 and 63, Section 4, quote | licence filled (ACL Anthology page: CC BY 4.0) |
| 2606.03656 | confirmed | Table 1 coverage, Table 4 SEs, quote | licence filled |
| 2610.23700 | confirmed | 3%, 12 runs, settings, quote | licence filled |
| 2103.03098 | confirmed | 50% of bootstrap, Figure 6 rates, quote | licence filled |
| 2002.06305 | confirmed | Table 2 sizes, Table 3 spreads, quote | licence filled |
| cawley2010 | corrected | Table 7 and its text, quote | Table 7 tests a difference in bias between two classifiers, not a bias of one |
| 2104.00673 | corrected | 31%, 1.6x, Table 1, quote | the 31% example is n = 90, p = 1000; quote is from the Abstract; licence filled |
| 1506.02629 | confirmed | 63%, k = 500, n and d, quote | licence filled |
| 1502.04585 | confirmed | Theorem 3.1 rate, quote | licence filled |
| 2207.07048 | confirmed | 17 fields, 329 papers, 8 types, Figure 1, quote | nothing |
| 2211.14238 | confirmed | Tables 1 and 12, 13 methods, quote | licence filled |
| 1807.07838 | confirmed | 129K, AUT values, Figure 5 caption, quote | licence filled |
| 2107.06499 | confirmed | 4.6%, 14.4%, quote | nothing |
| 2606.15153 | corrected | Tables 1 to 3, Sections 3.2 to 3.5, quote | 9 to 30% is the synthetic shift only; real holdout rates added (also in conclusion 4) |
| 2110.01052 | confirmed | Algorithm 1, Proposition 3, binomial p-value, n < 25 clip, quote | nothing |
| 1705.08500 | confirmed | Algorithm 1, Theorem 3.2, Table 1, quote | nothing |
| own-calc | confirmed | all pass-table numbers recomputed by code (source is our own arithmetic) | nothing in the entry; see below |
| 2208.02814 | confirmed | Theorem 1, Proposition 1, quote | nothing |
| 2512.12844 | corrected | DKW guarantee, Eq. 18, quote | the statement is Proposition 4, not Theorem 4 |
| 2510.14581 | confirmed | Theorem 3.1, calibration sizes, Figure 2 text, quote | nothing |
| 2401.11974 | confirmed | Theorem 1, fold condition, quote | nothing |
| 1905.02928 | confirmed | Theorem 4 bound | nothing |
| 2305.15508 | corrected | Table 2 values, 31%, 84 models, quote | the metric is average positive gain (no gain counts as 0), not mean gain |
| 2302.11874 | confirmed | Section 1 finding 4, AURC remark, quote | nothing |
| 2405.05160 | confirmed | Table 3 AURC values, quote | nothing |
| 1706.04599 | confirmed | Section 4.2 quote, Table 1 | nothing |
| 2306.09335 | corrected | 20 to 75, 100 examples, quote | it is Section 4, not Section 5; Read lowered |
| 2306.06342 | confirmed | Theorem 1, quote | nothing |
| 2603.08907 | corrected | Table 2, Definition 1, quote | calibration sizes run to 11,250, not 6,468 |
| 2006.01862 | confirmed | quote and framing | nothing |
| 1901.09192 | corrected | Table 1 and text | the softmax threshold was set on training data, not validation data |
| 2407.01032 | confirmed | 6 data sets, 13 scores, 5 of 6, quote | nothing |

Other edits in the top sections of 02:

- Conclusion 2: 300 rows at 70% coverage allows 3 errors in 210, so 1.4%, not "about 1%".
- Conclusion 4: certifying two paths at d each gives a joint failure probability of up to 2d (our arithmetic).

Recomputed at limit 0.033: at d = 0.1, minimum accepted rows for 0 to 5 errors are 69, 117, 160, 201, 241, 279; at d = 0.05 they are 90, 142, 189, 233, 275, 316. Largest passing errors at d = 0.1: 0 of 70, 2 of 200, 5 of 300, 10 of 500, 25 of 1,000, 46 of 1,700. At d/11: 0 of 200, 7 of 500, 38 of 1,700. At d/100: none of 200, 5 of 500, 34 of 1,700.
