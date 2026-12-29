# Fine-tuning, distillation and merging on one GPU

## What this stream concludes

1. **Learning rate is the first setting to sweep. One fixed value is not evidence.** With tuned learning rates, LoRA variants converge to within 1-2% on reasoning, code and instruction tasks. Confidence: high for the principle, low for the exact best value at 1,700 short rows. [2602.04998, thinkingmachines-lora, 2602.09492] Implication: sweep 5e-5 to 4e-4 around today's 2e-4. Sweep batch size with it, because the two interact.

2. **Rank 8 with all linear layers is a reasonable default. Warm-up is unlikely to matter.** Small ranks suffice on simple supervised tasks (the rank study used large training sets). High ranks were needed for code and maths with far more data. Confidence: medium for rank, medium for warm-up, low for decay. [2106.09685, 2305.14314, 2405.09673, 2602.09492] Implication: keep all layers, test rank 16 once, skip a warm-up study, test one decay schedule.

3. **Seed noise can be as large as the gains we hope to see.** Seed alone changed results substantially on small datasets, and some runs failed to converge. Confidence: medium (BERT and patent data, not Qwen LoRA). [2002.06305, 2512.12677] Implication: run 3 seeds for the chosen setting. Add a dev set evaluation every epoch and keep the best epoch.

4. **A classification head is worth one side-by-side test, not a switch on faith.** A head beat answer-letter generation by about 0.7 to 3 points on three commonsense benchmarks at 0.6B and 1.7B, with no significant gain at 4B and 8B. A second study found "matches or exceeds" but no statistical significance. Confidence: medium-low. [2607.03801, 2512.12677] Implication: on the same split, compare label scoring (sum and per-token mean) with a 23-way head.

5. **Label-likelihood confidence depends on the scoring rule, the label wording and the weight precision.** Confidence: medium that the effect exists, low on its size after fine-tuning. [2104.08315, 2102.09690, 2608.03854, 2405.00632] Implication: log label token lengths. Try per-token mean and per-class bias correction fitted on dev. Refit the abstain threshold for every model, precision and scorer.

6. **Distillation, rationales and model soups have no direct evidence at our size.** Soups added 0.0 to 0.8 points on text classification. Distillation results rely on large transfer sets. Confidence: medium for soups being small, low for distillation. [2203.05482, 1503.02531, 2305.02301, 2306.13649] Implication: do the sweep and head test first. Treat a larger local teacher as a later experiment that needs unlabelled rows.

### Proposed sweep (our design, not taken from any one paper; 12 runs)

Use one model size (2B suggested), rank 8, alpha 16, all linear layers. Split train+tune into fit and dev, grouped or dated so repeat payees do not flatter dev. Never touch the sealed test rows.

| Runs | Setting | Range backing |
|---|---|---|
| 1-8 | learning rate {5e-5, 1e-4, 2e-4, 4e-4} x batch {8, 32}; constant rate; 8 epochs maximum; score dev every epoch and keep the best | Grids from 2e-6 to 2e-2 (2602.04998, Table 4) and 1e-5 to 3e-3 (2602.09492). 2e-4 at batch 16 is QLoRA's setting (2305.14314, Table 9). Best rate rises with batch (2602.04998, Section 3.3.1) |
| 9-10 | best setting, two more seeds | 2002.06305 |
| 11 | best setting with linear or cosine decay | 2602.09492, Appendix C |
| 12 | best setting with rank 16 | 2106.09685, 2405.09673 |

The 8-epoch ceiling is our guess so that the best epoch can fall past 3. Read results with care: at 90% accuracy and 300 dev rows, one binomial standard error is about 1.7 points (our arithmetic).

## Conflicts between sources

- **Batch size.** thinkingmachines-lora finds smaller batches better for LoRA. 2602.09492 finds an interior optimum that depends on dataset size. 2602.04998 finds batch matters much less than learning rate. Likely cause: dataset size (10k to 100k rows) and fixed epochs, which give large batches fewer steps. Settle with runs 1-8.
- **Rank.** 2305.14314 finds rank unrelated to performance on all layers. 2405.09673 finds high ranks needed. Likely cause: task difficulty and data volume. Settle with run 12.
- **Head against label scoring.** 2607.03801 favours a head at small sizes, but not consistently on its science benchmarks. 2512.12677 finds no significant difference. Neither scores 23 fixed class names the way our tool does. Settle with a paired comparison on dev, 3 seeds each, reporting accuracy and coverage at 96.7% precision.
- **Quantisation.** 2305.14314 finds NF4 matches 16-bit accuracy. 2405.00632 finds 4-bit lowers confidence (GPTQ, no fine-tuning). 2608.03854 finds mixed calibration effects. Likely cause: accuracy and confidence are different measures, and the quantisers differ. Settle by scoring the 2B model in 16-bit and nf4 on dev.
- **Base or instruct checkpoint.** No source read here isolates this for fine-tuned classification. It is open. Settle with one paired run per checkpoint type at the best setting, outside the 12.

## Sources

### [2602.04998] Learning Rate Matters: Vanilla LoRA May Suffice for LLM Fine-tuning
- Authors: Yu-Ang Lee et al.
- Date: 2026-02
- Link: https://arxiv.org/abs/2602.04998
- Licence: arXiv non-exclusive distribution licence
- Read: sections abstract, 3, parts of appendix (by text search)
- Setting: maths, commonsense, code, instruction tasks; 15k to about 104k rows; Qwen3-0.6B, Gemma-3-1B, Llama-2 7B and 13B
- Finding: Peak gaps between LoRA and variants were 0.43% to 1.81% after tuning (Section 3.3.1). Tuning the learning rate mattered far more than tuning batch size (Table 1, Section 3.3.1).
- Quote: "once learning rates are properly tuned, all methods achieve similar peak performance (within 1–2%)" (Abstract)
- Limits: No classification with a small label set, and at least about 9 times our rows.
- Use here: Sweep learning rate before trying any LoRA variant.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2602.09492] Beware of the Batch Size: Hyperparameter Bias in Evaluating LoRA
- Authors: Sangyoon Lee et al.
- Date: 2026-02
- Link: https://arxiv.org/abs/2602.09492
- Licence: arXiv non-exclusive distribution licence
- Read: sections 1-5, appendix C
- Setting: maths (MetaMathQA 25k to 200k), Llama-2 7B and 13B, one epoch, ranks 32 to 256
- Finding: Batch choice alone moved accuracy by over 10% (Figure 1). The best batch depends on data scale, not much on rank (Section 4). Removing warm-up changed little, but the schedule mattered by about 5% (Appendix C, Figure 4).
- Quote: "the inclusion of a warm-up stage yields marginal performance differences" (Appendix C)
- Limits: Maths generation, not classification. The Appendix C wording on which way the schedule helps is unclear.
- Use here: Skip warm-up tuning, test one decay run.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [thinkingmachines-lora] LoRA Without Regret
- Authors: John Schulman et al.
- Date: 2025-09-29, Thinking Machines Lab blog
- Link: https://thinkingmachines.ai/blog/lora/
- Licence: none stated on the page
- Read: sections on rank, batch size, layers, learning rate (by text search)
- Setting: Tulu3 and OpenThoughts3 supervised runs, maths reinforcement learning; Llama and Qwen
- Finding: Best LoRA learning rate was about 10 times the full fine-tuning one, and changed by less than 2 times between rank 4 and 512 (section "Optimal learning rate and rank"). Very short runs (about under 100 steps, anecdotal) favour higher rates.
- Quote: "Even in small data settings, LoRA performs better when applied to all weight matrices" (key findings)
- Limits: Blog, not peer reviewed. "Small data" is 10,000 examples or so.
- Use here: Keep all linear layers, and do not retune learning rate when changing rank.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2106.09685] LoRA: Low-Rank Adaptation of Large Language Models
- Authors: Edward J. Hu et al.
- Date: 2021-06
- Link: https://arxiv.org/abs/2106.09685
- Licence: arXiv non-exclusive distribution licence
- Read: sections on method and rank (by text search)
- Setting: GLUE, E2E NLG, WikiSQL; RoBERTa, DeBERTa, GPT-2, GPT-3
- Finding: On GPT-3, ranks as small as 1 to 4 were competitive on WikiSQL and MultiNLI (Table 6, Section 7.2). Seed noise was about 0.5% on WikiSQL and 0.1% on MultiNLI (Table 5).
- Quote: "To our surprise, a rank as small as one suffices for adapting both Wq and Wv on these datasets" (Table 6 caption)
- Limits: Very large base model and large training sets.
- Use here: Rank 8 is not an obvious bottleneck.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2305.14314] QLoRA: Efficient Finetuning of Quantized LLMs
- Authors: Tim Dettmers et al.
- Date: 2023-05
- Link: https://arxiv.org/abs/2305.14314
- Licence: CC BY 4.0
- Read: sections 3, 4, appendix B (by text search)
- Setting: GLUE (RoBERTa), Super-NaturalInstructions (T5), instruction tuning (LLaMA 7B to 65B)
- Finding: NF4 QLoRA matched 16-bit LoRA on these benchmarks (Table 3). Rank did not affect performance when all layers were adapted (Section 4, appendix). Their settings include learning rate 2e-4 at batch 16 for 7B (Table 9).
- Quote: "4-bit QLoRA with NF4 data type matches 16-bit full finetuning and 16-bit LoRA finetuning performance" (Section 4)
- Limits: Reports accuracy and RougeL, not confidence.
- Use here: nf4 for 4B is defensible for accuracy, not yet for the abstain threshold.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2405.09673] LoRA Learns Less and Forgets Less
- Authors: Dan Biderman et al.
- Date: 2024-05
- Link: https://arxiv.org/abs/2405.09673
- Licence: CC BY 4.0
- Read: sections intro, 3, 4.1 (by text search)
- Setting: code and maths, continued pretraining and instruction tuning, Llama-2, ranks 16, 64, 256, alpha 2r
- Finding: On code instruction tuning, rank 16 and 64 reached HumanEval 0.358 and 0.417, rank 256 0.498, full fine-tuning 0.497 (Section 4.1). LoRA is very sensitive to learning rate, target modules, rank and scaling (introduction).
- Quote: "LoRA is very sensitive to hyperparameters, including learning rates, choice of target modules, ranks, and scaling factors" (Introduction)
- Limits: Generation tasks needing much new knowledge. A 23-way label task needs far less.
- Use here: Check rank 16 once instead of assuming rank is irrelevant.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2002.06305] Fine-Tuning Pretrained Language Models: Weight Initializations, Data Orders, and Early Stopping
- Authors: Jesse Dodge et al.
- Date: 2020-02
- Link: https://arxiv.org/abs/2002.06305
- Licence: arXiv non-exclusive distribution licence
- Read: sections 1, 3, 5 (by text search)
- Setting: BERT full fine-tuning on four GLUE tasks (MRPC, RTE, CoLA, SST), hundreds of seeds
- Finding: Head initialisation and data order each contributed comparably to variance (abstract, Section 3). Early performance rank-correlated with final performance, partly within the first epoch on the three smaller sets (Section 5, Figure 5).
- Quote: "On small datasets, we observe that many fine-tuning trials diverge part of the way through" (Abstract)
- Limits: Not LoRA, not an LLM decoder.
- Use here: Report several seeds and evaluate often.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2607.03801] Punching Above Their Weight: Classification-Head Fine-Tuning of Tiny Language Models (TLMs) for Verifiable Multiple-Choice Tasks
- Authors: Bhavesh Sood et al.
- Date: 2026-07
- Link: https://arxiv.org/abs/2607.03801
- Licence: CC BY 4.0
- Read: sections 4, 5, results tables
- Setting: multiple choice (2 to 4 options), five benchmarks, Qwen3 0.6B to 8B, LoRA, 2 epochs, learning rate 2e-4
- Finding: Head over label-letter generation on HellaSwag: +2.45 at 0.6B, +1.48 at 1.7B, +0.34 at 4B (p=.105), +0.11 at 8B (results table). A letter-trained adapter scored by candidate log-probability fell to 47.93 against 78.50 at 0.6B.
- Quote: "Classification-head fine-tuning reliably outperforms label generation (+2–3%) at the 0.6B and 1.7B scales." (Abstract)
- Limits: The head scores each candidate; it is not a fixed 23-class layer. Science benchmarks showed no consistent gain (Table 13).
- Use here: Train and score in the same way, and test a head on 0.8B and 2B.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2512.12677] Fine-Tuning Causal LLMs for Text Classification: Embedding-Based vs. Instruction-Based Approaches
- Authors: Amirhossein Yousefiramandi et al.
- Date: 2025-12
- Link: https://arxiv.org/abs/2512.12677
- Licence: CC BY 4.0
- Read: sections 1, 3, 4.2, Table 1, limitations, settings table
- Setting: patent text classification (one proprietary set, one WIPO set), 1B to 8B models, 4-bit LoRA
- Finding: Head matched or exceeded instruction tuning, but McNemar p=0.24 and 0.51 (Table 2). Several seeds failed to converge (F1 below 0.5) under identical settings (Limitations, Table 1 note).
- Quote: "The A1-vs-A2 headline advantage is not statistically certified" (Section 4)
- Limits: Long patent text, training size not checked here, instruction baseline differs in several settings.
- Use here: Check every run for collapse to one label.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2104.08315] Surface Form Competition: Why the Highest Probability Answer Isn't Always Right
- Authors: Ari Holtzman et al.
- Date: 2021-04
- Link: https://arxiv.org/abs/2104.08315
- Licence: CC BY 4.0
- Read: sections abstract, 1, 2, method (by text search)
- Setting: zero-shot multiple choice, GPT-2 and GPT-3, no fine-tuning
- Finding: Ranking by string probability is distorted because strings compete for probability. Dividing by each answer's prior within the domain (PMI_DC) improved zero-shot accuracy across models (Section 1, Section 4).
- Quote: "ranking by string probability can be problematic due to surface form competition" (Section 1)
- Limits: Fine-tuning on fixed labels probably removes much of this. That is our inference and is untested.
- Use here: Test a label prior correction on dev.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2102.09690] Calibrate Before Use: Improving Few-Shot Performance of Language Models
- Authors: Tony Z. Zhao et al.
- Date: 2021-02
- Link: https://arxiv.org/abs/2102.09690
- Licence: arXiv non-exclusive distribution licence
- Read: sections 1, 4, 5.1 (by text search)
- Setting: few-shot prompting (0 to 8 examples), GPT-2 and GPT-3
- Finding: Outputs are biased to majority, recent and common-token answers. Correcting with a content-free input ("N/A") raised accuracy by up to 30.0 points absolute (Section 5.1, Table 1).
- Quote: "Because certain label names appear more frequently in the pre-training data, the model will be inherently biased" (Section 4)
- Limits: Prompting only. The "up to" figure is a best case.
- Use here: Check per-class over-prediction on dev; a bias vector is cheap.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2608.03854] When Calibration Depends on the Scoring Rule: Quantized Biomedical LLM Classification
- Authors: Anton Rasmussen et al.
- Date: 2026-08
- Link: https://arxiv.org/abs/2608.03854
- Licence: CC BY 4.0
- Read: sections abstract, method, results, temperature scaling
- Setting: five-class sentence classification, three 7B Mistral variants without task fine-tuning, FP16, INT8, NF4, 2,000 test sentences
- Finding: Switching summed to mean-token log-likelihood reversed which model looked better calibrated; accuracy changed by at most 1.4 points for two checkpoints (abstract, Tables 2 and 3). NF4 effects were mixed, without severe loss (quantization section).
- Quote: "switching from summed to mean-token log-likelihood reverses which model appears better calibrated" (Abstract)
- Limits: No fine-tuning; calibration numbers have no intervals.
- Use here: Make the scoring rule an explicit, recorded option.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2405.00632] When Quantization Affects Confidence of Large Language Models?
- Authors: Irina Proskurina et al.
- Date: 2024-05, Findings of NAACL 2024
- Link: https://arxiv.org/abs/2405.00632
- Licence: CC BY 4.0
- Read: sections abstract, 3, 4, limitations (by text search)
- Setting: zero-shot commonsense tasks, GPTQ 4-bit, several model families
- Finding: 4-bit GPTQ lowered confidence in true labels, unevenly across models, hitting low-confidence samples most (abstract, Table 2).
- Quote: "quantization disproportionately affects samples where the full model exhibited low confidence levels in the first place" (Abstract)
- Limits: GPTQ after training, not nf4 QLoRA. The authors list no fine-tuning as a limit.
- Use here: Low-confidence rows are the ones the abstain rule decides, so fit the threshold at deployment precision.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [1503.02531] Distilling the Knowledge in a Neural Network
- Authors: Geoffrey Hinton et al.
- Date: 2015-03
- Link: https://arxiv.org/abs/1503.02531
- Licence: arXiv non-exclusive distribution licence
- Read: sections 2, 3, 6 (by text search)
- Setting: MNIST and speech recognition
- Finding: With 3% of speech data (about 20M examples), soft targets reached 57.0% test accuracy against 44.5% with hard targets (Table 5).
- Quote: "soft targets allow a new model to generalize well from only 3% of the training set" (Table 5 caption)
- Limits: 20M examples, and the teacher was trained on all the data. Our teacher sees no more labels than the student.
- Use here: Soft labels need a teacher that knows more, or many unlabelled rows.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2305.02301] Distilling Step-by-Step! Outperforming Larger Language Models with Less Training Data and Smaller Model Sizes
- Authors: Cheng-Yu Hsieh et al.
- Date: 2023-05
- Link: https://arxiv.org/abs/2305.02301
- Licence: arXiv non-exclusive distribution licence
- Read: sections 3, 4 (by text search)
- Setting: e-SNLI, ANLI, CQA, SVAMP; T5 students; PaLM 540B rationales
- Finding: With rationales as an extra task, 12.5% of e-SNLI beat standard fine-tuning on all of it; the data needed fell by 75%, 25% and 20% on ANLI, CQA and SVAMP (Section 4, Figure 4).
- Quote: "finetuning and distillation require large amounts of training data to achieve comparable performance" (Abstract)
- Limits: Reasoning tasks with a 540B teacher. Bank strings carry little to reason about, and a local teacher is far weaker.
- Use here: Do not build rationale distillation now.
- Verdict: does not transfer
- Checked: confirmed (2026-12-28)

### [2306.13649] On-Policy Distillation of Language Models: Learning from Self-Generated Mistakes
- Authors: Rishabh Agarwal et al.
- Date: 2023-06
- Link: https://arxiv.org/abs/2306.13649
- Licence: CC BY 4.0
- Read: sections 1, 3, 4 (by text search)
- Setting: summarisation, translation, arithmetic reasoning; T5 students, teacher T5-XL
- Finding: Training on student-sampled outputs beat supervised and sequence-level distillation (Figure 1).
- Quote: "On-policy GKD substantially outperforms supervised KD and SeqKD" (related work)
- Limits: Solves a sequence generation problem. With one label per row, the full 23-way teacher distribution can be used directly.
- Use here: None now.
- Verdict: does not transfer
- Checked: confirmed (2026-12-28)

### [2203.05482] Model soups: averaging weights of multiple fine-tuned models improves accuracy without increasing inference time
- Authors: Mitchell Wortsman et al.
- Date: 2022-03
- Link: https://arxiv.org/abs/2203.05482
- Licence: arXiv non-exclusive distribution licence
- Read: sections 1, 2, 3.3.3, 4
- Setting: mainly image classification; text: BERT and T5 on four GLUE tasks, 32 fine-tunes each
- Finding: Greedy soup gained 0.0 to 0.8 points over the best single text model on validation (Table 5).
- Quote: "While the improvements are not as pronounced as in image classification" (Section 3.3.3)
- Limits: Validation numbers from 32 runs, not LoRA.
- Use here: After the sweep, try averaging the merged weights of the 3 seed runs (merge first, do not average LoRA factors; our inference).
- Verdict: test
- Checked: confirmed (2026-12-28)

## Searched but not used

- 2402.09353 (DoRA): opened; a LoRA variant, and 2602.04998 finds variant gaps vanish under tuning.
- aclanthology 2026.aacl-long.291 and 2026.aacl-short.32: seen in search results only, not opened.
- 2508.16785 (quantisation and confidence): search summary only, not opened; versions reportedly differ.
- 2509.19375, 2509.03525, 2505.17510: search summary only, not opened.
- 2310.00035 (LoRA ensembles), 2607.25583 (rank on a 60M model), 2503.07329 (seeds): not opened.
