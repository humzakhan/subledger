# Bibliography

150 sources, each with notes in the linked library file. Collected and checked on 2026-12-28.

- **Read** says how much was opened. `sections` means the named parts, often found by text search. It does not mean end to end.
- **Checked** is the result of a second, independent pass that reopened the source. `corrected` means our note was wrong or overstated somewhere and was fixed.
- **Verdict** is our judgement for this tool: `adopt`, `test`, `background` or `does not transfer`.
- **Licence** is for the paper or page. It does not cover code or model weights. Cite these works. Do not copy their text or figures.

## Measuring

Notes: [01-measurement.md](library/01-measurement.md)

| Source | Authors | Date | Read | Checked | Verdict | Licence |
|---|---|---|---|---|---|---|
| [Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations](https://arxiv.org/abs/2411.00640) `2411.00640`, also [Existing design](library/09-existing-design.md) | Evan Miller | 2024-11 | sections 2 to 5 (parts) | confirmed | adopt | arXiv non-exclusive distribution licence |
| [With Little Power Comes Great Responsibility](https://arxiv.org/abs/2010.06595) `2010.06595` | Dallas Card et al. | 2020-10, EMNLP | sections 3, 4 (parts) and recommendations | confirmed | adopt | arXiv non-exclusive distribution licence |
| [Approximate Statistical Tests for Comparing Supervised Classification Learning Algorithms](https://web.engr.oregonstate.edu/~tgd/publications/dietterich-approximate-statistical-tests-nc1998.pdf) `dietterich1998` | Thomas G. Dietterich | 1998, Neural Computation | abstract, introduction, parts of section 3 (preprint dated 1997-12-30) | confirmed | adopt | not checked |
| [The Hitchhiker's Guide to Testing Statistical Significance in Natural Language Processing](https://aclanthology.org/P18-1128.pdf) `P18-1128` | Rotem Dror et al. | 2018-07, ACL | abstract, sections 3 (parts) and survey table | confirmed | background | CC BY 4.0 |
| [Beyond Point Estimates: Reliable Evaluation of Prediction Performance Metrics under Clustered Data](https://arxiv.org/abs/2606.03656) `2606.03656` | Taekwon Hong et al. (FDA) | 2026-06 (v2) | abstract, introduction, sections on non-inferiority, simulations and application (parts) | confirmed | test | arXiv non-exclusive distribution licence |
| [Equivalence testing and run-count design for stochastic machine-learning experiments](https://arxiv.org/abs/2610.23700) `2610.23700` | Dmytro Knopov and Nadiya Shvai | 2026-10 | abstract and first lines of the introduction | confirmed | background | arXiv non-exclusive distribution licence |
| [Accounting for Variance in Machine Learning Benchmarks](https://arxiv.org/abs/2103.03098) `2103.03098` | Xavier Bouthillier et al. | 2021-03 | sections 2 to 5 (parts) | confirmed | adopt | CC BY 4.0 |
| [Fine-Tuning Pretrained Language Models: Weight Initializations, Data Orders, and Early Stopping](https://arxiv.org/abs/2002.06305) `2002.06305`, also [Fine-tuning](library/05-fine-tuning.md) | Jesse Dodge et al. | 2020-02 | sections 1 to 4 (parts) | confirmed | adopt | arXiv non-exclusive distribution licence |
| [On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation](https://www.jmlr.org/papers/v11/cawley10a.html) `cawley2010` | Gavin C. Cawley and Nicola L. C. Talbot | 2010, JMLR | abstract and sections 4 to 5 (parts) | corrected | adopt | not checked |
| [Cross-validation: what does it estimate and how well does it do it?](https://arxiv.org/abs/2104.00673) `2104.00673` | Stephen Bates, Trevor Hastie and Robert Tibshirani | 2021-04 (v4 2022-07) | abstract, section 1, section 5 (parts) | corrected | background | CC BY 4.0 |
| [Generalization in Adaptive Data Analysis and Holdout Reuse](https://arxiv.org/abs/1506.02629) `1506.02629`, also [Existing design](library/09-existing-design.md) | Cynthia Dwork et al. | 2015-06 | introduction and experiments section (parts) | confirmed | background | arXiv non-exclusive distribution licence |
| [The Ladder: A Reliable Leaderboard for Machine Learning Competitions](https://arxiv.org/abs/1502.04585) `1502.04585` | Avrim Blum and Moritz Hardt | 2015-02 | introduction, algorithm, theorems (parts) | confirmed | test | arXiv non-exclusive distribution licence |
| [Leakage and the Reproducibility Crisis in ML-based Science](https://arxiv.org/abs/2207.07048) `2207.07048`, also [Existing design](library/09-existing-design.md) | Sayash Kapoor and Arvind Narayanan | 2022-07 | introduction, section 2 taxonomy, Figure 1 | confirmed | adopt | arXiv non-exclusive distribution licence |
| [Wild-Time: A Benchmark of in-the-Wild Distribution Shift over Time](https://arxiv.org/abs/2211.14238) `2211.14238`, also [Retraining and loops](library/08-pipelines-and-loops.md), also [Existing design](library/09-existing-design.md) | Huaxiu Yao et al. | 2022-11, NeurIPS Datasets and Benchmarks | sections 1, 4, Tables 1 and 12 | confirmed | test | arXiv non-exclusive distribution licence |
| [TESSERACT: Eliminating Experimental Bias in Malware Classification across Space and Time](https://arxiv.org/abs/1807.07838) `1807.07838` | Feargus Pendlebury et al. | 2018-07 (v4 2019-09) | introduction, sections on constraints and time decay (parts) | confirmed | background | arXiv non-exclusive distribution licence |
| [Deduplicating Training Data Makes Language Models Better](https://arxiv.org/abs/2107.06499) `2107.06499`, also [Data and labels](library/06-data-and-labels.md) | Katherine Lee et al. | 2021-07 (v2 2022-03) | introduction and sections on overlap (parts) | confirmed | background | arXiv non-exclusive distribution licence |

## Accept rule

Notes: [02-accept-rule.md](library/02-accept-rule.md)

| Source | Authors | Date | Read | Checked | Verdict | Licence |
|---|---|---|---|---|---|---|
| [False Sense of Safety in Selective Signal Classification: Auditing Bound Tightness and Exchangeability for Risk Control](https://arxiv.org/abs/2606.15153) `2606.15153` | Jingwen Zhou et al. | 2026-06-13 | full | corrected | adopt | arXiv non-exclusive distribution licence |
| [Learn then Test: Calibrating Predictive Algorithms to Achieve Risk Control](https://arxiv.org/abs/2110.01052) `2110.01052` | Anastasios N. Angelopoulos et al. | 2021-10 (journal version cited as Annals of Applied Statistics 2025 by 2606.15153) | sections 2.2 to 2.4, 3.2 | confirmed | adopt | arXiv non-exclusive distribution licence |
| [Selective Classification for Deep Neural Networks](https://arxiv.org/abs/1705.08500) `1705.08500`, also [Existing design](library/09-existing-design.md) | Yonatan Geifman et al. | 2017-05-23, NeurIPS 2017 | sections 3, 5 (parts) | confirmed | background | arXiv non-exclusive distribution licence |
| [Binomial pass table computed by this reader](https://arxiv.org/abs/1705.08500) `own-calc` | this research stream | 2026-12-28 | full | confirmed | adopt | not checked |
| [Conformal Risk Control](https://arxiv.org/abs/2208.02814) `2208.02814` | Anastasios N. Angelopoulos et al. | 2022-08 (ICLR 2024 as cited by 2606.15153) | sections 1, 2, 4 (parts) | confirmed | does not transfer | arXiv non-exclusive distribution licence |
| [Selective Conformal Risk Control](https://arxiv.org/abs/2512.12844) `2512.12844` | Yunpeng Xu et al. | 2025-12 | sections 3 (parts), 5 (parts) | corrected | background | CC BY 4.0 |
| [Provable Selective Auto-labeling with Reliability Guarantees](https://arxiv.org/abs/2510.14581) `2510.14581` | Huipeng Huang et al. | 2025-10 | sections 3.2, 4 (parts) | confirmed | test | arXiv non-exclusive distribution licence |
| [Cross-Validation Conformal Risk Control](https://arxiv.org/abs/2401.11974) `2401.11974` | Kfir M. Cohen et al. | 2024-01-22 (v2 2024-05) | sections 1, 3 (parts) | confirmed | does not transfer | arXiv non-exclusive distribution licence |
| [Predictive inference with the jackknife+](https://arxiv.org/abs/1905.02928) `1905.02928` | Rina Foygel Barber et al. | 2019-05 | sections 1, 3 (parts) | confirmed | does not transfer | arXiv non-exclusive distribution licence |
| [How to Fix a Broken Confidence Estimator: Evaluating Post-hoc Methods for Selective Classification with Deep Neural Networks](https://arxiv.org/abs/2305.15508) `2305.15508` | Luís Felipe P. Cattelan et al. | 2023-05-24, UAI 2024 | sections 5, 6, Appendix E | corrected | test | arXiv non-exclusive distribution licence |
| [What Can We Learn From The Selective Prediction And Uncertainty Estimation Performance Of 523 Imagenet Classifiers](https://arxiv.org/abs/2302.11874) `2302.11874` | Ido Galil et al. | 2023-02, ICLR 2023 | sections 1, 2 (parts) | confirmed | test | CC BY 4.0 |
| [Selective Classification Under Distribution Shifts](https://arxiv.org/abs/2405.05160) `2405.05160` | Hengyue Liang et al. | 2024-05-08, TMLR (OpenReview) | sections 1, 3, 4 (parts) | confirmed | test | CC BY 4.0 |
| [On Calibration of Modern Neural Networks](https://arxiv.org/abs/1706.04599) `1706.04599` | Chuan Guo et al. | 2017-06, ICML 2017 | sections 4, 5 (parts) | confirmed | background | arXiv non-exclusive distribution licence |
| [Class-Conditional Conformal Prediction with Many Classes](https://arxiv.org/abs/2306.09335) `2306.09335` | Tiffany Ding et al. | 2023-06 | abstract, section 4 (parts) | corrected | background | arXiv non-exclusive distribution licence |
| [Distribution-free inference with hierarchical data](https://arxiv.org/abs/2306.06342) `2306.06342` | Yonghoon Lee et al. | 2023-06-10 | sections 1, 2 (parts) | confirmed | background | arXiv non-exclusive distribution licence |
| [Cross-Domain Uncertainty Quantification for Selective Prediction: A Comprehensive Bound Ablation with Transfer-Informed Betting](https://arxiv.org/abs/2603.08907) `2603.08907` | Abhinaba Basu | 2026-03-09 | abstract, sections 2, 3 (parts), Table 2 | corrected | does not transfer | CC BY 4.0 |
| [Consistent Estimators for Learning to Defer to an Expert](https://arxiv.org/abs/2006.01862) `2006.01862` | Hussein Mozannar et al. | 2020-06-02 | abstract and introduction only | confirmed | does not transfer | arXiv non-exclusive distribution licence |
| [SelectiveNet: A Deep Neural Network with an Integrated Reject Option](https://arxiv.org/abs/1901.09192) `1901.09192` | Yonatan Geifman et al. | 2019-01-26, ICML 2019 | abstract, one results section | corrected | does not transfer | arXiv non-exclusive distribution licence |
| [Overcoming Common Flaws in the Evaluation of Selective Classification Systems](https://arxiv.org/abs/2407.01032) `2407.01032` | Jeremias Traub et al. | 2024-07 | abstract only | confirmed | background | arXiv non-exclusive distribution licence |

## Transactions

Notes: [03-transactions.md](library/03-transactions.md)

| Source | Authors | Date | Read | Checked | Verdict | Licence |
|---|---|---|---|---|---|---|
| [Transaction Categorization with Relational Deep Learning in QuickBooks](https://arxiv.org/abs/2506.09234) `2506.09234` | Kaiwen Dong et al. | 2025-06 | sections 3, 4, appendix 0.A (by search and extracts) | confirmed | adopt | CC BY 4.0 |
| [Where A Small Language Model Helps in Invoice Categorisation, Understood Through Embedding Geometry](https://arxiv.org/abs/2608.18033) `2608.18033` | Emma Ceccherini et al. | 2026-08 | sections 2, 3, 4, limitations (by extracts) | corrected | test | CC BY 4.0 |
| [Identifying Banking Transaction Descriptions via Support Vector Machine Short-Text Classification Based on a Specialized Labelled Corpus](https://arxiv.org/abs/2404.08664) `2404.08664` | Silvia García-Méndez et al. | 2024-03 (arXiv) | sections on method, features, results (by extracts) | confirmed | test | CC BY 4.0 |
| [Categorising SME Bank Transactions with Machine Learning and Synthetic Data Generation](https://arxiv.org/abs/2508.05425) `2508.05425` | Aluffi Pietro Alessandro et al. | 2025-08 | sections 3, 4, 5 (by extracts) | corrected | test | arXiv non-exclusive distribution |
| [Two-Stage Classification of Bank Transaction with Decision Trees and MLP-Mixer](https://arxiv.org/abs/2612.10174) `2612.10174` | Risako Oh et al. | 2026-12-07 | sections on method and results (by extracts) | corrected | test | arXiv non-exclusive distribution |
| [Scalable and Weakly Supervised Bank Transaction Classification](https://arxiv.org/abs/2305.18430) `2305.18430` | Liam Toran et al. | 2023-06 (v2) | sections on results and Appendix B (by extracts) | corrected | background | CC BY 4.0 |
| [Beyond the AI Hype: Evaluating LLMs vs. Digits AGL for Accounting Tasks](https://digits.com/downloads/beyond-the-hype-evaluating-llms-vs-digits-agl.pdf) `digits-agl` | Digits Financial, Inc. | 2026-10-05, vendor report | sections 1, 4, 5, 6 (by extracts) | corrected | background | none stated in the PDF |
| [Better with Less: Small Proprietary Models Surpass Large Language Models in Financial Transaction Understanding](https://arxiv.org/abs/2509.25803) `2509.25803` | Wanying Ding et al. | 2025-09 | sections on data, models, results, deployment (by extracts) | confirmed | background | CC BY-NC-ND 4.0 |
| [How Small Can You Go? LoRA Fine-Tuning 270M-8B Models for Merchant Information Extraction in Financial Transactions](https://arxiv.org/abs/2606.08051) `2606.08051` | Donghao Huang et al. | 2026-09 (v4) | sections III, IV, VII (by extracts) | confirmed | background | CC BY 4.0 |
| [Benchmarking Multimodal AutoML for Tabular Data with Text Fields](https://arxiv.org/abs/2111.02705) `2111.02705` | Xingjian Shi et al. | 2021-11 | sections on methods and results (by extracts) | confirmed | test | arXiv non-exclusive distribution |
| [Hierarchical Classification of Financial Transactions Through Context-Fusion of Transformer-based Embeddings and Taxonomy-aware Attention Layer](https://arxiv.org/abs/2312.07730) `2312.07730` | Antonio J. G. Busson et al. | 2023-12 | sections on data and experiments (by extracts) | confirmed | test | arXiv non-exclusive distribution |
| [Character-level Convolutional Networks for Text Classification](https://arxiv.org/abs/1509.01626) `1509.01626` | Xiang Zhang et al. | 2016-04 (v3) | sections on models and discussion (by extracts) | confirmed | background | arXiv non-exclusive distribution |
| [Bag of Tricks for Efficient Text Classification](https://arxiv.org/abs/1607.01759) `1607.01759` | Armand Joulin et al. | 2016-08 (v3) | sections 2 and 3 (by search) | corrected | background | arXiv non-exclusive distribution |

## Small classifiers

Notes: [04-small-classifiers.md](library/04-small-classifiers.md)

| Source | Authors | Date | Read | Checked | Verdict | Licence |
|---|---|---|---|---|---|---|
| [Comparing Specialised Small and General Large Language Models on Text Classification: 100 Labelled Samples to Achieve Break-Even Performance](https://arxiv.org/abs/2402.12819) `2402.12819` | Pecher, Branislav et al. | 2024-02 (v4 2026-01), EMNLP 2025 | sections abstract, 3, 4, Table 1 | confirmed | background | CC BY 4.0 |
| [Efficient Intent Detection with Dual Sentence Encoders](https://arxiv.org/abs/2003.04807) `2003.04807` | Casanueva, Iñigo et al. | 2020-03 | sections 3 to 5, Tables 1 to 4 | confirmed | test | arXiv non-exclusive distribution licence |
| [In-Context Learning for Text Classification with Many Labels](https://arxiv.org/abs/2309.10954) `2309.10954` | Milios, Aristides et al. | 2023-09 (v2 2023-12) | sections method, results, Tables 1 to 3 | corrected | test | CC BY 4.0 |
| [KNN-BERT: Fine-Tuning Pre-Trained Models with KNN Classifier](https://arxiv.org/abs/2110.02523) `2110.02523` | Li, Linyang et al. | 2021-10 | sections method, experiments, Tables 1 to 3 | corrected | background | arXiv non-exclusive distribution licence |
| [Efficient Few-Shot Learning Without Prompts](https://arxiv.org/abs/2209.11055) `2209.11055` | Tunstall, Lewis et al. | 2022-09 | sections 3 to 7, Tables 2 to 5 | confirmed | test | CC BY 4.0 |
| [On the Stability of Fine-tuning BERT: Misconceptions, Explanations, and Strong Baselines](https://arxiv.org/abs/2006.04884) `2006.04884` | Mosbach, Marius et al. | 2020-06 (v3 2021-03), ICLR 2021 | sections 1, 4, 5, 6, Table 1 | confirmed | adopt | arXiv non-exclusive distribution licence |
| [Revisiting Few-sample BERT Fine-tuning](https://arxiv.org/abs/2006.05987) `2006.05987` | Zhang, Tianyi et al. | 2020-06 (v3 2021-03), ICLR 2021 | sections 4 to 6, Tables 1 and 2 | confirmed | adopt | arXiv non-exclusive distribution licence |
| [Linear Classifier: An Often-Forgotten Baseline for Text Classification](https://arxiv.org/abs/2306.07111) `2306.07111` | Lin, Yu-Chen et al. | 2023-06, ACL 2023 | full | confirmed | background | arXiv non-exclusive distribution licence |
| [A thorough benchmark of automatic text classification: From traditional approaches to large language models](https://arxiv.org/abs/2504.01930) `2504.01930` | Cunha, Washington et al. | 2025-04 | sections 2 to 4, Tables 1 to 3 | confirmed | background | CC BY 4.0 |
| [Smarter, Better, Faster, Longer: A Modern Bidirectional Encoder for Fast, Memory Efficient, and Long Context Finetuning and Inference](https://arxiv.org/abs/2412.13663) `2412.13663` | Warner, Benjamin et al. | 2024-12 | sections abstract, evaluation, GLUE results and hyperparameter appendix (partly) | confirmed | test | paper CC BY 4.0 |
| [Seq vs Seq: An Open Suite of Paired Encoders and Decoders](https://arxiv.org/abs/2507.11412) `2507.11412` | Weller, Orion et al. | 2025-07 (v2 2026-03), ICLR 2026 | sections 1, 4, Table 3 | corrected | test | CC BY 4.0 |
| [Qwen3 Embedding: Advancing Text Embedding and Reranking Through Foundation Models](https://arxiv.org/abs/2506.05176) `2506.05176` | Zhang, Yanzhao et al. | 2025-06 | sections 1 to 4, Tables 2 and 3 | confirmed | background | paper arXiv non-exclusive distribution licence; model licence not checked |
| [AutoGluon-Tabular: Robust and Accurate AutoML for Structured Data](https://arxiv.org/abs/2003.06505) `2003.06505` | Erickson, Nick et al. | 2020-03 | sections 2 to 4, Table 5 | confirmed | test | paper arXiv non-exclusive distribution licence; repo licence not checked |
| [Simple and Scalable Predictive Uncertainty Estimation using Deep Ensembles](https://arxiv.org/abs/1612.01474) `1612.01474` | Lakshminarayanan, Balaji et al. | 2016-12 (v3 2017-11), NIPS 2017 | sections 1, 2 (method); results not checked | confirmed | test | arXiv non-exclusive distribution licence |
| [TabICLv2: A better, faster, scalable, and open tabular foundation model](https://arxiv.org/abs/2602.11139) `2602.11139` | Qu, Jingang et al. | 2026-02 (v2 2026-09), ICML 2026 | sections 3 (many-class), 6 results, 8 limitations | corrected | background | paper arXiv non-exclusive distribution licence; model licence not checked |
| [Towards Pretraining Text Encoders for TabPFN](https://arxiv.org/abs/2606.04876) `2606.04876` | Tajjar, Mustafa et al. | 2026-06 | sections 3 to 6, Tables 1 to 3 | corrected | does not transfer | CC BY 4.0 |

## Fine-tuning

Notes: [05-fine-tuning.md](library/05-fine-tuning.md)

| Source | Authors | Date | Read | Checked | Verdict | Licence |
|---|---|---|---|---|---|---|
| [Learning Rate Matters: Vanilla LoRA May Suffice for LLM Fine-tuning](https://arxiv.org/abs/2602.04998) `2602.04998` | Yu-Ang Lee et al. | 2026-02 | sections abstract, 3, parts of appendix (by text search) | confirmed | adopt | arXiv non-exclusive distribution licence |
| [Beware of the Batch Size: Hyperparameter Bias in Evaluating LoRA](https://arxiv.org/abs/2602.09492) `2602.09492` | Sangyoon Lee et al. | 2026-02 | sections 1-5, appendix C | confirmed | test | arXiv non-exclusive distribution licence |
| [LoRA Without Regret](https://thinkingmachines.ai/blog/lora/) `thinkingmachines-lora` | John Schulman et al. | 2025-09-29, Thinking Machines Lab blog | sections on rank, batch size, layers, learning rate (by text search) | confirmed | adopt | none stated on the page |
| [LoRA: Low-Rank Adaptation of Large Language Models](https://arxiv.org/abs/2106.09685) `2106.09685` | Edward J. Hu et al. | 2021-06 | sections on method and rank (by text search) | confirmed | background | arXiv non-exclusive distribution licence |
| [QLoRA: Efficient Finetuning of Quantized LLMs](https://arxiv.org/abs/2305.14314) `2305.14314` | Tim Dettmers et al. | 2023-05 | sections 3, 4, appendix B (by text search) | confirmed | adopt | CC BY 4.0 |
| [LoRA Learns Less and Forgets Less](https://arxiv.org/abs/2405.09673) `2405.09673` | Dan Biderman et al. | 2024-05 | sections intro, 3, 4.1 (by text search) | confirmed | background | CC BY 4.0 |
| [Punching Above Their Weight: Classification-Head Fine-Tuning of Tiny Language Models (TLMs) for Verifiable Multiple-Choice Tasks](https://arxiv.org/abs/2607.03801) `2607.03801` | Bhavesh Sood et al. | 2026-07 | sections 4, 5, results tables | confirmed | test | CC BY 4.0 |
| [Fine-Tuning Causal LLMs for Text Classification: Embedding-Based vs. Instruction-Based Approaches](https://arxiv.org/abs/2512.12677) `2512.12677` | Amirhossein Yousefiramandi et al. | 2025-12 | sections 1, 3, 4.2, Table 1, limitations, settings table | confirmed | test | CC BY 4.0 |
| [Surface Form Competition: Why the Highest Probability Answer Isn't Always Right](https://arxiv.org/abs/2104.08315) `2104.08315` | Ari Holtzman et al. | 2021-04 | sections abstract, 1, 2, method (by text search) | confirmed | test | CC BY 4.0 |
| [Calibrate Before Use: Improving Few-Shot Performance of Language Models](https://arxiv.org/abs/2102.09690) `2102.09690` | Tony Z. Zhao et al. | 2021-02 | sections 1, 4, 5.1 (by text search) | confirmed | background | arXiv non-exclusive distribution licence |
| [When Calibration Depends on the Scoring Rule: Quantized Biomedical LLM Classification](https://arxiv.org/abs/2608.03854) `2608.03854` | Anton Rasmussen et al. | 2026-08 | sections abstract, method, results, temperature scaling | confirmed | test | CC BY 4.0 |
| [When Quantization Affects Confidence of Large Language Models?](https://arxiv.org/abs/2405.00632) `2405.00632` | Irina Proskurina et al. | 2024-05, Findings of NAACL 2024 | sections abstract, 3, 4, limitations (by text search) | confirmed | background | CC BY 4.0 |
| [Distilling the Knowledge in a Neural Network](https://arxiv.org/abs/1503.02531) `1503.02531` | Geoffrey Hinton et al. | 2015-03 | sections 2, 3, 6 (by text search) | confirmed | background | arXiv non-exclusive distribution licence |
| [Distilling Step-by-Step! Outperforming Larger Language Models with Less Training Data and Smaller Model Sizes](https://arxiv.org/abs/2305.02301) `2305.02301` | Cheng-Yu Hsieh et al. | 2023-05 | sections 3, 4 (by text search) | confirmed | does not transfer | arXiv non-exclusive distribution licence |
| [On-Policy Distillation of Language Models: Learning from Self-Generated Mistakes](https://arxiv.org/abs/2306.13649) `2306.13649` | Rishabh Agarwal et al. | 2023-06 | sections 1, 3, 4 (by text search) | confirmed | does not transfer | CC BY 4.0 |
| [Model soups: averaging weights of multiple fine-tuned models improves accuracy without increasing inference time](https://arxiv.org/abs/2203.05482) `2203.05482` | Mitchell Wortsman et al. | 2022-03 | sections 1, 2, 3.3.3, 4 | confirmed | test | arXiv non-exclusive distribution licence |

## Data and labels

Notes: [06-data-and-labels.md](library/06-data-and-labels.md)

| Source | Authors | Date | Read | Checked | Verdict | Licence |
|---|---|---|---|---|---|---|
| [Confident Learning: Estimating Uncertainty in Dataset Labels](https://arxiv.org/abs/1911.00068) `1911.00068` | Curtis G. Northcutt et al. | 2019-10 | sections 3, 5 | corrected | adopt | arXiv non-exclusive distribution licence |
| [Pervasive Label Errors in Test Sets Destabilize Machine Learning Benchmarks](https://arxiv.org/abs/2103.14749) `2103.14749` | Curtis G. Northcutt et al. | 2021-03, NeurIPS datasets track (venue not checked) | sections 3 to 6 | confirmed | adopt | arXiv non-exclusive distribution licence |
| [Is BERT Robust to Label Noise? A Study on Learning with Noisy Labels in Text Classification](https://arxiv.org/abs/2204.09371) `2204.09371` | Dawei Zhu et al. | 2022-04 | sections 4, appendix tables | confirmed | background | arXiv non-exclusive distribution licence |
| [On the Fragility of Active Learners for Text Classification](https://arxiv.org/abs/2403.15744) `2403.15744` | Abhishek Ghose et al. | 2024-03, revised 2024-10 | sections 4, 5, 6 | corrected | test | CC BY 4.0 |
| [On the Limitations of Simulating Active Learning](https://arxiv.org/abs/2305.13342) `2305.13342` | Katerina Margatina et al. | 2023-05 | sections 3, 4, 5 (position paper) | corrected | background | CC BY 4.0 |
| [Don't Stop Pretraining: Adapt Language Models to Domains and Tasks](https://arxiv.org/abs/2004.10964) `2004.10964` | Suchin Gururangan et al. | 2020-04, ACL 2020 | sections 4, 5 | confirmed | test | arXiv non-exclusive distribution licence |
| [TSDAE: Using Transformer-based Sequential Denoising Auto-Encoder for Unsupervised Sentence Embedding Learning](https://arxiv.org/abs/2104.06979) `2104.06979` | Kexin Wang et al. | 2021-04, Findings of EMNLP 2021 (venue not checked) | sections 6, 7, appendix on labelled-data crossover | confirmed | test | CC BY-SA 4.0 |
| [Self-training Improves Pre-training for Few-shot Learning in Task-oriented Dialog Systems](https://arxiv.org/abs/2108.12589) `2108.12589` | Fei Mi et al. | 2021-08 | sections 4, 5 | confirmed | test | arXiv non-exclusive distribution licence |
| [Unsupervised Data Augmentation for Consistency Training](https://arxiv.org/abs/1904.12848) `1904.12848` | Qizhe Xie et al. | 2019-04, NeurIPS 2020 | sections 2, 4 (tables) | corrected | background | arXiv non-exclusive distribution licence |
| [Snorkel: Rapid Training Data Creation with Weak Supervision](https://arxiv.org/abs/1711.10160) `1711.10160` | Alexander Ratner et al. | 2017-11, PVLDB | sections 4.1, 4.2 | confirmed | background | arXiv non-exclusive distribution licence |
| [Synthetic Data Generation with Large Language Models for Text Classification: Potential and Limitations](https://arxiv.org/abs/2310.07849) `2310.07849`, also [Existing design](library/09-existing-design.md) | Zhuoyan Li et al. | 2023-10, EMNLP 2023 (venue not checked) | sections 3, 4, appendix B | corrected | test | arXiv non-exclusive distribution licence |
| [The Curse of Recursion: Training on Generated Data Makes Models Forget](https://arxiv.org/abs/2305.17493) `2305.17493` | Ilia Shumailov et al. | 2023-05 | abstract only | confirmed | background | CC BY-NC-SA 4.0 |
| [Is Model Collapse Inevitable? Breaking the Curse of Recursion by Accumulating Real and Synthetic Data](https://arxiv.org/abs/2404.01413) `2404.01413` | Matthias Gerstgrasser et al. | 2024-04 | abstract only | confirmed | background | arXiv non-exclusive distribution licence |
| [EDA: Easy Data Augmentation Techniques for Boosting Performance on Text Classification Tasks](https://arxiv.org/abs/1901.11196) `1901.11196` | Jason Wei et al. | 2019-01, EMNLP 2019 | sections 3, 4 | confirmed | does not transfer | arXiv non-exclusive distribution licence |
| [Datasheets for Datasets](https://arxiv.org/abs/1803.09010) `1803.09010` | Timnit Gebru et al. | 2018-03, revised 2021-12 | sections 1 (introduction and objectives only) | confirmed | adopt | arXiv non-exclusive distribution licence |

## Large-lab pipelines

Notes: [07-frontier-pipelines.md](library/07-frontier-pipelines.md)

| Source | Authors | Date | Read | Checked | Verdict | Licence |
|---|---|---|---|---|---|---|
| [Olmo 3](https://arxiv.org/abs/2512.13961) `2512.13961` | Team Olmo (Ai2) | 2025-12 | sections 3.5, 4.2, 4.3 and appendix parts (searched, not full) | corrected | adopt | CC BY 4.0 |
| [Tulu 3: Pushing Frontiers in Open Language Model Post-Training](https://arxiv.org/abs/2411.15124) `2411.15124` | Lambert et al. | 2024-11 | sections on decontamination, seeds, PPO against DPO, unseen suite | corrected | adopt | CC BY 4.0 |
| [SmolLM2: When Smol Goes Big -- Data-Centric Training of a Small Language Model](https://arxiv.org/abs/2502.02737) `2502.02737` | Ben Allal et al. | 2025-02 | sections 3 to 5 (searched) | corrected | background | CC BY 4.0 |
| [The Smol Training Playbook](https://huggingface.co/spaces/HuggingFaceTB/smol-training-playbook) `smol-playbook` | Hugging Face TB team | not checked (SmolLM3 era) | sections on ablations and post-training evaluation (searched) | corrected | adopt | CC BY 4.0 (LICENSE file of the Space) |
| [GTA: Supervised-Guided Reinforcement Learning for Text Classification with Large Language Models](https://arxiv.org/abs/2509.12108) `2509.12108` | Min Zeng et al. | 2025-09 | sections 4 to 6, Tables 1 to 3 | corrected | background | arXiv non-exclusive |
| [Does Reinforcement Learning Really Incentivize Reasoning Capacity in LLMs Beyond the Base Model?](https://arxiv.org/abs/2504.13837) `2504.13837` | Yue et al. | 2025-04 | sections 1, 2, discussion (searched) | corrected | background | CC BY 4.0 |
| [Qwen3 Technical Report](https://arxiv.org/abs/2505.09388) `2505.09388` | Qwen Team | 2025-05 | sections 2, 3, 4 (searched) | corrected | background | arXiv non-exclusive |
| [DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning](https://arxiv.org/abs/2501.12948) `2501.12948` | DeepSeek-AI | 2025-01 | appendix F and G (searched) | corrected | background | arXiv non-exclusive |
| [Training Compute-Optimal Large Language Models (Chinchilla)](https://arxiv.org/abs/2203.15556) `2203.15556` | Hoffmann et al. | 2022-03 | introduction and section 3 (searched) | confirmed | does not transfer | arXiv non-exclusive |
| [DataComp-LM: In search of the next generation of training sets for language models](https://arxiv.org/abs/2406.11794) `2406.11794` | Li et al. | 2024-06 | sections 3, 4, appendix tables (searched) | corrected | adopt | CC BY 4.0 |
| [The FineWeb Datasets: Decanting the Web for the Finest Text Data at Scale](https://arxiv.org/abs/2406.17557) `2406.17557` | Penedo et al. | 2024-06 | section 3 and appendix D (searched) | corrected | test | CC BY 4.0 |
| [Direct Preference Optimization: Your Language Model is Secretly a Reward Model](https://arxiv.org/abs/2305.18290) `2305.18290` | Rafailov et al. | 2023-05 | section 6 (searched) | corrected | does not transfer | CC BY 4.0 |
| [Training language models to follow instructions with human feedback (InstructGPT)](https://arxiv.org/abs/2203.02155) `2203.02155` | Ouyang et al. | 2022-03 | sections 3 to 5 (searched) | corrected | background | arXiv non-exclusive |
| [DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models](https://arxiv.org/abs/2402.03300) `2402.03300` | Shao et al. | 2024-02 | abstract, introduction, GRPO method (searched) | corrected | does not transfer | arXiv non-exclusive |
| [Scaling Laws for Reward Model Overoptimization](https://arxiv.org/abs/2210.10760) `2210.10760` | Gao et al. | 2022-10 | sections 3, 4 (searched) | confirmed | background | arXiv non-exclusive |
| [Gemma 3 Technical Report](https://arxiv.org/abs/2503.19786) `2503.19786` | Gemma Team | 2025-03 | sections 2, 3, 6 (searched) | confirmed | background | CC BY 4.0 |
| [Benchmark Data Contamination of Large Language Models: A Survey](https://arxiv.org/abs/2406.04244) `2406.04244` | Xu et al. | 2024-06 | introduction and section 2 (searched) | corrected | background | arXiv non-exclusive |
| [Marin documentation and site](https://marin.readthedocs.io/en/latest/explanations/eval-policy/) `marin` | marin-community | not checked | eval policy page, seed-repeats page, home page | corrected | adopt | Apache-2.0 (marin-community/marin repository) |
| [nanochat README](https://github.com/karpathy/nanochat) `nanochat` | A. Karpathy | not checked | README (searched) | corrected | background | MIT |

## Retraining and loops

Notes: [08-pipelines-and-loops.md](library/08-pipelines-and-loops.md)

| Source | Authors | Date | Read | Checked | Verdict | Licence |
|---|---|---|---|---|---|---|
| [What Fits (Into Few Tokens) Doesn't Overfit: Compression and Generalization in ML Research Agents](https://arxiv.org/abs/2606.11045) `2606.11045` | Martin Andres Bertran et al. | 2026-06-09 | sections 1, 2, 4, parts of appendices | corrected | adopt | CC BY 4.0 |
| [RewardHackingAgents: Benchmarking Evaluation Integrity for LLM ML-Engineering Agents](https://arxiv.org/abs/2603.11337) `2603.11337` | Yonas Atinafu et al. | 2026-03-11 | sections I to VII | confirmed | adopt | arXiv non-exclusive licence |
| [EvilGenie: A Reward Hacking Benchmark](https://arxiv.org/abs/2511.21654) `2511.21654` | Jonathan Gabor et al. | 2025-11-26 | sections 2, 3, parts of 4 | corrected | background | arXiv non-exclusive licence |
| [The AI Scientist: Towards Fully Automated Open-Ended Scientific Discovery](https://arxiv.org/abs/2408.06292) `2408.06292` | Chris Lu et al. | 2024-08 | sections on limitations and failure modes (searched text) | confirmed | background | CC BY 4.0 |
| [MLE-bench: Evaluating Machine Learning Agents on Machine Learning Engineering](https://arxiv.org/abs/2410.07095) `2410.07095` | Jun Shern Chan et al. | 2024-10 | sections 2 to 4 (searched text) | confirmed | background | CC BY 4.0 |
| [When to Retrain: An Empirical Study of Retraining Policies for Streaming ML Under Concept Drift, Budget, and Latency Constraints](https://arxiv.org/abs/2608.19488) `2608.19488` | Sawan Dasari | 2026-08-19 | abstract and introduction, system model, related work | corrected | test | arXiv non-exclusive licence |
| [Cost-Effective Retraining of Machine Learning Models](https://arxiv.org/abs/2310.04216) `2310.04216` | Ananth Mahadevan et al. | 2023-10 | sections 1, 2, 5 and 7 (searched text) | corrected | does not transfer | arXiv non-exclusive licence |
| [Learning under Concept Drift: A Review](https://arxiv.org/abs/2004.05785) `2004.05785` | Jie Lu et al. | 2020-04 | sections on drift types, detection, retraining (searched text) | corrected | background | arXiv non-exclusive licence |
| [Can BERT Refrain from Forgetting on Sequential Tasks? A Probing Study](https://arxiv.org/abs/2303.01081) `2303.01081` | Mingxu Tao et al. | 2023-03-02 | sections 1 to 3 (searched text) | corrected | does not transfer | arXiv non-exclusive licence |
| [The ML Test Score: A Rubric for ML Production Readiness and Technical Debt Reduction](https://research.google.com/pubs/archive/aad9f93b86b7addfea4c419b9100c6cdd26cacea.pdf) `ml-test-score` | Eric Breck et al. | 2017, IEEE Big Data | test sections, scoring, interview results (searched text) | confirmed | adopt | not checked |
| [Hidden Technical Debt in Machine Learning Systems](https://proceedings.neurips.cc/paper_files/paper/2015/file/86df7dcfd896fcaf2674f757a2463eba-Paper.pdf) `tech-debt` | D. Sculley et al. | 2015, NeurIPS | sections on entanglement, feedback loops, configuration (searched text) | confirmed | adopt | not checked |
| [Model Cards for Model Reporting](https://arxiv.org/abs/1810.03993) `1810.03993` | Margaret Mitchell et al. | 2018-10 | section 4 | confirmed | adopt | arXiv non-exclusive licence |
| [Random Search for Hyper-Parameter Optimization](https://jmlr.org/papers/volume13/bergstra12a/bergstra12a.pdf) `rs-bergstra` | James Bergstra et al. | 2012-02, JMLR 13 | abstract, sections 2 to 5 (searched text) | confirmed | adopt | not checked |
| [Hyperband: A Novel Bandit-Based Approach to Hyperparameter Optimization](https://arxiv.org/abs/1603.06560) `1603.06560` | Lisha Li et al. | 2016-03, JMLR version | section 4 (searched text) | confirmed | background | arXiv non-exclusive licence |
| [BOHB: Robust and Efficient Hyperparameter Optimization at Scale](https://arxiv.org/abs/1807.01774) `1807.01774` | Stefan Falkner et al. | 2018-07, ICML 2018 | sections 1, 3 to 5 (searched text) | corrected | does not transfer | arXiv non-exclusive licence |
| [Show Your Work: Improved Reporting of Experimental Results](https://arxiv.org/abs/1909.03004) `1909.03004` | Jesse Dodge et al. | 2019-09 | sections 1, 3, 4 (searched text) | confirmed | adopt | arXiv non-exclusive licence |
| [Nondeterminism and Instability in Neural Network Optimization](https://arxiv.org/abs/2103.04514) `2103.04514` | Cecilia Summers et al. | 2021-03, ICML 2021 | sections 1, 3 | corrected | adopt | arXiv non-exclusive licence |

## Existing design

Notes: [09-existing-design.md](library/09-existing-design.md)

| Source | Authors | Date | Read | Checked | Verdict | Licence |
|---|---|---|---|---|---|---|
| [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685) `2306.05685` | Lianmin Zheng et al. | 2023-06, v4 2023-12 | sections 3.3, 3.4, Table 2 text | corrected | background | arXiv non-exclusive distribution |
| [LLM Evaluators Recognize and Favor Their Own Generations](https://arxiv.org/abs/2404.13076) `2404.13076` | Arjun Panickssery et al. | 2024-04 | sections 2.4 to 3, ordering results | confirmed | background | CC BY 4.0 |
| [Justice or Prejudice? Quantifying Biases in LLM-as-a-Judge](https://arxiv.org/abs/2410.02736) `2410.02736` | Jiayi Ye et al. | 2024-10 | sections 2, 4.1, 4.2 (text) | confirmed | background | arXiv non-exclusive distribution |
| [No Free Labels: Limitations of LLM-as-a-Judge Without Human Grounding](https://arxiv.org/abs/2503.05061) `2503.05061` | Michael Krumdick et al. | 2025-03, v4 on arXiv | sections 3, 4, 6 (text) | confirmed | background | CC BY-NC-SA 4.0 |
| [The advantages of multiple classes for reducing overfitting from test set reuse](https://arxiv.org/abs/1905.10360) `1905.10360` | Vitaly Feldman et al. | 2019-05 | abstract, introduction | confirmed | test | arXiv non-exclusive distribution |
| [Are We Really Making Much Progress? A Worrying Analysis of Recent Neural Recommendation Approaches](https://arxiv.org/abs/1907.06902) `1907.06902` | Maurizio Ferrari Dacrema et al. | 2019-07, RecSys 2019 | abstract and opening pages | corrected | background | arXiv non-exclusive distribution |
| [Selective Classification Can Magnify Disparities Across Groups](https://arxiv.org/abs/2010.14134) `2010.14134` | Erik Jones et al. | 2020-10, v3 2021-04 | abstract, introduction | confirmed | test | arXiv non-exclusive distribution |
| [Fine-Tuned 'Small' LLMs (Still) Significantly Outperform Zero-Shot Generative AI Models in Text Classification](https://arxiv.org/abs/2406.08660) `2406.08660` | Martin Juan José Bucher et al. | 2024-06, v2 2024-08 | introduction, section 5 (ablation text) | corrected | test | CC BY 4.0 |
| [Extracting Training Data from Large Language Models](https://arxiv.org/abs/2012.07805) `2012.07805` | Nicholas Carlini et al. | 2020-12, v2 2021-06 | sections 4, 6, Table 1 | corrected | background | arXiv non-exclusive distribution |
| [Scalable Extraction of Training Data from (Production) Language Models](https://arxiv.org/abs/2311.17035) `2311.17035` | Milad Nasr et al. | 2023-11 | introduction, section 5 parts | confirmed | background | arXiv non-exclusive distribution |
| [Practical Membership Inference Attacks against Fine-tuned Large Language Models via Self-prompt Calibration](https://arxiv.org/abs/2311.06062) `2311.06062` | Wenjie Fu et al. | 2023-11, v4 2024-11 | introduction, section 5 setup, Table 1 | corrected | test | arXiv non-exclusive distribution |
| [Do Membership Inference Attacks Work on Large Language Models?](https://arxiv.org/abs/2402.07841) `2402.07841` | Michael Duan et al. | 2024-02, v2 2024-09 | introduction, section 3.1, Table 1 | confirmed | background | CC BY 4.0 |
| [Faith and Fate: Limits of Transformers on Compositionality](https://arxiv.org/abs/2305.18654) `2305.18654` | Nouha Dziri et al. | 2023-05, v3 2023-10 | introduction, section 3.1 | confirmed | adopt | arXiv non-exclusive distribution |
| [PAL: Program-aided Language Models](https://arxiv.org/abs/2211.10435) `2211.10435` | Luyu Gao et al. | 2022-11, v2 2023-01 | introduction, Table 1 | confirmed | adopt | CC Zero |
| [Not what you've signed up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection](https://arxiv.org/abs/2302.12173) `2302.12173` | Kai Greshake et al. | 2023-02, v2 2023-05 | introduction, section 4.1 | confirmed | adopt | arXiv non-exclusive distribution |
| [The Instruction Hierarchy: Training LLMs to Prioritize Privileged Instructions](https://arxiv.org/abs/2404.13208) `2404.13208` | Eric Wallace et al. | 2024-04 | sections 3, 4, 6 | confirmed | background | arXiv non-exclusive distribution |
| [Defending Against Indirect Prompt Injection Attacks With Spotlighting](https://arxiv.org/abs/2403.14720) `2403.14720` | Keegan Hines et al. | 2024-03 | sections III, V, VI | confirmed | test | CC BY 4.0 |
| [Sycophancy to Subterfuge: Investigating Reward-Tampering in Large Language Models](https://arxiv.org/abs/2406.10162) `2406.10162` | Carson Denison et al. | 2024-06 | introduction, section 4 results | confirmed | background | arXiv non-exclusive distribution |
| [Monitoring Reasoning Models for Misbehavior and the Risks of Promoting Obfuscation](https://arxiv.org/abs/2503.11926) `2503.11926` | Bowen Baker et al. | 2025-03 | section 2 | confirmed | background | arXiv non-exclusive distribution |

## Seen in the first pass but not reviewed in full

These 5 papers were found in the first pass. No claim in our recommendations rests on them.

| Paper | First date | Latest | Paper licence | Status |
|---|---|---|---|---|
| [Selecting Informative Conformal Prediction Sets with an Optimized FCR-Controlled Approach](https://arxiv.org/abs/2605.22004) (2605.22004) | 2026-05-21 | 2026-10-05 | arXiv | Scout only |
| [Language Models for Text Classification: Is In-Context Learning Enough?](https://arxiv.org/abs/2403.17661) (2403.17661) | 2024-03-26 | 2024-04-14 | CC BY 4.0 | Scout only |
| [mmBERT: A Modern Multilingual Encoder with Annealed Language Learning](https://arxiv.org/abs/2509.06888) (2509.06888) | 2025-09-08 | 2025-09-08 | CC BY 4.0 | Scout only |
| [TabPFN-2.5: Advancing the State of the Art in Tabular Foundation Models](https://arxiv.org/abs/2511.08667) (2511.08667) | 2025-11-11 | 2026-02-05 | arXiv | Scout only |
| [DoRA: Weight-Decomposed Low-Rank Adaptation](https://arxiv.org/abs/2402.09353) (2402.09353) | 2024-02-14 | 2024-07-09 | CC BY-NC-SA 4.0 | Scout only |
