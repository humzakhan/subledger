# Labels, unlabelled rows and synthetic data

## What this stream concludes
1. Use out-of-fold model probabilities (confident learning) to rank train and tune rows for human re-check. Do not auto-delete. Human-confirmed share of flags was about 88% (20 Newsgroups), 73% (Amazon reviews) and 55% (IMDB), and about 42% for ImageNet. Flags also miss errors. Confidence: high for "it ranks better than random", low for the precision we will see with 23 classes and 1,700 rows. [1911.00068] [2103.14749] Implication: a review queue command, a logged confirm rate, and a relabel step. The queue size is whatever a person can read, for example the top 50 to 150 rows (our suggestion, not a tested number).
2. 2 to 5% random label noise is unlikely to be a large training problem for a pretrained encoder with early stopping, but this is an extrapolation: the text study read here injected 20% or more. Systematic noise (rules, weak supervision) hurts more than random noise. Errors in the evaluation rows matter more: they move measured accuracy directly, and a filed-row target of 96.7% leaves only 3.3% room. Confidence: medium. [2204.09371] [2103.14749] Implication: audit tune and test labels by hand under the test-sealing rules; treat repeat-payee labelling conventions as the main noise risk.
3. Do not expect uncertainty-based active learning to reliably beat random labelling at this size. Gains are small and inconsistent, though a transformer pipeline fared better than others. Confidence: medium. [2403.15744] [2305.13342] Implication: keep random (or payee-stratified) sampling as the default and for any evaluation rows; test margin sampling as an option only.
4. Unlabelled text from the same stream is the most promising extra data: continued masked-LM pretraining on it and self-training both gave gains with few labels. The size of gain at short transaction strings is unknown, and pretraining on only a few hundred sentences gave little. Confidence: medium. [2004.10964] [2108.12589] [2104.06979] Implication: test task-adaptive pretraining and one round of confidence-filtered self-training; collect on the order of 10,000 or more unlabelled strings (an estimate borrowed from other tasks).
5. Synthetic rows from a language model should not replace real rows. Trained alone they usually lose to real data, badly on some tasks, including a financial one. Few-shot generation is better than zero-shot, and adding it to a small real set sometimes helps. Confidence: medium. [2310.07849] [2404.01413] Implication: if used, only as additions to train, tagged by source, never in tune or test.
6. Simple word-edit augmentation gave a few points on non-pretrained models with 500 rows. It is not evidence for a pretrained encoder, and word deletion or swapping can destroy a payee name. Confidence: medium. [1901.11196] Implication: skip by default. Split by payee or near-duplicate group when measuring, and report duplicates. [2107.06499]

## Conflicts between sources
1. Active learning. [2403.15744] finds little reliable gain; [2305.13342] argues that simulated studies may understate or overstate real gains (arguments, not measurements). Likely cause: pipelines, seeds, clean benchmark pools. Experiment: on the train pool only, run margin sampling against random from a 300-row seed to 1,200 rows, 5 or more seeds, grouped by payee, and compare accuracy and coverage at the target precision.
2. Noise robustness. [2204.09371] finds BERT robust to injected noise and noise handling often not useful; [1911.00068] reports gains from removing flagged rows (images). Likely cause: model, noise type, noise rate, rows. Experiment: flip 0, 2, 5 and 10% of train labels (random, and confused-pair), train 5 seeds, compare with and without dropping flagged rows. Score on the hand-audited tune set.
3. Synthetic data. [2310.07849] finds results depend strongly on task subjectivity; some tasks come within a few points, others lose tens of points. Experiment: real only, real plus few-shot synthetic (generated from train rows only), synthetic only, scored on real tune rows grouped by unseen payee. Note that sending real rows to a hosted model is a privacy question; use a local generator.

## Sources

### [1911.00068] Confident Learning: Estimating Uncertainty in Dataset Labels
- Authors: Curtis G. Northcutt et al.
- Date: 2019-10
- Link: https://arxiv.org/abs/1911.00068
- Licence: arXiv non-exclusive distribution licence
- Read: sections 3, 5
- Setting: CIFAR-10 with synthetic noise, ImageNet, Amazon reviews; ResNets and logistic regression
- Finding: Method: get out-of-sample predicted probabilities; a row counts towards class j if its probability for j reaches the average self-confidence of class j; this "confident joint" of given versus likely label is calibrated to the label counts, then rows are pruned or ranked (Section 3). On CIFAR-10 the main variant had 67 to 78% precision and 84 to 91% recall at finding injected errors (Table 4); on ImageNet, 58% of 500 sampled flags were errors, multi-label or ontology issues (Section 5).
- Quote: "we conducted a small-scale human validation on a random sample of 500 errors" (Section 5)
- Limits: Synthetic noise is easier than real annotator confusion; images; large data.
- Use here: Implement ranking from k-fold probabilities, grouped by payee so a twin row cannot vouch for itself (our addition).
- Verdict: adopt
- Checked: corrected (2026-12-28)

### [2103.14749] Pervasive Label Errors in Test Sets Destabilize Machine Learning Benchmarks
- Authors: Curtis G. Northcutt et al.
- Date: 2021-03, NeurIPS datasets track (venue not checked)
- Link: https://arxiv.org/abs/2103.14749
- Licence: arXiv non-exclusive distribution licence
- Read: sections 3 to 6
- Setting: test sets of 10 benchmarks, including 20 Newsgroups, IMDB, Amazon; crowd review of flagged rows
- Finding: Confirmed errors among checked flags: 82 of 93 (20news), 725 of 1,310 (IMDB), 732 of 1,000 (Amazon) (Tables 1 and 2). On ImageNet, experts found errors in 41.4% of flagged and 16.0% of unflagged images (Table 3). Model rankings can change once test labels are corrected (Section 5).
- Quote: "we thus recommend using CL to prioritize examples when verifying the labels in a large dataset." (Section 6)
- Limits: Benchmarks with crowd labels, not one careful owner.
- Use here: Audit evaluation labels, and also read a random sample of unflagged rows to estimate missed errors.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2204.09371] Is BERT Robust to Label Noise? A Study on Learning with Noisy Labels in Text Classification
- Authors: Dawei Zhu et al.
- Date: 2022-04
- Link: https://arxiv.org/abs/2204.09371
- Licence: arXiv non-exclusive distribution licence
- Read: sections 4, appendix tables
- Setting: AG-News (4 classes, 108,000 train rows), IMDB, Yoruba and Hausa; BERT and mBERT
- Finding: On AG-News with 40% uniform noise, early stopping on a noisy validation set gave 92.40% against 94.40% clean, and 84.48% without a validation set (Table 4). Noise-handling methods did not always help, and weak-supervision noise was much more harmful than injected noise (Section 4.2).
- Quote: "we find that BERT is vulnerable under weak supervision noise." (Section 4.2)
- Limits: Far more rows than ours; lowest text noise rate far above 2 to 5%.
- Use here: Early stopping (or cross-validated epochs) before any noise-robust loss.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2403.15744] On the Fragility of Active Learners for Text Classification
- Authors: Abhishek Ghose et al.
- Date: 2024-03, revised 2024-10
- Link: https://arxiv.org/abs/2403.15744
- Licence: CC BY 4.0
- Read: sections 4, 5, 6
- Setting: many text datasets, several pipelines including RoBERTa, batch and seed sizes 200 and 500, up to 5,000 labels
- Finding: Across pipelines, active learning was often worse than random; with RoBERTa only 7.71% of cases were worse, with a mean relative F1 gain of 1.29 in the other cases and 1.01 over all cases (Table 1). The pipeline mattered more than the query strategy (Section 5.3).
- Quote: "it is difficult to practically benefit from AL." (Section 6)
- Limits: No large language models; seed sizes are a large share of 1,700 rows.
- Use here: Spend effort on the model pipeline first.
- Verdict: test
- Checked: corrected (2026-12-28)

### [2305.13342] On the Limitations of Simulating Active Learning
- Authors: Katerina Margatina et al.
- Date: 2023-05
- Link: https://arxiv.org/abs/2305.13342
- Licence: CC BY 4.0
- Read: sections 3, 4, 5 (position paper)
- Setting: review and argument, no decisive experiments
- Finding: Lists untuned acquisition models, unstable small-data training and clean benchmark pools as reasons published results may not predict real use.
- Quote: "simulation can be perceived as a lower bound for AL performance" (Section 4)
- Limits: Argument, not measurement; the paper also argues that simulation can overstate gains.
- Use here: If active learning is tried, test it on our own pool.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2004.10964] Don't Stop Pretraining: Adapt Language Models to Domains and Tasks
- Authors: Suchin Gururangan et al.
- Date: 2020-04, ACL 2020
- Link: https://arxiv.org/abs/2004.10964
- Licence: arXiv non-exclusive distribution licence
- Read: sections 4, 5
- Setting: 8 classification tasks, RoBERTa with continued masked-LM pretraining
- Finding: On RCT with 500 labelled rows, F1 was 79.3 at baseline, 79.8 with only those 500 as pretraining text, 81.7 with 185K selected documents and 83.4 with a 180K curated unlabelled set (Table 9). On ACL-ARC, task-adaptive pretraining moved 63.0 to 67.4 (Table 8).
- Quote: "curating large amounts of data from the task distribution is extremely beneficial to end-task performance." (Section 5.1)
- Limits: Long scientific and review text; large unlabelled pools; RoBERTa only.
- Use here: A masked-LM adaptation step over unlabelled strings before fine-tuning.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2104.06979] TSDAE: Using Transformer-based Sequential Denoising Auto-Encoder for Unsupervised Sentence Embedding Learning
- Authors: Kexin Wang et al.
- Date: 2021-04, Findings of EMNLP 2021 (venue not checked)
- Link: https://arxiv.org/abs/2104.06979
- Licence: CC BY-SA 4.0
- Read: sections 6, 7, appendix on labelled-data crossover
- Setting: retrieval, re-ranking and paraphrase tasks; BERT-base; 128 to 65,536 unlabelled sentences
- Finding: Performance often levelled off around 10K unlabelled sentences (Section 7.1, Figure 3). Supervised training matched it with 140 to about 6K labelled pairs (Table 10).
- Quote: "comparatively little unlabeled data of 10K sentences is needed to tune pretrained transformers to a specific domain." (Section 7.1)
- Limits: Sentence similarity, not classification.
- Use here: One candidate pretraining step for an embedding or lookup model.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2108.12589] Self-training Improves Pre-training for Few-shot Learning in Task-oriented Dialog Systems
- Authors: Fei Mi et al.
- Date: 2021-08
- Link: https://arxiv.org/abs/2108.12589
- Licence: arXiv non-exclusive distribution licence
- Read: sections 4, 5
- Setting: intent classification on OOS (151 intents), 1% or 10% labelled, rest unlabelled; BERT and ToD-BERT; 3 seeds
- Finding: At 10% labels, BERT accuracy rose from 73.6 to 80.6 with self-training; at 1%, from 36.5 to 70.1 (Table 1).
- Quote: "iteratively labels the most confident unlabeled data to train a stronger Student model." (Abstract)
- Limits: Unlabelled pool is the true, balanced training set; method adds its own augmentation, so the gain is not from pseudo-labels alone.
- Use here: Test one confidence-filtered round; never pseudo-label evaluation rows.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [1904.12848] Unsupervised Data Augmentation for Consistency Training
- Authors: Qizhe Xie et al.
- Date: 2019-04, NeurIPS 2020
- Link: https://arxiv.org/abs/1904.12848
- Licence: arXiv non-exclusive distribution licence
- Read: sections 2, 4 (tables)
- Setting: sentiment and topic classification; UDA (consistency on augmented unlabelled text), similar in spirit to FixMatch
- Finding: On IMDb with 20 labelled rows, error fell from 6.50 to 4.20 for BERT already adapted on in-domain text (Table 4). Five-class tasks with 2,500 labels stayed about 3 points above the fully supervised error (Table 4).
- Quote: "UDA is complementary to transfer learning / representation learning." (Section 4)
- Limits: Long reviews; back-translation is meaningless for bank strings. FixMatch itself was not read.
- Use here: Only worth it if a noise transform safe for payee strings exists.
- Verdict: background
- Checked: corrected (2026-12-28)

### [1711.10160] Snorkel: Rapid Training Data Creation with Weak Supervision
- Authors: Alexander Ratner et al.
- Date: 2017-11, PVLDB
- Link: https://arxiv.org/abs/1711.10160
- Licence: arXiv non-exclusive distribution licence
- Read: sections 4.1, 4.2
- Setting: relation extraction and cross-modal tasks; labelling functions combined by a generative model, then a discriminative model
- Finding: Label-model outputs beat an unweighted average of rules by 0.5 to 5.5 points on the end model (Table 5). Results came within an average 3.60% of hand supervision (Section 4).
- Quote: "by writing tens of labeling functions, we were able to approach or match results using hand-labeled training data" (Section 4)
- Limits: Mostly binary tasks with large unlabelled pools; rule noise is systematic (see [2204.09371]).
- Use here: Keep rules and payee lookup as their own stage; try them as weak labels only if unlabelled rows are plentiful.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2310.07849] Synthetic Data Generation with Large Language Models for Text Classification: Potential and Limitations
- Authors: Zhuoyan Li et al.
- Date: 2023-10, EMNLP 2023 (venue not checked)
- Link: https://arxiv.org/abs/2310.07849
- Licence: arXiv non-exclusive distribution licence
- Read: sections 3, 4, appendix B
- Setting: 10 classification tasks, GPT-3.5 generator, BERT and RoBERTa
- Finding: With RoBERTa, real data beat zero-shot synthetic by 16.9 macro-F1 points on average and few-shot synthetic by 6.7 (Section 4.4). On Financial Phrasebank, synthetic-only training lost about 35 points zero-shot and 13 few-shot in macro-F1 with BERT (Table 1).
- Quote: "when the few-shot synthetic data is combined with the small set of real-world data, the resulting model can outperform" (Appendix B.2)
- Limits: Older generator; public datasets the generator may have seen.
- Use here: Synthetic rows only as tagged extras, judged on real rows.
- Verdict: test
- Checked: corrected (2026-12-28)

### [2305.17493] The Curse of Recursion: Training on Generated Data Makes Models Forget
- Authors: Ilia Shumailov et al.
- Date: 2023-05
- Link: https://arxiv.org/abs/2305.17493
- Licence: CC BY-NC-SA 4.0
- Read: abstract only
- Setting: repeated generate-then-train cycles (GMM, VAE, language models)
- Finding: Reports that the tails of the original distribution disappear when models train on model output (abstract).
- Quote: "tails of the original content distribution disappear." (Abstract)
- Limits: Recursive generations, not one round of augmentation.
- Use here: Do not train on the tool's own unreviewed predictions over many cycles; rare categories are at risk.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2404.01413] Is Model Collapse Inevitable? Breaking the Curse of Recursion by Accumulating Real and Synthetic Data
- Authors: Matthias Gerstgrasser et al.
- Date: 2024-04
- Link: https://arxiv.org/abs/2404.01413
- Licence: arXiv non-exclusive distribution licence
- Read: abstract only
- Setting: generative model sequences, replace versus accumulate
- Finding: Replacing data each generation tends to collapse; keeping the real data and accumulating avoids it (abstract).
- Quote: "data accumulation avoids model collapse." (Abstract)
- Limits: Generative pretraining, not classification.
- Use here: Always keep all original human-labelled rows when adding accepted or synthetic rows.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [1901.11196] EDA: Easy Data Augmentation Techniques for Boosting Performance on Text Classification Tasks
- Authors: Jason Wei et al.
- Date: 2019-01, EMNLP 2019
- Link: https://arxiv.org/abs/1901.11196
- Licence: arXiv non-exclusive distribution licence
- Read: sections 3, 4
- Setting: 5 tasks, CNN and RNN, 500 to full training set
- Finding: At 500 rows the average went from 76.9 to 79.9; the gain on full sets was 0.8 points (Table 2).
- Quote: "EDA demonstrates particularly strong results for smaller datasets" (Abstract)
- Limits: No pretrained transformer; English sentences with synonyms.
- Use here: Not for the encoder path.
- Verdict: does not transfer
- Checked: confirmed (2026-12-28)

### [2107.06499] Deduplicating Training Data Makes Language Models Better
- Authors: Katherine Lee et al.
- Date: 2021-07, ACL 2022
- Link: https://arxiv.org/abs/2107.06499
- Licence: arXiv non-exclusive distribution licence
- Read: sections 4, 5
- Setting: language-model pretraining corpora; exact substring and MinHash deduplication
- Finding: Near-duplicates were 3.04% (C4) to 13.63% (RealNews) of examples (Table 2), and train-validation overlap inflates evaluation (Table 2 and abstract).
- Quote: "over 4% of the validation set of standard datasets" (Abstract)
- Limits: Pretraining, not labelled classification; repeat payees are real frequency, not only noise.
- Use here: Do not blindly delete repeats; group them so they cannot cross splits, and report score on seen and unseen payees.
- Verdict: adopt
- Checked: corrected (2026-12-28)

### [1803.09010] Datasheets for Datasets
- Authors: Timnit Gebru et al.
- Date: 2018-03, revised 2021-12
- Link: https://arxiv.org/abs/1803.09010
- Licence: arXiv non-exclusive distribution licence
- Read: sections 1 (introduction and objectives only)
- Setting: documentation proposal
- Finding: Proposes a question set covering motivation, composition, collection process and recommended uses. No measured effect.
- Quote: "documents its motivation, composition, collection process, recommended uses" (Section 1)
- Limits: No accuracy evidence.
- Use here: A short generated datasheet per dataset: source, date range, class counts, duplicate rate, labeller, audit result, synthetic share.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

## Searched but not used
2305.11206 (LIMA): downloaded, abstract only; instruction tuning for generation, so its "1,000 good examples" result says nothing about 23-class classification.
FixMatch paper: not opened; UDA used instead.
Data Statements for NLP: not opened; Datasheets used instead.
