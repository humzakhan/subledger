# Choosing when to file and when to ask

## What this stream concludes

1. Replace the raw-error threshold with fixed-sequence testing on an exact binomial test (Learn then Test). The current rule has no guarantee: in one audit it broke its error budget in 49 to 73% of synthetic trials at a 5% budget and 200 calibration points, while Clopper-Pearson (CP) and betting (WSR) rules showed no violations on exchangeable synthetic data. Confidence: high for validity under exchangeability, medium for "keeps the most rows" (our comparison of rules is a calculation, not an experiment on our data). [2606.15153] [2110.01052] [1705.08500] [own-calc]
   Recommended algorithm (specification draft):
   - Inputs: a frozen model and score function s(x), larger means more sure. A calibration set C of n labelled rows never used for training, tuning, score choice or grid choice. Error limit a = 0.033. Failure probability d = 0.1 (owner's choice).
   - Grid: thresholds t1 > t2 > ... > tM, fixed before any calibration label is read. Take them from score quantiles on tune (or out-of-fold) rows, for example coverage 30%, 35%, ... 100%.
   - Start: t1 is the first grid point expected to accept at least 117 calibration rows (predicted from tune-set coverage, not from C). 117 accepted rows can pass with 1 error at d = 0.1; 69 is the minimum and passes only with 0 errors.
   - Loop i = 1..M: k = number of rows in C with s >= ti, e = errors among them. p = P(Binomial(k, a) <= e). If p <= d, set t* = ti and go on. Otherwise stop. Never test past the first failure.
   - Output: t*, k, e, and the CP upper bound at level 1 - d (it is at most a exactly when p <= d). If no grid point passed, file nothing.
   - Guarantee: with probability at least 1 - d over the draw of C, the error rate among accepted rows from the same distribution is at most a. It is not a promise about any one batch of filed rows, any one class or any one payee.
   - Assumptions: calibration and future rows are i.i.d. from one distribution; model, score and grid do not depend on calibration labels; labels are correct. The ordering may be any fixed one, so monotone risk affects power only, not validity.
   - What breaks it: many rows per payee (not independent), a split or deployment by date (drift), new payees, and reusing C to pick the model or score. If C has been looked at to choose anything, the guarantee is gone.
   - Implication for the tool: report "certified" only for this path. Report t*, k, e, d, the split rule, and "no certificate" when it abstains on everything.

2. The limit is much stricter in practice than 3.3%. At d = 0.1 the largest passing observed error is 0 of 70 accepted rows, 2 of 200 (1.0%), 5 of 300 (1.7%), 10 of 500 (2.0%), 25 of 1,000 (2.5%) and 46 of 1,700 (2.7%). With 300 calibration rows at 70% coverage (210 accepted) at most 3 errors pass, so the model must show 1.4% error or less. The Selection with Guaranteed Risk (SGR) binary search splits d over about 11 steps and passes only 7 of 500; Bonferroni over 100 thresholds passes 5 of 500. Confidence: high (arithmetic). [own-calc] [1705.08500] [2110.01052]
   Implication: keep a calibration set as large as we can afford, and keep the grid path a single fixed sequence. WSR does not help for 0/1 errors, where CP is already the exact bound. Expected-error methods (conformal risk control, conformal labeling) can file more rows but promise only an average over calibration draws, a weaker statement than the one above. [2606.15153] [2208.02814] [2510.14581]

3. Out-of-fold (cross-fitted) scores do not give this guarantee for a single retrained model. The scores come from different fold models, not from the deployed scorer. Cross-validation conformal risk control proves a bound only in expectation, for bounded monotone losses, for a predictor that keeps and combines all K fold models. CV+ and jackknife+ are coverage results for prediction sets with a worst case of about 1 - 2a. None of them certifies the selective error of one threshold on one final model. Confidence: medium (we did not find such a theorem; that is not proof none exists). [2401.11974] [1905.02928] [2208.02814]
   Implication: use out-of-fold scores to choose the score function and the grid, or to print an "estimated, not certified" threshold. Do not label it certified.

4. Grouped rows and shift are the main risk, not the bound. Under a controlled synthetic group shift, certified rules broke the budget in 9 to 30% of trials against a 10% allowance (real holdouts in the same audit: 2 to 6% on image forensics, 18 to 26% on three of four anomaly-sound backends). A per-group minimum threshold restored it in the controlled test but cut coverage from 0.62 to 0.02. Hierarchical conformal prediction handles grouped data for coverage, not for selective error. Confidence: high that shift breaks the certificate, low on the best fix at our size. [2606.15153] [2306.06342] [2405.05160]
   Implication: define the calibration split the way the tool is used. If future statements contain new payees and later dates, a random row split overstates safety. Report error on new-payee rows separately, re-calibrate after drift, and certify the lookup path and the model path separately (if each is within a, the mix is too; the two failure probabilities add, so up to 2d).

5. Do not use per-class thresholds, and do not expect temperature scaling to provide safety. Each class would need at least 69 accepted calibration rows with no error, more after correcting for 23 tests; we have about 1,700 labelled rows in total. Class-conditional conformal work recommends pooling or clustering classes when examples per class are about 20 to 75. Temperature scaling leaves the predicted class unchanged and improves ECE, but ECE is not the guarantee. Confidence: high. [2306.09335] [1706.04599] [own-calc]
   Implication: one global threshold. Show per-class error as information only. Per-group thresholds only for groups fixed in advance that each have well over 117 accepted rows.

6. Test better confidence scores, because the score decides how many rows pass. Post-hoc changes (temperature tuned for ranking, max logit p-norm, margin) helped many ImageNet models but not all, and weak scores certified nothing in one audit. Confidence: medium for gains existing, low for which score wins on a 23-class small text model. [2305.15508] [2302.11874] [2405.05160] [2606.15153]
   Implication: compare max softmax, softmax with tuned temperature, logit margin and max logit p-norm on tune or out-of-fold rows, by coverage at the target error (not only AURC). Freeze the choice before touching C. Learning to defer and SelectiveNet-style reject heads are not worth it here. [2006.01862] [1901.09192] [2407.01032]

## Conflicts between sources

- WSR against CP. One audit says CP is as tight or tighter for 0/1 losses; another says WSR with fixed-sequence testing is tightest on all four datasets. Likely cause: the second bounds the joint rate P(wrong and accepted), not the error among accepted rows (its Definition 1), so its numbers are not comparable with ours. Experiment: run CP and WSR on the same 200 random calibration draws of our selective error and compare certified coverage and violations.
- Temperature scaling. Calibration work treats it as a probability fix; selective work reports it can also change, and often improve, the ranking of rows (multiclass softmax ranking across rows depends on T). Cause: different metrics (ECE against AURC) and model families. Experiment: coverage at 3.3% error with and without T on out-of-fold scores, over several seeds.
- Margin against max logit p-norm. One study finds margins best under shift; another finds p-norm the clearest winner and margins only modest before normalisation. Cause: different models, classes and datasets (ImageNet-scale, not 23 classes). Experiment: the four-score comparison in finding 6, split by date and by new payee.

## Sources

### [2606.15153] False Sense of Safety in Selective Signal Classification: Auditing Bound Tightness and Exchangeability for Risk Control
- Authors: Jingwen Zhou et al.
- Date: 2026-06-13
- Link: https://arxiv.org/abs/2606.15153
- Licence: arXiv non-exclusive distribution licence
- Read: full
- Setting: binary detector errors (machine sound, image forensics, synthetic); 200 synthetic calibration points; frozen scores.
- Finding: the raw rule violated in 49 to 73% of synthetic trials at a 0.05 budget; certified rules had 0 violations there (Table 1). Controlled synthetic grouped splits gave 9 to 30% violations and the per-group fix cut coverage 0.62 to 0.02 (Table 3, Section 3.5); real forensics holdout gave only 2 to 6% and anomaly-sound holdout 18 to 26% on three of four backends (Section 3.3).
- Quote: "The failure is therefore a property of the broken exchangeability premise, not of the bounds." (Section 3.3)
- Limits: binary signal tasks, very small audit, uses Bonferroni over all thresholds rather than fixed sequence.
- Use here: evidence to drop the raw rule and to test with grouped and date splits.
- Verdict: adopt
- Checked: corrected (2026-12-28)

### [2110.01052] Learn then Test: Calibrating Predictive Algorithms to Achieve Risk Control
- Authors: Anastasios N. Angelopoulos et al.
- Date: 2021-10 (journal version cited as Annals of Applied Statistics 2025 by 2606.15153)
- Link: https://arxiv.org/abs/2110.01052
- Licence: arXiv non-exclusive distribution licence
- Read: sections 2.2 to 2.4, 3.2
- Setting: general risk control; selective ImageNet demo with 5,000 calibration points.
- Finding: fixed-sequence testing controls the family-wise error without a multiplicity penalty when started once (Algorithm 1, Proposition 3). Selective classification uses the exact binomial tail, on a fixed threshold grid, clipped where fewer than 25 rows are accepted (Section 3.2).
- Quote: "Any ordering leads to valid error control, but some orderings will lead to better power than others." (Section 2.3.1)
- Limits: needs i.i.d. calibration rows; demo is far larger than ours; multi-start splits d.
- Use here: the recommended rule.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [1705.08500] Selective Classification for Deep Neural Networks
- Authors: Yonatan Geifman et al.
- Date: 2017-05-23, NeurIPS 2017
- Link: https://arxiv.org/abs/1705.08500
- Licence: arXiv non-exclusive distribution licence
- Read: sections 3, 5 (parts)
- Setting: CIFAR-10, CIFAR-100, ImageNet; large held-out sets; softmax response.
- Finding: SGR binary-searches the threshold in ceil(log2 m) steps, bounding each with the exact binomial tail at d/ceil(log2 m) (Algorithm 1, Theorem 3.2). On CIFAR-10 at target 0.01 it got test risk 0.0092 at coverage 0.7856 with d = 0.001 (Table 1).
- Quote: "the numerical bound of Lemma 3.1 is the tightest possible in this setting" (Section 3)
- Limits: i.i.d.; thousands of rows; pays for the search steps.
- Use here: the binomial bound yes, the binary search no.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [own-calc] Binomial pass table computed by this reader
- Authors: this research stream
- Date: 2026-12-28
- Link: https://arxiv.org/abs/1705.08500 (the binomial bound of Lemma 3.1; the numbers are our own)
- Licence: not checked
- Read: full
- Setting: a = 0.033; largest e with P(Binomial(k, a) <= e) <= d.
- Finding: at d = 0.1 the minimum accepted rows for 0 to 5 errors are 69, 117, 160, 201, 241, 279; at d = 0.05 they are 90, 142, 189, 233, 275, 316. SGR-like d/11 passes 0 of 200, 7 of 500, 38 of 1,700; d/100 passes none of 200, 5 of 500, 34 of 1,700.
- Quote: "none; computed values" (no section)
- Limits: k is accepted rows, not calibration rows; says nothing about real score quality.
- Use here: put this check in the tool so it can say "too few rows to certify".
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2208.02814] Conformal Risk Control
- Authors: Anastasios N. Angelopoulos et al.
- Date: 2022-08 (ICLR 2024 as cited by 2606.15153)
- Link: https://arxiv.org/abs/2208.02814
- Licence: arXiv non-exclusive distribution licence
- Read: sections 1, 2, 4 (parts)
- Setting: monotone losses, split calibration.
- Finding: controls expected loss at a for exchangeable, bounded, non-increasing losses (Theorem 1). For non-monotone losses control can fail by an arbitrary amount (Proposition 1).
- Quote: "if the risk is non-monotone, then this algorithm does not control the risk" (Section 1)
- Limits: selective error is a ratio and need not be monotone; guarantee is in expectation only.
- Use here: not for the selective threshold.
- Verdict: does not transfer
- Checked: confirmed (2026-12-28)

### [2512.12844] Selective Conformal Risk Control
- Authors: Yunpeng Xu et al.
- Date: 2025-12
- Link: https://arxiv.org/abs/2512.12844
- Licence: CC BY 4.0
- Read: sections 3 (parts), 5 (parts)
- Setting: two-stage select then predict sets; CIFAR-10 and retinopathy images.
- Finding: a calibration-only variant (SCRC-I) gets a high-probability guarantee using a DKW correction on coverage (Proposition 4 and Equation 18); the exact variant needs recomputation per test point (abstract).
- Quote: "SCRC-I being slightly more conservative" (Section 5)
- Limits: built for prediction sets; DKW terms are loose at a few hundred rows.
- Use here: none now, we file one label or ask.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2510.14581] Provable Selective Auto-labeling with Reliability Guarantees
- Authors: Huipeng Huang et al.
- Date: 2025-10
- Link: https://arxiv.org/abs/2510.14581
- Licence: arXiv non-exclusive distribution licence
- Read: sections 3.2, 4 (parts)
- Setting: auto-labelling images and QA with calibration sets of 100 to 1,000.
- Finding: conformal p-values with Benjamini-Hochberg control the expected false labelling rate under i.i.d. data (Theorem 3.1). Variance falls clearly from 100 to 500 calibration rows and little after (Figure 2 text).
- Quote: "Conformal Labeling can be applied with a small calibration set." (Section 4)
- Limits: average guarantee, not high probability; selection depends on the whole test batch.
- Use here: candidate "batch mode" if the owner accepts an average promise.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2401.11974] Cross-Validation Conformal Risk Control
- Authors: Kfir M. Cohen et al.
- Date: 2024-01-22 (v2 2024-05)
- Link: https://arxiv.org/abs/2401.11974
- Licence: arXiv non-exclusive distribution licence
- Read: sections 1, 3 (parts)
- Setting: set predictors from K fold models; synthetic regression and classification.
- Finding: with K at least B/(a - b) - 1, average risk is at most a for bounded monotone losses and a permutation-invariant training rule (Theorem 1). The predictor uses all K fold models (Equation 14).
- Quote: "guarantees on the average risk of the set predictor" (abstract)
- Limits: expectation only, monotone loss, ensemble of folds.
- Use here: shows why out-of-fold thresholds cannot be called certified.
- Verdict: does not transfer
- Checked: confirmed (2026-12-28)

### [1905.02928] Predictive inference with the jackknife+
- Authors: Rina Foygel Barber et al.
- Date: 2019-05
- Link: https://arxiv.org/abs/1905.02928
- Licence: arXiv non-exclusive distribution licence
- Read: sections 1, 3 (parts)
- Setting: regression prediction intervals.
- Finding: K-fold CV+ guarantees coverage of at least 1 - 2a minus a small term (Theorem 4).
- Quote: "none taken" (Section 3)
- Limits: regression coverage, not selective classification error.
- Use here: background for finding 3.
- Verdict: does not transfer
- Checked: confirmed (2026-12-28)

### [2305.15508] How to Fix a Broken Confidence Estimator: Evaluating Post-hoc Methods for Selective Classification with Deep Neural Networks
- Authors: Luís Felipe P. Cattelan et al.
- Date: 2023-05-24, UAI 2024
- Link: https://arxiv.org/abs/2305.15508
- Licence: arXiv non-exclusive distribution licence
- Read: sections 5, 6, Appendix E
- Setting: 84 ImageNet classifiers, 5,000 tuning images; CIFAR-100.
- Finding: average positive gain in normalised AURC over max softmax (models with no gain count as 0) was 0.069 for max logit p-norm, 0.058 for temperature tuned on AURC, 0.037 for temperature tuned on NLL, 0.020 for raw softmax margin (Table 2). About 31% of models were not improved by any method (Section 6).
- Quote: "requiring on average less than 1 sample per class of hold-out data" (Section 6)
- Limits: vision models with 100 to 1,000 classes; ranking metric, not certified coverage.
- Use here: add p-norm and tuned temperature to the score comparison.
- Verdict: test
- Checked: corrected (2026-12-28)

### [2302.11874] What Can We Learn From The Selective Prediction And Uncertainty Estimation Performance Of 523 Imagenet Classifiers
- Authors: Ido Galil et al.
- Date: 2023-02, ICLR 2023
- Link: https://arxiv.org/abs/2302.11874
- Licence: CC BY 4.0
- Read: sections 1, 2 (parts)
- Setting: 523 pretrained ImageNet models.
- Finding: temperature scaling generally improves AUROC and selective performance as well as ECE (Section 1, finding 4). AURC is sensitive to accuracy (Section 2).
- Quote: "neither accuracy nor AURC reflect selective performance well enough" (Section 2)
- Limits: large vision models.
- Use here: judge scores by coverage at the target error.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [2405.05160] Selective Classification Under Distribution Shifts
- Authors: Hengyue Liang et al.
- Date: 2024-05-08, TMLR (OpenReview)
- Link: https://arxiv.org/abs/2405.05160
- Licence: CC BY 4.0
- Read: sections 1, 3, 4 (parts)
- Setting: ImageNet, image and text models, covariate and label shift.
- Finding: for EVA on in-distribution ImageNet, confidence-margin AURC was 0.16 against 3.20 for max softmax at coverage level 0.1, and 2.39 against 3.38 at level 1 (Table 3, units 0.01).
- Quote: "margin-based score functions are much more preferred and reliable than SR-based scores" (Section 3)
- Limits: large pretrained models; no error certificate.
- Use here: include logit margin.
- Verdict: test
- Checked: confirmed (2026-12-28)

### [1706.04599] On Calibration of Modern Neural Networks
- Authors: Chuan Guo et al.
- Date: 2017-06, ICML 2017
- Link: https://arxiv.org/abs/1706.04599
- Licence: arXiv non-exclusive distribution licence
- Read: sections 4, 5 (parts)
- Setting: vision and NLP classifiers.
- Finding: one temperature parameter lowers ECE on most datasets without changing the predicted class (Table 1, Section 4.2).
- Quote: "temperature scaling does not affect the model's accuracy" (Section 4.2)
- Limits: ECE is not selective error.
- Use here: optional for displayed probabilities.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2306.09335] Class-Conditional Conformal Prediction with Many Classes
- Authors: Tiffany Ding et al.
- Date: 2023-06
- Link: https://arxiv.org/abs/2306.09335
- Licence: arXiv non-exclusive distribution licence
- Read: abstract, section 4 (parts)
- Setting: image datasets with 100 to 1,000 classes.
- Finding: clustering classes is preferred at about 20 to 75 calibration examples per class; per-class calibration suits about 100 or more for the rarest class (Section 4).
- Quote: "The boundaries between these regimes are not universal" (Section 4)
- Limits: set coverage, not selective error.
- Use here: supports one global threshold.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2306.06342] Distribution-free inference with hierarchical data
- Authors: Yonghoon Lee et al.
- Date: 2023-06-10
- Link: https://arxiv.org/abs/2306.06342
- Licence: arXiv non-exclusive distribution licence
- Read: sections 1, 2 (parts)
- Setting: grouped data, prediction sets.
- Finding: hierarchical conformal prediction gives marginal coverage for a new group under hierarchical exchangeability (Theorem 1).
- Quote: "standard notions of exchangeability may not hold" (abstract)
- Limits: coverage for sets, not the error among accepted rows; assumes exchangeable groups, not drift.
- Use here: background; a payee-level bound is open work.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2603.08907] Cross-Domain Uncertainty Quantification for Selective Prediction: A Comprehensive Bound Ablation with Transfer-Informed Betting
- Authors: Abhinaba Basu
- Date: 2026-03-09
- Link: https://arxiv.org/abs/2603.08907
- Licence: CC BY 4.0
- Read: abstract, sections 2, 3 (parts), Table 2
- Setting: intent classification; calibration from 134 to 11,250 rows.
- Finding: with 134 calibration rows at 0.10, guaranteed coverage was 3.4% for CP with fixed sequence and 18.5% for WSR (Table 2). The risk bounded is P(wrong and accepted) (Definition 1).
- Quote: "the probability that a randomly drawn query is both cached and misclassified" (Definition 1)
- Limits: not the selective error we need; single author preprint.
- Use here: warning to state which risk is bounded.
- Verdict: does not transfer
- Checked: corrected (2026-12-28)

### [2006.01862] Consistent Estimators for Learning to Defer to an Expert
- Authors: Hussein Mozannar et al.
- Date: 2020-06-02
- Link: https://arxiv.org/abs/2006.01862
- Licence: arXiv non-exclusive distribution licence
- Read: abstract and introduction only
- Setting: joint training of a classifier and a deferral rule against a specific expert.
- Finding: the gain comes from adapting to where the expert is weak (Section 1); no numbers used.
- Quote: "The learned model should adapt to the underlying human expert" (Section 1)
- Limits: needs expert predictions on training rows; our reviewer is treated as correct.
- Use here: none.
- Verdict: does not transfer
- Checked: confirmed (2026-12-28)

### [1901.09192] SelectiveNet: A Deep Neural Network with an Integrated Reject Option
- Authors: Yonatan Geifman et al.
- Date: 2019-01-26, ICML 2019
- Link: https://arxiv.org/abs/1901.09192
- Licence: arXiv non-exclusive distribution licence
- Read: abstract, one results section
- Setting: CIFAR-10 and other image tasks; trained reject head per target coverage.
- Finding: Table 1 shows realised coverage can miss the trained target (average violation 3.63 points for SelectiveNet, 11.98 for softmax response with a threshold set on training data; CIFAR-10).
- Quote: "none taken" (Table 1)
- Limits: needs retraining per coverage; large image data.
- Use here: not worth the complexity.
- Verdict: does not transfer
- Checked: corrected (2026-12-28)

### [2407.01032] Overcoming Common Flaws in the Evaluation of Selective Classification Systems
- Authors: Jeremias Traub et al.
- Date: 2024-07
- Link: https://arxiv.org/abs/2407.01032
- Licence: arXiv non-exclusive distribution licence
- Read: abstract only
- Setting: 6 datasets, 13 confidence scores.
- Finding: proposes AUGRC and says it changes score rankings on 5 of 6 datasets (abstract).
- Quote: "current approaches fail to meet them" (abstract)
- Limits: a benchmarking metric, not a threshold rule.
- Use here: report it beside coverage at target if cheap.
- Verdict: background
- Checked: confirmed (2026-12-28)

## Searched but not used

- 2010.09875 (ensembles and augmentation harm calibration): only the abstract was seen; about calibration of ensembles, not the accept rule.
- Chow 1970 and El-Yaniv and Wiener 2010 (classic reject option): not opened.
- WSR betting paper (Waudby-Smith and Ramdas): not opened; described here only through 2606.15153.
- A binomial bound for payee-clustered selective error: we did not find or open a source; open gap.
