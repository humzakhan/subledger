# Multilingual encoder: exact cat-1k

**Below the >=0.79 target:** L3 .7450, clustered 95% CI [.6905, .7948]. V0 .7020; point improvement .0430, not a demonstrated statistically significant win.

Model: MIT `intfloat/multilingual-e5-small`, revision `614241f622f53c4eeff9890bdc4f31cfecc418b3`, 117,707,660 parameters including linear head (140 L3 labels). Source: https://huggingface.co/intfloat/multilingual-e5-small .

| Slice | V0 L3 | Selected blend L3 | Clustered 95% CI |
|---|---:|---:|---|
| all | 0.7020 | 0.7450 | 0.6905-0.7948 |
| not_in_db_control | 0.8800 | 0.9000 | 0.8367-0.9573 |
| test_fr_qc | 0.7480 | 0.8040 | 0.7110-0.8954 |
| test_unseen_chain | 0.4480 | 0.5360 | 0.3783-0.6957 |
| test_unseen_city | 0.7320 | 0.7400 | 0.6825-0.7912 |

Every slice has 250 rows; all has 1,000. Exact v0 scorer, truth-class macro-F1, validity gate and clustered bootstrap (400 accuracy / 200 macro-F1 draws; same seed) are unchanged. All-row L3 macro-F1: 0.7143. Coverage 100%, abstention 0%. No final-holdout tuning or second model selection. GPU predictions provide the reported score.

Training: exact v0 loader, exclusions and 120k row-ID hash, raw descriptors only. Four epochs maximum, stopped after epoch 3; epoch 1 selected. Validation reservoir: 6,000 of 99,043 eligible v4.5 val rows, excluding retained train identities except city and exact text. Val encoder accuracies: .8260, .8217, .8153. Probability blend selected on val only: 75% encoder / 25% v0, .8285 versus encoder .8260 and v0 .7755. Learning rates 2e-5 encoder / 1e-3 head; AdamW, batch 64, max length 64, bf16, two CPU threads, one training process.

CPU throughput **58.79 rows/s**; GPU **2787.50 rows/s** (Ryzen 5900X / RTX 3080 Ti). Includes tokenization, forward and v0 prediction; excludes loading/imports. CPU has one warmup batch. CPU/GPU encoder argmax agreement .998: precision can change two encoder answers; CPU blend accuracy was not separately scored. Batched throughput is not interactive latency.

Fit including epoch validation/checkpoint saves: 365.71s; end-to-end experiment 434.67s. Estimated energy 42.65 Wh, assuming 300W GPU + 65W CPU outside CPU inference, 65W CPU during CPU inference. Not metered; excludes setup/download and idle. No tests or full suites were authored/run.

Artifact directory (local, outside git): `F:/projects/finance-models-data/models/categorizer-encoder-20261029/`. Self-contained selected blend includes `weights.pt`, tokenizer, config, labels, L2 map and `v0.joblib`.

Final bundle hash: `02d14d00653ad8fb24562daf47b26d008b97bb05e744f090ac4dd7d803d5fb6e`. This is SHA256 of the sorted JSON relative-path/file-hash map in `bundle-manifest.json`. Weights file SHA256: `63e1aef2927403c7067da70e2ee3d0284421b469443db3cca73e0780cfac4b4c`. Hashes and exact dependencies are in the adjacent JSON. Frozen selection manifest is preserved; post-run packaging added v0/L2 map without changing models/predictions. `run_source.py` preserves the executed source. Committed source additionally saves labels, L2 map, v0 and source snapshot automatically for future runs; those packaging changes were syntax-reviewed, not rerun.

Gas-apparel: [five examples and evidence](categorizer-encoder-gas-audit.md). Cause is incidental char features and brand generalization, with no demonstrated train-side Valero label bug. Tom Thumb has convenience-store/gas gold ambiguity. Null chain IDs let Valero Gas Station aliases survive the declared-key exclusions: semantic brand isolation is incomplete in both runs. No labels or aliases were patched using holdout evidence.

Gaps: below target; wide clustered uncertainty; unseen-chain .536 remains weak. Fictional generator data and partly model-audited labels do not establish real-statement accuracy. Offline artifact reload was not exercised. No independent Claude review was launched because this task is an implementation child and orchestration instructions prohibit further delegation unless its task requests it. Co-author trailer is included as explicitly requested, not a claim of independent review.
