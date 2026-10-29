# Categorizer v2: one round and confidence cascade

**Target failed:** v2 L3 .7530 [.7039, .7992], versus v1 .7450 [.6905, .7948]. The 0.8 percentage-point increase is not an established significant improvement. Validation selects v1 for the cascade (.8285 versus v2 blend .816833).

| Slice | V1 L3 | V2 L3 | V2 clustered 95% CI |
|---|---:|---:|---|
| all | 0.7450 | 0.7530 | 0.7039-0.7992 |
| not_in_db_control | 0.9000 | 0.8960 | 0.8333-0.9569 |
| test_fr_qc | 0.8040 | 0.8280 | 0.7227-0.9222 |
| test_unseen_chain | 0.5360 | 0.5440 | 0.4174-0.6825 |
| test_unseen_city | 0.7400 | 0.7440 | 0.6867-0.8016 |

Same exact 120k training-ID hash, declared leakage exclusions, 6000 validation-ID hash, scorer and cat-1k subset as v1. No alias/label repairs. Four epochs maximum; stopped after epoch 3; epoch 1 selected. Validation encoder accuracies .8145/.811167/.808833. Blend grid unchanged; selected 75% encoder. AdamW encoder 2e-5/head 1e-3, batch 64, max length 64, bf16, one process/two CPU threads. MIT [multilingual-e5-base](https://huggingface.co/intfloat/multilingual-e5-base), revision d128750597153bb5987e10b1c3493a34e5a4502a, 278151308 parameters including head. Final holdout scored once; no holdout selection. V2 L3 macro-F1 .6749 (v1 .7143).

V2 CPU **18.70 rows/s**, GPU **1359.01 rows/s**, versus v1 58.79/2787.50. Includes tokenization, encoder and TF-IDF inference; excludes model loading. CPU warmup 64 rows. GPU predictions scored; CPU encoder argmax agreement 0.9940. Throughput is batched, not interactive latency.

Fit 590.81s; experiment wall 715.01s including download/setup inside runner. Estimated energy 68.04 Wh: assumes 365W for all non-CPU-inference wall seconds and 65W for CPU inference. Not metered; assumes power even during download/setup and includes v1 calibration loading. The inherited JSON energy_method incorrectly says downloads excluded; the formula includes them. Excludes final sealing/report writing.

## Cascade (v1 chosen on validation only)

Temperature .9094606792132508 minimizes validation NLL over 401 log-spaced values .05-10. Operational threshold **.5106868147850037**, confidence >= threshold; exactly 90% validation coverage. Applied unchanged to cat-1k: coverage .868, covered accuracy .828341, deferred .132 (132 IDs in deferred-val90.json). No LLM evaluated.

| Ranked coverage | Covered accuracy | Deferred | Descriptive cutoff |
|---:|---:|---:|---:|
| 100% | 74.5000% | 0% | 0.114540599 |
| 95% | 77.7895% | 5% | 0.340316266 |
| 90% | 81.2222% | 10% | 0.450047404 |
| 85% | 83.7647% | 15% | 0.544684052 |
| 80% | 87.6250% | 20% | 0.613844633 |
| 70% | 92.2857% | 30% | 0.763603806 |

Ranked cutoffs describe the frozen holdout confidence distribution, not deployment choices. Stable cohort order breaks ties for exact coverage. Deferred IDs: deferred-ranked-{100,95,90,85,80,70}.json. Predictions/confidences are retained for replay.

Artifact directory: `F:/projects/finance-models-data/models/categorizer-encoder-v2-20261029`. V2 weights/tokenizer/config/labels/L2/TF-IDF, source snapshots, validation probabilities, selection, predictions, deferred IDs, result and per-file hashes are retained. Selected cascade references existing hash-verified v1 bundle `F:/projects/finance-models-data/models/categorizer-encoder-20261029/` (bundle 02d14d00653ad8fb24562daf47b26d008b97bb05e744f090ac4dd7d803d5fb6e).

V2 bundle SHA256: `00d9cd60f043bfcc6518efc68cf3e9bfbff89d966adaa754093a81b95f11fe53` (sorted JSON relative-path/file-hash map). Weights SHA256: `ccfe03f1e46527eedf4b57d284d4790b146b8a86205a311e15aa1dda2bd20d22`. Details in bundle-manifest.json and result.json.

Gaps: below target, broad clustered CIs, unseen-chain weakness, inherited semantic alias overlap and fictional/model-audited labels; no real-statement accuracy established. Calibration and selection share validation, so calibration quality needs separate evidence. Offline bundle reload not exercised; CPU blend accuracy not separately scored. No tests authored or suites run. Runtime work was expressly authorized on Humza-Desktop. No private inputs accessed. Independent Claude review not delegated from implementation child; requested co-author trailer does not assert a review.
