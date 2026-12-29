# Research: training matchers and rerankers locally

All sources checked **2026-12-28**. Nothing was installed, trained or downloaded to disk.

Marks: **V** = VERIFIED (I read the page or API response at the URL). **I** = INFERENCE (my reasoning, arithmetic or recommendation).

"Params" is `safetensors.total` from `https://huggingface.co/api/models/<id>`. "Licence" is the model card metadata from the same response. I did not open each LICENSE file. Check the LICENSE file before shipping a default.

## 1. Candidate models

### 1.1 Rerankers that fit Apache-2.0 use (all V unless marked)

| HF id | Licence | Total params | Head | Max length | Languages | Remote code |
|---|---|---|---|---|---|---|
| [cross-encoder/ms-marco-MiniLM-L6-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2) | apache-2.0 | 22.71M | BERT seq-classification | 512 | en | no |
| [cross-encoder/ms-marco-MiniLM-L12-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L12-v2) | apache-2.0 | 33.36M | BERT seq-classification | (512, I) | en | no |
| [cross-encoder/ettin-reranker-{17m,32m,68m,150m,400m,1b}-v1](https://huggingface.co/cross-encoder/ettin-reranker-150m-v1) (May 2026) | apache-2.0 (32m, 150m, 1b checked) | 31.9M / 149.0M / 1,028M | ModernBERT + pooling + dense scoring modules (sentence-transformers) | 7,999 (150m) | en | no |
| [Alibaba-NLP/gte-reranker-modernbert-base](https://huggingface.co/Alibaba-NLP/gte-reranker-modernbert-base) | apache-2.0 | 149.61M | ModernBERT seq-classification | 8,192 | en | no |
| [ibm-granite/granite-embedding-reranker-english-r2](https://huggingface.co/ibm-granite/granite-embedding-reranker-english-r2) | apache-2.0 | 149.61M | ModernBERT seq-classification | not checked | en | no |
| [BAAI/bge-reranker-base](https://huggingface.co/BAAI/bge-reranker-base) | **mit** | 278.04M | XLM-R seq-classification | 512 (514 positions) | en, zh | no |
| [Alibaba-NLP/gte-multilingual-reranker-base](https://huggingface.co/Alibaba-NLP/gte-multilingual-reranker-base) | apache-2.0 | 305.96M | GTE seq-classification | 8,192 | 70+ | native from transformers 5.18; needed before that |
| [mixedbread-ai/mxbai-rerank-base-v2](https://huggingface.co/mixedbread-ai/mxbai-rerank-base-v2) | apache-2.0 | 494.03M | Qwen2 causal LM, two-token readout (ids 16 true / 15 false) | 32,768 positions | 100+ | no |
| [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) | apache-2.0 | 567.76M | XLM-R seq-classification | 8,192 | multilingual | no |
| [Qwen/Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B) | apache-2.0 | 595.78M | Qwen3 causal LM, "yes"/"no" readout | card says 32k; example uses 8,192 | 100+ | no (transformers >= 4.51) |
| [lightonai/LightOn-rerank-{PW,LW}-{0.8B,2B,4B}](https://huggingface.co/lightonai/LightOn-rerank-PW-0.8B) (Jul 2026) | apache-2.0 | 0.853B / 2.213B (PW) | Qwen3.5 multimodal generative | 262,144 positions (0.8B) | en, fr | no auto_map |
| [mixedbread-ai/mxbai-rerank-large-v2](https://huggingface.co/mixedbread-ai/mxbai-rerank-large-v2) | apache-2.0 | 1.544B | Qwen2 causal LM, two-token readout | 32,768 positions | 100+ | no |
| [zeroentropy/zerank-1-small-reranker](https://huggingface.co/zeroentropy/zerank-1-small-reranker) | apache-2.0 | 1.721B | Qwen3 causal LM | not checked | en | **yes** (auto_map; card says `trust_remote_code=True`) |
| [Qwen/Qwen3-Reranker-4B](https://huggingface.co/Qwen/Qwen3-Reranker-4B) | apache-2.0 | 4.022B | as 0.6B | 32k (card) | 100+ | no |
| [zeroentropy/zerank-2-reranker](https://huggingface.co/zeroentropy/zerank-2-reranker) | apache-2.0 | 4.022B | Qwen3 causal LM | not checked | en | no auto_map |
| [Qwen/Qwen3-Reranker-8B](https://huggingface.co/Qwen/Qwen3-Reranker-8B) | apache-2.0 | **8.189B** | as 0.6B | 32k (card) | 100+ | no |

- **8B and the 9B cap (I):** 8.189B is under 9B. The margin is 0.81B. Count adapters and added heads against it. It is a poor local training target (section 1.3).
- **ms-marco and ettin are relevance-trained on English web data (I).** Bank-line to ledger-entry matching is a different task. Expect to need fine-tuning.

### 1.2 Excluded or flagged (V)

| Model | Why |
|---|---|
| jinaai [v2-base-multilingual](https://huggingface.co/jinaai/jina-reranker-v2-base-multilingual) (278M), [v3](https://huggingface.co/jinaai/jina-reranker-v3) (597M), [v3.5](https://huggingface.co/jinaai/jina-reranker-v3.5) (Jul 2026), [m0](https://huggingface.co/jinaai/jina-reranker-m0) (2.44B) | **CC-BY-NC-4.0**, non-commercial. v2, v3 and m0 also need remote code. |
| [ContextualAI/ctxl-rerank-v2-instruct-multilingual-1b](https://huggingface.co/ContextualAI/ctxl-rerank-v2-instruct-multilingual-1b) | CC-BY-NC-SA-4.0 |
| [nvidia/Nemotron-Labs-Agent-Context-Aware-Rerank-4B](https://huggingface.co/nvidia/Nemotron-Labs-Agent-Context-Aware-Rerank-4B) | CC-BY-NC-4.0 |
| [nvidia/llama-nemotron-rerank-1b-v2](https://huggingface.co/nvidia/llama-nemotron-rerank-1b-v2) (1.24B), [Nemotron-3.5-Rerank-1B](https://huggingface.co/nvidia/Nemotron-3.5-Rerank-1B-BF16) (1.55B) | OpenMDW-1.1 (not Apache/MIT, needs licence review). Both need remote code. |
| [BAAI/bge-reranker-v2.5-gemma2-lightweight](https://huggingface.co/BAAI/bge-reranker-v2.5-gemma2-lightweight) | Gemma licence, 9.24B (**over the cap**), remote code |

Newer releases seen but not examined: `tencent/Tencent-Yuanbao-Reranker-v1.5-2B` (licence "other"), `hindsight-ai/hs-rerank-1` (MIT tag), `Alibaba-NLP/core-reranker-2b/8b` (CC-BY-4.0), `Qwen/Qwen3-VL-Reranker-2B/8B` (Apache tag).

### 1.3 How each is trained officially

| Family | Official recipe (V) |
|---|---|
| ms-marco MiniLM, gte, bge, granite | sentence-transformers `CrossEncoderTrainer` ([docs](https://github.com/huggingface/sentence-transformers/blob/main/docs/cross_encoder/training_overview.md)); bge also via [FlagEmbedding reranker fine-tune](https://github.com/FlagOpen/FlagEmbedding/tree/master/examples/finetune/reranker). gte-modernbert follows the earlier GTE scheme ([card](https://huggingface.co/Alibaba-NLP/gte-reranker-modernbert-base)); I did not find its fine-tune script. |
| ettin | Pointwise MSE distillation from mxbai-rerank-large-v2 scores; script and data published ([blog](https://huggingface.co/blog/ettin-reranker)). |
| Qwen3-Reranker | [ms-swift](https://github.com/QwenLM/Qwen3-Embedding/blob/main/docs/training/SWIFT.md) `--task_type generative_reranker`: pointwise BCE on "yes"/"no", or listwise cross-entropy; full, LoRA, QLoRA, DoRA. ms-swift is Apache-2.0 ([LICENSE](https://github.com/modelscope/ms-swift/blob/main/LICENSE)). The repo also ships a sentence-transformers `LogitScore` config ([files](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/tree/main)). |
| mxbai v2 | Vendor used RL (GRPO) then contrastive learning then preference learning ([card](https://huggingface.co/mixedbread-ai/mxbai-rerank-base-v2)). For user fine-tuning, use sentence-transformers or ms-swift (I, untested). |
| LightOn | LoRA merged into released weights ([card](https://huggingface.co/lightonai/LightOn-rerank-PW-0.8B)). |

### 1.4 Local training fit (I, arithmetic only, nothing measured)

Assumptions:

- Full fine-tune, fp32 AdamW: weights 4 + grads 4 + two moments 8 = **16 bytes/param**.
- Full fine-tune, all bf16: **about 8 bytes/param**.
- LoRA: frozen bf16 weights **2 bytes/param**; adapter memory is negligible.
- Activations come on top and scale with batch x group size x sequence length. Matching records are short (roughly under 256 tokens, I), so keep 3-6 GB spare.

| Model | Full fp32 | Full bf16 | LoRA base | Verdict on 16 / 24 GB |
|---|---|---|---|---|
| MiniLM-L6 (22.7M) | 0.4 GB | 0.2 GB | n/a | full; CPU is plausible |
| ModernBERT 150M | 2.4 GB | 1.2 GB | 0.3 GB | full on both |
| bge-base 278M | 4.4 GB | 2.2 GB | 0.6 GB | full on both |
| Qwen3-0.6B | 9.5 GB | 4.8 GB | 1.2 GB | full fits (tight at fp32 on 16); LoRA easy |
| bge-m3 reranker 568M | 9.1 GB | 4.5 GB | 1.1 GB | same |
| ettin-1b (1.03B) | 16.4 GB | 8.2 GB | 2.1 GB | bf16 or LoRA on 16; full on 24 |
| mxbai-large 1.54B | 24.7 GB | 12.4 GB | 3.1 GB | LoRA |
| Qwen3-4B | 64 GB | 32 GB | 8.0 GB | LoRA only |
| Qwen3-8B | 131 GB | 66 GB | 16.4 GB | does not fit 16; marginal on 24. Needs 4-bit (about 5 GB) or skip |

### 1.5 Embedding models for candidate generation (V: HF API and config.json)

| HF id | Licence | Params | Max positions | Dim | Note |
|---|---|---|---|---|---|
| [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | apache-2.0 | 22.7M | 512 | 384 | smallest default, en |
| [BAAI/bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) | mit | 33.4M | 512 | 384 | en |
| [intfloat/multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) | mit | 117.7M | 512 | 384 | multilingual |
| [Alibaba-NLP/gte-modernbert-base](https://huggingface.co/Alibaba-NLP/gte-modernbert-base) | apache-2.0 | 149.0M | 8,192 | 768 | en |
| [ibm-granite/granite-embedding-english-r2](https://huggingface.co/ibm-granite/granite-embedding-english-r2) | apache-2.0 | 149.0M | 8,192 | 768 | en |
| [Qwen/Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | apache-2.0 | 595.8M | 32,768 | 1024 | multilingual |
| [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) | mit | not in API | 8,194 | 1024 | multilingual; count params before use |

Avoid as defaults: [embeddinggemma-300m](https://huggingface.co/google/embeddinggemma-300m) (Gemma licence, gated) and nomic-embed-text-v1.5 (needs remote code).

## 2. Training tooling

### 2.1 Licences (V)

| Tool | Licence | Source |
|---|---|---|
| sentence-transformers 6.3.0 | Apache-2.0 | [PyPI](https://pypi.org/project/sentence-transformers/) |
| transformers, PEFT | Apache | [PyPI](https://pypi.org/project/transformers/) |
| FlagEmbedding | MIT | [LICENSE](https://github.com/FlagOpen/FlagEmbedding/blob/master/LICENSE) |
| mlx-lm | MIT | [LICENSE](https://github.com/ml-explore/mlx-lm/blob/main/LICENSE) |
| **mlx-embeddings** | **GPL-3.0** | [LICENSE](https://github.com/Blaizzy/mlx-embeddings/blob/main/LICENSE), [PyPI](https://pypi.org/project/mlx-embeddings/) |
| mlx-lm-lora | Apache-2.0 | [repo](https://github.com/Goekdeniz-Guelmez/mlx-lm-lora) |
| mlx-raclate | MIT | [repo](https://github.com/pappitti/mlx-raclate) |
| LightGBM / XGBoost | MIT / Apache-2.0 | [LightGBM](https://github.com/lightgbm-org/LightGBM), [XGBoost](https://github.com/dmlc/xgboost) |

**mlx-embeddings is GPL-3.0.** It is not AGPL, but making it a dependency of an Apache-2.0 tool raises copyleft questions. Do not add it without an explicit licence decision (I).

### 2.2 sentence-transformers CrossEncoder losses (V: [loss overview](https://github.com/huggingface/sentence-transformers/blob/main/docs/cross_encoder/loss_overview.md), [API](https://github.com/huggingface/sentence-transformers/blob/main/docs/package_reference/cross_encoder/losses.md))

| Loss | Columns | Label | Outputs |
|---|---|---|---|
| BinaryCrossEntropy | (a, b) pairs | 0/1 or float 0..1 | 1 |
| CrossEntropy | (a, b) pairs | class id | num_classes |
| MultipleNegativesRanking (and Cached) | (anchor, positive[, negative_1..n]) | none | 1 |
| LambdaLoss, ListNet, ListMLE, PListMLE, RankNet, ADRMSE | (query, [doc1..docN]) | [score1..scoreN] | 1 |
| MarginMSE | (query, pos, neg...) | teacher score gap or raw scores | 1 |
| MSE | (a, b) pairs | teacher score | 1 |

- The docs say BCE "remains very challenging to outperform" for labelled pairs (V).
- Causal LMs (`...ForCausalLM`) are wrapped with `LogitScore` and behave as `num_labels=1` scorers. The docs say not to use this for multi-class classification (V, [training overview](https://github.com/huggingface/sentence-transformers/blob/main/docs/cross_encoder/training_overview.md)).
- [`mine_hard_negatives`](https://github.com/huggingface/sentence-transformers/blob/main/sentence_transformers/util/hard_negatives.py) (V): embeds anchors and corpus; options `range_min`, `range_max`, `max_score`-style and `absolute_margin` / `relative_margin` filters, `include_positives`, `use_faiss`; output `triplet`, `n-tuple`, `labeled-pair` or `labeled-list`.

### 2.3 FlagEmbedding and Qwen paths (V)

- FlagEmbedding data: `{"query", "pos": [...], "neg": [...], "pos_scores", "neg_scores", "prompt"}`; `--train_group_size`; `model_type` is `encoder` or `decoder`; decoder examples use LoRA; ships a hard-negative miner and teacher-score script ([README](https://github.com/FlagOpen/FlagEmbedding/tree/master/examples/finetune/reranker)). Its decoder model scores with a single "yes" logit at the last position ([modeling.py](https://github.com/FlagOpen/FlagEmbedding/blob/master/FlagEmbedding/finetune/reranker/decoder_only/base/modeling.py)). It is not documented for Qwen3-Reranker's two-token template.
- Qwen3: ms-swift, section 1.3.

### 2.4 Gradient-boosted rankers (V)

- LightGBM: objectives `lambdarank` and `rank_xendcg` (XE-NDCG; docs say faster, similar quality). Data must be grouped by query (`group` / `group_column`); `lambdarank_truncation_level` default 30; labels are integers indexed into `label_gain` ([Parameters](https://github.com/lightgbm-org/LightGBM/blob/master/docs/Parameters.rst)).
- XGBoost: `XGBRanker`, default `rank:ndcg` (LambdaMART), `qid` sorted non-decreasing ([tutorial](https://github.com/dmlc/xgboost/blob/master/doc/tutorials/learning_to_rank.rst)).
- (I) Over pair features (amount difference, date gap, reference overlap, name similarity, TF-IDF cosine) this is the strongest cheap trainable baseline.

### 2.5 MLX

- **mlx-lm has no BERT/XLM-R/ModernBERT cross-encoder.** Its models directory lists Qwen-family and other causal LMs, no BERT entry (V, [models](https://github.com/ml-explore/mlx-lm/tree/main/mlx_lm/models); I saw a filtered listing).
- mlx-lm supports `lora`, `dora` and `full` training, `completions` data and `--mask-prompt` ([LORA.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md)). `tuner.trainer.train()` accepts a `loss` callable ([trainer.py](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/tuner/trainer.py)). (V)
- An MLX 4-bit conversion of Qwen3-Reranker-0.6B scores through mlx-lm with the yes/no recipe ([card](https://huggingface.co/mlx-community/Qwen3-Reranker-0.6B-4bit)). (V)
- mlx-embeddings does inference for XLM-R, ModernBERT and Qwen3-VL rerankers ([README](https://github.com/Blaizzy/mlx-embeddings)). I found no documented cross-encoder trainer there, and it is GPL-3.0. (V for the README; absence is I)
- mlx-raclate claims a full fine-tuning trainer for ModernBERT, Qwen2.5/3 and others, "early release stage" ([repo](https://github.com/pappitti/mlx-raclate)). Whether it trains a cross-encoder pair scorer is **not verified**.
- I found no published MLX example of LoRA-training a yes/no reranker.

### 2.6 Is a yes/no reranker just a causal-LM LoRA with a two-token readout?

**Yes for the model. Not quite for the loss.**

- Model (V): `Qwen3ForCausalLM`; take `logits[:, -1, :]`, pick the "yes" and "no" ids, `log_softmax` over those two ([card](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B)). `LogitScore` computes `logit_yes - logit_no` ([source](https://github.com/huggingface/sentence-transformers/blob/main/sentence_transformers/cross_encoder/modules/logit_score.py)); its sigmoid equals that two-way softmax (I).
- **So the existing LoRA injection, optimiser, checkpointing and adapter saving can be reused (I).**
- What must be new (I): the exact prompt template (system text, `<think>\n\n</think>` suffix); BCE (or a group softmax) on the two-logit difference at the last real token; no EOS target; group batching.
- Plain completion LoRA ("yes"/"no" as the completion) is **not** identical: mlx-lm's default loss is full-vocabulary cross-entropy over all completion tokens ([trainer.py](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/tuner/trainer.py), V). Use a custom loss.
- Encoder cross-encoders (MiniLM, ModernBERT, XLM-R) get **no** reuse from mlx-lm. On Mac, train them with PyTorch MPS or CPU, or write an MLX encoder trainer (I).

## 3. Method

### 3.1 Candidate generation (blocking) (I)

- The reranker can never recover a gold record that blocking dropped. **Candidate recall is the ceiling.**
- Use a union of cheap deterministic blocks (currency, amount within tolerance, date window, reference tokens, counterparty n-grams), then top-k by BM25/TF-IDF or an embedding.
- Measure candidate recall@k and all-gold@k on labelled queries for several k, per block and for the union. Record the candidate count distribution. Set k from the validation split only.
- dedupe describes blocking as comparing only records that share something ([docs](https://docs.dedupe.io/en/latest/how-it-works/Making-smart-comparisons.html), V).

### 3.2 Hard negatives (I unless marked)

- Best negatives are same amount or near date from other counterparties, and other candidates of the same query.
- **False negatives are the main risk.** An unlabelled candidate is not a negative. Mine negatives only from queries where the labeller marked the whole candidate set. Keep a review queue for high-scoring "negatives".
- Skip the very top mined ranks or use a margin (`range_min`, margins, V above). FlagEmbedding also lets you widen the sampling range to reduce difficulty (V).
- A 2026 controlled study concludes negative quality matters heavily: with a matched negative pool, pairwise hinge with hard negatives matched listwise LLM distillation ([arXiv 2603.03010](https://arxiv.org/abs/2603.03010), V abstract).

### 3.3 Pointwise, pairwise, listwise

| Evidence | Finding | Limit |
|---|---|---|
| [Morand et al. 2026](https://arxiv.org/abs/2603.03010) (V) | Relative-comparison objectives (pairwise MarginMSE, listwise InfoNCE) consistently beat others across 9 backbones | MS MARCO-scale training, not dozens of pairs |
| [sentence-transformers docs](https://github.com/huggingface/sentence-transformers/blob/main/docs/cross_encoder/loss_overview.md) (V) | BCE is very hard to beat for labelled pairs | General guidance |

**I found no study of loss choice with only a few dozen labelled pairs.** Recommendation (I): default to BCE (simplest, gives a thresholdable score); offer a group softmax/InfoNCE option when each query has its full candidate set; pick by grouped cross-validation; do not expose LambdaLoss/ListMLE in the first version.

### 3.4 Group-aware splitting (I)

- Split by **connected component** of the query-candidate match graph, so a ledger entry never appears in train and test.
- Also group by recurring counterparty or template where possible, or the model memorises names. PLM matchers are weak on unseen entities (section 5).
- Prefer a time-ordered holdout. With tiny data use grouped k-fold for model choice and keep one untouched test set. Fit the threshold on out-of-fold scores, never on test.

### 3.5 Abstention and "no match"

| Option | Note |
|---|---|
| Score threshold | Baseline. Choose on out-of-fold scores for a target precision. (I) |
| Margin (top1 - top2) | Catches near-duplicates. Combine with threshold. (I) |
| Null candidate ("none of these") | Needs no-match examples; adds a learned null score. (I) |
| Calibration | sklearn: isotonic overfits below about 1,000 samples; sigmoid and temperature scaling have few parameters ([docs](https://scikit-learn.org/stable/modules/calibration.html), V). With dozens of pairs use sigmoid at most. |
| Selective classification | Threshold chosen to bound risk with a guarantee ([Geifman & El-Yaniv 2017](https://arxiv.org/abs/1705.08500), V existence/abstract page). Needs an exchangeable calibration set of useful size. |
| Conformal prediction | Distribution-free sets ([Angelopoulos & Bates](https://arxiv.org/abs/2107.07511), V). Guarantees marginal coverage, not precision of accepted matches, and assumes exchangeability (I). |

(I) First version: threshold plus margin plus deterministic vetoes (amount, currency, date). Show the achieved bound, not a promise.

### 3.6 Cardinality and assignment

- One-to-many (query to several): threshold each candidate independently; then deterministic code checks that amounts add up. Independent sigmoid scores suit this; a softmax over candidates does not. (I)
- Many-to-one: several queries may claim one candidate; allow it only where the business rule allows, then check the amount sum. (I)
- One-to-one: run [`scipy.optimize.linear_sum_assignment`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linear_sum_assignment.html) (modified Jonker-Volgenant, rectangular matrices allowed, V) after scoring. Add one dummy "unmatched" column per query with value = threshold, so weak matches are not forced; use `maximize=True` (I).
- Split payments are a subset-sum search over high-scoring candidates, with a size limit. Keep it deterministic. (I)

### 3.7 Order bias

- Pointwise cross-encoders score each pair alone, so candidate order does not change scores (apart from batching numerics). Break ties deterministically. (I)
- Listwise and "select from a list" LLM matchers are position-biased: [ComEM](https://arxiv.org/abs/2405.16884) notes position bias in the selecting strategy; [permutation self-consistency](https://arxiv.org/abs/2310.07712) addresses it for listwise ranking (V).
- ComEM also found that comparing or selecting across candidates beats independent yes/no matching for LLMs (V abstract). Jina v3/v3.5 do listwise scoring but are non-commercial.

## 4. Metrics

### 4.1 Definitions (I, proposed convention; fix these in a spec)

Query types: **A** = gold non-empty, all gold in candidates. **M** = gold non-empty, some or all missing from candidates. **Z** = no gold. Always report the count of each.

| Metric | Definition | Z (no gold) | M (gold missing) |
|---|---|---|---|
| Candidate recall@k | gold pairs in top k / all gold pairs; also all-gold@k per query | excluded | missing pairs count as misses |
| Hit@1 (often called recall@1) | queries whose top item is gold / queries with gold. Strict recall@1 is lower when a query has several golds, so name it hit@1 | excluded, reported via no-match metrics | 0 if no gold present; also report "reranker-only" over A |
| MRR | mean of 1/rank of first gold | excluded | 0 if absent; also report over A |
| Pair precision | correct accepted pairs / accepted pairs; `n/a` when nothing accepted | any accepted pair is a FP | wrong accepts are FP |
| Pair recall | correct accepted pairs / all gold pairs | no contribution | missing pairs are FN |
| F1 | from the two above | | |
| Precision at coverage | precision among auto-decided queries, at coverage = queries with >=1 accepted match / **all** queries | in denominator | in denominator |
| Group exact match | predicted set == gold set | correct only if empty | **wrong**, even if empty |
| No-match precision/recall | "predicted empty" against Z | the target class | an empty answer on M is not a correct no-match |

### 4.2 Intervals on tiny samples

Exact Clopper-Pearson, computed with stdlib binomial sums (same as `scipy.stats.binomtest(k, n).proportion_ci(method="exact")`, [docs](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html)).

| Observation | Point | 95% two-sided | 95% one-sided bound |
|---|---|---|---|
| Precision 22 TP / 0 FP | 100% | **[84.6%, 100%]** | lower **87.3%** |
| Recall 22 of 26 | 84.6% | **[65.1%, 95.6%]** | lower **68.2%** (upper 94.6%) |

- Rule of three for 22/22: error rate at most about 3/22 = 13.6% (exact 12.7%).
- So 22 clean accepts do **not** support even "precision >= 90%" (that needs 29).

**Zero-error accepted matches needed, one-sided 95%.** With all n correct the lower bound is `0.05^(1/n)`, so `n >= ln(0.05) / ln(p)`.

| Claim precision >= | 0 errors | 1 error | 2 errors | 3 errors | (0 errors, two-sided 95%) |
|---|---|---|---|---|---|
| 95% | **59** | 93 | 124 | 153 | 72 |
| 98% | **149** | 236 | 313 | 386 | 183 |
| 99% | **299** | 473 | 628 | 773 | 368 |

(With e errors: smallest n with `sum_{i<=e} C(n,i) (1-p)^i p^(n-i) <= 0.05`.)

Caveats (I): these assume independent decisions and a threshold fixed **before** looking at the test set. Matches from the same counterparty or batch are correlated, so the real interval is wider. Testing many thresholds or models on the same set invalidates the bound.

**Cluster bootstrap (I, standard practice; no source fetched):** resample whole groups (query, or connected component) with replacement, recompute each metric, take the 2.5th and 97.5th percentiles over 2,000+ replicates with a fixed seed. With zero observed errors the bootstrap returns [100%, 100%], which is meaningless. Report the exact bound beside it.

## 5. Entity matching literature and baselines

| Work | Point for small data |
|---|---|
| [Magellan / py_entitymatching](https://github.com/anhaidgroup/py_entitymatching) (BSD-3), [DeepMatcher](https://github.com/anhaidgroup/deepmatcher) (BSD-3); both last pushed 2024 (V) | Feature-based and deep matching workflows; useful design reference, not a dependency |
| [Ditto](https://arxiv.org/abs/2004.00584) ([repo](https://github.com/megagonlabs/ditto), Apache-2.0) (V) | Fine-tunes BERT-family as pair classifier; adds domain-knowledge highlighting, summarisation, data augmentation. These ideas transfer to serialising records |
| [Peeters, Steiner & Bizer, LLM entity matching](https://arxiv.org/abs/2310.11244) (V) | Best LLMs with zero or few examples are comparable to PLMs fine-tuned on thousands; PLM matchers do poorly on unseen entities (transferred Ditto/RoBERTa drop 22-61% F1). Includes hosted models such as GPT-4, so local small LLMs need their own test |
| [Steiner et al., fine-tuning LLMs for EM](https://arxiv.org/abs/2409.08185) (V) | Fine-tuning helps smaller models a lot (Llama 3.1 8B +17.3 F1 average over zero-shot), helps in-domain transfer, hurts cross-domain transfer |
| [ComEM](https://arxiv.org/abs/2405.16884) (V) | Use candidate context, not only isolated pairs |
| [Splink](https://moj-analytical-services.github.io/splink/) (MIT) (V) | Fellegi-Sunter probabilistic linkage on DuckDB/Spark; can train unsupervised, no labels |
| [dedupe](https://github.com/dedupeio/dedupe) (MIT; last push mid-2025) (V) | Learns blocking and matching rules from human-labelled examples |

**Baseline ladder (I):**
1. Deterministic rules (exact amount, currency, reference, date window).
2. TF-IDF/BM25 similarity plus threshold.
3. Logistic regression or LightGBM over pair features.
4. Zero-shot pretrained reranker.
5. Fine-tuned reranker.

**When fine-tuned beats cheap (I):** free-text evidence (abbreviations, payment narratives, other languages) carries the decision, and there are a few hundred labelled groups. With a few dozen pairs, expect 3 or 4 to be as good or better. Promote 5 only if it beats 3 on grouped held-out data by more than the interval noise.

## 6. Reranker as a classifier over labels

**For:**
- Zero-shot: [BTZSC](https://arxiv.org/abs/2603.11991) (22 datasets, 38 checkpoints) finds modern rerankers best (Qwen3-Reranker-8B, macro F1 0.72); NLI cross-encoders plateau (V).
- New labels need no retraining of an output layer; only a description is added. A fixed head cannot predict an unseen label (I).

**Against:**
- BTZSC finds strong embedding models close much of the gap and give the best accuracy/latency trade-off (V).
- N labels = N forward passes per record. 200 labels x 10,000 records = 2,000,000 passes. A head needs 10,000. Mitigate by retrieving top-k labels first, which adds a recall ceiling (I).
- I found **no direct study** comparing a fine-tuned reranker with a fine-tuned classifier head at few-shot sizes. For a fixed label set with some examples per label, expect the head or TF-IDF+logreg to win on cost and often accuracy (I).

| Alternative | Licence (V, HF or repo) | Note |
|---|---|---|
| [SetFit](https://arxiv.org/abs/2209.11055) ([repo](https://github.com/huggingface/setfit)) | Apache-2.0 | Contrastive fine-tune of an embedder then a head; built for few-shot; one pass per record |
| [GLiClass](https://arxiv.org/abs/2508.07662): [small](https://huggingface.co/knowledgator/gliclass-small-v1.0) 144M, [base](https://huggingface.co/knowledgator/gliclass-base-v1.0) 186M | Apache-2.0 | All labels in one pass; accepts new labels |
| NLI: [deberta-v3-base-zeroshot-v2.0](https://huggingface.co/MoritzLaurer/deberta-v3-base-zeroshot-v2.0) 184M | MIT | N passes |
| NLI: [ModernBERT-base-zeroshot-v2.0](https://huggingface.co/MoritzLaurer/ModernBERT-base-zeroshot-v2.0) 150M | Apache-2.0 | N passes |
| [bart-large-mnli](https://huggingface.co/facebook/bart-large-mnli) 407M | MIT | N passes |
| Embedding similarity to label text | as section 1.5 | One pass per record plus cached labels |

## Recommendations for the plan

All **I**, based on the above.

1. Build the pipeline in layers: blocking, scorer, decision (threshold, margin, vetoes), deterministic assignment. Each layer gets its own metric.
2. Make candidate recall@k a gate. Refuse to report end-to-end quality without it.
3. Ship cheap baselines first (rules, TF-IDF, LightGBM `lambdarank`/binary over pair features). They reuse the CPU lane and are the bar to beat.
4. Default neural scorer: `gte-reranker-modernbert-base` (English, Apache-2.0, 150M, full fine-tune). CPU/small option: `ms-marco-MiniLM-L6-v2`. Multilingual: `bge-reranker-v2-m3`. Benchmark `ettin-reranker-150m-v1` against the default.
5. LLM scorer option: `Qwen3-Reranker-0.6B` with LoRA, on CUDA and MLX, reusing the existing LoRA machinery plus a two-logit loss and exact prompt template. 4B as a later opt-in. Do not plan 8B training.
6. On CUDA use `CrossEncoderTrainer` (it covers both encoder and LogitScore models). Start with BCE, one optional listwise loss.
7. On MLX, support only the yes/no LM route at first. Do not depend on mlx-embeddings (GPL-3.0). Treat encoder cross-encoder training on Mac as PyTorch MPS/CPU or later work.
8. Default model allowlist: Apache-2.0/MIT, no remote code. Block CC-BY-NC (all recent Jina, ContextualAI) and hold OpenMDW/Gemma for licence review.
9. Require group labels to record whether the candidate set was exhaustively judged. Mine hard negatives only from exhaustive groups.
10. Split by match-graph component (and time); tune thresholds on out-of-fold scores; report A/M/Z counts and the metric table in 4.1.
11. Print exact Clopper-Pearson bounds and cluster-bootstrap intervals in every report. Do not allow an "auto-accept at >=95%" claim with fewer than 59 clean, independent accepted test matches.
12. For label classification keep the classifier head as default; offer reranker/embedding scoring only for new or very rare labels.

## Unverified or contested

- **Licences** come from HF card metadata; LICENSE files were not opened for model repos. Base-model terms (Qwen3.5 for LightOn, Ministral for Nemotron) not checked.
- **Memory fit** is arithmetic only. No model was loaded. Actual peak memory, speed and Windows/MPS behaviour (FlashAttention, ModernBERT) are untested.
- **Loss choice at dozens of pairs:** no evidence found either way. Published results favour relative-comparison losses at large scale, while library docs praise BCE.
- **Zero-shot LLM vs fine-tuned small encoder** on accounting records: no accounting-specific evidence found. The EM benchmarks are products and publications.
- **Reranker vs classifier head** at few-shot: no direct comparison found.
- **MLX:** no published yes/no-reranker LoRA example found; mlx-raclate's cross-encoder training support unconfirmed; MLX port parity with PyTorch scores untested.
- **mxbai v2 prompt template** was not read; only its readout token ids. ms-swift with mxbai is untested.
- **Qwen3-Reranker length:** card says 32k, config has 40,960 positions, tokenizer says 131,072, example uses 8,192.
- **Parameter counts:** zerank-1-small's card names a Qwen3-4B base but the API reports 1.72B; not reconciled. bge-m3 embedding count not returned by the API.
- **Not checked:** max length for granite reranker, MiniLM-L12 and zerank; ettin 17m/68m/400m licences; whether newer small rerankers (Tencent, hs-rerank, core-reranker) are worth adding.
- **Cluster bootstrap** and metric conventions are my proposals, not quoted from a source.
