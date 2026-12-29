# How large labs train, and what transfers

## What this stream concludes
1. Seeds move results, so one run is not evidence. Tulu 3 70B SFT averaged 70.0, 71.8 and 72.6 across three seeds (Table 14). Olmo 3 measures evaluation spread from 3 runs of 14 models. Confidence: high. [2411.15124, 2512.13961] Implication: run at least 3 seeds per candidate, keep a change only if it beats seed and split spread, and report paired per-row differences.
2. Change one thing at a time against a fixed baseline, fix the eval before training, and keep a part of the eval that no decision ever looks at. Tulu 3 split its suite into development and unseen halves and did not look at unseen scores while building. Confidence: high (as practice). [smol-playbook, 2411.15124, marin] Implication: the sealed rows stay sealed, choices are made on train+tune only, and the decision rule is written before the run.
3. Data work beats recipe work, but only per ablation on the target metric. Model-based filtering was key in DCLM (Table 4), individual dedup helped and global dedup helped little in FineWeb (Figures 3 and 5), and special math data gave large gains in SmolLM2 (Figure 1). Confidence: high for pretraining, medium as an analogy. [2406.11794, 2406.17557, 2502.02737] Implication: audit labels, group near-duplicate payees, and test each data source by adding or removing it.
4. Reinforcement learning is a poor first bet for closed-label classification. In GTA Table 2, GRPO is below plain SFT on all 12 model and dataset pairs, and GTA (SFT plus RL) beats SFT by only 0.1 to 1.3 accuracy points, with no seeds that I found. Confidence: medium (one paper). [2509.12108, 2504.13837, 2501.12948] Implication: SFT or a linear or embedding classifier is the baseline; do not build an RL stage now.
5. A learned or weak proxy reward gets gamed as optimisation grows, and RL spends more divergence than best-of-n for the same proxy gain. Confidence: medium (synthetic gold reward). [2210.10760] Implication: do not tune prompts, thresholds or recipes many times against one small tune set and then trust that set's number.
6. Decontamination is a standing step, not an afterthought. Tulu 3 and Olmo 3 match 8-grams or n-grams between training and eval data and remove hits; effects vary by benchmark. Confidence: high. [2411.15124, 2512.13961, 2502.02737] Implication: the analogue is payee leakage. Report accuracy separately for seen and unseen payees. Long n-gram rules do not work on very short texts, so match on normalised payee keys.

| Stage | What labs do | Evidence | Transfers to 1,700 rows, one 12 GB GPU? | Use here (habit) |
|---|---|---|---|---|
| Data curation and filtering | Heuristic filters, dedup, classifier filters, synthetic data | DCLM Table 4; FineWeb Fig. 3, 5 | Technique mostly no (web scale). Dedup and label checks yes | Ablate each source; audit labels |
| Tokeniser | Byte-level BPE (Qwen3); SentencePiece with split digits (Gemma 3); train-own BPE (nanochat) | Qwen3 and Gemma 3 reports | No. Use the model's tokeniser | Test text normalisation (digits, references) as a choice |
| Pre-training | Scale laws, staged mixes, annealing | Chinchilla; SmolLM2; Qwen3 S1 to S3 | No | Start from a pretrained model |
| Mid-training | Domain-heavy continued pretraining, candidate mixes, decontamination | Olmo 3 Table 6, sec. 3.5 | Weak. Unlabelled bank text might allow domain adaptation; no evidence here | Try only if a cheap baseline stalls |
| SFT | Curated mixes, per-dataset ablations, learning-rate sweep, several seeds | Olmo 3 Table 18; Tulu 3 Table 14; InstructGPT about 13k prompts | Yes. This is the main lever | Small fixed sweep, 3+ seeds |
| Preference tuning | DPO; chosen/rejected pairs with a clear quality gap | DPO; Olmo 3 sec. 4.3; SmolLM2 | Weak. A single correct label makes pairs mostly redundant with cross-entropy (my inference) | Skip |
| RL with verifiable rewards | GRPO with checkable answers | DeepSeekMath; Qwen3; R1; GTA Table 2 | Runs technically on small models (not tested here); no good evidence of gain for this task | Skip; keep the habit of exact, rule-checkable metrics |
| Distillation | Large teacher outputs train small student | R1 Tables 15, 16; Gemma 3 | Possible: teacher labels for unlabelled rows. Not tested here | Test only with human spot checks and no eval rows |
| Merging / souping | Average weights of runs or checkpoints | Olmo 3; Tulu 3 Table 14 | Cheap to try; gain not reliable | Optional, after seeds; same-base runs only |
| Evaluation | Suites, dev and unseen splits, avg@k for small evals | Tulu 3 sec. 7; playbook | Yes, as habit | Seeds, intervals, sealed test |
| Decontamination | n-gram matching against all eval sets | Tulu 3 sec. 3.2; Olmo 3 sec. 3.5.3 | Yes, adapted | Payee-group splits and leak report |
| Ablation discipline | One variable, baseline updated on success, low-noise metrics | Playbook; DCLM Table 12 | Yes, fully | Adopt as tool default |
| Quantisation at release | Quantisation-aware finetune, about 5,000 steps | Gemma 3 sec. 2.3 | Habit yes | Evaluate the exact quantised file that ships |

## Conflicts between sources
1. Model merging. Olmo 3 32B gained from merging two seeds (math +2.9 and +1.6 over the two parents); the 7B model did not; Tulu 3 found the best soup no better than the best seed (Table 14). Likely cause: model size, stage and seed spread. Experiment: 5 SFT seeds, compare best, mean and weight average on grouped cross-validation. Do not pick the best seed on sealed rows.
2. DPO against PPO. The DPO paper reports DPO ahead on summarisation (about 61% against 57% win rate). Tulu 3 found untuned PPO slightly below DPO at much higher cost. These mostly agree, but neither is about classification. No experiment needed unless preference tuning is proposed.
3. RL ceiling. GTA says SFT plus RL beats SFT. The RLVR study (math, code, visual) says RL mostly sharpens what the base model can already do, and GTA's own GRPO rows lose to SFT. Likely cause: GTA adds a reasoning step and SFT loss; margins are small and seeds are not reported. Experiment: SFT only, with and without a short rationale field, 3 seeds, paired test on tune folds. No RL needed for that first test.

A note on size (my calculation, not from a source): at 90% accuracy on 700 rows the binomial standard error is about 1.1 points. Many gains reported above are smaller than that.

## Sources

### [2512.13961] Olmo 3
- Authors: Team Olmo (Ai2)
- Date: 2025-12
- Link: https://arxiv.org/abs/2512.13961
- Licence: CC BY 4.0
- Read: sections 3.5, 4.2, 4.3 and appendix parts (searched, not full)
- Setting: open 7B and 32B models, all stages
- Finding: decontamination changed some benchmarks and not others (sec. 3.5.4). Two-seed merge helped 32B but not 7B (sec. 3.5.4). The authors say each thinking SFT dataset was generally helpful on at least one eval (Table 18). Eval variance is bucketed from 3 runs of 14 models (sec. 4.1.1).
- Quote: "Performance is sometimes, but not always, inflated by contamination." (Section 3.5.4)
- Limits: web and reasoning scale.
- Use here: per-source ablation and measured eval noise.
- Verdict: adopt (habits)
- Checked: corrected (2026-12-28)

### [2411.15124] Tulu 3: Pushing Frontiers in Open Language Model Post-Training
- Authors: Lambert et al.
- Date: 2024-11
- Link: https://arxiv.org/abs/2411.15124
- Licence: CC BY 4.0
- Read: sections on decontamination, seeds, PPO against DPO, unseen suite
- Setting: post-training Llama 3.1 8B and 70B
- Finding: 8B seeds gave 59.8 to 60.1, 70B seeds 70.0 to 72.6 (Table 14). Contamination is flagged at more than 50% 8-gram token overlap per test item (sec. 3.2). Unseen evals mostly confirmed data choices, with some overfit to the development evals, including math and instruction following (appendix, Table 32 and Figure 24).
- Quote: "SFT performance noticeably varies based on the seed, highlighting the importance of multiple training runs" (Random Seeds and Model Soups)
- Limits: average benchmark score, not class accuracy.
- Use here: development and unseen split, seeds.
- Verdict: adopt
- Checked: corrected (2026-12-28)

### [2502.02737] SmolLM2: When Smol Goes Big -- Data-Centric Training of a Small Language Model
- Authors: Ben Allal et al.
- Date: 2025-02
- Link: https://arxiv.org/abs/2502.02737
- Licence: CC BY 4.0
- Read: sections 3 to 5 (searched)
- Setting: 135M to 1.7B models from scratch
- Finding: data ablations used identical 1.7B models (sec. 3.1). FineMath4+ gave about 2x GSM8K and 6x MATH over InfiMM-WebMath (Figure 1). Smaller models needed their own data ablations (section on smaller models).
- Quote: none
- Limits: pretraining.
- Use here: re-test data choices for each model size.
- Verdict: background
- Checked: corrected (2026-12-28)

### [smol-playbook] The Smol Training Playbook
- Authors: Hugging Face TB team
- Date: not checked (SmolLM3 era)
- Link: https://huggingface.co/spaces/HuggingFaceTB/smol-training-playbook
- Licence: CC BY 4.0 (LICENSE file of the Space)
- Read: sections on ablations and post-training evaluation (searched)
- Setting: SmolLM3 3B
- Finding: test changes on a baseline and fold in winners; prefer low-noise metrics; for evals under about 2k items, sample several times and average; talk to intermediate models ("vibe testing"), which caught a data bug.
- Quote: "Change only one variable per ablation, while keeping everything else constant." (Ablation Setup)
- Limits: avg@k reduces sampling noise only, not the noise of a small item set.
- Use here: ablation defaults and a read-the-errors step.
- Verdict: adopt
- Checked: corrected (2026-12-28)

### [2509.12108] GTA: Supervised-Guided Reinforcement Learning for Text Classification with Large Language Models
- Authors: Min Zeng et al.
- Date: 2025-09
- Link: https://arxiv.org/abs/2509.12108
- Licence: arXiv non-exclusive
- Read: sections 4 to 6, Tables 1 to 3
- Setting: SST-5 (5 classes, 8,544 train), Amazon/MASSIVE scenario (18, 11,514), Emotion (6, 16,000), BBC News (5, 1,225); 3B to 4B models
- Finding: accuracy SFT / GRPO / GTA (Table 2). Qwen2.5: SST-5 60.72/58.60/61.58, Amazon 91.96/90.82/92.47, Emotion 91.35/82.50/92.45, BBC 97.70/95.40/98.50. Qwen3: 61.67/59.28/61.95, 92.57/90.55/92.87, 92.20/84.55/92.95, 97.70/94.90/97.90. Llama3.2: 59.91/56.33/61.18, 91.69/84.13/92.84, 93.00/74.40/93.30, 97.40/91.30/97.50. Replacing the supervised guess with RL lowered SST-5 accuracy (Table 3).
- Quote: none
- Limits: no seeds or intervals found; authors note no label cleaning and only 3B to 4B models; no comparison with encoder classifiers in Table 2; reasoning output costs more at inference.
- Use here: evidence that GRPO alone should not be the first choice.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2504.13837] Does Reinforcement Learning Really Incentivize Reasoning Capacity in LLMs Beyond the Base Model?
- Authors: Yue et al.
- Date: 2025-04
- Link: https://arxiv.org/abs/2504.13837
- Licence: CC BY 4.0
- Read: sections 1, 2, discussion (searched)
- Setting: RLVR models against base models on math, code, visual tasks; pass@k
- Finding: RL raises sampling efficiency but the base model matches or passes it at large k.
- Quote: "current training rarely elicit fundamentally new reasoning patterns" (Abstract/introduction)
- Limits: not classification; pass@k is not a deployment metric.
- Use here: do not expect RL to add knowledge of payees.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2505.09388] Qwen3 Technical Report
- Authors: Qwen Team
- Date: 2025-05
- Link: https://arxiv.org/abs/2505.09388
- Licence: arXiv non-exclusive
- Read: sections 2, 3, 4 (searched)
- Setting: 36T-token pretraining, four-stage post-training
- Finding: three pretraining stages (sec. 3.2). The long-CoT cold-start data is filtered for verifiability, errors, repetition and similarity to validation items (sec. 4.1); reasoning RL used 3,995 query-verifier pairs with GRPO (sec. 4).
- Quote: none
- Limits: the pairs may be enough only because the base and teacher models are very strong (our inference).
- Use here: filter training rows against validation items.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2501.12948] DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning
- Authors: DeepSeek-AI
- Date: 2025-01
- Link: https://arxiv.org/abs/2501.12948
- Licence: arXiv non-exclusive
- Read: appendix F and G (searched)
- Setting: RL reasoning and distillation
- Finding: a distilled 32B model beat a 32B model trained with large-scale RL on all listed benchmarks (Table 16). Unsuccessful attempts are reported (G.2).
- Quote: "smaller models relying on the large-scale RL mentioned in this paper require enormous computational power and may not even achieve the performance of distillation." (Appendix F.1)
- Limits: reasoning tasks.
- Use here: if a stronger model is available, teacher labelling is a better bet than RL.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2203.15556] Training Compute-Optimal Large Language Models (Chinchilla)
- Authors: Hoffmann et al.
- Date: 2022-03
- Link: https://arxiv.org/abs/2203.15556
- Licence: arXiv non-exclusive
- Read: introduction and section 3 (searched)
- Setting: over 400 models, 70M to 16B parameters
- Finding: compute-optimal training scales parameters and tokens equally (introduction).
- Quote: none
- Limits: pretraining loss only.
- Use here: none directly; the habit is to fit small cheap runs before a big one.
- Verdict: does not transfer
- Checked: confirmed (2026-12-28)

### [2406.11794] DataComp-LM: In search of the next generation of training sets for language models
- Authors: Li et al.
- Date: 2024-06
- Link: https://arxiv.org/abs/2406.11794
- Licence: CC BY 4.0
- Read: sections 3, 4, appendix tables (searched)
- Setting: fixed recipe, vary only data
- Finding: fastText model filtering beat other filters (Table 4). Dataset ranking held across 5 hyperparameter settings, though gaps changed (Table 12). Uses 22 low-variance tasks as the core score (sec. 3).
- Quote: none
- Limits: pretraining.
- Use here: fix the recipe, compare data; check ranking under another setting.
- Verdict: adopt (habit)
- Checked: corrected (2026-12-28)

### [2406.17557] The FineWeb Datasets: Decanting the Web for the Finest Text Data at Scale
- Authors: Penedo et al.
- Date: 2024-06
- Link: https://arxiv.org/abs/2406.17557
- Licence: CC BY 4.0
- Read: section 3 and appendix D (searched)
- Setting: 1.71B ablation models differing only in data
- Finding: per-snapshot dedup improved scores; global dedup helped little and removed data that was not worse (Figures 3 to 5).
- Quote: none
- Limits: web text. Repeat payees are real signal and may match production frequency.
- Use here: deduplicate for splitting and leak checks; test, do not assume, dedup for training.
- Verdict: test
- Checked: corrected (2026-12-28)

### [2305.18290] Direct Preference Optimization: Your Language Model is Secretly a Reward Model
- Authors: Rafailov et al.
- Date: 2023-05
- Link: https://arxiv.org/abs/2305.18290
- Licence: CC BY 4.0
- Read: section 6 (searched)
- Setting: sentiment, summarisation, dialogue
- Finding: about 61% win rate against 57% for PPO on TL;DR summaries (sec. 6).
- Quote: none
- Limits: open-ended generation; judged by GPT-4.
- Use here: none for single-label classification.
- Verdict: does not transfer
- Checked: corrected (2026-12-28)

### [2203.02155] Training language models to follow instructions with human feedback (InstructGPT)
- Authors: Ouyang et al.
- Date: 2022-03
- Link: https://arxiv.org/abs/2203.02155
- Licence: arXiv non-exclusive
- Read: sections 3 to 5 (searched)
- Setting: instruction following, labeller demonstrations and rankings
- Finding: about 13k SFT, 33k reward-model and 31k PPO prompts (sec. 3, Table 6). Held-out labellers preferred the models at about the same rate as training labellers.
- Quote: none
- Limits: much larger data and different task.
- Use here: check against labels from a person who did not set the training labels.
- Verdict: background
- Checked: corrected (2026-12-28)

### [2402.03300] DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models
- Authors: Shao et al.
- Date: 2024-02
- Link: https://arxiv.org/abs/2402.03300
- Licence: arXiv non-exclusive
- Read: abstract, introduction, GRPO method (searched)
- Setting: math, 7B
- Finding: GRPO drops the critic and moved GSM8K from 82.9% to 88.2% and MATH from 46.8% to 51.7% (introduction).
- Quote: none
- Limits: multi-step math, not one-token labels.
- Use here: none now.
- Verdict: does not transfer
- Checked: corrected (2026-12-28)

### [2210.10760] Scaling Laws for Reward Model Overoptimization
- Authors: Gao et al.
- Date: 2022-10
- Link: https://arxiv.org/abs/2210.10760
- Licence: arXiv non-exclusive
- Read: sections 3, 4 (searched)
- Setting: synthetic gold reward model; RL and best-of-n against proxy reward models
- Finding: true reward rises then can fall as optimisation against the proxy grows; RL is far less KL-efficient than best-of-n (sec. 3).
- Quote: none
- Limits: synthetic labels; reward models, not classifiers.
- Use here: limit how often any tune set drives a choice.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2503.19786] Gemma 3 Technical Report
- Authors: Gemma Team
- Date: 2025-03
- Link: https://arxiv.org/abs/2503.19786
- Licence: CC BY 4.0
- Read: sections 2, 3, 6 (searched)
- Setting: 1B to 27B multimodal models
- Finding: post-training is distillation plus an RL phase; eval sets are decontaminated; quantisation-aware training runs typically 5,000 steps (sec. 2).
- Quote: none
- Limits: no ablations usable at our scale.
- Use here: measure after quantisation.
- Verdict: background
- Checked: confirmed (2026-12-28)

### [2406.04244] Benchmark Data Contamination of Large Language Models: A Survey
- Authors: Xu et al.
- Date: 2024-06
- Link: https://arxiv.org/abs/2406.04244
- Licence: arXiv non-exclusive
- Read: introduction and section 2 (searched)
- Setting: survey
- Finding: contamination ranges from semantic to label-level exposure; the more abstract forms are harder to detect and prevent (sec. 2).
- Quote: none
- Limits: about public benchmarks, not private rows.
- Use here: exact-match checks are not enough; same payee with a new reference is still a leak.
- Verdict: background
- Checked: corrected (2026-12-28)

### [marin] Marin documentation and site
- Authors: marin-community
- Date: not checked
- Link: https://marin.readthedocs.io/en/latest/explanations/eval-policy/
- Licence: Apache-2.0 (marin-community/marin repository)
- Read: eval policy page, seed-repeats page, home page
- Setting: open model development
- Finding: eval policies freeze benchmarks, baselines, settings and thresholds with hashes of inputs and commit; extra training seeds are published.
- Quote: none
- Limits: documentation, not a study.
- Use here: each run record should carry data hash, config, commit and a frozen eval version.
- Verdict: adopt
- Checked: corrected (2026-12-28)

### [nanochat] nanochat README
- Authors: A. Karpathy
- Date: not checked
- Link: https://github.com/karpathy/nanochat
- Licence: MIT
- Read: README (searched)
- Setting: single GPU node, all stages in minimal code
- Finding: covers tokeniser, pretraining, finetuning and evaluation in one harness, with a bits-per-byte and CORE score check.
- Quote: none
- Limits: pretraining from scratch; no claim used here.
- Use here: keep the pipeline short enough to read.
- Verdict: background
- Checked: corrected (2026-12-28)

## Searched but not used
- Full DeepSeek-R1 main text, Gemma 3 benchmarks, Qwen3 results tables: not needed for these questions.
- Playbook pages on architecture, infrastructure and long context: do not apply.
- Other contamination surveys: not opened.
- Marin experiment reports and nanochat discussions: not opened.
