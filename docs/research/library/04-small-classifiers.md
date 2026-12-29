# Small models that learn from a few thousand rows

## What this stream concludes

1. No model family is shown to win at 1,000 to 3,000 short rows with 20+ classes. The closest evidence is intent detection (64 to 150 classes, 5 or 10 rows per class): the best method and the size of its lead change with the dataset. Sentence-encoder, fine-tuned encoder and retrieval plus LLM methods can all lead. Confidence: medium. [2003.04807, 2309.10954] Implication: choose by out-of-fold results on our own data. Do not pick a family from a paper.
2. A tuned linear model is a serious baseline, but it can lose badly on some tasks. In one benchmark, linear SVM matched or beat fine-tuned RoBERTa on 20NG and lost by 12 points of Macro-F1 on WebKB. Its evidence is mostly from long documents and larger sets. Confidence: medium. [2306.07111, 2504.01930] Implication: keep TF-IDF logistic regression, tune C, and test a linear SVM and character n-grams (character n-grams are our idea, not tested in these papers).
3. A fine-tuned small encoder is the clearest missing arm. On Banking77 with 10 rows per class, full fine-tuning of BERT-large scored 83.4 against 67.6 for the same BERT frozen. Purpose-built sentence encoders, frozen, reached 83 to 85. Confidence: medium. [2003.04807] Implication: add a fine-tuned encoder (ModernBERT, Ettin or DeBERTaV3 class) and SetFit. Frozen Qwen3-Embedding may already be close; that is untested here.
4. Instability on small data is real, and much of it comes from too few optimizer steps and the optimizer setup. Training longer and using bias-corrected Adam cut seed variance. Confidence: high for BERT-class encoders, low for LoRA on LLMs. [2006.04884, 2006.05987] Implication: fix a minimum step count, not only an epoch count, and report mean and spread over at least 5 seeds.
5. Out-of-fold bagging and stacking improve accuracy on tabular benchmarks. Deep ensembles improve probability quality. None of this was shown for short text at our size. Confidence: medium that a simple ensemble helps, low on the size of the gain. [2003.06505, 1612.01474] Implication: test an average or a logistic-regression stacker over out-of-fold probabilities of the existing arms. It needs no new model.
6. Tabular foundation models with text embeddings are not yet a clear gain for text-heavy rows. TF-IDF input did poorly, and a 30-dimension PCA of embeddings did better. We found no result for short text with 23 classes. Confidence: low. [2606.04876, 2602.11139] Implication: low priority. If tried, use it for mixed rows (text plus amount, sign, date, account) with reduced embeddings.

## Conflicts between sources

- Fine-tuned encoder vs SetFit on Banking77. 2309.10954 (Table 1) reports adapter-tuned DeBERTa-v2-XXL above SetFit at 10 rows per class (88.41 vs 84.51). 2209.11055 (Table 2) reports SetFit far above standard fine-tuning at 8 rows per class, on other datasets with at most 6 classes. Likely cause: baseline training recipe, encoder choice and class count. Experiment: run both on the same 5 folds and 5 seeds of our train+tune rows.
- Linear vs transformer. 2306.07111 (Table 2) shows linear SVM beating its own BERT run on SCOTUS (78.1 vs 67.1 Micro-F1), but the BERT result it cites is 68.3 to 76.6 depending on the variant (Table 1). 2504.01930 (Table 2) mostly favours transformers. Likely cause: truncation of long documents and uneven tuning. Neither setting is short text. Experiment: tuned linear (word and character n-grams) vs fine-tuned encoder, equal tuning budget.
- LLMs vs small encoders. 2504.01930 and 2309.10954 find LLMs ahead on many tasks. 2507.11412 finds encoders ahead of same-recipe decoders on classification. Likely cause: size mismatch and different training (retrieval in-context vs fine-tuning). Experiment: compare our Qwen3.5 LoRA with a similar-or-smaller encoder at equal wall time, on accuracy and on coverage at 96.7% precision.
- None of these papers measures our real metric: coverage at a fixed precision with abstention. Accuracy rank may not match it. Experiment: score every arm by risk-coverage on out-of-fold predictions. Split by payee to separate repeat payees from new ones.

## Sources

### [2402.12819] Comparing Specialised Small and General Large Language Models on Text Classification: 100 Labelled Samples to Achieve Break-Even Performance
- Authors: Pecher, Branislav et al.
- Date: 2024-02 (v4 2026-01), EMNLP 2025
- Link: https://arxiv.org/abs/2402.12819
- Licence: CC BY 4.0
- Read: sections abstract, 3, 4, Table 1
- Setting: 8 datasets, mostly 2 to 14 classes; fine-tuning, instruction tuning, prompting, in-context learning; repeated seeds (100 for fine-tuning).
- Finding: Specialised models often need only about 100 labelled samples on average to match or beat general models (abstract). Counting run-to-run variance raises the needed samples by 100 to 200% on average, and some break-even points are never reached (Table 1).
- Quote: "the number of required labels increases on average by 100 - 200%." (abstract)
- Limits: Few classes, balanced public benchmarks, general models are now older.
- Use here: Fine-tuning at 1,700 rows is reasonable, but compare arms on worst-case seeds, not only the mean.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2003.04807] Efficient Intent Detection with Dual Sentence Encoders
- Authors: Casanueva, Iñigo et al.
- Date: 2020-03
- Link: https://arxiv.org/abs/2003.04807
- Licence: arXiv non-exclusive distribution licence
- Read: sections 3 to 5, Tables 1 to 4
- Setting: intent detection, Banking77 (77 classes, 13,083 rows), CLINC150, HWU64; 10, 30 or all rows per class; frozen encoders with an MLP head vs fine-tuned BERT-large.
- Finding: Banking77 accuracy at 10 rows per class: BERT frozen 67.55, BERT fine-tuned 83.42, USE+ConveRT frozen 85.19; with full data 87.19, 93.66, 93.36 (Table 3).
- Quote: "BERT is competitive only in its fine-tuning mode of usage" (Section 5)
- Limits: Encoders are old; chat queries, not bank strings; balanced few-shot splits; no linear TF-IDF baseline seen.
- Use here: The nearest domain analogue; 10 rows per class over 77 classes is close to 770 rows.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2309.10954] In-Context Learning for Text Classification with Many Labels
- Authors: Milios, Aristides et al.
- Date: 2023-09 (v2 2023-12)
- Link: https://arxiv.org/abs/2309.10954
- Licence: CC BY 4.0
- Read: sections method, results, Tables 1 to 3
- Setting: Banking77, HWU64, CLINC150, GoEmotions; 5 or 10 rows per class; retrieve nearest examples with SBERT and give them to an LLM; compared with SBERT 1-NN, SetFit and DeBERTa-v2-XXL tuned with bottleneck adapters (not full fine-tuning).
- Finding: Banking77 10-shot: SBERT 1-NN 85.39, SetFit 84.51, DeBERTa 88.41, retrieval plus LLaMA-2 7B 89.45, 70B with 4K context 92.11 (Table 1). Example order matters: OPT-13B on Banking77 moves from 73.64 to 85.65 (Table 3).
- Quote: "DeBERTa model showed lower performance in the 5-shot scenarios, likely due to the extremely limited data" (results section)
- Limits: Label names are meaningful English intents; no abstention or calibration; large models cost more than our setup allows.
- Use here: A kNN arm over Qwen3 embeddings is cheap and was strong untuned; retrieval in the LLM prompt is a second test.
- Verdict: test
- Checked: corrected (2026-12-28)

### [2110.02523] KNN-BERT: Fine-Tuning Pre-Trained Models with KNN Classifier
- Authors: Li, Linyang et al.
- Date: 2021-10
- Link: https://arxiv.org/abs/2110.02523
- Licence: arXiv non-exclusive distribution licence
- Read: sections method, experiments, Tables 1 to 3
- Setting: GLUE-type and sentiment/topic tasks with 2 to 4 classes; BERT and RoBERTa-large with contrastive training and a kNN vote mixed with the linear head.
- Finding: The kNN classifier gives an average gain of 1.39 points over the BERT baseline (main results text, Table 1); RTE moves 65.34 to 72.56 in Table 1 and 66.4 to 70.2 on the GLUE test server (Table 2).
- Quote: "The parameters are not particularly tuned" (implementations)
- Limits: Few classes; mixes two changes (contrastive loss and kNN); weak baseline tuning.
- Use here: Weak support for blending a kNN score with a classifier head on a fine-tuned encoder.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2209.11055] Efficient Few-Shot Learning Without Prompts
- Authors: Tunstall, Lewis et al.
- Date: 2022-09
- Link: https://arxiv.org/abs/2209.11055
- Licence: CC BY 4.0
- Read: sections 3 to 7, Tables 2 to 5
- Setting: SetFit (contrastive fine-tuning of a sentence transformer, then logistic regression); 8 or 64 rows per class; 2 to 6 classes in the main table.
- Finding: Average score at 8 per class: standard fine-tuning 43.0, SetFit MPNet 62.3; at 64 per class: 69.7 and 75.3 (Table 2). Full-data fine-tuning averages 84.8 (Table 2).
- Quote: "as the number of training samples increases to N = 64, the gap decreases to 5.6 points." (results)
- Limits: Few classes; our 1,700 rows average about 74 per class, where the gain over fine-tuning is shrinking; no frozen-embedding baseline in this table.
- Use here: Cheap to run on top of an open embedding model; most likely to help the rare classes.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2006.04884] On the Stability of Fine-tuning BERT: Misconceptions, Explanations, and Strong Baselines
- Authors: Mosbach, Marius et al.
- Date: 2020-06 (v3 2021-03), ICLR 2021
- Link: https://arxiv.org/abs/2006.04884
- Licence: arXiv non-exclusive distribution licence
- Read: sections 1, 4, 5, 6, Table 1
- Setting: BERT, RoBERTa, ALBERT on RTE, MRPC, CoLA, QNLI; 25 seeds; 1,000-row subsample experiment.
- Finding: With 1,000 rows, 3 epochs gives many failed runs; training for as many steps as on the full set almost restores the full-data variance (Section 4, Fig. 3). Their recipe (small learning rate, bias correction, longer training) cuts CoLA seed standard deviation from 25.6 to 1.8 (Table 1).
- Quote: "What is crucial is rather the number of training iterations." (Section 4)
- Limits: Binary tasks, 2019-era models; modern optimizers usually include bias correction already; small data still generalised worse.
- Use here: Set training length in steps and check the loss curve for runs that never left the majority class.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2006.05987] Revisiting Few-sample BERT Fine-tuning
- Authors: Zhang, Tianyi et al.
- Date: 2020-06 (v3 2021-03), ICLR 2021
- Link: https://arxiv.org/abs/2006.05987
- Licence: arXiv non-exclusive distribution licence
- Read: sections 4 to 6, Tables 1 and 2
- Setting: BERT on small GLUE sets and 1k subsets; 20 to 50 seeds; re-initialising top layers; longer training.
- Finding: On RTE (1k), longer training moves 62.5 ± 2.8 to 65.2 ± 2.1; on MRPC (1k), 80.5 ± 3.3 to 83.8 ± 2.1 (Table 1). They recommend 5 or 10 random trials with validation selection, and warn that many more can overfit the validation set (Section 4).
- Quote: "we recommend performing a moderate number of random trials (i.e., 5 or 10)." (Section 4)
- Limits: BERT only; layer re-initialisation may not suit newer encoders.
- Use here: Tune training length and limit seed picking.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2306.07111] Linear Classifier: An Often-Forgotten Baseline for Text Classification
- Authors: Lin, Yu-Chen et al.
- Date: 2023-06, ACL 2023
- Link: https://arxiv.org/abs/2306.07111
- Licence: arXiv non-exclusive distribution licence
- Read: full
- Setting: long legal documents (LexGLUE); unigram TF-IDF with linear SVM vs BERT-family models.
- Finding: Linear SVM is competitive or better than the authors' own BERT runs on several sets (Table 2) at far lower training time (Table 3). Published, better-tuned BERT variants beat it on several sets (Table 1).
- Quote: "simple uni-gram TF-IDF features trained by linear classifiers can be a useful" (abstract)
- Limits: Long documents, many multi-label tasks; nothing like short bank strings.
- Use here: Justifies keeping a tuned linear arm and class-weighted or threshold-tuned variants.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2504.01930] A thorough benchmark of automatic text classification: From traditional approaches to large language models
- Authors: Cunha, Washington et al.
- Date: 2025-04
- Link: https://arxiv.org/abs/2504.01930
- Licence: CC BY 4.0
- Read: sections 2 to 4, Tables 1 to 3
- Setting: 22 topic and sentiment datasets, about 5,000 to 860,000 documents, 2 to 90 classes; tuned SVM, LR, random forest vs fine-tuned small and large models; Macro-F1 with cross-validation.
- Finding: 20NG: linear SVM 89.8, RoBERTa 86.8, best LLM 90.4. WebKB: linear SVM 70.7, RoBERTa 83.0 (Table 2). LLMs cost on average 590 times more compute time than traditional methods (Section 3).
- Quote: "traditional models exhibited competitive scores in some cases" (Section 3)
- Limits: Larger and longer-text datasets; traditional models were grid searched, transformers were not searched the same way.
- Use here: Do not assume either side wins; measure per task.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2412.13663] Smarter, Better, Faster, Longer: A Modern Bidirectional Encoder for Fast, Memory Efficient, and Long Context Finetuning and Inference
- Authors: Warner, Benjamin et al.
- Date: 2024-12
- Link: https://arxiv.org/abs/2412.13663
- Licence: paper CC BY 4.0
- Read: sections abstract, evaluation, GLUE results and hyperparameter appendix (partly)
- Setting: ModernBERT base and large vs other encoders; retrieval, GLUE, code; large training sets.
- Finding: GLUE average for base-size models: ModernBERT 88.4, DeBERTaV3 88.1, RoBERTa 86.4 (main results table, NLU column).
- Quote: none
- Limits: GLUE is pair and sentence tasks with large training sets; says nothing about 1,700 rows.
- Use here: A practical encoder candidate that fits easily on 12 GB.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2507.11412] Seq vs Seq: An Open Suite of Paired Encoders and Decoders
- Authors: Weller, Orion et al.
- Date: 2025-07 (v2 2026-03), ICLR 2026
- Link: https://arxiv.org/abs/2507.11412
- Licence: CC BY 4.0
- Read: sections 1, 4, Table 3
- Setting: encoders and decoders from 17M to 1B parameters trained with the same data recipe; GLUE and retrieval.
- Finding: On MNLI, a 150M encoder scores 89.2 against 88.2 for a 400M decoder (Section 4). Continued training does not turn a decoder into an encoder-class classifier (Section 4).
- Quote: "encoders dominate decoders, as typically found." (Section 4)
- Limits: MNLI is large-data; decoders are not the Qwen3.5 models we use.
- Use here: A small encoder may match our LoRA LLM at lower cost.
- Verdict: test
- Checked: corrected (2026-12-28)

### [2506.05176] Qwen3 Embedding: Advancing Text Embedding and Reranking Through Foundation Models
- Authors: Zhang, Yanzhao et al.
- Date: 2025-06
- Link: https://arxiv.org/abs/2506.05176
- Licence: paper arXiv non-exclusive distribution licence; model licence not checked
- Read: sections 1 to 4, Tables 2 and 3
- Setting: 0.6B, 4B, 8B embedding models on MTEB and MMTEB.
- Finding: MTEB English v2 task mean: 0.6B 70.70, 4B 74.60, 8B 75.22 (Table 3).
- Quote: none
- Limits: Vendor report; the task mean mixes retrieval, similarity and classification, so it does not predict our task.
- Use here: Try an instruction prefix that states the accounting task, which the models support (Section 1); measure it.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2003.06505] AutoGluon-Tabular: Robust and Accurate AutoML for Structured Data
- Authors: Erickson, Nick et al.
- Date: 2020-03
- Link: https://arxiv.org/abs/2003.06505
- Licence: paper arXiv non-exclusive distribution licence; repo licence not checked
- Read: sections 2 to 4, Table 5
- Setting: tabular AutoML, 39 benchmark datasets; k-fold bagging, out-of-fold stacking, ensemble selection.
- Finding: Ablation average rank (lower is better): full 1.93, no repeats 2.12, no multi-layer stacking 2.85, no bagging 3.91 (Table 5).
- Quote: "it is critical that higher-layer models are only" (Section 2, on training stackers without in-sample predictions)
- Limits: Tabular data, many model types, hours of compute; ranks do not give a gain size for us.
- Use here: Train any stacker on out-of-fold predictions only; bagging over folds comes first.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [1612.01474] Simple and Scalable Predictive Uncertainty Estimation using Deep Ensembles
- Authors: Lakshminarayanan, Balaji et al.
- Date: 2016-12 (v3 2017-11), NIPS 2017
- Link: https://arxiv.org/abs/1612.01474
- Licence: arXiv non-exclusive distribution licence
- Read: sections 1, 2 (method); results not checked
- Setting: ensembles of randomly initialised networks, image and regression data.
- Finding: Proposes averaging M = 5 independently trained networks as the default (Section 2). No numbers are used here.
- Quote: none
- Limits: Fine-tuned models that start from the same weights are less diverse than random initialisations; not text.
- Use here: A 5-seed average is a cheap candidate for better abstention scores.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2602.11139] TabICLv2: A better, faster, scalable, and open tabular foundation model
- Authors: Qu, Jingang et al.
- Date: 2026-02 (v2 2026-09), ICML 2026
- Link: https://arxiv.org/abs/2602.11139
- Licence: paper arXiv non-exclusive distribution licence; model licence not checked
- Read: sections 3 (many-class), 6 results, 8 limitations
- Setting: tabular in-context model; pretrained up to 10 classes, extended by mixed-radix ensembling or output codes.
- Finding: Beats the baselines on 12 benchmark datasets with more than 10 classes (Section 6, Fig. 7). It does not use text meaning natively (Section 8).
- Quote: "it does not natively leverage semantic information from column names or textual features" (Section 8)
- Limits: Numeric and categorical benchmarks; many-class results are not text.
- Use here: Only relevant as a head over embeddings plus numeric fields.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2606.04876] Towards Pretraining Text Encoders for TabPFN
- Authors: Tajjar, Mustafa et al.
- Date: 2026-06
- Link: https://arxiv.org/abs/2606.04876
- Licence: CC BY 4.0
- Read: sections 3 to 6, Tables 1 to 3
- Setting: TextTabBench, 6 classification datasets with long text columns, 3-fold; TabPFN with TF-IDF (reduced by truncated SVD), PCA-30 embeddings or a learned adapter.
- Finding: Normalised ROC-AUC: ConTextTab 97.65, PCA-30 86.4, adapter 84.5, TF-IDF 56.8 (Table 1). Raw per-dataset AUC gaps are often small (Table 3).
- Quote: none
- Limits: Long text, mixed tables, ROC-AUC, min-max scores that enlarge small gaps; no plain logistic regression baseline in Table 3.
- Use here: If a tabular model is tried, feed reduced embeddings, not TF-IDF.
- Verdict: does not transfer
- Checked: corrected (2026-12-28)

## Searched but not used

- 2403.17661 (Edwards and Camacho-Collados): compares fine-tuning with zero and one-shot prompting on the text side, so it does not answer a 1,700-row question.
- 2509.06888 (mmBERT): downloaded and skimmed table titles only; multilingual encoder, keep in mind if payee text is not English.
- Wolpert, "Stacked generalization"; Breiman, "Stacked regressions"; van der Laan et al., "Super Learner": not opened.
- arXiv API search for kNN with fine-tuned text classifiers and for tabular models with text embeddings: only the two hits used above were taken; 2601.01290 was not opened.
- No direct study of bank-transaction text at this size was searched for in this stream.
