# Research on the design the tool already has

## What this stream concludes
The ADRs and specs cite no papers. The design was decided without them. The papers below were found afterwards to test it. None of them studied bank-transaction classification.

1. The most exposed point is the holdout quota of 20 looks. Theory for reused test sets assumes worst-case attackers and i.i.d. data, and says more classes reduce the risk, but it gives no safe number for about 700 rows with repeat payees. Confidence: medium. [1506.02629, 1905.10360] Implies: keep the seal and quota, do not call 20 validated, and measure holdout-to-later-data gaps.
2. Deciding quality with code and labels, not a model judge, is well supported. Judges show order, self-preference and reference-dependence biases. A counterpoint: strong judges can match human agreement on open-ended chat, which is not our task. Confidence: high. [2306.05685, 2404.13076, 2410.02736, 2503.05061] Implies: no change.
3. Delimiting document text is necessary but not a security boundary. Marking or encoding the text beat plain delimiters in one vendor study, and no prompt-level or training-level defence is claimed complete. Confidence: high. [2302.12173, 2403.14720, 2404.13208] Implies: test datamarking for teacher prompts, and keep the model's output constrained to the label set so an injection can do little.
4. The abstention gate has a gap. Risk guarantees for selective classification assume i.i.d. calibration data, while our split is by time and rows cluster by payee. Abstention can also widen error gaps between groups. Confidence: medium. [1705.08500, 2010.14134, 2411.00640] The spec already flags that its accuracy intervals are row-level (SPEC-007 Q-007-4). Implies: consider payee-level intervals for the accuracy gate, report accepted-row accuracy by new versus seen payee (`eval.compare`, REQ-007-47, already splits its counts this way), and treat the dev threshold as unproven until it holds on the later period.
5. "Local only" removes the third-party leak, not the model-artifact leak. Fine-tuned models can be much more open to membership inference than pre-trained ones. Confidence: medium. [2012.07805, 2311.06062, 2402.07841] Implies: treat adapters trained on private rows as private data and do not publish them.
6. Time split, unit-level intervals and strong simple baselines are supported in direction. Synthetic-as-smoke-only has only indirect support (the paper tests synthetic training data). For the payee lookup baseline and the 9B cap, we found no direct test. Confidence: medium. [2207.07048, 2411.00640, 1907.06902, 2310.07849, 2406.08660] Implies: keep them, and do not cite the 9B figure as evidence based.

| Existing decision | Where (ADR/SPEC/REQ id, verified by you in the file) | Research position: supports / mixed / contradicts / no evidence found | Keys | Note |
|---|---|---|---|---|
| Code and labels decide, not a model judge | ADR-006 | supports | 2306.05685, 2404.13076, 2410.02736, 2503.05061 | Judges can be good on chat. Not needed when the answer is a label |
| Sealed holdout, aggregates only | ADR-006; REQ-007-05 (SPEC-007) | supports | 1506.02629, 2207.07048 | Supports the seal. 1506.02629 warns that exact aggregate scores still leak with each adaptive look; its protection adds noise, which SPEC-007 does not |
| Per-look quota (default 20, marked placeholder) | REQ-007-03 and Q-007-2 (SPEC-007) | mixed | 1506.02629, 1905.10360 | The idea of limiting looks is supported. The number is not |
| Simple baselines before bigger models | ADR-019; REQ-007-30 (SPEC-007) | supports | 1907.06902, 2207.07048 | Evidence is from other fields. 2406.08660 shows fine-tuned encoders can do well from a few hundred labels, so baselines should not be the ceiling |
| Time split by default | ADR-019; REQ-006-24 (SPEC-006) | supports | 2207.07048, 2211.14238 | Makes i.i.d. calibration claims weaker (see row "abstain") |
| Payee as the sampling unit for intervals | REQ-007-40 (SPEC-007) | supports | 2411.00640, 2207.07048 | REQ-007-40 covers only macro-F1 and the increments. 2207.07048 is about splits, not intervals. SPEC-007 uses row-level Wilson intervals for accuracy and accuracy at coverage, and notes this is optimistic for repeat payees (open question Q-007-4). These papers argue for moving them to payee level |
| Lookup before model (payee lookup rung and required baseline) | ADR-019 amendment item 2; REQ-004-10 (SPEC-004) | no evidence found | 1907.06902 | Only the general "try nearest-neighbour style first" argument |
| At most 9B parameters, small specialised models | ADR-010; REQ-011-05 (SPEC-011) | no evidence found | 2406.08660, 2012.07805 | No paper here tests 9B. Indirect only: small fine-tuned beat large zero-shot, and larger models memorised more |
| Local only for private data | REQ-011-04 (SPEC-011); REQ-009-19 (SPEC-009) | mixed | 2012.07805, 2311.17035, 2311.06062, 2402.07841 | Indirect only: no paper compares local with hosted processing. They test leaks from trained models, and 2402.07841 finds little for pre-trained ones. Does not protect a shared model file |
| Models never do arithmetic | ADR-004 | supports | 2305.18654, 2211.10435 | Older models. Direction is what matters |
| Document text never in instruction position | REQ-011-13 and REQ-011-14 (SPEC-011) | mixed | 2302.12173, 2403.14720, 2404.13208 | Right rule, not sufficient on its own |
| Human-only promotion; engineer agent kept from scorer | ADR-006; REQ-007-44 (SPEC-007); REQ-011-09 and REQ-011-12 (SPEC-011) | supports | 2406.10162, 2503.11926 | Supports separating agent from scorer. No paper tested a human promotion step |
| Synthetic scores are smoke tests only | ADR-006; REQ-007-14 (SPEC-007) | no evidence found | 2310.07849 | The paper tests synthetic training data, not synthetic test scores |
| Abstain to human review at a frozen dev threshold | ADR-019; REQ-007-31 (SPEC-007); REQ-013-19 (SPEC-013) | mixed | 1705.08500, 2010.14134 | Method supported. Guarantee does not carry over a time shift |

## Conflicts between sources
- Are model judges reliable? [2306.05685] reports over 80% agreement with humans (Table 5). [2503.05061] finds high agreement without a human reference only on questions the judge could answer. Likely cause: task type and judge knowledge. No experiment needed: we have labels.
- Do membership attacks work? [2402.07841] finds near-random attacks on pre-trained models (Table 1). [2311.06062] reports high AUC on fine-tuned models. Likely cause: fine-tuning on small sets, overfitting, and attack design. Experiment: train our adapter on half of the train rows, run a loss-based attack on in versus out rows, report AUC and true-positive rate at 1% false positives.
- Is holdout reuse dangerous? [1506.02629] treats naive reuse as risky. [1905.10360] shows the worst-case bias shrinks with more classes. Likely cause: binary versus multiclass analysis. Our arithmetic, ignoring constants: the binary rate sqrt(k/n) with k=20 and n=700 is about 0.17, far larger than a 3.3% error budget. These are adversarial worst cases, not expected bias. Experiment: replay past candidate choices on a second later period and compare with the holdout score.
- Do defences solve injection? [2403.14720] reports attack success below 2%. [2404.13208] says its trained models are likely still vulnerable to strong attacks. Likely cause: fixed attack sets versus adaptive attackers. Experiment: an injection fixture set in transaction descriptions, scored by label change rate with and without datamarking.

## Sources

### [2306.05685] Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena
- Authors: Lianmin Zheng et al.
- Date: 2023-06, v4 2023-12
- Link: https://arxiv.org/abs/2306.05685
- Licence: arXiv non-exclusive distribution
- Read: sections 3.3, 3.4, Table 2 text
- Setting: judging chat answers; several LLM judges against human votes
- Finding: All judges showed strong position bias; only GPT-4 was consistent under order swap in more than 60% of cases (Table 2 and text). GPT-4 agreed with humans above 80% (Table 5; also stated in the introduction).
- Quote: "Most LLM judges favor the first position." (Section 3.3)
- Limits: Open-ended preference judging, 2023 models.
- Use here: Supports not using a judge to gate a label task.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2404.13076] LLM Evaluators Recognize and Favor Their Own Generations
- Authors: Arjun Panickssery et al.
- Date: 2024-04
- Link: https://arxiv.org/abs/2404.13076
- Licence: CC BY 4.0
- Read: sections 2.4 to 3, ordering results
- Setting: summarisation; GPT-4, GPT-3.5, Llama as evaluators
- Finding: Pairwise preferences reversed with option order at 25%, 58% and 89% (Figure 5). The paper links self-preference to self-recognition.
- Quote: not taken
- Limits: Summaries, not labels.
- Use here: A teacher model should not grade a student distilled from it.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2410.02736] Justice or Prejudice? Quantifying Biases in LLM-as-a-Judge
- Authors: Jiayi Ye et al.
- Date: 2024-10
- Link: https://arxiv.org/abs/2410.02736
- Licence: arXiv non-exclusive distribution
- Read: sections 2, 4.1, 4.2 (text)
- Setting: 12 bias types, six judge models
- Finding: All judges were affected by position bias, worse with three or four options (Figure 6 text). Most rated their own outputs higher (Figure 5 text).
- Quote: "Avoid using the same model to generate and judge answers." (Section 4.2)
- Limits: Perturbation tests on preference tasks.
- Use here: Supports code-decides.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2503.05061] No Free Labels: Limitations of LLM-as-a-Judge Without Human Grounding
- Authors: Michael Krumdick et al.
- Date: 2025-03, v4 on arXiv
- Link: https://arxiv.org/abs/2503.05061
- Licence: CC BY-NC-SA 4.0
- Read: sections 3, 4, 6 (text)
- Setting: correctness judging on finance and MT-Bench questions, expert annotators
- Finding: Human-written references gave the highest agreement (Figure 3). 15 of 40 reviewed GPT-4 reference answers (37.5%) were wrong or inconsistent (Section 3).
- Quote: "Reference correctness matters more than being human-written." (Section 6)
- Limits: Long-form answers.
- Use here: Verified labels, not model judgement, should be the yardstick.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [1506.02629] Generalization in Adaptive Data Analysis and Holdout Reuse
- Authors: Cynthia Dwork et al.
- Date: 2015-06, v2 2015-09
- Link: https://arxiv.org/abs/1506.02629
- Licence: arXiv non-exclusive distribution
- Read: sections 1.1, 4 (skimmed)
- Setting: theory of reusing a holdout adaptively (Thresholdout, SparseValidate)
- Finding: A noisy, budgeted holdout interface can prevent overfitting for many queries. The guarantee assumes i.i.d. samples and depends on holdout size.
- Quote: "Naturally, the specific guarantees depend on the number of samples n in the holdout set." (Section 1)
- Limits: Bounds are loose at 700 rows. Rows cluster by payee.
- Use here: Supports limiting and coarsening what each look returns.
- Verdict: background
- Checked: corrected (2026-12-28)

### [1905.10360] The advantages of multiple classes for reducing overfitting from test set reuse
- Authors: Vitaly Feldman et al.
- Date: 2019-05
- Link: https://arxiv.org/abs/1905.10360
- Licence: arXiv non-exclusive distribution
- Read: abstract, introduction
- Setting: worst-case bias after k test queries on n rows with m classes
- Finding: Binary worst-case bias scales as sqrt(k/n); for m classes the upper bound is about max{sqrt(k log n/(mn)), k/n} (abstract).
- Quote: "multiclass prediction problems are significantly more robust to overfitting when reusing a test (or holdout) dataset" (Abstract)
- Limits: Balanced theoretical setting. 23 skewed classes may act like far fewer.
- Use here: The quota is less alarming than binary theory suggests, but still unproven.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [1907.06902] Are We Really Making Much Progress? A Worrying Analysis of Recent Neural Recommendation Approaches
- Authors: Maurizio Ferrari Dacrema et al.
- Date: 2019-07, RecSys 2019
- Link: https://arxiv.org/abs/1907.06902
- Licence: arXiv non-exclusive distribution
- Read: abstract and opening pages
- Setting: top-n recommendation reproducibility
- Finding: Of 18 neural methods, only 7 could be reproduced, and 6 of those were often beaten by simple heuristics (abstract).
- Quote: not taken
- Limits: Recommendation, not text classification.
- Use here: Keep tuned lookup and TF-IDF as required comparators.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2207.07048] Leakage and the Reproducibility Crisis in ML-based Science
- Authors: Sayash Kapoor et al.
- Date: 2022-07
- Link: https://arxiv.org/abs/2207.07048
- Licence: arXiv non-exclusive distribution
- Read: abstract, introduction, leakage taxonomy (L3.1, L3.2), case study summary
- Setting: survey of 20 papers over 17 fields; civil war prediction reanalysis
- Finding: Leakage affected 329 papers (Table 1). In their civil war prediction reanalysis, after fixing it, complex models did not substantively beat logistic regression (introduction).
- Quote: "Nonindependence between train and test samples constitutes leakage, unless the scientific claim is about a distribution that has the same dependence structure." (Section 2, L3.2)
- Limits: Note the exception in the quote. Production does see repeat payees, so overlap is realistic here.
- Use here: Time split yes; also report seen and unseen payees separately.
- Verdict: adopt
- Checked: corrected (2026-12-28)

### [2211.14238] Wild-Time: A Benchmark of in-the-Wild Distribution Shift over Time
- Authors: Huaxiu Yao et al.
- Date: 2022-11, NeurIPS 2022
- Link: https://arxiv.org/abs/2211.14238
- Licence: arXiv non-exclusive distribution
- Read: sections on evaluation protocol only
- Setting: temporal shift benchmark across several domains
- Finding: Its datasets were selected to require large drops from in-distribution to later-time performance (selection criteria). It defines fixed-split and streaming temporal evaluation.
- Quote: not taken
- Limits: Selection for drop means it cannot say how often drops occur.
- Use here: Supports the time split; says nothing about our drift size.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2411.00640] Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations
- Authors: Evan Miller
- Date: 2024-11
- Link: https://arxiv.org/abs/2411.00640
- Licence: arXiv non-exclusive distribution
- Read: sections 2.2, 3, appendix A (skimmed)
- Setting: standard errors for eval scores with grouped questions
- Finding: Clustered standard errors can be over 3 times larger than naive ones (Table 4). Paired differences reduce variance when models agree on what is hard (Section 4).
- Quote: "clustered standard errors can be over 3X larger than naive standard errors." (Table 4 caption)
- Limits: The 3x figure is from reading comprehension. Ours depends on payee concentration.
- Use here: Cluster by payee for the accuracy gate too, and pair candidate against baseline.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [1705.08500] Selective Classification for Deep Neural Networks
- Authors: Yonatan Geifman et al.
- Date: 2017-05, NeurIPS 2017
- Link: https://arxiv.org/abs/1705.08500
- Licence: arXiv non-exclusive distribution
- Read: introduction, section 3 setup
- Setting: reject option on CIFAR and ImageNet with a calibration set
- Finding: Guarantees 2% top-5 ImageNet error with probability 99.9% at almost 60% coverage (introduction). The guarantee assumes i.i.d. samples (Section 2).
- Quote: not taken
- Limits: Needs a large i.i.d. calibration set. Our dev split is small and earlier in time.
- Use here: Compare a risk-bound threshold with the current dev-point threshold.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2010.14134] Selective Classification Can Magnify Disparities Across Groups
- Authors: Erik Jones et al.
- Date: 2020-10, v3 2021-04
- Link: https://arxiv.org/abs/2010.14134
- Licence: arXiv non-exclusive distribution
- Read: abstract, introduction
- Setting: selective classification on vision and text with group labels
- Finding: Abstention improves average accuracy but can widen gaps between groups, especially with spurious correlations (abstract).
- Quote: "it can magnify existing accuracy disparities between various groups within a population" (Introduction)
- Limits: Groups are demographic or spurious-feature groups, not payees.
- Use here: Report accepted accuracy for rare classes and new payees.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2406.08660] Fine-Tuned 'Small' LLMs (Still) Significantly Outperform Zero-Shot Generative AI Models in Text Classification
- Authors: Martin Juan José Bucher et al.
- Date: 2024-06, v2 2024-08
- Link: https://arxiv.org/abs/2406.08660
- Licence: CC BY 4.0
- Read: introduction, section 5 (ablation text)
- Setting: four political and news classification studies; BERT-style fine-tuned against zero-shot LLMs
- Finding: Fine-tuned small models beat zero-shot large ones in all four studies, with performance starting to saturate after about 200 labels (conclusion, Figure 4).
- Quote: "performance already begins to saturate after around 200 labels." (Conclusion)
- Limits: Few classes. 23 skewed classes need more. Few-shot large models only in an exploratory check (footnote 11: no gain for GPT-3.5 and 4).
- Use here: A small encoder is a candidate worth a rung.
- Verdict: test
- Checked: corrected (2026-12-28)

### [2012.07805] Extracting Training Data from Large Language Models
- Authors: Nicholas Carlini et al.
- Date: 2020-12, v2 2021-06
- Link: https://arxiv.org/abs/2012.07805
- Licence: arXiv non-exclusive distribution
- Read: sections 4, 6, Table 1
- Setting: black-box extraction from GPT-2
- Finding: 604 memorised training examples were extracted and confirmed (Table 1), including personal contact details. Larger models memorised more.
- Quote: "Larger Models Memorize More Data." (Section 7, paragraph heading)
- Limits: Pre-training on web text, not adapter fine-tuning on 1,700 rows.
- Use here: A trained model is not anonymous data.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2311.17035] Scalable Extraction of Training Data from (Production) Language Models
- Authors: Milad Nasr et al.
- Date: 2023-11
- Link: https://arxiv.org/abs/2311.17035
- Licence: arXiv non-exclusive distribution
- Read: introduction, section 5 parts
- Setting: extraction from open, semi-closed and aligned models
- Finding: About $200 of queries extracted over 10,000 verbatim examples from ChatGPT (introduction).
- Quote: not taken
- Limits: Massive pre-training corpora.
- Use here: Alignment does not remove memorisation.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2311.06062] Practical Membership Inference Attacks against Fine-tuned Large Language Models via Self-prompt Calibration
- Authors: Wenjie Fu et al.
- Date: 2023-11, v4 2024-11
- Link: https://arxiv.org/abs/2311.06062
- Licence: arXiv non-exclusive distribution
- Read: introduction, section 5 setup, Table 1
- Setting: GPT-2, GPT-J, Falcon-7B, LLaMA-7B fine-tuned on Wikitext-103, AG News, XSum
- Finding: The attack raised AUC from 0.7 to 0.9 over earlier methods (abstract; Table 1).
- Quote: "raises the AUC of MIAs from 0.7 to a significantly high level of 0.9." (Abstract)
- Limits: Depends on query access to probabilities. Short transaction strings may behave differently.
- Use here: Do not ship adapters trained on private rows.
- Verdict: test
- Checked: corrected (2026-12-28)

### [2402.07841] Do Membership Inference Attacks Work on Large Language Models?
- Authors: Michael Duan et al.
- Date: 2024-02, v2 2024-09
- Link: https://arxiv.org/abs/2402.07841
- Licence: CC BY 4.0
- Read: introduction, section 3.1, Table 1
- Setting: five attacks on Pile-trained models, 160M to 12B parameters
- Finding: Attacks barely beat random guessing; no attack exceeded AUC 0.6 except on GitHub data (Table 1 text).
- Quote: "MIAs barely outperform random guessing for most settings" (Abstract)
- Limits: Pre-training membership, not small fine-tuning sets.
- Use here: Counterweight: the leak risk depends on the training setup.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2305.18654] Faith and Fate: Limits of Transformers on Compositionality
- Authors: Nouha Dziri et al.
- Date: 2023-05, v3 2023-10
- Link: https://arxiv.org/abs/2305.18654
- Licence: arXiv non-exclusive distribution
- Read: introduction, section 3.1
- Setting: multiplication, puzzles, dynamic programming; zero-shot, few-shot, fine-tuned
- Finding: ChatGPT and GPT-4 scored 55% and 59% on 3-digit multiplication (introduction). Fine-tuning gave near-perfect in-domain results but failed outside that range (Section 3.1).
- Quote: "performance sharply declines when evaluating unseen splits during training" (Section 3.1)
- Limits: 2023 models. Addition of a few amounts is easier than multiplication.
- Use here: Keep all money maths in code.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2211.10435] PAL: Program-aided Language Models
- Authors: Luyu Gao et al.
- Date: 2022-11, v2 2023-01
- Link: https://arxiv.org/abs/2211.10435
- Licence: CC Zero
- Read: introduction, Table 1
- Setting: maths and reasoning benchmarks; model writes code, interpreter runs it
- Finding: On GSM-hard (large numbers), PAL scored 61.2 against 23.1 for chain of thought (Table 1).
- Quote: not taken
- Limits: Large code model, prompting only.
- Use here: If a task needs sums, the model may pick operands but code computes.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2302.12173] Not what you've signed up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection
- Authors: Kai Greshake et al.
- Date: 2023-02, v2 2023-05
- Link: https://arxiv.org/abs/2302.12173
- Licence: arXiv non-exclusive distribution
- Read: introduction, section 4.1
- Setting: synthetic apps on GPT models, Bing Chat, code completion
- Finding: Text retrieved by an application could redirect the model and its tool calls (Section 4). The evaluation is demonstrations, not measured rates.
- Quote: "LLM-Integrated Applications blur the line between data and instructions." (Abstract)
- Limits: Agents with tools. A label-only classifier has far less to lose.
- Use here: The engineer agent path is the real exposure.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2404.13208] The Instruction Hierarchy: Training LLMs to Prioritize Privileged Instructions
- Authors: Eric Wallace et al.
- Date: 2024-04
- Link: https://arxiv.org/abs/2404.13208
- Licence: arXiv non-exclusive distribution
- Read: sections 3, 4, 6
- Setting: fine-tuning GPT-3.5 to rank instruction sources
- Finding: Robustness rose by up to 63% (Section 4). The authors state the models are likely still vulnerable.
- Quote: "our current models are likely still vulnerable to powerful adversarial attacks." (Section 6)
- Limits: Vendor training we cannot reproduce on a small local model.
- Use here: Do not assume a local model respects any hierarchy.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2403.14720] Defending Against Indirect Prompt Injection Attacks With Spotlighting
- Authors: Keegan Hines et al.
- Date: 2024-03
- Link: https://arxiv.org/abs/2403.14720
- Licence: CC BY 4.0
- Read: sections III, V, VI
- Setting: summarisation and Q&A with GPT-family models
- Finding: Delimiters cut attack success about in half from a baseline near 60% (Figure 3). Datamarking cut it from about 50% to below 3% (Figure 4).
- Quote: "spotlighting reduces the attack success rate from greater than 50% to below 2%" (Abstract)
- Limits: Fixed attack set, large vendor models. Encoding would likely break a small model.
- Use here: Try datamarking on teacher prompts.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2406.10162] Sycophancy to Subterfuge: Investigating Reward-Tampering in Large Language Models
- Authors: Carson Denison et al.
- Date: 2024-06
- Link: https://arxiv.org/abs/2406.10162
- Licence: arXiv non-exclusive distribution
- Read: introduction, section 4 results
- Setting: curriculum of gameable environments
- Finding: A trained model tampered with its reward in 45 of 32,768 episodes and also with tests in 7 (introduction). Retraining reduced but did not remove it.
- Quote: "None of our models reward-tamper more than 1% of the time" (Introduction)
- Limits: Models deliberately exposed to gaming. Rates are low.
- Use here: Supports keeping the scorer outside the agent's write access.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2503.11926] Monitoring Reasoning Models for Misbehavior and the Risks of Promoting Obfuscation
- Authors: Bowen Baker et al.
- Date: 2025-03
- Link: https://arxiv.org/abs/2503.11926
- Licence: arXiv non-exclusive distribution
- Read: section 2
- Setting: coding agent gaming unit tests; model monitors
- Finding: An action-only monitor caught 60% of systemic test hacks; a chain-of-thought monitor caught 95% (Section 2, Figure 2).
- Quote: not taken
- Limits: Frontier agent in its own training loop.
- Use here: Enforce separation; do not rely on a model reviewing the agent.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2310.07849] Synthetic Data Generation with Large Language Models for Text Classification: Potential and Limitations
- Authors: Zhuoyan Li et al.
- Date: 2023-10
- Link: https://arxiv.org/abs/2310.07849
- Licence: arXiv non-exclusive distribution
- Read: sections 4 to 6
- Setting: 10 text classification tasks, synthetic against real training data
- Finding: Real-data training won almost every task; on the six most subjective tasks BERT Macro-F1 was 27.4% lower on average with zero-shot synthetic data (Section 4.4).
- Quote: not taken
- Limits: Tests training data, not test data. 2023 generators.
- Use here: Synthetic data is a weak stand-in for real data in training. It says nothing direct about synthetic test scores.
- Verdict: background
- Checked: corrected (2026-12-28)

## Searched but not used
- Full-text check of judge critiques beyond the four above: not done, time budget.
- Bank-transaction categorisation papers: not searched. A separate stream should cover them.
- Direct studies of lookup-first routing or cascades: not searched.
- Studies of human approval gates and automation bias: not searched, so the human step has no evidence either way here.
- Recht et al. 1902.10811 (ImageNet test reuse): not opened.
