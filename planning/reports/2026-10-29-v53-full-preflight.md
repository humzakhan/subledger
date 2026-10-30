# v5.3-full preflight — 2026-10-29

Verdict: PASS for the requested preflight. **No training job launched.** Windows CPU only; no GPU, private paths, tests/full validation, merge or force push. Base origin/main `26d0f3db6c7ab68f09522502bbf328f580d4dd2f`; branch `preflight/v53-full-20261029`. Final SHA is the pushed commit containing this report.

| Check | Result | Evidence |
|---|---|---|
| Deterministic mix / retention | PASS | 16,800 train / 960 val; all non-cat_full v52 rows retained exactly; +800 continuation from screened unused v51 source rows. Seed20261029; first 21 rows reordered for preview coverage. |
| Re-run v52 screens | PASS | Source input/namespace hashes, benchmark input/group, category descriptor/identity closure, input dedup, train/val group exclusions re-run by inherited builder. Counts below. |
| Benchmark isolation | PASS | Zero output statement-ID and input-hash overlap against full.jsonl, core300.jsonl and prompt examples; full.jsonl includes all 340 QA and 165 full-extraction rows. Train/val input and group overlap zero. Category identity closure inherited. |
| Every-row static checks | PASS | 17,760 strict chat/JSON/schema, scalar/map envelope, terminal EOS and continuation start/contiguity checks; no sequence >16,384. |
| Model limits/config | PASS | Live max SFT131072; LoRA rank<=128; batch min=max8. SDK request builder accepts packing=True and exact config. Limits response has no separate packing capability flag. |
| Upload and file check | PASS | SDK check_file passed both; provider COMPLETED, valid=true, nlines16800/960 and bytes match. No duplicate uploads. |
| Token parity/masking | PASS | 42/42 comparisons, three per kind per split; local token IDs equal remote; one final assistant trained span after assistant/<think>, closing </think> and JSON body present. |
| Budget | PASS | Live $13.283421312; estimation_available and allowed_to_proceed true. <=19 gate; ledger reservation cap20. No eval1 fallback needed. |
| Post-run path readiness | PASS (existing artifacts/source) | Pilot-3 same rank32/alpha64, 496 tensors, 259,794,448-byte adapter; adapter and converted GGUF hashes match prior receipts. Mirror converter and bounded archive path reused; 503 GiB free (>80 GiB guard). New full-run artifacts cannot be executed before training. |

Training file: `file-d8960405-630e-4027-8dd2-35d5645bf33b`. Validation file: `file-9ac96cbe-7306-473d-8ccf-1047b3fc0a75`.
Exact launch config SHA256 (file bytes including newline): `463d1582c2f22fda6dfd96a425ce51435cefe43cf7487c88c7f82754da061089`.
Live quote: `{"allowed_to_proceed": true, "credit_limit": 0, "estimated_eval_token_count": 1210276.0, "estimated_total_price": 13.283421312, "estimated_train_token_count": 18556720.0, "estimation_available": true, "user_limit": null}`.

## Mix and maximum tokens

| Kind | Train rows | Train max | Val rows | Val max |
|---|---:|---:|---:|---:|
| cat_compact | 4000 | 165 | 200 | 164 |
| continuation | 2400 | 3086 | 90 | 3080 |
| full_extraction | 2400 | 5060 | 160 | 4975 |
| qa_closing | 2400 | 1572 | 160 | 1566 |
| qa_currency | 2400 | 1565 | 160 | 1548 |
| reconciliation | 1600 | 1596 | 100 | 1590 |
| summary | 1600 | 2434 | 90 | 2427 |
| cat_full | 0 | — | 0 | — |

Local full-chat tokens: train 23,657,491; val 1,361,221.

## Screening exclusions

| Source screen | Excluded |
|---|---:|
| train|benchmark_cat_descriptor | 270 |
| train|benchmark_cat_identity_closure | 0 |
| train|benchmark_input_hash | 2 |
| train|benchmark_statement_id | 6 |
| train|duplicate_input | 637 |
| train|train_correlation | 0 |
| val|benchmark_cat_descriptor | 106 |
| val|benchmark_cat_identity_closure | 2 |
| val|benchmark_input_hash | 0 |
| val|benchmark_statement_id | 0 |
| val|duplicate_input | 52 |
| val|train_correlation | 0 |

Counts are per guard (may overlap), with dedup/group screens sequenced exactly as v52. Final-output overlaps are zero. Original alias closure is conservative, not semantic deduplication or human adjudication.

## Exact configuration

```json
{
  "batch_size": 8,
  "early_stopping_enabled": false,
  "gradient_accumulation_steps": 1,
  "learning_rate": 0.0001,
  "lora": true,
  "lora_alpha": 64,
  "lora_dropout": 0.05,
  "lora_r": 32,
  "lora_trainable_modules": "all-linear",
  "max_grad_norm": 1,
  "max_seq_length": 16384,
  "model": "Qwen/Qwen3.5-4B",
  "n_checkpoints": 2,
  "n_epochs": 2,
  "n_evals": 2,
  "packing": true,
  "random_seed": 20261029,
  "train_on_inputs": false,
  "train_vision": false,
  "training_file": "file-d8960405-630e-4027-8dd2-35d5645bf33b",
  "training_method": "sft",
  "validation_file": "file-9ac96cbe-7306-473d-8ccf-1047b3fc0a75",
  "warmup_ratio": 0.03,
  "weight_decay": 0
}
```

## Step math and launch risks

Effective batch =8×1=8. Unpacked: ceil(16800/8)×2=4,200 optimizer steps; ceil(4200×0.03)=126 warmup steps. Ideal packed estimate using complete local chat tokens: ceil(23657491/16384)=1,444 packed sequences/epoch; ceil(1444/8)×2=362 steps; ceil(362×0.03)=11 warmup steps. This is a packing estimate, not an exact provider schedule: packing fragmentation, sharding and rounding are not exposed by the free endpoints. Quote token counts are billing estimates and are not a documented packed-step count.
LR1e-4 matches pilot-3, but ~362 packed steps with ~11 warmup steps is a short schedule and the full run has two epochs. Retain requested settings; inspect epoch-1 against final before promotion. n_checkpoints2 requests the epoch-1 and final checkpoints, but actual artifact availability must be confirmed from the completed job.
No hard budget/data/schema blocker found. Stop launch if remote file identities/config change, live quote exceeds19 or becomes unavailable, or preview parity fails. Refresh quote at launch. credit_limit=0 is returned alongside allowed_to_proceed=true; the estimate does not independently verify the stated $23 wallet balance. Seven inherited train continuation rows have all transaction values illegible: structural indexing passes, semantic labels remain unadjudicated. Prior pilot category collapse and adaptive benchmark reuse limit generalization; skip taxonomy cat as requested.

## Post-run commands (not executed)

The future launcher must consume launch-config.json exactly and record one full-4b job-created event; do not use the generic together launch defaults (3 epochs/LR1e-5). The wrapper below only downloads/converts. Mirror mode requires same-job merged metadata parity and existing preview receipt; do not reuse pilot weights as full-run weights. Review converter warnings/config fallback before evaluation.

```powershell
$env:PYTHONPATH="$pwd/src"
$py="$env:TEMP/finlab-together-research/venv/Scripts/python.exe"
& $py experiments/v53_full/postrun.py download
& $py experiments/v53_full/postrun.py convert
& $py experiments/v53_full/postrun_prepare.py
# Separate terminal: owns the foreground server; stop with Ctrl+C after the bench commands.
& $py -m finlab.bench.serve --registry F:/projects/finance-models-data/training/v53-full-20261029/benchmark-registry.yaml --model qwen3.5-4b-ft-v53-full --binary F:/projects/finance-models-data/runtime/llama.cpp/b11972/llama-server.exe --execute
# In the bench terminal, set $py and PYTHONPATH as above:
& $py -m finlab bench run --model qwen3.5-4b-ft-v53-full --set core300 --registry F:/projects/finance-models-data/training/v53-full-20261029/benchmark-registry.yaml --concurrency 1
& $py -m finlab bench run --model qwen3.5-4b-ft-v53-full --set full --registry F:/projects/finance-models-data/training/v53-full-20261029/benchmark-registry.yaml --concurrency 1
& $py -m finlab bench score
```

The full command uses a hash-bound subset of all340 QA questions; no cat inference. core300 headline_split_macro is the target (4B>=0.81); read row_recall/row_precision in score slices and QA field_exact in the selected full result. 640 requests (97 QA repeated), 543 unique IDs. Expected 70–100 minutes inference plus 5–15 minutes download/conversion, inferred from pilot-3’s34.5 minutes for440 mostly-scalar rows; model output length can change this materially. Single server/parallel1, frozen prompts, seed20261028, thinking disabled, output8192 inherited from pilot registry.

## Evidence inventory

Runtime root: `F:/projects/finance-models-data/training/v53-full-20261029`. Key read only by existing t.client; never persisted. No remote job create endpoint exists in preflight driver.

| File | SHA256 |
|---|---|
| manifest.json | `baee11f253f2fa1f610d2c2a2eb64513d6259092c5398e1e06f876a8ddffa799` |
| train.jsonl | `3e18c3ac2508df41345d73a14a0bab1218bf7d3a4a0bf49b73eee49d910663f6` |
| val.jsonl | `100bb9cdb2e495849dfe6211a8e749133f43b815c427f166e9c60671e9891630` |
| source-rows.json | `e97155e472945ce365efeda0ef2e8a8e287a8f99bd61fc29347b216a6ac0ee5e` |
| launch-config.json | `463d1582c2f22fda6dfd96a425ce51435cefe43cf7487c88c7f82754da061089` |
| estimate.json | `d3a997f54342fac5412782339a89cdb28b7a99fca7c7d9e983a5fce6fb6453b7` |
| preview-parity.json | `0feb751a6b8f87f51ee62c73c8a24c89e745dfa38a2c3b9dedd217cff30d1881` |
| model-limits.json | `ae51ea7a822c7ff297ab2df3ed470029520bb8c79925411935c3576e1e0e73eb` |
| postrun-readiness.json | `fadd3e02eba1efe52b9fd0ea0d02002db90773ccd6794af3868099c7a775d492` |

Observed work approximately 19:57–20:05 America/Toronto, about 8 minutes against M/40-minute target (60-minute hard stop); no workers. This is the requested dataset/API preflight and source review, not a training run or new GPU/runtime validation.
