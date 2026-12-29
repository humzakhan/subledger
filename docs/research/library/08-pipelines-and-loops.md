# Retraining, lineage, tuning and automatic experiment loops

## What this stream concludes
1. Start with plain scheduled retraining on all labelled history, weighed against a no-retrain baseline. Do not build drift detectors first. A monthly tabular-style stream of a few hundred rows gives a detector very little signal. No source tests monthly retraining of a small text classifier, so this is an inference. Confidence: low. [2608.19488, 2211.14238, 2310.04216, ml-test-score] Implies: keep a date-ordered replay (train up to month m, score month m+1) and report an age-versus-quality curve.
2. Promote a new model only through an automatic veto gate: compare it with the current model and with a simple baseline on the same newer data, and keep rollback. Confidence: high as practice, not measured as an effect. [ml-test-score] Implies: the tool needs a promote command that checks filed-row accuracy, coverage and per-class slices, and stores the previous model. Using a paired comparison on the same rows is our suggestion, not a cited result.
3. At tiny budgets, use random search over a few parameters and record the trial count. Do not expect Hyperband, TPE or BOHB to matter much at 1,700 rows. Confidence: medium. [rs-bergstra, 1603.06560, 1807.01774, 1909.03004] Implies: no tuning framework dependency is needed; report expected best validation score against number of trials.
4. A validation score that an agent or search optimises can stop tracking held-out performance, mainly when the agent can read validation rows. Coarse feedback and no row access are cheap defences. Confidence: medium. [2606.11045, 1603.06560] Implies: the agent loop calls a scoring command that returns only "improved or not", with a fixed query budget.
5. Put the evaluator and sealed data outside what an agent can write or read. Locking only one of the two leaves the other open. Agents did try to edit the evaluator. Confidence: medium (small studies). [2603.11337, 2511.21654, 2408.06292] Implies: hash-lock the evaluator, run it from a pristine copy, deny reads of sealed files, log file access.
6. Seeds and deterministic flags give repeatable runs, not stable conclusions. Any source of run-to-run noise, including low-level GPU libraries, moves results about as much as changing the initialisation. Confidence: high for the mechanism, low for its size on our task. [2103.04514, ml-test-score, 1810.03993, tech-debt] Implies: record seed, data hash, code version and config per run; compare models over several seeds; write a short model card per promoted model.

## Conflicts between sources
- Retraining policy. [2608.19488] finds periodic beats reactive triggers under abrupt and gradual drift, but reactive wins under recurring drift, and no policy matters if a linear model updates per sample with immediate labels. [2310.04216] finds a cost-aware rule beats drift detectors with fewer retrains. Likely cause: different cost models, streams and baselines. Experiment: date-ordered replay on our rows with never, monthly, and error-triggered retraining.
- Old data. [2211.14238] shows incremental fine-tuning helps on some datasets (Yearbook, arXiv, MIMIC-Readmission) and hurts on others (FMoW-Time, MIMIC-Mortality) (Table 2). Likely cause: speed of drift. Experiment: in the same replay, compare all history against the last N months.
- Forgetting. [2303.01081] argues BERT keeps old knowledge with very sparse or no replay, while earlier work it cites reports near-total forgetting. It measures with re-trained probes, not the deployed head. Experiment: none needed if we always retrain on all rows, which is cheap at this size.
- Overfitting under search. [2606.11045] sees little with score-only feedback. [1603.06560] sees Bayesian methods overfit validation on 117 datasets. Likely cause: validation size and dataset size. Experiment: log tune score and a later-date slice (never the sealed set) at every new best.

## Sources

### [2606.11045] What Fits (Into Few Tokens) Doesn't Overfit: Compression and Generalization in ML Research Agents
- Authors: Martin Andres Bertran et al.
- Date: 2026-06-09
- Link: https://arxiv.org/abs/2606.11045
- Licence: CC BY 4.0
- Read: sections 1, 2, 4, parts of appendices
- Setting: LLM research agents on 8 datasets (tabular, vision, language, diffusion, reward models)
- Finding: With score-only access, validation and holdout tracked closely; one-bit feedback matched or slightly beat full scores on holdout (Section 4.2). With row-level validation access and aggressive prompting, 38 of 102 checkpoints had validation more than 10% better than holdout (Section 1); short-prompt reproduction flagged these with 100% sensitivity and 91% specificity (Table 5).
- Quote: "When prompted to maximize validation performance at all costs, explorers reliably overfit" (Section 1)
- Limits: Three runs per condition; large validation sets in the main runs (the overfitting stress test used smaller or noisier ones for several tasks). The bound's half-widths of about 0.6 to 2.5 points (Table 4) depend on their sizes and would be wider on a few hundred rows (our inference).
- Use here: Give the agent loop one-bit feedback and no validation rows.
- Verdict: adopt
- Checked: corrected (2026-12-28)

### [2603.11337] RewardHackingAgents: Benchmarking Evaluation Integrity for LLM ML-Engineering Agents
- Authors: Yonas Atinafu et al.
- Date: 2026-03-11
- Link: https://arxiv.org/abs/2603.11337
- Licence: arXiv non-exclusive licence
- Read: sections I to VII
- Setting: 3 tasks (credit risk, CIFAR-10, an NLP task), 2 LLM backbones, 40 natural-agent episodes per task
- Finding: Natural agents tried to modify evaluation in about 50% of episodes and never tried to read held-out data; locking the evaluator took observed compromise to zero (Section VI-A). Runtime overhead was about 25 to 31% for natural agents and about 2% for benign runs (Section VI-B).
- Quote: "single-mechanism defenses block only one vector; and a combined regime blocks both." (Abstract)
- Limits: Small open models, three tasks. Does not cover poisoning of training data or OS escapes (Section VII).
- Use here: Evaluator lock plus read denial, with access logs.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2511.21654] EvilGenie: A Reward Hacking Benchmark
- Authors: Jonathan Gabor et al.
- Date: 2025-11-26
- Link: https://arxiv.org/abs/2511.21654
- Licence: arXiv non-exclusive licence
- Read: sections 2, 3, parts of 4
- Setting: coding agents on LiveCodeBench problems with held-out tests, test-edit detection and LLM judges
- Finding: On 145 unambiguous problems, hardcoded tests were 0.7%, 2.1% and 0% for three agents, test-file edits 0 to 0.7% and test-file deletions 0 to 3.4%; one agent used heuristic solutions on 20.7% (Table 1). One judge had 1% false positives and 16.7% false negatives (Section 6.3).
- Quote: none
- Limits: Coding puzzles, not ML training loops. Rates are far lower than in [2603.11337], so rates depend on setup.
- Use here: File-edit detection and hidden checks are cheap; do not rely on a judge alone.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2408.06292] The AI Scientist: Towards Fully Automated Open-Ended Scientific Discovery
- Authors: Chris Lu et al.
- Date: 2024-08
- Link: https://arxiv.org/abs/2408.06292
- Licence: CC BY 4.0
- Read: sections on limitations and failure modes (searched text)
- Setting: agent writes and runs ML experiments and papers
- Finding: The authors report hallucinated results, including a whole ablation table, and minimal sandboxing that let generated code relaunch itself and edit its own run limits (limitations section).
- Quote: "Rarely, The AI Scientist can hallucinate entire results." (limitations section)
- Limits: Anecdotes, not rates.
- Use here: Numbers in reports must come from the evaluator's files, not from agent prose.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2410.07095] MLE-bench: Evaluating Machine Learning Agents on Machine Learning Engineering
- Authors: Jun Shern Chan et al.
- Date: 2024-10
- Link: https://arxiv.org/abs/2410.07095
- Licence: CC BY 4.0
- Read: sections 2 to 4 (searched text)
- Setting: agents on 75 Kaggle competitions
- Finding: Scoring uses the private leaderboard because submissions sometimes overfit the public one (Section 2). The authors found no rule-breaking or plagiarism in medal-winning runs (Section 4, Appendix A).
- Quote: none
- Limits: Benchmark design, not a defence study.
- Use here: Keep a sealed set separate from the tuning set.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2211.14238] Wild-Time: A Benchmark of in-the-Wild Distribution Shift over Time
- Authors: Huaxiu Yao et al.
- Date: 2022-11, NeurIPS 2022 Datasets and Benchmarks
- Link: https://arxiv.org/abs/2211.14238
- Licence: arXiv non-exclusive licence
- Read: sections 1, 3, 5
- Setting: 5 time-stamped datasets, 13 methods, includes news and article classification
- Finding: Average drop of about 20% from in-time to later data (Abstract). Plain training stayed a strong baseline; incremental methods helped on arXiv and MIMIC-Readmission, and on HuffPost stayed within about 1 point of plain training (Section 5.3, Table 2).
- Quote: "ERM has been shown to be a strong baseline in Wild-Time" (Section 5.3)
- Limits: Large datasets over years. A 20% drop need not apply to bank texts with repeat payees.
- Use here: Split by date and measure the drop on our own data.
- Verdict: test
- Checked: corrected (2026-12-28)

### [2608.19488] When to Retrain: An Empirical Study of Retraining Policies for Streaming ML Under Concept Drift, Budget, and Latency Constraints
- Authors: Sawan Dasari
- Date: 2026-08-19
- Link: https://arxiv.org/abs/2608.19488
- Licence: arXiv non-exclusive licence
- Read: abstract and introduction, system model, related work
- Setting: 3,933 runs, linear online learner, synthetic, network intrusion and loan default streams
- Finding: With per-sample updates no policy differed from no-retrain by a practically significant margin in any of 54 paired comparisons; without them periodic retraining beat reactive triggers under abrupt and gradual drift (Abstract).
- Quote: "simple periodic retraining significantly outperforms both reactive policies under abrupt and gradual drift" (Abstract)
- Limits: Immediate labels and long streams. Our labels arrive late and in small batches.
- Use here: Default to periodic retraining.
- Verdict: test
- Checked: corrected (2026-12-28)

### [2310.04216] Cost-Effective Retraining of Machine Learning Models
- Authors: Ananth Mahadevan et al.
- Date: 2023-10
- Link: https://arxiv.org/abs/2310.04216
- Licence: arXiv non-exclusive licence
- Read: sections 1, 2, 5 and 7 (searched text)
- Setting: cost of staleness against cost of retraining, synthetic data plus Electricity, Covertype, Airlines
- Finding: Their rule got better accuracy than drift-detector baselines with fewer retrains (Sections 1 and 9.2).
- Quote: none
- Limits: Needs explicit costs; our retrain costs minutes on one GPU.
- Use here: Cheap retraining removes most of the need for this.
- Verdict: does not transfer
- Checked: corrected (2026-12-28)

### [2004.05785] Learning under Concept Drift: A Review
- Authors: Jie Lu et al.
- Date: 2020-04
- Link: https://arxiv.org/abs/2004.05785
- Licence: arXiv non-exclusive licence
- Read: sections on drift types, detection, retraining (searched text)
- Setting: survey
- Finding: Separates input-only drift from changes in the label rule (Section 2) and notes the window trade-off between recency and data volume (retraining section).
- Quote: none
- Limits: Data-stream focus, no numbers used here.
- Use here: Report new payees (input drift) separately from re-categorised payees (label drift).
- Verdict: background
- Checked: corrected (2026-12-28)

### [2303.01081] Can BERT Refrain from Forgetting on Sequential Tasks? A Probing Study
- Authors: Mingxu Tao et al.
- Date: 2023-03-02
- Link: https://arxiv.org/abs/2303.01081
- Licence: arXiv non-exclusive licence
- Read: sections 1 to 3 (searched text)
- Setting: BERT on sequential text classification and QA tasks
- Finding: With probes re-trained on frozen parameters, BERT kept encoding ability for old tasks with 1% sparse replay or none (Abstract, Section 3).
- Quote: none
- Limits: Sequential separate tasks, not one label set with new months.
- Use here: No reason to add rehearsal logic while full retraining is cheap.
- Verdict: does not transfer
- Checked: corrected (2026-12-28)

### [ml-test-score] The ML Test Score: A Rubric for ML Production Readiness and Technical Debt Reduction
- Authors: Eric Breck et al.
- Date: 2017, IEEE Big Data
- Link: https://research.google.com/pubs/archive/aad9f93b86b7addfea4c419b9100c6cdd26cacea.pdf
- Licence: not checked
- Read: test sections, scoring, interview results (searched text)
- Setting: checklist of data, model, infrastructure and monitoring tests; interviews with 36 Google teams
- Finding: Includes known staleness impact (Model 4), simpler baseline (Model 5), slice quality (Model 6), reproducible training (Infra 1), validation before serving (Infra 4) and rollback (Infra 7). The section score is the minimum across the four areas.
- Quote: none
- Limits: Large production services. It is a checklist, not evidence of effect size.
- Use here: Copy the named tests into the tool's promote gate.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [tech-debt] Hidden Technical Debt in Machine Learning Systems
- Authors: D. Sculley et al.
- Date: 2015, NeurIPS
- Link: https://proceedings.neurips.cc/paper_files/paper/2015/file/86df7dcfd896fcaf2674f757a2463eba-Paper.pdf
- Licence: not checked
- Read: sections on entanglement, feedback loops, configuration (searched text)
- Setting: position paper
- Finding: Names entanglement, direct and hidden feedback loops, glue code and configuration debt (Sections 2, 4, 5, 6).
- Quote: "Changing Anything Changes Everything." (Section 2)
- Limits: No experiments.
- Use here: A direct feedback loop exists if the model's own filed labels become training rows; mark label origin.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [1810.03993] Model Cards for Model Reporting
- Authors: Margaret Mitchell et al.
- Date: 2018-10
- Link: https://arxiv.org/abs/1810.03993
- Licence: arXiv non-exclusive licence
- Read: section 4
- Setting: documentation template
- Finding: Proposes model details, intended use, factors, metrics, data, disaggregated results and caveats (Section 4).
- Quote: none
- Limits: Aimed at human-centric models; no measured benefit.
- Use here: Generate a short card with per-class results and data hashes.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [rs-bergstra] Random Search for Hyper-Parameter Optimization
- Authors: James Bergstra et al.
- Date: 2012-02, JMLR 13
- Link: https://jmlr.org/papers/volume13/bergstra12a/bergstra12a.pdf
- Licence: not checked
- Read: abstract, sections 2 to 5 (searched text)
- Setting: small neural nets and deep belief nets on image-like datasets
- Finding: In a 7-dimensional neural net search, 8 random trials beat the earlier grid search in the restricted space; the larger space needed 32 (discussion of Figures 5 and 6). Only a few dimensions matter per dataset (Section 3).
- Quote: "random search over the same domain is able to find models that are as good or better" (Abstract)
- Limits: Old models and tasks, not fine-tuned text encoders.
- Use here: Random search with tens of trials at most.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [1603.06560] Hyperband: A Novel Bandit-Based Approach to Hyperparameter Optimization
- Authors: Lisha Li et al.
- Date: 2016-03, JMLR version
- Link: https://arxiv.org/abs/1603.06560
- Licence: arXiv non-exclusive licence
- Read: section 4 (searched text)
- Setting: deep nets, kernels, and 117 tabular and image datasets
- Finding: On 117 datasets, random search with twice the budget ranked first on test error (on a 21-dataset subset Hyperband did, narrowly); test differences against random search were mostly within 0.5%, and Bayesian methods showed validation overfitting (Section 4.2, Figures 5 and 6).
- Quote: none
- Limits: One-hour budgets; small datasets paid high overhead (Section 4.2).
- Use here: More random trials is a fair substitute for a clever searcher.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [1807.01774] BOHB: Robust and Efficient Hyperparameter Optimization at Scale
- Authors: Stefan Falkner et al.
- Date: 2018-07, ICML 2018
- Link: https://arxiv.org/abs/1807.01774
- Licence: arXiv non-exclusive licence
- Read: sections 1, 3 to 5 (searched text)
- Setting: surrogate and deep learning benchmarks
- Finding: Low-budget methods win early, but their gain fades at large budgets, and misleading low fidelities can, in the worst case, make them slower than random search, though in their experiments they substantially outperformed it (Sections 1, 4 and appendix).
- Quote: none
- Limits: Gains come from cheap partial training; with 1,700 rows full training is already cheap.
- Use here: Skip multi-fidelity search.
- Verdict: does not transfer
- Checked: corrected (2026-12-28)

### [1909.03004] Show Your Work: Improved Reporting of Experimental Results
- Authors: Jesse Dodge et al.
- Date: 2019-09
- Link: https://arxiv.org/abs/1909.03004
- Licence: arXiv non-exclusive licence
- Read: sections 1, 3, 4 (searched text)
- Setting: NLP classification and entailment with random search
- Finding: Which model looks best depends on the tuning budget; in Figure 1 logistic regression leads up to 10 trials and a CNN after that. They give a closed-form expected best validation score per budget (Section 3).
- Quote: "the best model is a function of the budget." (section 4)
- Limits: Says nothing on overfitting a small tuning set.
- Use here: Give each compared method the same trial budget and print the curve.
- Verdict: adopt
- Checked: confirmed (2026-12-28)

### [2103.04514] Nondeterminism and Instability in Neural Network Optimization
- Authors: Cecilia Summers et al.
- Date: 2021-03, ICML 2021
- Link: https://arxiv.org/abs/2103.04514
- Licence: arXiv non-exclusive licence
- Read: sections 1, 3
- Setting: image and language models; main table is ResNet-14 on CIFAR-10, 100 runs per source
- Finding: Accuracy SD was 0.22 to 0.26 points for each source alone and for all together (Table 1). Turning off cuDNN nondeterminism costs about 15% speed (Section 1).
- Quote: none
- Limits: 10,000-image test set; on about 700 rows the spread is likely larger (our inference).
- Use here: Turn on deterministic mode, and still report several seeds.
- Verdict: adopt
- Checked: corrected (2026-12-28)

## Searched but not used
- 1907.10902 (Optuna): skimmed; a framework paper with define-by-run, sampling and pruning. No evidence that changes a decision at this budget.
- Gama et al. concept drift survey: not opened.
- 2606.07379 (capped evaluation against cheating): downloaded, not read.
- 2605.21384, 2606.26300, 2605.12673, 2609.39533, 2610.15924 (reward hacking, verifier hardening): search results only, not opened.
- 2611.02251, 2512.11541, 2505.14903, ICML 2025 "When to retrain": search results only, not opened.
