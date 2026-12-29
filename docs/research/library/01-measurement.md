# Measuring a gain on small data

## What this stream concludes
1. Compare A and B row by row on the same test rows. Report the difference, its paired standard error, the two discordant counts (A right and B wrong, and the reverse) and McNemar's test. Do not compare two separate accuracy intervals. Confidence: high. [2411.00640, 2010.06595, dietterich1998, P18-1128] Tool: make the paired report the default output of `eval compare`.
2. Repeat payees make rows dependent. Use the payee as the cluster, both for the standard error and for resampling, and report the number of payees next to the number of rows. Naive standard errors can be 3 times too small or more. Confidence: high for the method, low for the size of the effect on our data. [2411.00640, 2606.03656, 2207.07048] Tool: cluster bootstrap or cluster-robust variance, plus a separate score on payees never seen in training.
3. About 700 rows can only resolve gains of a few points. Our own arithmetic, not from a paper: at 80% power and two-sided 5%, the smallest detectable paired difference is about 2.8 x sqrt(d / 700), where d is the share of rows on which the models disagree. That gives about 1.8 points at d = 3%, 2.4 at 5% and 3.3 at 10%, before any clustering penalty. A design effect of 2 multiplies these by 1.4. Confidence: medium. [2411.00640, 2010.06595] Tool: print the minimum detectable effect before a comparison, using d from the tune split. "Not significant" must not be reported as "same". For "no worse than", use a margin fixed in advance and a one-sided bound [2606.03656, 2610.23700].
4. Use a time-ordered split as the headline number. Random splits overstate future accuracy, sometimes by a lot, on data that drifts. Confidence: medium (no source uses bank transactions). [2211.14238, 1807.07838, 2207.07048] Tool: keep the date split, add rolling-origin windows on train+tune, and show the seen-payee and new-payee scores separately.
5. A single training run is not evidence. Seed, data order and data sampling all move the score, and choosing the best of many runs or configs on the same small split inflates it. Confidence: high. [2103.03098, 2002.06305, cawley2010, 2104.00673] Tool: several seeds per arm, select on tune only (or nested CV inside train+tune), never pick a seed on the sealed set.
6. The sealed set wears out when results feed back into choices. Theory allows reuse only through a mechanism that limits what leaks, and the guarantees are weak at n = 700. Confidence: medium. [1506.02629, 1502.04585] Tool: log every sealed evaluation, show only "new best by more than a step" or pass/fail during development, and refresh the sealed set with newer months when possible.

## Conflicts between sources
- McNemar versus seed-aware testing. Dietterich recommends McNemar when a learner can be run only once, but notes it does not measure training-set or internal variation. Bouthillier et al. say single-run comparisons have high error rates. Cause: McNemar answers "is this trained model A better than this trained model B on rows like these", not "is recipe B better than recipe A". Experiment: on tune, train 5 to 10 seeds per recipe, and compare seed-to-seed spread with the paired row-sampling error. Report both.
- Random splits versus time splits. Wild-Time and TESSERACT show large drops over years of data (images, news, malware). Our rows may cover a short span with stable payees, so the gap could be near zero. Cause: span and drift rate. Experiment: on train+tune, score the same recipe under a random split, a payee-grouped split and rolling-origin months.
- Cross-validation for more data versus its intervals. CV uses all 1,700 rows, but Bates et al. show its usual intervals are too narrow and that it estimates the recipe's average error, not the error of the fitted model. Experiment: grouped, time-aware CV on train+tune for recipe choice only; keep the sealed set for the fitted model.
- How much clustering matters. Reported inflation ranges from 1.1x to 3x on two real evals (2411.00640, Table 4) and up to about 8x in strong-dependence simulations (2606.03656, Table 1). Cause: within-cluster correlation and cluster size. Experiment: compute the design effect on tune, (clustered SE / naive SE) squared, for single-model accuracy and for the paired difference.

## Sources

### [2411.00640] Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations
- Authors: Evan Miller
- Date: 2024-11
- Link: https://arxiv.org/abs/2411.00640
- Licence: arXiv non-exclusive distribution licence
- Read: sections 2 to 5 (parts)
- Setting: scoring language models on question sets; paired and clustered standard errors, power formula
- Finding: Clustered standard errors were 3.05x the naive ones on RACE-H and 1.10x and 1.88x in the two MGSM rows (Table 4). Equations 7 to 10 give paired, paired-clustered and sample-size formulas; an illustrative case needs at least 969 questions to detect 3 points (Section 5).
- Quote: "Failure to adjust standard errors for clustered sampling may lead an unsuspecting analyst to suppose that the measurement" (Section 2.2)
- Limits: Normal approximation; question groups are not payees; the worked numbers are fictional parameters.
- Use here: Implement Equation 8 with payee as cluster and Equation 10 for the minimum detectable effect.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2010.06595] With Little Power Comes Great Responsibility
- Authors: Dallas Card et al.
- Date: 2020-10, EMNLP
- Link: https://arxiv.org/abs/2010.06595
- Licence: arXiv non-exclusive distribution licence
- Read: sections 3, 4 (parts) and recommendations
- Setting: power of NLP comparisons; GLUE and SQuAD test sets
- Finding: With 80% power, the estimated smallest detectable gain is 1.02 points on SST-2 (1,821 rows, 97.2% state of the art) and 1.62 on MRPC (1,725 rows), above the typical reported gains of 0.57 and 0.63 (Table 2). Power depends on test size, effect and how often the two models agree (Figure 3).
- Quote: "The standard statistical test for comparing classifiers on paired data is McNemar's test" (Section 3.1)
- Limits: Assumes independent rows; binary tasks; agreement rates come from large pretrained models.
- Use here: Estimate agreement from tune predictions and simulate power before spending a sealed look.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [dietterich1998] Approximate Statistical Tests for Comparing Supervised Classification Learning Algorithms
- Authors: Thomas G. Dietterich
- Date: 1998, Neural Computation
- Link: https://web.engr.oregonstate.edu/~tgd/publications/dietterich-approximate-statistical-tests-nc1998.pdf
- Licence: not checked
- Read: abstract, introduction, parts of section 3 (preprint dated 1997-12-30)
- Setting: five tests compared by type I error and power on real and simulated tasks
- Finding: The difference-of-proportions test and the resampled t test can have high type I error; McNemar is low; 5x2cv is acceptable and slightly more powerful than McNemar but costs ten training runs (Abstract).
- Quote: "For algorithms that can be executed only once, McNemar's test is the only test with acceptable Type I error." (Abstract)
- Limits: Old learners; independent rows; McNemar ignores training variation.
- Use here: Use McNemar (exact form for small discordant counts) for two frozen models, and never a t test over repeated random splits.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [P18-1128] The Hitchhiker's Guide to Testing Statistical Significance in Natural Language Processing
- Authors: Rotem Dror et al.
- Date: 2018-07, ACL
- Link: https://aclanthology.org/P18-1128.pdf
- Licence: CC BY 4.0
- Read: abstract, sections 3 (parts) and survey table
- Setting: test selection guide and survey of ACL and TACL 2017
- Finding: Of 180 experimental ACL 2017 long papers, 63 ran a significance test (Section 4). The guide maps metric type to McNemar, permutation or paired bootstrap (Section 3).
- Quote: "statistical significance testing is often ignored or misused" (Abstract)
- Limits: Guidance, no experiments; standard tests assume independent observations.
- Use here: Paired bootstrap or permutation for metrics that are not per-row accuracy, such as filed share at a fixed precision.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2606.03656] Beyond Point Estimates: Reliable Evaluation of Prediction Performance Metrics under Clustered Data
- Authors: Taekwon Hong et al. (FDA)
- Date: 2026-06 (v2)
- Link: https://arxiv.org/abs/2606.03656
- Licence: arXiv non-exclusive distribution licence
- Read: abstract, introduction, sections on non-inferiority, simulations and application (parts)
- Setting: accuracy, F1 and similar with cluster-robust variance; binary and multiclass; simulations with 50, 100, 200 clusters; one activity-recognition dataset
- Finding: In simulations with strong dependence, robust 95% intervals covered about 94 to 95% while naive ones covered about 74% or about 20% in the rows inspected (Table 1). In the real example the naive SE of an F1 difference was 0.004 against 0.013 clustered (Table 4).
- Quote: "Some undercoverage appears at smaller sample sizes (n = 50)" (Simulation results)
- Limits: Recent preprint; large clusters of repeated measurements, unlike payees with a skewed size mix; 23 classes not simulated as far as we read.
- Use here: Template for a non-inferiority test (margin, one-sided lower bound) with payee clusters.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2610.23700] Equivalence testing and run-count design for stochastic machine-learning experiments
- Authors: Dmytro Knopov and Nadiya Shvai
- Date: 2026-10
- Link: https://arxiv.org/abs/2610.23700
- Licence: arXiv non-exclusive distribution licence
- Read: abstract and first lines of the introduction
- Setting: equivalence (two one-sided tests) over training seeds, two-level seed and item variance model
- Finding: In their calibrated case, two runs per method certify equivalence with about 3% probability, and certifying 0.01 AUROC at 80% power needs 12 runs (Abstract).
- Quote: "failure to reject the hypothesis of no difference is not evidence of no difference" (Introduction)
- Limits: AUROC, image and BERT models, very new preprint.
- Use here: If the tool ever claims "as good as", require a preset margin and enough seeds.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2103.03098] Accounting for Variance in Machine Learning Benchmarks
- Authors: Xavier Bouthillier et al.
- Date: 2021-03
- Link: https://arxiv.org/abs/2103.03098
- Licence: CC BY 4.0
- Read: sections 2 to 5 (parts)
- Setting: five case studies including BERT fine-tuning and CIFAR10; variance by source; simulated decision rules
- Finding: Data sampling was the largest variance source, and weight initialisation was generally under 50% of bootstrap variance (Section 2). A single-run comparison had about 10% false positives and 75% false negatives; their probability-of-outperforming test had about 5% and 30% (Figure 6).
- Quote: "variance due to data sampling is well explained by the limited statistical power in the test set" (Section 2)
- Limits: Error rates come from simulation; their test needs many paired runs over varied splits, which conflicts with one sealed date split.
- Use here: Vary seed, order and train/tune split together when comparing recipes.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2002.06305] Fine-Tuning Pretrained Language Models: Weight Initializations, Data Orders, and Early Stopping
- Authors: Jesse Dodge et al.
- Date: 2020-02
- Link: https://arxiv.org/abs/2002.06305
- Licence: arXiv non-exclusive distribution licence
- Read: sections 1 to 4 (parts)
- Setting: BERT on four binary GLUE tasks, 2.5k to 67k training rows (Table 2), 2,100 trials
- Finding: Expected standard deviation of validation score across seeds was .061 (MRPC, 3.7k rows), .069 (RTE), .101 (CoLA) and .0028 (SST, 67k rows) (Table 3). Initialisation and data order contributed about equally.
- Quote: "even with the same hyperparameter values, distinct random seeds can lead to substantially different results" (Abstract)
- Limits: The large spread includes runs that diverged to majority-class output; old optimiser defaults.
- Use here: Record every seed, flag diverged runs, and report the spread and not the maximum.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [cawley2010] On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation
- Authors: Gavin C. Cawley and Nicola L. C. Talbot
- Date: 2010, JMLR
- Link: https://www.jmlr.org/papers/v11/cawley10a.html
- Licence: not checked
- Read: abstract and sections 4 to 5 (parts)
- Setting: kernel classifiers, thirteen small benchmark sets, model selection protocols
- Finding: Choosing hyperparameters once by the median over the first splits, instead of inside each trial, gave a bias that differed significantly between two classifiers, favouring one, on five of thirteen benchmarks (Table 7). Low variance of the selection score matters as much as lack of bias (Abstract).
- Quote: "a low variance is at least as important" (Abstract)
- Limits: Kernel methods, not fine-tuning.
- Use here: Any tuning step must be repeated inside each CV fold, and fewer configs is safer on a small tune split.
- Verdict: adopt
- Checked: corrected (2026-12-28)

### [2104.00673] Cross-validation: what does it estimate and how well does it do it?
- Authors: Stephen Bates, Trevor Hastie and Robert Tibshirani
- Date: 2021-04 (v4 2022-07)
- Link: https://arxiv.org/abs/2104.00673
- Licence: CC BY 4.0
- Read: abstract, section 1, section 5 (parts)
- Setting: linear and logistic models, simulations, for example n = 100 and p = 20
- Finding: A naive CV interval meant to miss 10% of the time missed 31% in their example (penalised logistic, n = 90, p = 1000) and needed to be about 1.6x wider (Section 1.1). Nested CV gets close to nominal coverage (Table 1).
- Quote: "the estimate of variance is too small and the intervals are too narrow" (Abstract)
- Limits: Assumes independent rows, so it does not cover payee groups or time order; nested CV is costly for fine-tuning.
- Use here: Do not print a naive across-folds interval; nested CV only for cheap baselines.
- Verdict: background
- Checked: corrected (2026-12-28)

### [1506.02629] Generalization in Adaptive Data Analysis and Holdout Reuse
- Authors: Cynthia Dwork et al.
- Date: 2015-06
- Link: https://arxiv.org/abs/1506.02629
- Licence: arXiv non-exclusive distribution licence
- Read: introduction and experiments section (parts)
- Setting: Thresholdout; synthetic data with n = 10,000, d = 10,000
- Finding: With labels independent of the features, reusing a plain holdout to select variables reported over 63% accuracy at k = 500 selected variables, where the truth is 50% (experiment on uncorrelated data, Figure 2). Thresholdout avoided this.
- Quote: "reusing a standard holdout results in reported accuracy of over 63%" (Experiments)
- Limits: Extreme adaptivity and 14x our test size; the noise Thresholdout adds would swamp point-sized gains at n = 700 (our inference).
- Use here: Justifies limiting what a sealed evaluation reveals.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [1502.04585] The Ladder: A Reliable Leaderboard for Machine Learning Competitions
- Authors: Avrim Blum and Moritz Hardt
- Date: 2015-02
- Link: https://arxiv.org/abs/1502.04585
- Licence: arXiv non-exclusive distribution licence
- Read: introduction, algorithm, theorems (parts)
- Setting: leaderboard that only reports a new score when it beats the best by a step
- Finding: The leaderboard error bound is of order log^(1/3)(kn) / n^(1/3) for k adaptive submissions (Theorem 3.1), so it grows very slowly with k but shrinks slowly with n.
- Quote: "they may begin to overfit to the holdout data that supports the leaderboard" (Abstract)
- Limits: At n = 700 the n^(-1/3) rate is loose (about 0.1 before constants and logs, our arithmetic).
- Use here: A cheap rule for the tool: reveal a sealed score only when it beats the best by more than one standard error.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2207.07048] Leakage and the Reproducibility Crisis in ML-based Science
- Authors: Sayash Kapoor and Arvind Narayanan
- Date: 2022-07
- Link: https://arxiv.org/abs/2207.07048
- Licence: arXiv non-exclusive distribution licence
- Read: introduction, section 2 taxonomy, Figure 1
- Setting: survey of leakage, plus a civil war prediction case study
- Finding: Leakage was found across 17 fields affecting 329 papers (Table 1), with 8 types including duplicates, temporal leakage and non-independent train and test units. After fixes, complex models did not substantively beat logistic regression in the case study (Figure 1).
- Quote: "The train-test split should account for the dependencies in the data" (Section 2)
- Limits: Science papers on tabular data; a payee overlap is legitimate if production also sees repeat payees.
- Use here: Turn the taxonomy into an automatic split check (duplicate text, date order, payee overlap share, preprocessing fitted on train only).
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2211.14238] Wild-Time: A Benchmark of in-the-Wild Distribution Shift over Time
- Authors: Huaxiu Yao et al.
- Date: 2022-11, NeurIPS Datasets and Benchmarks
- Link: https://arxiv.org/abs/2211.14238
- Licence: arXiv non-exclusive distribution licence
- Read: sections 1, 4, Tables 1 and 12
- Setting: five time-stamped datasets, 13 methods; text tasks include HuffPost headlines and arXiv titles
- Finding: Accuracy fell from in-time to later data, for example 79.40 to 70.42 on HuffPost (Table 1). Mixed-time training against past-only gave 78.11 against 70.42 on HuffPost and 52.12 against 45.94 on arXiv (Table 12). No method closed the gap.
- Quote: "we observe an average performance drop of 20% from in-distribution to out-of-distribution data" (Abstract)
- Limits: Multi-year spans, topic drift, far more rows.
- Use here: Show a random-versus-time gap on train+tune as a drift warning.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [1807.07838] TESSERACT: Eliminating Experimental Bias in Malware Classification across Space and Time
- Authors: Feargus Pendlebury et al.
- Date: 2018-07 (v4 2019-09)
- Link: https://arxiv.org/abs/1807.07838
- Licence: arXiv non-exclusive distribution licence
- Read: introduction, sections on constraints and time decay (parts)
- Setting: Android malware, 129K apps over three years
- Finding: Under time-aware evaluation the area under F1 over 24 months was 0.58, 0.32 and 0.64 for three classifiers, below their 10-fold scores (Figure 5). Defines rules: train before test, and a realistic class mix in test.
- Quote: "results are commonly inflated due to two pervasive sources of experimental bias" (Abstract)
- Limits: Adversarial drift, far faster than bookkeeping.
- Use here: Report per-month scores after the cut date, not only one pooled number.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2107.06499] Deduplicating Training Data Makes Language Models Better
- Authors: Katherine Lee et al.
- Date: 2021-07 (v2 2022-03)
- Link: https://arxiv.org/abs/2107.06499
- Licence: arXiv non-exclusive distribution licence
- Read: introduction and sections on overlap (parts)
- Setting: language modelling corpora (C4, RealNews, LM1B, Wiki-40B)
- Finding: 4.6% of the C4 validation set and 14.4% of the RealNews validation set had near-duplicates in training (train-test overlap results, next to Table 2).
- Quote: "This train-test set overlap not only causes researchers to over-estimate model accuracy" (Section 1)
- Limits: Generative pretraining. In bank data, repeated text is real traffic, so removing it from test would change the question.
- Use here: Report exact and near-duplicate share between train and test, and score that slice apart instead of deleting it.
- Verdict: background
- Checked: confirmed (2026-12-28)

## Searched but not used
- 2505.22356 Suitability Filter: seen in search snippet only; non-inferiority on unlabelled deployment data; not opened.
- 2607.08522, 2610.36311, 2512.15783: seen in search snippets only; not opened.
- Rolling-origin forecasting literature (for example Tashman 2000): not searched; time budget. Finding 4 rests on the time-bias sources only.
- Nadeau and Bengio corrected resampled t test: only seen cited; not opened.
- Grouped-split studies specific to short transaction text: not searched.
