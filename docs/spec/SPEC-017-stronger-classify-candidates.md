# SPEC-017 Stronger Classify candidates

- ID: SPEC-017
- Status: draft
- Serves: [OUT-03](../01-outcomes.md#out-03)
- Milestone: M3
- Built by: S-M3-15, S-M3-17, S-M3-19, S-M3-20

This spec adds candidates that published work suggests for short transaction text. Each is a block of a pipeline file
(SPEC-015), so the replay of [SPEC-016](SPEC-016-replay-and-label-review.md) can compare them. Nothing here is a new default. A candidate must win a replay first.

Sources: `2404.08664`, `2305.18430` (inputs), `2602.04998`, `2602.09492`, `2006.05987` (LoRA), `2608.18033`, `2003.04807`,
`2006.04884`, `2412.13663` (encoder), `2506.09234`, `2003.06505`, `1612.01474` (neighbours and blend). Keys are listed in the
[bibliography](../research/BIBLIOGRAPHY.md).

## 1 Contract

A new setting is optional. When it is left out, the result is the same as before this spec. No setting is a float.

### 1.1 More inputs for `tfidf_logreg`

New params of SPEC-009 section 1.4 and of `train.tfidf_logreg@1`:

| Key | Type | Default | Meaning |
|---|---|---|---|
| `char_ngram_min` | int | 0 | 0 is off. Otherwise the shortest character piece, from 2 to 8 |
| `char_ngram_max` | int | 0 | the longest character piece, from `char_ngram_min` to 8 |
| `keep_accents` | int | 0 | 1 keeps letters and digits of every script |
| `money_field` | str | none | an input property that holds a money value |
| `date_field` | str | none | an input property that holds an ISO date |

- With `keep_accents` 1, text is put in Unicode form NFC and lowercased, and a token is a run of letters or digits of any script.
- A character piece is cut from `" " + token + " "`, one token at a time.
- Money gives two tokens: direction (`out` below zero, `in` above zero, `zero`) and the number of digits of the absolute minor units. For
  −1250 minor units these are `#dir:out` and `#dig:4`. The amount stays an integer. The currency is not used.
- A date gives the weekday, from 0 for Monday. 2 March 2026 gives `#dow:0`.
- A character piece starts with `#c:`. The mark `#` cannot occur in a text token, so text cannot imitate these tokens.
- A missing or null field gives no token.
- The marked tokens are counted, hashed and weighted with the other tokens. The settings are stored in `featurizer.json`.

Hash vectors with 16 bits: `#dir:out` → 58713, `#dir:in` → 33234, `#dig:4` → 14983, `#dow:0` → 62211, `#c:caf` → 28993, `#c: ca` → 2068.

**Only use a field that is known when the prediction is made.** The owner confirms each field.

### 1.2 Lookup first, as blocks

| Block | From, to | What it does |
|---|---|---|
| `train.payee_lookup@1` | `rows@1` → `model@1` | The `payee_lookup` method alone |
| `apply.lookup_first@1` | `rows@1`, `lookup` and `model` (`model@1`) → `predictions@1` | The rule of REQ-009-40: the lookup's label with confidence 1.0 where its own threshold accepts, else the model's label and confidence |

### 1.3 LoRA settings

New params of the `lora` method on `local-cuda` and of `train.lora@1`:

| Key | Type | Default | Meaning |
|---|---|---|---|
| `keep_best_epoch` | int | 0 | 1 measures dev after each epoch and keeps the epoch with the most correct dev rows. On a tie the earliest wins |
| `warmup_percent` | int | 0 | share of all steps with a rising learning rate, from 0 to 50 |
| `schedule` | str | `constant` | `constant`, `linear` or `cosine`, after the warm-up |

With `keep_best_epoch` 1 the artifact has `epochs.json`: for each epoch, `dev_correct` and `n_dev`, and the epoch that was kept.
The dev result of a kept epoch is too good, because dev chose it. Use the replay to judge it.

### 1.4 The `encoder_finetune` method

A small encoder model with a linear layer on the mean of its token vectors, trained as a whole. It runs on `local-cuda`, for a registry
entry of kind `encoder`. The block is `train.encoder@1`, with the ports of `train.tfidf_logreg@1`.

| Key | Default | Meaning |
|---|---|---|
| `learning_rate_micro` | 20 | 20 is 2e-5 |
| `epochs` | 5 | the least number of passes |
| `min_steps` | 500 | more passes are added until this many steps are done |
| `warmup_percent` | 10 | as in section 1.3 |
| `keep_best_epoch` | 1 | as in section 1.3 |

The defaults are starting values. They were not measured here. The artifact holds safetensors, the tokenizer files, the labels and `epochs.json`. No
code from the model's repository runs. The rung follows `embedding_head` in the Classify ladder and is built in M3, as REQ-004-25 allows.

Some encoder settings failed badly in `2608.18033`. So a replay of this block should use at least three seeds, and a person looks at every seed.

### 1.5 Neighbours and blend

`neighbours` is a method that runs where `embedding_head` runs, with the same embedding model. It stores the embedding and label
of each train row. For a new row it takes the `k` most similar train rows (default 5, from 1 to 50) by cosine similarity. A similarity below zero counts as
zero. Each neighbour votes for its label with its similarity. The confidence is the winner's share of all votes. A tie goes to
the label that sorts first. With no votes, the label is the majority label with confidence 0. The block is `train.neighbours@1`.

The stored embeddings come from the owner's rows. They have the privacy class of the data and are never exported without the decision that
RISK-04 asks for.

`apply.blend@1` takes `rows`, `first` and `second` (`model@1`) and one setting, `first_percent` (default 50, from 0 to 100). With `w = first_percent / 100`,
the score of a label is `w` times the first model's confidence if it chose that label, plus `1 - w` times the second's if it chose that label.
The highest score wins and is the confidence. A tie goes to the first model, or to the second when `first_percent` is 0.

| First | Second | `first_percent` | Result |
|---|---|---|---|
| travel, 0.8 | travel, 0.6 | 50 | travel, 0.7 |
| travel, 0.8 | meals, 0.6 | 50 | travel, 0.4 |
| travel, 0.5 | meals, 0.9 | 50 | meals, 0.45 |

No weight is learned from data. The accept threshold is fitted on dev after the blend, so the confidence does not need to be a probability.

## 2 Requirements

- **REQ-017-01** `[M3 · S-M3-15]` With every new param left out, `tfidf_logreg` MUST give the same `dev_predictions.parquet` content as before, and an artifact written before this spec MUST load and predict the same.
- **REQ-017-02** `[M3 · S-M3-15]` The featurizer MUST produce the tokens and hash vectors of section 1.1, and training and prediction MUST use the settings stored in `featurizer.json`.
- **REQ-017-03** `[M3 · S-M3-15]` On synthetic rows where only the direction of the amount decides the label, `tfidf_logreg` with `money_field` MUST label at least 95% of dev rows correctly, and without it MUST NOT.
- **REQ-017-04** `[M3 · S-M3-15]` A text value MUST NOT be able to produce a marked token, and `money_field` or `date_field` that names no input property of that type MUST be refused with `E_VALIDATION` before training.
- **REQ-017-05** `[M3 · S-M3-15]` A chain with `apply.lookup_first@1` MUST give the same labels, confidences and threshold as `run start --lookup-first` for the same data, seed and settings.
- **REQ-017-10** `[M3 · S-M3-17]` With every new param left out, the `lora` method MUST take the same training steps and learning rates as before.
- **REQ-017-11** `[M3 · S-M3-17]` With `keep_best_epoch` 1, the artifact MUST hold the weights of the epoch that section 1.3 selects, and `epochs.json` MUST list every epoch.
- **REQ-017-12** `[M3 · S-M3-17]` `warmup_percent` and `schedule` MUST give the learning rate of each step as a function that a test checks without a GPU.
- **REQ-017-20** `[M3 · S-M3-19]` `encoder_finetune` MUST pass the conformance suite on `local-cuda`, MUST stay within 12 GB of video memory, and MUST load weights as REQ-009-35 requires.
- **REQ-017-21** `[M3 · S-M3-19]` It MUST train for at least `min_steps` steps, and its artifact MUST hold no pickle and no code from the model's repository.
- **REQ-017-22** `[M3 · S-M3-19]` The registry entry of each encoder MUST be verified as SPEC-010 requires before a job can use it, and a job for an unverified entry MUST be refused.
- **REQ-017-23** `[M3 · S-M3-19]` `train.encoder@1` MUST replace `train.tfidf_logreg@1` by a change to one step.
- **REQ-017-30** `[M3 · S-M3-20]` `neighbours` MUST vote as in section 1.5, MUST give the same result for any order of the train rows, and its stored rows MUST be the train rows only.
- **REQ-017-31** `[M3 · S-M3-20]` `apply.blend@1` MUST give the results of the table in section 1.5, and MUST give the first model's result at 100 and the second's at 0.
- **REQ-017-32** `[M3 · S-M3-20]` A chain with `apply.blend@1` MUST hold both models as members, and a change to either MUST make evaluation and prediction refuse.

## 3 Acceptance

- **AC-017-01** `[REQ-017-01]` `tests/backends/test_linear_inputs.py::test_req_017_01_defaults_and_old_artifacts_are_unchanged`
- **AC-017-02** `[REQ-017-02]` `tests/backends/test_linear_inputs.py::test_req_017_02_tokens_and_vectors`
- **AC-017-03** `[REQ-017-03]` `tests/backends/test_linear_inputs.py::test_req_017_03_direction_is_learnable`
- **AC-017-04** `[REQ-017-04]` `tests/backends/test_linear_inputs.py::test_req_017_04_marks_cannot_be_imitated`
- **AC-017-05** `[REQ-017-05]` `tests/pipelines/test_lookup_first_block.py::test_req_017_05_equals_run_start`
- **AC-017-10** `[REQ-017-10]` `tests/backends/test_lora_settings.py::test_req_017_10_defaults_take_the_same_steps`
- **AC-017-11** `[REQ-017-11]` `tests/backends/test_lora_settings.py::test_req_017_11_best_epoch_is_kept`
- **AC-017-12** `[REQ-017-12]` `tests/backends/test_lora_settings.py::test_req_017_12_learning_rate_of_each_step`
- **AC-017-20** `[REQ-017-20]` `tests/backends/test_encoder_gpu.py::test_req_017_20_conformance_and_memory`
- **AC-017-21** `[REQ-017-21]` `tests/backends/test_encoder.py::test_req_017_21_minimum_steps_and_safe_files`
- **AC-017-22** `[REQ-017-22]` `tests/registry/test_encoders.py::test_req_017_22_unverified_encoder_is_refused`
- **AC-017-23** `[REQ-017-23]` `tests/pipelines/test_encoder_block.py::test_req_017_23_one_step_swap`
- **AC-017-30** `[REQ-017-30]` `tests/backends/test_neighbours.py::test_req_017_30_vote_and_order`
- **AC-017-31** `[REQ-017-31]` `tests/pipelines/test_blend_block.py::test_req_017_31_blend_table`
- **AC-017-32** `[REQ-017-32]` `tests/pipelines/test_blend_block.py::test_req_017_32_both_members_are_checked`

## 4 Failure modes

- [RISK-02](../risks.md#risk-02) Leakage. A field that is only known after the fact makes a model look good and fail in use. The owner confirms each field.
- [RISK-08](../risks.md#risk-08) Hardware. The encoder and LoRA settings are for NVIDIA only.
- [RISK-17](../risks.md#risk-17) More candidates mean more tries. The replay counts them.

## 5 Out of scope

- A learned combiner. It would need out-of-sample predictions that keep the real mix of repeat and new payees.
- A classification head on the language model. The encoder tests a similar idea first.
- MLX versions, the account as an input, and any model above the size limit of ADR-021.

## 6 Open questions

- **Q-017-1** Are the amount and the date known at prediction time in the owner's work? Is the account? Owner: project owner. Due: before the first real replay with these inputs.
- **Q-017-2** May `modernbert-base` and one more encoder be downloaded? Owner: project owner. Due: before S-M3-19.
