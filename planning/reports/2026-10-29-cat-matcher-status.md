# Tickmark categorizer and matcher status — 2026-10-29

Scope: fictional/public-places synthetic data only, on the authorized Windows desktop. No private files, real statements, cloud inference, GPU execution, servers or training. One heavy process; native and Torch threads capped at six, Torch interop at one. Package setup added LightGBM 4.7.0 to the existing local encoder environment.


Latest categorizer: **v3-lite encoder trained on v4.5**, not the older logistic artifact. CPU scores below; full-5k results have the training-overlap caveat described below.

| Artifact / cohort | L3 accuracy (95% clustered CI) | L2 accuracy (95% clustered CI) |
|---|---|---|
| Latest encoder, full 5,000 | 0.7812 [0.7359, 0.8331] | 0.8350 [0.7899, 0.8880] |
| Latest encoder, matched cat-1k | 0.7700 [0.7188, 0.8193] | 0.8290 [0.7796, 0.8746] |
| v4.5 logistic, full 5,000 | 0.7062 [0.6570, 0.7558] | 0.7720 [0.7288, 0.8177] |
| v4.5 logistic, matched cat-1k | 0.7020 [0.6511, 0.7581] | 0.7770 [0.7277, 0.8259] |

On matched cat-1k, the latest encoder exceeds the **4B ≥0.71 target** by 0.060 and the base Qwen 4B **0.422** by 0.348. Its lower CI bound is above 0.71. This is a numeric comparison with an LLM target, not evidence of a fine-tuned 4B. Logistic falls 0.008 short of target on cat-1k. No paired significance comparison with Qwen was run.

Matcher CPU re-evaluation: validation n=4,634, precision 0.997266, recall 0.999315, **F1 0.998289**; test n=4,514, precision 0.993248, recall 1.000000, **F1 0.996612** (TP 1,471 / FP 10 / FN 0); OOD n=178, precision/recall/**F1 1.000000** (41 positive). CIs missing from existing scorer. These reproduce the historical record.

Measured final run wall times: logistic evaluation **5.379 s**, including **0.644 s** loading/vectorization/prediction; matcher **0.939 s**; latest encoder full-set evaluation **52.712 s**, including load, bundle verification, inference and scoring; total **59.076 s**. Both categorizers scored all 5,000 rows, with cat-1k additionally scored for matched comparison; the slow-CPU subset exception was unnecessary. Machine-readable metrics and training receipts: [adjacent JSON](2026-10-29-cat-matcher-status.json).

## Artifacts and training evidence

A trained **v4.5 TF-IDF/logistic categorizer exists** at `F:/projects/finance-models-data/models/local-categorizer-v45-20261029/categorizer.joblib`, SHA256 `b6212352e074e28a444a3ba885c61ff51f51adf307b0edd33fa3d2cc22295804`. Its `manifest.json` and `training-source.py` record raw-descriptor char TF-IDF 3–5 plus one-vs-rest logistic regression, 120,000 sampled training rows from `synthetic/categorizer-v4.5`. Training took 156.420 s (fit 133.785 s). The manifest hashes all 35 TRAIN shards and records 118,488 overlap exclusions, 745,017 eligible rows and zero retained ID/group overlap with cat-1k. Release receipt SHA256: `cd4be7c7f20967e61e4eadcd8a5a0de3043b71aa6722b49e72e4b1d4577e4ed6`.

**Newer trained categorizer artifacts also exist:** `categorizer-encoder-20261029`, `categorizer-encoder-v2-20261029`, and latest `categorizer-v3-lite-20261029`, all under the same `models/` directory. The latest uses multilingual-e5-small revision `614241f622f53c4eeff9890bdc4f31cfecc418b3`, trained on the same v4.5 TRAIN sample. Its `selection.json`, `full/run.json`, packaged source and `bundle-manifest.json` are the training/selection records. Frozen winner: `full`, normalized descriptors, training augmentation and hierarchy smoothing, encoder weight 1. Training history has three epochs; winner fit 390.518 s; recorded overall experiment 1,879.327 s. These are historical training measurements, not this CPU evaluation.

The **matcher was trained**. Artifact: `F:/projects/finance-models-data/synthetic/v3.1-full/models/matcher-v6.joblib`, SHA256 `a69d9f6f0990a3bcd383a06d376ad50c0095657071d6fb325c874f7f82d67615`. Record: `synthetic/v3.1-full/reports/smoke_match.json`; fictional v3.1-full data, 40,118 TRAIN pairs, contract `matcher-pairs-6`, LightGBM engineered observable pair features, fixed probability threshold 0.5. TRAIN SHA256 `e62cdabcdd814da2d9c4a2748f4c0d26e9da1892c4aa800f54596165c063de1e`. Earlier saved matchers exist in `v3-pilot` and `v31-v3full-model-baseline-20261026`; the latter is the older v3-full baseline, not the current v3.1 fit. No matcher was trained for this task.

## Command and method

Run from this branch's repository root in PowerShell:

```powershell
$env:CUDA_VISIBLE_DEVICES=''
$env:OMP_NUM_THREADS='6'
$env:MKL_NUM_THREADS='6'
$env:OPENBLAS_NUM_THREADS='6'
$env:NUMEXPR_NUM_THREADS='6'
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
& F:/projects/finance-models-data/models/encoder-env/Scripts/python.exe experiments/statement-trial/cat_matcher_status.py
```

The committed inference-only adapter uses the existing `finlab.bench.score.summarize`: seed 20261028, 400 merchant-group bootstrap draws for accuracy, 95% percentile intervals. It verifies frozen bench hashes, model hashes and packaged latest-encoder bytes. It uses raw descriptor input for logistic regression and the packaged normalization/tokenizer/masked mean pooling/classification head for the encoder. All predictions use argmax, without abstention. Matcher evaluation reuses `matcher_contract.features` and the exact precision/recall/F1 calculation in `smoke_train_match.py`, without invoking its training entry point. Windows CRLF is normalized for the recorded matcher source hash; the two unchanged calendar functions are loaded by AST to avoid the unrelated Unix `fcntl` import. Evaluation input hashes match the training record. The existing matcher scorer has **no CI implementation**, so matcher CI is missing, not fabricated.

## Limits

The full 5,000-row cat result is descriptive: only cat-1k was excluded from this model's TRAIN cohort. Bench includes TRAIN-derived rows; overlap protection for all 5,000 has not been established. Cat-1k is the matched Qwen comparison cohort. Synthetic performance does not establish real-statement accuracy. Label review caveats remain: the logistic manifest reports independent 300-row WRONG 1.3%, MINOR 9.3%, with the MINOR bar relaxed to 10% and open cleanup items.

The historical v3.1 “0.605” was **macro-F1 0.604507**, not this bench's exact L3 accuracy: `notebook/what-failed.md` records per-split merchant renaming and zero name overlap. It is not a directly comparable baseline. The 4B target 0.71 and Qwen3.5-4B instruct cat-1k baseline 0.422 come from `planning/reports/2026-10-29-bench-v1-baseline-targets.md`.

No new tests or full-project validation were run. No pre-execution plan file was registered; this task followed the user's supplied bounded evaluation request. Search covered repository `src/finlab`, experiments, bench, reports and notebook, plus non-private external models, training, bench and synthetic artifact inventories; it did not read private data. Missing: matcher CIs, independent real-data evidence, and verified full-5k training exclusion.

The latest encoder weights are `F:/projects/finance-models-data/models/categorizer-v3-lite-20261029/full/weights.pt`, SHA256 `bd83a75462f0dda9947906f2a2b378403d0c586a5fe22fd00077beca7ed407ce`; selection record SHA256 `087aa5d25850f3e11dfbe80d01bfc500ddfb7cbf06002f20b9956483f30fd4e4`. The bundle receipt binds configuration, tokenizer, label order, normalization and weights. Its historical GPU result was 0.769 L3; the fresh CPU result is 0.770 on cat-1k. This small numerical/backend difference is disclosed; neither result was used to change selection.

The first two evaluation attempts stopped at provenance/import guards (CRLF source hash, then Unix-only fcntl); they produced no completed matcher evaluation. The adapter was corrected before the successful run. A successful 1k encoder pilot took 58.569 s total, including 53.007 s encoder evaluation; that measured speed justified scoring the full set rather than applying the >15-minute subset exception.

Publication branch: `t3/cat-matcher-status`. Evaluation source base: `143ea2c`; the report commit SHA is supplied in the handoff (a commit cannot contain its own SHA).
