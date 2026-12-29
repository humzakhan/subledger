# Classifying bank transactions, invoices and other accounting text

## What this stream concludes

1. **Same-client history is the strongest signal for repeat payees, and it does nothing for labels the client has never used.** In QuickBooks, nearest neighbour over the company's own history reached 79.72% top-1 where the true category was already in that history and 0.16% where it was not [2506.09234]. Vendor lookup beat frozen transformers on invoices [2608.18033]. Per-company trees beat a shared neural model on a private bank dataset [2612.10174]. Confidence: high. Tool: keep lookup first, measure seen and new payees separately, and give new payees their own model and threshold.
2. **Character n-grams help a lot over word n-grams alone in a linear model on short bank text, but the size of the gain depends on the baseline.** Macro F went from 42.16% to 86.88% when char n-grams were added to word n-grams, yet a competing system scored 91.16% with word n-grams alone [2404.08664]. Confidence: medium. Tool: test word plus character n-grams with a linear model as the baseline any neural model must beat.
3. **Evidence for amount, sign and date is weak and task-dependent.** Amount-range and date features together added about 4 F points on top of words and lexicons [2404.08664]. A time series of amounts beat text for rent and lost to text for utilities [2305.18430]. No source read here isolates the sign alone or the counterparty field. Confidence: low. Tool: run a leave-one-input-out ablation on our rows. Do not assume.
4. **A small fine-tuned encoder can beat a zero-shot LLM on the same accounting task, with about 2,000 rows.** SBERT reached 0.961 accuracy on 2,168 invoices against 0.52 for zero-shot Qwen3-4B [2608.18033]. A fine-tuned FinBERT beat zero-shot GPT-4o 73.4% to 60.4% [2508.05425]. In both, the LLM got no client history, so this is not a fair test of an LLM with retrieval. Confidence: medium. Tool: an LLM baseline should be given retrieved same-client examples.
5. **Accuracy on new clients or new payees is far below in-distribution accuracy.** On one test set, text-only models with no company history got 43.83% to 45.52% top-1 against 68.67% for the model with history; this is not a new-client split [2506.09234]. The vendor baseline collapsed on a left-out client [2608.18033]. A held-out SME gave about 73% [2508.05425], though that paper is unclear on what was held out. Confidence: high. Tool: never quote one pooled accuracy.
6. **No source shows coverage at anything like 96.7% accuracy on new payees with about 1,700 rows.** The nearest figures are 90.36% on confidence above 0.8 (coverage not reported) [2508.05425] and company rules at 86% to 89% accuracy on 44% to 52% coverage [2612.10174]. Confidence: medium (limited search). Tool: expect abstention to be high on new payees. The target must be shown on our own sealed rows.

## Conflicts between sources

- **Character n-grams.** [2404.08664] shows a very large gain for its SVM, but its competitor All-In-1 gains about 1 point or loses slightly (Tables VIII and XIV). Likely cause: the proposed system's word-only baseline is unusually weak (recall 25.70% to 30.67%), possibly from its preprocessing. Experiment: word 1-2, char 3-5, and both, with the same linear model and grouped-by-payee folds.
- **Amount and time features.** In [2305.18430] Table 2, text beats the amount series for utilities (mean 0.586 vs 0.531) and the reverse holds for rent (0.495 vs 0.634). Standard deviations over 50 seeds are 0.01 to 0.09. Likely cause: category type (recurring fixed sums vs named suppliers). Experiment: per-category ablation of amount, sign and recurrence features with repeated seeds.
- **Vendor identity vs text model.** In [2608.18033] the vendor lookup (0.89) beats frozen SBERT (0.87) but loses to fine-tuned SBERT (0.961). In [2612.10174] per-company trees also beat the shared neural model on the private data, but not on the public MoneyData set. Likely cause: fine-tuning, and share of repeat vendors. Experiment: lookup, linear and fine-tuned encoder, scored separately on seen and new payees.
- **Do LLMs do well here?** Zero-shot LLMs trail small models by a wide margin in [2508.05425] and [2608.18033]. In [digits-agl] the best one-shot LLM reaches 79.5% and agents with history lookup do about 10 points better for the top three. Likely cause: access to the client's history. Experiment: LLM with and without retrieved same-payee rows, against our small model, on the same split.

## Sources

### [2506.09234] Transaction Categorization with Relational Deep Learning in QuickBooks
- Authors: Kaiwen Dong et al.
- Date: 2025-06
- Link: https://arxiv.org/abs/2506.09234
- Licence: CC BY 4.0
- Read: sections 3, 4, appendix 0.A (by search and extracts)
- Setting: company-specific category prediction. Train 3,000K transactions from 15K companies with 100K categories. Test 15K transactions, two per company from 7.5K companies. 6-layer transformer, nearest neighbour, graph network.
- Finding: Top-1 was 43.83% text only (6 layers), 62.49% for the production few-shot model (Lynx), 65.80% nearest neighbour over history, 68.67% hybrid (Table 1). Nearest neighbour scored 79.72% on historically seen categories and 0.16% on unseen ones (Table 2). A trained-from-scratch transaction encoder beat off-the-shelf Sentence-BERT, 63.38% vs 55.46% inside the graph model (Table 1).
- Quote: "TopK NN, while having the best performance at repeated labels, has no predictive power for unseen labels." (Section 4.3)
- Limits: millions of rows, huge label space, no abstention, amount and polarity are in the input text but not ablated. "Unseen" means unseen category, not unseen payee.
- Use here: retrieval over the client's own labelled rows first, a model for the rest, with the two subsets reported separately.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2608.18033] Where A Small Language Model Helps in Invoice Categorisation, Understood Through Embedding Geometry
- Authors: Emma Ceccherini et al.
- Date: 2026-08
- Link: https://arxiv.org/abs/2608.18033
- Licence: CC BY 4.0
- Read: sections 2, 3, 4, limitations (by extracts)
- Setting: invoice to general ledger code. 2,168 invoices, 12 classes, 7 clients, one UK accountancy firm, 5 splits. SBERT all-MiniLM-L6-v2, DeBERTa-v3-base, zero-shot Qwen3-4B, vendor-to-most-common-code baseline.
- Finding: Frozen encoder with linear head: SBERT with full text 0.87 accuracy, vendor baseline 0.89, zero-shot LLM 0.52 (Table 5). Fine-tuned SBERT with a business-type prefix reached 0.961 accuracy and 0.939 macro F1; several DeBERTa settings collapsed to about 0.35 to 0.46 (Table 6). Frozen SBERT macro F1 was 0.67 with vendor, date and price only, 0.80 with line items added (Table 5). On a left-out client SBERT's F1 was 10% above DeBERTa and the vendor baseline was far behind (Section 4.3, Figure 4).
- Quote: "For a new client, the vendor baseline, which was competitive in-distribution, severely underperforms both models" (Section 4.3)
- Limits: invoices with line items (about 75 tokens) carry much more text than bank lines. Splits are stratified by category, so vendors repeat across train and test. Private data. No abstention.
- Use here: test a small sentence encoder with the last 4 layers unfrozen (the best setting; 2 and 6 were close) and a business-type prefix.
- Verdict: test
- Checked: corrected (2026-12-28)

### [2404.08664] Identifying Banking Transaction Descriptions via Support Vector Machine Short-Text Classification Based on a Specialized Labelled Corpus
- Authors: Silvia García-Méndez et al.
- Date: 2024-03 (arXiv)
- Link: https://arxiv.org/abs/2404.08664
- Licence: CC BY 4.0
- Read: sections on method, features, results (by extracts)
- Setting: 15 categories, 30,844 Spanish bank descriptions, linear SVM with word 1-4 and char 3-5 n-grams, lexicons, amount range, sign, date range.
- Finding: At the 70/30 split, macro F was 42.16% with word n-grams, 86.88% adding char n-grams (Table XIV); 75.84% words plus lexicons, 80.01% adding amount and date, 91.12% with everything (Table XV). Near-duplicate filtering at Jaccard above 85% cut training data by more than 56% and also copies the label to near-identical new rows (Section on similarity detector, Table VII).
- Quote: "Our lexicon feature is crucial to attain high precision, especially if the training dataset is small." (Conclusions)
- Limits: Spanish, about 18 times more rows, random splits with repeats, no new-payee split. The features list includes sign, but I saw no result that isolates it.
- Use here: the word plus char linear model and the near-duplicate shortcut are cheap to try.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2508.05425] Categorising SME Bank Transactions with Machine Learning and Synthetic Data Generation
- Authors: Aluffi Pietro Alessandro et al.
- Date: 2025-08
- Link: https://arxiv.org/abs/2508.05425
- Licence: arXiv non-exclusive distribution
- Read: sections 3, 4, 5 (by extracts)
- Setting: UK SME Open Banking data. Labelled data from three manufacturing firms, two for training, one held out. FinBERT fine-tuned on GPT-4o synthetic data, temperature plus bias calibration, TF-IDF baselines, zero-shot GPT-4o. Class count not captured in my extracts.
- Finding: Held-out firm: calibrated FinBERT 73.4%, uncalibrated 68.0%, GPT-4o zero-shot 60.4%, TF-IDF word 1-2 with random forest 50.0% (Table 6). Accuracy at confidence above 0.8 was 90.36% with a spread of 6.52 (Section 4.3). Cleaning removes numeric tokens and references and groups equal cleaned strings (Section 3.1.2).
- Quote: "Without access to historical patterns or company-specific knowledge, the LLM relied purely on textual cues" (Section 4.4.2)
- Limits: one held-out firm, and Section 4.3 says 5-fold cross-validation was run on that firm, so it may not be a clean new-client result. Text only. Coverage at the 0.8 threshold not found. The paper reports both ±5.09 and ±8.1 for the headline number. TF-IDF baselines lack character n-grams. The bias term in calibration may be shifting class priors, which explains the accuracy gain.
- Use here: test a per-class bias calibration on a held-out calibration set.
- Verdict: test
- Checked: corrected (2026-12-28)

### [2612.10174] Two-Stage Classification of Bank Transaction with Decision Trees and MLP-Mixer
- Authors: Risako Oh et al.
- Date: 2026-12-07
- Link: https://arxiv.org/abs/2612.10174
- Licence: arXiv non-exclusive distribution
- Read: sections on method and results (by extracts)
- Setting: freee (Japan) accounting data, 5,000 companies in each of three size groups, mean 1,466, 597 and 193 test transactions per company. Per-company tree rules, then a shared MLP-Mixer.
- Finding: Trees beat the shared model (0.642 vs 0.621, 0.636 vs 0.626, 0.677 vs 0.612), and the two-stage model reached 0.70 to 0.715 (Table 2). Rules kept at 85% training accuracy gave 0.864 to 0.890 test accuracy on 44% to 52% coverage (Table 2). On the public MoneyData set the shared model alone was best, 0.971 against 0.955 for trees (Table 4).
- Quote: "capturing company-specific patterns is more important than leveraging cross-company generalization." (results section)
- Limits: Japanese text with digits removed. A rule with 85% training accuracy is not a calibrated guarantee. Overall accuracy is low.
- Use here: filter lookup rules by their past precision, and expect test precision near the filter level, not above it.
- Verdict: test
- Checked: corrected (2026-12-28)

### [2305.18430] Scalable and Weakly Supervised Bank Transaction Classification
- Authors: Liam Toran et al.
- Date: 2023-06 (v2)
- Link: https://arxiv.org/abs/2305.18430
- Licence: CC BY 4.0
- Read: sections on results and Appendix B (by extracts)
- Setting: binary category tasks, weak supervision, FastText text embeddings plus a recurrent model over amounts and dates of grouped transactions.
- Finding: Mean balanced accuracy over 50 seeds, rent: text 0.495, time series 0.634. Utilities: text 0.586, time series 0.531. Best mean row is time series plus "pretrained FastText", rent 0.665 and utilities 0.723 (Table 2, Appendix B).
- Quote: "We tested all possible combinations of three potential modalities: time series, CharNGram text embeddings, and 1D CNN character embeddings." (Appendix B)
- Limits: balanced accuracy on binary tasks with non-random test sets; the authors say precision could not be estimated. Large seed variance. The labelling of the FastText row is ambiguous against the text. The Appendix B study used an earlier training setup (SGD, other hyperparameters) than the main results.
- Use here: recurrence and amount history per payee are worth an ablation; report over several seeds.
- Verdict: background
- Checked: corrected (2026-12-28)

### [digits-agl] Beyond the AI Hype: Evaluating LLMs vs. Digits AGL for Accounting Tasks
- Authors: Digits Financial, Inc.
- Date: 2026-10-05, vendor report
- Link: https://digits.com/downloads/beyond-the-hype-evaluating-llms-vs-digits-agl.pdf
- Licence: none stated in the PDF
- Read: sections 1, 4, 5, 6 (by extracts)
- Setting: 2,000 transactions from 4 small businesses, 15 to 128 categories each. Frontier LLMs one-shot and with a history lookup tool, against the vendor's own system.
- Finding: Best one-shot LLM 79.5%, outsourced accountants 79.1% (Sections 5.1 and 7). The vendor system reached 97.8% (summary). In 77% of one agent's corrections the history held earlier bookings of the same merchant in the right category (Section 6.3, Table 4). The ten most frequent merchant clusters gave 40% to 56% of errors (Section 6).
- Quote: "search identifies the merchant, but not how the business books it." (Section 6.3)
- Limits: written by the vendor of the winning system, whose method and training history are not reproducible. Four businesses.
- Use here: errors may cluster on a few recurring merchants with client-specific conventions, so list errors by payee.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2509.25803] Better with Less: Small Proprietary Models Surpass Large Language Models in Financial Transaction Understanding
- Authors: Wanying Ding et al.
- Date: 2025-09
- Link: https://arxiv.org/abs/2509.25803
- Licence: CC BY-NC-ND 4.0
- Read: sections on data, models, results, deployment (by extracts)
- Setting: map transaction text to a merchant ID (not a category). Regex rules and string distance, then small transformers or LLMs.
- Finding: A 1.7M parameter decoder reached 72.07% against 72.89% for Llama 3 8B (Figure 2 text). It added 14% coverage on transactions that rules and string matching missed, at 72% accuracy (Table 4).
- Quote: "our business priority is expanding coverage on Rawcleansed data." (Section on deployment)
- Limits: merchant matching at very large scale, labels partly generated by the old rules, 72% is far below our target.
- Use here: rules and string matching before a model is a normal production design.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2606.08051] How Small Can You Go? LoRA Fine-Tuning 270M-8B Models for Merchant Information Extraction in Financial Transactions
- Authors: Donghao Huang et al.
- Date: 2026-09 (v4)
- Link: https://arxiv.org/abs/2606.08051
- Licence: CC BY 4.0
- Read: sections III, IV, VII (by extracts)
- Setting: extract ten merchant fields. 6,125 train, 668 validation, 1,222 test. Gemma, Qwen, Aya, LLaMA with LoRA.
- Finding: Qwen 3.5 0.8B reached 94.75% field F1 against 96.95% for the 8B production reference (Section IV, Table II).
- Quote: "transfer to KYC parsing, remittance text, invoices, addresses, or other domains has not been established." (Section VII)
- Limits: extraction, not category labelling. Checkpoints were picked on the test records, which the authors say can bias upward (Section III).
- Use here: a sub-1B model is a candidate for merchant name normalisation, not proven for our categories.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2111.02705] Benchmarking Multimodal AutoML for Tabular Data with Text Fields
- Authors: Xingjian Shi et al.
- Date: 2021-11
- Link: https://arxiv.org/abs/2111.02705
- Licence: arXiv non-exclusive distribution
- Read: sections on methods and results (by extracts)
- Setting: 18 business tables with text, numeric and categorical columns. Not accounting.
- Finding: N-gram features in a stacked tabular ensemble often beat frozen or fine-tuned text embeddings fed to tabular models, and combining tabular models with a text network by ensembling was strongest overall (Table 3 and discussion).
- Quote: "we are surprised to find both N-Grams and word2vec here provide superior text featurization than Pre-Embedding." (results discussion)
- Limits: generic datasets, mostly much larger, older encoders.
- Use here: feed amount and sign to a tree or linear model beside n-grams instead of writing numbers into transformer input only.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2312.07730] Hierarchical Classification of Financial Transactions Through Context-Fusion of Transformer-based Embeddings and Taxonomy-aware Attention Layer
- Authors: Antonio J. G. Busson et al.
- Date: 2023-12
- Link: https://arxiv.org/abs/2312.07730
- Licence: arXiv non-exclusive distribution
- Read: sections on data and experiments (by extracts)
- Setting: Brazilian bank data, about 151,000 card and 151,000 account transactions, merchant name plus business activity description.
- Finding: Merchant name alone gave 56.78% and 59.14% F1; with the business activity description, 93.02% and 95.07% at macro category level (Tables 3 and 5).
- Quote: "more than the merchant name alone is needed for the classification task" (experiments section)
- Limits: needs an external merchant activity field. Large data.
- Use here: if a source file carries a merchant category code or business type, keep it as an input.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [1509.01626] Character-level Convolutional Networks for Text Classification
- Authors: Xiang Zhang et al.
- Date: 2016-04 (v3)
- Link: https://arxiv.org/abs/1509.01626
- Licence: arXiv non-exclusive distribution
- Read: sections on models and discussion (by extracts)
- Setting: large general text datasets; n-gram TF-IDF against character ConvNets.
- Finding: TF-IDF n-grams stayed strong up to several hundred thousand examples (discussion, Figure 3). The n-grams here are word n-grams, not character n-grams.
- Quote: "Traditional methods like n-grams TFIDF remain strong candidates for dataset of size up to several hundreds of thousands" (discussion)
- Limits: not short bank text, predates pretrained transformers.
- Use here: do not train a character network from scratch on 1,700 rows.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [1607.01759] Bag of Tricks for Efficient Text Classification
- Authors: Armand Joulin et al.
- Date: 2016-08 (v3)
- Link: https://arxiv.org/abs/1607.01759
- Licence: arXiv non-exclusive distribution
- Read: sections 2 and 3 (by search)
- Setting: large sentiment and tag datasets, linear model with word n-gram features.
- Finding: On sentiment analysis, adding bigram information improved performance by 1 to 4% (Section 3.1).
- Quote: "adding bigram information improves the performance by 1-4 %." (Section 3.1)
- Limits: not evidence about character n-grams or small data.
- Use here: cheap linear baseline only.
- Verdict: background
- Checked: corrected (2026-12-28)

## Searched but not used

- Cavnar and Trenkle, n-gram text categorisation: not opened.
- Bardelli et al. 2020, account and VAT code prediction (https://www.mdpi.com/2504-4990/2/4/33): fetch returned only a stub, not opened.
- University of Copenhagen account-mapping study seen only as a Scribd copy: not opened.
- CEU thesis on accounting prediction (single client): search snippet only.
- ECIS 2026 journal-entry LLM paper (https://aisel.aisnet.org/ecis2026/entmodel/entmodel/4/): a proposal per snippet, not opened.
- arXiv 2010.15356, BERT for ticket accounting entries: snippet only, not opened.
- arXiv 2601.05271, LLM merchant embeddings for sequence models: snippet only, different task.
- US patents on account-code recommendation and personalised categorisation: no measured accuracy checked.
