# S3 batch 1: prompt-v2

Round 1: P0 OOM at 384/275,000 pairs; its resumed attempt also OOM.
Round 2: cancelled; no completed pilot or statistical verdict.
Neither round produced a completed comparator or statistical keep/drop evidence.

Swap verification: 4998/5120 select directions are money out (exact negative share); 1000/1000 mix pairs match episode re-renders, one swap each.
Public data only. E-test/E-dev-calib untouched. No commits, pushes, new tests or full validation suite.
All rates below are percentages; differences are percentage points, paired CI90 clustered by ledger (2,000 draws, seed 20261116).
Keep requires all top-1 delta >=1 pp, CI90 lower >0, rename drop increase <=1 pp. Independent R1-dev veto remains pending.

P0: default negatives/descriptions on; L1: descriptions off in training and scoring; L2a: uniform same-list random negatives; L2b: lexical-confusable negatives.

| Pilot | Top-1 all / k0 | Delta all [CI90] | Rename drop | Pairs | Train wall / score seconds | Final loss | Peak GiB allocated / reserved | Verdict |
|---|---:|---|---:|---:|---:|---:|---|---|
| P0 | 48.05 / 46.88 | +0.00 [+0.00,+0.00] | 0.31 | 275000 | 22532.6 / 1502.3 | 0.226404 | 2.209 / 2.609 | comparator |
| L1 | 59.71 / 48.87 | +11.66 [+5.57,+16.45] | -0.43 | 275000 | 21884.6 / 1438.4 | 0.563798 | 2.208 / 2.682 | provisional keep |
| L2a | 61.33 / 51.84 | +13.28 [+6.61,+18.71] | 0.47 | 275000 | 23006.5 / 1596.2 | 0.367582 | 2.209 / 2.609 | provisional keep |
| L2b | 54.71 / 48.67 | +6.66 [-3.38,+13.58] | 0.35 | 275000 | 23866.2 / 1573.1 | 0.552510 | 2.209 / 2.609 | drop |

| Pilot | Slice | Top-1 | R@3 | Delta top-1 [CI90] | Delta R@3 [CI90] |
|---|---|---:|---:|---|---|
| P0 | all | 48.05 | 70.64 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | k0 | 46.88 | 70.94 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | canonical | 46.22 | 71.72 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | native | 53.52 | 67.42 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | original | 48.20 | 72.23 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | renamed | 47.89 | 69.06 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | ct-expcat-v1 | 25.31 | 41.25 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | dc-mcc-v1 | 37.50 | 61.88 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | delaware-mcc-v1 | 54.69 | 69.06 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | guide23-v1 | 42.50 | 78.44 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | la-exptype-v1 | 96.56 | 97.50 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | schedc-v1 | 41.25 | 62.11 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | t2125-v1 | 54.92 | 74.61 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | ct | 30.47 | 57.97 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | dc | 47.97 | 68.52 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | delaware | 58.28 | 76.25 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| P0 | la | 55.47 | 79.84 | +0.00 [+0.00,+0.00] | +0.00 [+0.00,+0.00] |
| L1 | all | 59.71 | 81.99 | +11.66 [+5.57,+16.45] | +11.35 [+9.40,+13.70] |
| L1 | k0 | 48.87 | 79.88 | +1.99 [-7.11,+9.78] | +8.95 [+6.50,+12.19] |
| L1 | canonical | 59.53 | 83.80 | +13.31 [+4.72,+20.21] | +12.08 [+9.13,+15.26] |
| L1 | native | 60.23 | 76.56 | +6.72 [+3.51,+11.45] | +9.14 [+5.73,+13.62] |
| L1 | original | 59.49 | 81.95 | +11.29 [+5.30,+15.97] | +9.73 [+7.93,+12.04] |
| L1 | renamed | 59.92 | 82.03 | +12.03 [+5.91,+16.86] | +12.97 [+10.43,+15.71] |
| L1 | ct-expcat-v1 | 33.44 | 58.75 | +8.12 [+3.93,+17.12] | +17.50 [+13.16,+22.13] |
| L1 | dc-mcc-v1 | 50.31 | 74.06 | +12.81 [+6.21,+21.30] | +12.19 [+6.54,+20.35] |
| L1 | delaware-mcc-v1 | 60.94 | 75.31 | +6.25 [-1.22,+12.88] | +6.25 [+1.82,+10.09] |
| L1 | guide23-v1 | 69.45 | 90.94 | +26.95 [+20.05,+33.05] | +12.50 [+7.78,+16.75] |
| L1 | la-exptype-v1 | 96.25 | 98.12 | -0.31 [-0.34,+0.00] | +0.62 [+0.00,+0.68] |
| L1 | schedc-v1 | 53.36 | 77.11 | +12.11 [+7.11,+17.04] | +15.00 [+11.65,+19.63] |
| L1 | t2125-v1 | 55.78 | 83.36 | +0.86 [-14.12,+16.42] | +8.75 [+4.54,+14.95] |
| L1 | ct | 48.91 | 71.72 | +18.44 [+13.62,+23.29] | +13.75 [+8.86,+18.42] |
| L1 | dc | 60.78 | 77.42 | +12.81 [+9.78,+17.19] | +8.91 [+6.94,+12.91] |
| L1 | delaware | 68.20 | 86.56 | +9.92 [+6.89,+13.12] | +10.31 [+7.57,+14.04] |
| L1 | la | 60.94 | 92.27 | +5.47 [-29.37,+25.47] | +12.42 [+6.37,+24.27] |
| L2a | all | 61.33 | 79.20 | +13.28 [+6.61,+18.71] | +8.55 [+4.03,+13.79] |
| L2a | k0 | 51.84 | 72.50 | +4.96 [-4.65,+13.17] | +1.56 [-6.43,+10.70] |
| L2a | canonical | 59.84 | 77.60 | +13.62 [+4.92,+20.82] | +5.89 [+1.65,+10.55] |
| L2a | native | 65.78 | 83.98 | +12.27 [+6.60,+19.18] | +16.56 [+7.88,+27.72] |
| L2a | original | 61.56 | 80.27 | +13.36 [+6.64,+18.63] | +8.05 [+3.92,+13.03] |
| L2a | renamed | 61.09 | 78.12 | +13.20 [+6.45,+18.73] | +9.06 [+2.85,+15.05] |
| L2a | ct-expcat-v1 | 43.75 | 77.19 | +18.44 [+1.76,+26.27] | +35.94 [+7.35,+51.07] |
| L2a | dc-mcc-v1 | 59.06 | 80.31 | +21.56 [+11.98,+31.82] | +18.44 [+12.70,+23.26] |
| L2a | delaware-mcc-v1 | 62.81 | 78.44 | +8.13 [+2.63,+13.13] | +9.38 [+3.70,+14.69] |
| L2a | guide23-v1 | 68.12 | 80.31 | +25.63 [+17.72,+32.26] | +1.87 [-3.56,+8.50] |
| L2a | la-exptype-v1 | 97.50 | 100.00 | +0.94 [+0.00,+1.03] | +2.50 [+0.00,+12.50] |
| L2a | schedc-v1 | 56.48 | 75.23 | +15.23 [+10.48,+19.57] | +13.12 [+8.50,+17.30] |
| L2a | t2125-v1 | 54.92 | 77.27 | +0.00 [-14.69,+15.23] | +2.66 [-6.19,+12.74] |
| L2a | ct | 48.20 | 71.95 | +17.73 [+10.20,+24.65] | +13.98 [+3.57,+25.50] |
| L2a | dc | 60.94 | 82.50 | +12.97 [+6.75,+21.12] | +13.98 [+9.05,+23.49] |
| L2a | delaware | 72.42 | 85.55 | +14.14 [+9.83,+18.62] | +9.30 [+6.32,+13.15] |
| L2a | la | 63.75 | 76.80 | +8.28 [-27.36,+29.35] | -3.05 [-18.94,+6.02] |
| L2b | all | 54.71 | 78.34 | +6.66 [-3.38,+13.58] | +7.70 [+5.24,+10.18] |
| L2b | k0 | 48.67 | 73.83 | +1.80 [-7.40,+8.68] | +2.89 [-1.72,+7.46] |
| L2b | canonical | 52.34 | 78.28 | +6.12 [-6.68,+15.70] | +6.56 [+3.25,+9.83] |
| L2b | native | 61.80 | 78.52 | +8.28 [+4.74,+13.42] | +11.09 [+7.28,+16.98] |
| L2b | original | 54.88 | 78.40 | +6.68 [-3.37,+13.67] | +6.17 [+3.60,+8.74] |
| L2b | renamed | 54.53 | 78.28 | +6.64 [-3.56,+13.62] | +9.22 [+6.47,+11.92] |
| L2b | ct-expcat-v1 | 30.94 | 51.25 | +5.63 [+0.97,+16.48] | +10.00 [+4.92,+21.51] |
| L2b | dc-mcc-v1 | 56.56 | 83.75 | +19.06 [+12.33,+25.97] | +21.88 [+18.01,+26.59] |
| L2b | delaware-mcc-v1 | 61.56 | 79.06 | +6.87 [+2.11,+11.60] | +10.00 [+3.54,+16.36] |
| L2b | guide23-v1 | 66.95 | 79.22 | +24.45 [+17.06,+30.73] | +0.78 [-3.82,+6.06] |
| L2b | la-exptype-v1 | 98.12 | 100.00 | +1.56 [+0.00,+1.71] | +2.50 [+0.00,+12.50] |
| L2b | schedc-v1 | 47.89 | 75.47 | +6.64 [-0.11,+12.86] | +13.36 [+4.91,+21.02] |
| L2b | t2125-v1 | 42.19 | 80.16 | -12.73 [-36.74,+9.61] | +5.55 [+0.99,+11.45] |
| L2b | ct | 40.00 | 62.42 | +9.53 [+6.15,+13.26] | +4.45 [+0.58,+8.91] |
| L2b | dc | 60.62 | 79.30 | +12.66 [+6.24,+22.47] | +10.78 [+5.95,+18.75] |
| L2b | delaware | 66.80 | 85.23 | +8.52 [+5.93,+11.65] | +8.98 [+6.30,+12.45] |
| L2b | la | 51.41 | 86.41 | -4.06 [-63.27,+20.42] | +6.56 [-6.80,+11.34] |

Settings: bf16 0.6B; r16/alpha32, seven projections, AdamW LR 0.0002; 512 max tokens; 9 GiB cap; checkpointing on.
Scoring uses candidate batches of 16, max 512 tokens, for every 0.6B arm.
Optimizer steps use 16 pairs, split at the padded-token budget; the final step has 8 pairs to reach exactly 275,000. BCE is normalized per pair.
Final loss is mean BCE on the final 8-pair optimizer step.
L2b uses highest lexical overlap, with seeded ties filling fixed group sizes.
Calibration: 7,296 pairs in 623.1 wall seconds, 2.208 GiB allocated / 2.607 GiB reserved peak. All four pilots completed without OOM.
Mix order is preserved. Calibration is discarded; settings and peak are in runs/s3-v2-settings.json.
Prompt contract: `{"prompt_version": "prompt-v2", "prompt_version_sha256": "6045ed6685bacae81ab06b505c62e97bc762549b8e51da19b3f7efdeeafbe8a2"}`.

Adapters:
- P0: `F:\projects\finance-models-data\opencat\runs\s3-v2-p0\checkpoint` (token budget 4096).
- L1: `F:\projects\finance-models-data\opencat\runs\s3-v2-l1\checkpoint` (token budget 4096).
- L2a: `F:\projects\finance-models-data\opencat\runs\s3-v2-l2a\checkpoint` (token budget 4096).
- L2b: `F:\projects\finance-models-data\opencat\runs\s3-v2-l2b\checkpoint` (token budget 4096).

Historical round-1 adapter remains at `F:/projects/finance-models-data/opencat/runs/s3-p0/checkpoint/`.
Full machine-readable statistics: `F:/projects/finance-models-data/opencat/runs/s3-v2-results.json`. Process wall times include manifest verification and model loading; score timing includes model loading but excludes module import. CPU eval is separate.
