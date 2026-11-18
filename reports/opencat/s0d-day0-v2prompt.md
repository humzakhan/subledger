# Day-0 edev-v1 select: prompt-v2

2026-11-16. Frozen select manifest `6f7262da6fee446d9044389cb46444465c910aaa4fa282dc9bc1b44de2935dca`; 5,120 episodes. E-test remains sealed.

Eligible subsets per system; shared-ID is the intersection of all four systems. Top-1/recall@3 and 95% percentile CIs use 2,000 ledger-clustered draws (seed 20261116). Deltas are paired top-1 / recall@3 minus stock 4B on exactly the row IDs in that table row. Canonical includes renamed canonical twins; native includes native twins. Frozen eval ranking breaks score ties by cat_id.

| System | Slice | n | Top-1 [95% CI] | R@3 [95% CI] | Delta@1 vs 4B [95% CI], pp | Delta@3 vs 4B [95% CI], pp |
|---|---|---:|---|---|---|---|
| rerank-0.6b | all | 5120 | 18.20 [15.02,21.70] | 36.13 [31.12,41.44] | -21.19 [-26.71,-16.68] | -22.73 [-26.02,-18.70] |
| rerank-0.6b | k0 | 2560 | 10.35 [7.67,13.47] | 26.60 [21.05,33.12] | -22.93 [-28.96,-17.71] | -30.08 [-35.23,-23.50] |
| rerank-0.6b | k4 | 2560 | 26.05 [22.03,30.53] | 45.66 [39.62,51.14] | -19.45 [-25.12,-14.76] | -15.39 [-20.28,-10.74] |
| rerank-0.6b | canonical | 3840 | 14.51 [11.47,18.10] | 30.99 [25.80,37.28] | -25.39 [-31.52,-19.75] | -27.76 [-32.15,-22.18] |
| rerank-0.6b | native | 1280 | 29.30 [21.62,39.71] | 51.56 [41.61,61.82] | -8.59 [-15.26,-4.52] | -7.66 [-12.32,-4.18] |
| rerank-0.6b | original | 2560 | 16.29 [13.13,19.85] | 35.70 [30.95,40.79] | -19.34 [-24.72,-14.90] | -21.48 [-25.43,-16.83] |
| rerank-0.6b | renamed | 2560 | 20.12 [16.65,23.72] | 36.56 [31.24,42.24] | -23.05 [-28.86,-18.10] | -23.98 [-27.52,-19.53] |
| rerank-0.6b | shared-ID | 384 | 14.06 [9.69,19.24] | 30.99 [23.29,40.27] | -23.96 [-30.83,-16.87] | -26.82 [-32.21,-20.85] |
| rerank-0.6b | shared-ID/k0 | 192 | 4.17 [0.88,8.47] | 20.31 [12.26,29.21] | -22.40 [-32.95,-12.77] | -35.42 [-42.27,-27.07] |
| rerank-0.6b | ct-expcat-v1 | 320 | 17.19 [8.85,37.50] | 35.00 [21.02,64.56] | -4.69 [-14.56,5.17] | -9.06 [-18.38,-0.80] |
| rerank-0.6b | dc-mcc-v1 | 320 | 48.44 [37.58,61.07] | 63.12 [54.43,72.60] | -9.06 [-22.67,-1.57] | -9.69 [-19.08,-4.02] |
| rerank-0.6b | delaware-mcc-v1 | 320 | 32.81 [26.18,38.62] | 59.69 [51.00,68.80] | -17.81 [-24.64,-11.92] | -5.31 [-14.77,4.20] |
| rerank-0.6b | guide23-v1 | 1280 | 29.06 [24.87,34.12] | 49.69 [45.95,53.63] | -28.59 [-33.30,-24.24] | -27.66 [-32.25,-23.67] |
| rerank-0.6b | la-exptype-v1 | 320 | 18.75 [0.00,20.69] | 48.44 [19.23,55.89] | -2.81 [-31.82,-0.23] | -6.56 [-36.67,-3.12] |
| rerank-0.6b | schedc-v1 | 1280 | 7.73 [4.55,12.48] | 19.22 [12.62,28.65] | -23.20 [-30.11,-16.07] | -29.38 [-37.61,-17.30] |
| rerank-0.6b | t2125-v1 | 1280 | 6.72 [3.36,11.35] | 24.06 [15.31,34.95] | -24.37 [-35.39,-14.78] | -26.25 [-33.69,-19.37] |
| rerank-0.6b | ct | 1280 | 18.05 [12.43,25.89] | 35.78 [28.18,45.76] | -15.86 [-23.67,-10.05] | -15.47 [-21.68,-9.76] |
| rerank-0.6b | dc | 1280 | 23.44 [20.47,28.24] | 40.55 [35.17,48.42] | -29.53 [-39.04,-18.89] | -28.36 [-37.06,-15.71] |
| rerank-0.6b | delaware | 1280 | 20.16 [15.71,24.45] | 44.14 [38.22,49.61] | -28.67 [-32.58,-24.76] | -24.30 [-28.26,-19.09] |
| rerank-0.6b | la | 1280 | 11.17 [1.04,15.77] | 24.06 [4.23,32.82] | -10.70 [-14.11,-3.77] | -22.81 [-24.55,-16.82] |
| rerank-4b | all | 5120 | 39.39 [32.46,47.17] | 58.87 [52.28,65.26] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | k0 | 2560 | 33.28 [26.35,40.90] | 56.68 [50.37,61.74] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | k4 | 2560 | 45.51 [38.07,53.46] | 61.05 [53.16,68.73] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | canonical | 3840 | 39.90 [32.67,47.14] | 58.75 [51.60,65.19] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | native | 1280 | 37.89 [28.75,51.94] | 59.22 [49.44,70.39] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | original | 2560 | 35.62 [28.83,43.44] | 57.19 [51.25,63.20] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | renamed | 2560 | 43.16 [35.79,51.10] | 60.55 [52.84,67.65] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | shared-ID | 384 | 38.02 [28.08,48.22] | 57.81 [49.36,66.47] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | shared-ID/k0 | 192 | 26.56 [15.94,38.79] | 55.73 [47.53,63.82] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | ct-expcat-v1 | 320 | 21.88 [12.85,40.12] | 44.06 [28.94,71.95] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | dc-mcc-v1 | 320 | 57.50 [42.86,72.34] | 72.81 [62.09,83.93] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | delaware-mcc-v1 | 320 | 50.62 [43.71,58.58] | 65.00 [58.95,73.11] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | guide23-v1 | 1280 | 57.66 [53.06,63.01] | 77.34 [73.52,81.51] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | la-exptype-v1 | 320 | 21.56 [18.18,31.82] | 55.00 [48.08,63.16] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | schedc-v1 | 1280 | 30.94 [23.88,38.93] | 48.59 [40.63,56.09] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | t2125-v1 | 1280 | 31.09 [19.39,44.28] | 50.31 [39.31,62.83] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | ct | 1280 | 33.91 [25.18,43.65] | 51.25 [41.02,61.90] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | dc | 1280 | 52.97 [41.64,63.67] | 68.91 [58.26,76.91] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | delaware | 1280 | 48.83 [42.75,54.21] | 68.44 [62.15,74.29] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| rerank-4b | la | 1280 | 21.88 [4.93,29.81] | 46.88 [22.83,57.18] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| tfidf | all | 3840 | 50.16 [39.20,60.97] | 76.56 [69.47,83.22] | 10.26 [-0.45,24.48] | 17.81 [9.10,27.81] |
| tfidf | k0 | 1920 | 49.79 [37.91,61.11] | 77.29 [70.04,84.32] | 19.32 [8.66,31.96] | 22.29 [15.12,29.41] |
| tfidf | k4 | 1920 | 50.52 [39.83,60.86] | 75.83 [68.53,82.67] | 1.20 [-11.35,17.19] | 13.33 [2.65,26.77] |
| tfidf | canonical | 3840 | 50.16 [39.20,60.97] | 76.56 [69.47,83.22] | 10.26 [-0.45,24.48] | 17.81 [9.10,27.81] |
| tfidf | original | 1920 | 50.16 [39.20,60.97] | 76.56 [69.47,83.22] | 14.32 [3.68,27.97] | 18.70 [9.48,28.10] |
| tfidf | renamed | 1920 | 50.16 [39.20,60.97] | 76.56 [69.47,83.22] | 6.20 [-4.83,21.10] | 16.93 [8.50,28.14] |
| tfidf | shared-ID | 384 | 52.60 [40.50,64.30] | 77.08 [68.17,84.97] | 14.58 [3.21,28.14] | 19.27 [8.54,28.75] |
| tfidf | shared-ID/k0 | 192 | 47.40 [32.87,62.31] | 76.56 [67.12,85.15] | 20.83 [8.67,35.87] | 20.83 [11.82,29.11] |
| tfidf | guide23-v1 | 1280 | 46.09 [32.36,60.82] | 70.62 [52.82,89.15] | -11.56 [-23.08,1.33] | -6.72 [-23.06,10.97] |
| tfidf | schedc-v1 | 1280 | 47.81 [37.09,60.31] | 79.84 [69.45,87.95] | 16.88 [9.25,25.70] | 31.25 [21.33,39.50] |
| tfidf | t2125-v1 | 1280 | 56.56 [38.00,71.23] | 79.22 [68.67,87.34] | 25.47 [-1.30,50.29] | 28.91 [12.50,46.15] |
| tfidf | ct | 960 | 35.83 [28.78,41.87] | 70.00 [60.50,78.74] | -2.08 [-15.04,8.98] | 16.35 [5.65,26.09] |
| tfidf | dc | 960 | 57.50 [34.74,68.29] | 84.79 [72.80,91.65] | 6.04 [-16.49,16.77] | 17.19 [9.13,27.78] |
| tfidf | delaware | 960 | 66.04 [55.83,75.09] | 86.46 [78.42,92.83] | 17.81 [11.08,25.33] | 16.88 [11.34,22.90] |
| tfidf | la | 960 | 41.25 [16.07,82.73] | 65.00 [26.61,89.09] | 19.27 [-16.18,79.27] | 20.83 [-23.50,67.78] |
| llm9b | all | 512 | 46.68 [41.04,52.71] | 76.56 [71.54,81.48] | 8.79 [3.04,13.87] | 17.77 [11.60,23.54] |
| llm9b | k0 | 256 | 38.28 [30.16,45.89] | 71.09 [64.92,77.68] | 7.03 [-1.33,13.96] | 13.28 [7.22,19.23] |
| llm9b | k4 | 256 | 55.08 [46.82,63.12] | 82.03 [75.81,87.17] | 10.55 [2.99,20.12] | 22.27 [13.10,30.86] |
| llm9b | canonical | 384 | 46.09 [37.80,53.92] | 75.26 [68.36,81.32] | 8.07 [1.23,15.17] | 17.45 [10.61,25.26] |
| llm9b | native | 128 | 48.44 [36.28,57.86] | 80.47 [73.25,87.83] | 10.94 [-1.71,20.51] | 18.75 [7.14,27.01] |
| llm9b | original | 256 | 46.88 [40.23,53.81] | 75.78 [70.00,80.89] | 13.67 [6.25,19.61] | 19.53 [11.84,25.59] |
| llm9b | renamed | 256 | 46.48 [39.76,53.08] | 77.34 [70.59,83.25] | 3.91 [-2.77,11.66] | 16.02 [8.90,25.59] |
| llm9b | shared-ID | 384 | 46.09 [37.80,53.92] | 75.26 [68.36,81.32] | 8.07 [1.23,15.17] | 17.45 [10.61,25.26] |
| llm9b | shared-ID/k0 | 192 | 33.85 [24.07,43.43] | 68.75 [61.44,76.76] | 7.29 [-0.72,14.74] | 13.02 [5.58,20.44] |
| llm9b | ct-expcat-v1 | 32 | 31.25 [15.15,61.90] | 71.88 [56.52,95.00] | 15.62 [0.00,34.62] | 18.75 [-13.64,36.59] |
| llm9b | dc-mcc-v1 | 32 | 53.12 [42.50,67.74] | 84.38 [74.47,94.60] | 0.00 [-17.25,23.08] | 18.75 [0.00,40.74] |
| llm9b | delaware-mcc-v1 | 32 | 53.12 [40.53,67.74] | 84.38 [71.88,96.55] | 3.12 [-7.14,15.62] | 18.75 [4.16,35.48] |
| llm9b | guide23-v1 | 128 | 60.16 [48.33,72.00] | 85.16 [76.07,92.04] | 3.91 [-3.39,12.26] | 11.72 [3.37,20.18] |
| llm9b | la-exptype-v1 | 32 | 56.25 [0.00,58.62] | 81.25 [0.00,100.00] | 25.00 [-50.00,31.03] | 18.75 [-100.00,24.14] |
| llm9b | schedc-v1 | 128 | 37.50 [26.06,49.58] | 65.62 [53.72,77.78] | 12.50 [3.15,22.22] | 19.53 [10.00,31.53] |
| llm9b | t2125-v1 | 128 | 40.62 [30.53,48.49] | 75.00 [62.32,83.85] | 7.81 [-9.25,21.72] | 21.09 [4.84,36.73] |
| llm9b | ct | 128 | 41.41 [34.22,49.15] | 67.97 [60.76,75.86] | 13.28 [1.53,22.22] | 18.75 [7.69,26.12] |
| llm9b | dc | 128 | 57.81 [46.67,63.53] | 84.38 [77.78,89.75] | 3.12 [-5.48,8.70] | 12.50 [6.32,20.91] |
| llm9b | delaware | 128 | 50.00 [38.77,59.31] | 80.47 [72.00,86.92] | 1.56 [-5.75,8.38] | 13.28 [2.61,24.27] |
| llm9b | la | 128 | 37.50 [29.99,43.25] | 73.44 [54.29,89.89] | 17.19 [0.00,31.17] | 26.56 [8.89,47.06] |

## Runtime and scope
- rerank-0.6b: 858.3744538999163 seconds; predictions SHA256 `9a30b5e20d9c71c4348683c419ac24abbeb01c9dad306cb3d549fa65cf3c368f`.
- rerank-4b: 4319.764942000154 seconds; predictions SHA256 `11d416d82900bdde9a0f784047b8a47e034bbcd23b66933dda20778adaa00ecf`.
- tfidf: 27.75 seconds; predictions SHA256 `9ba11592b1af36b7634d78f4ccf3bd84209564ef678cfc98294995569a2bb27e`.
- llm9b: 369.26599999982864 seconds; predictions SHA256 `9c78cf0b495be594a1f3dbc1b2b86527d41ff8f3d3bebd18541d07721487cc40`.
- Timing scope: rerankers measure inference only (exclude weight loading); TF-IDF includes pool loading/fitting; 9B includes server startup. The provisional prefix TF-IDF fit took 1741.11s and is excluded from the final table. The abandoned full-batch 4B attempt is excluded.
- TF-IDF/LR: per canonical taxonomy, all distinct text/label original k0 positives from the shuffled hash-stratified pilot mix; exact training/source counts and mix hash are in metadata. The LR fit is bounded at 300 iterations with actual iteration counters in metadata; labels absent from the fit receive zero score; no eval rows are fitted.
- Stock rerankers: bf16, frozen orientation A, max length 1024. 0.6B uses whole-episode candidate batches; 4B uses batches of 8 after an abandoned whole-episode attempt spilled 1.74 GB into shared GPU memory. Batch-dependent floating-point differences remain possible.
- 9B: local b11972 Q4_K_M, seed-stratified 512-episode subset (8 per source/taxonomy/k/rename stratum), orientation A transaction query; existing H3 list-choice prompt. Three constrained choices support recall@3.

## 0.6B counts-only diagnostic
- First-position argmax counts (zero-based): `{0: 144, 1: 316, 2: 1071, 3: 84, 4: 387, 5: 184, 6: 146, 7: 151, 8: 202, 9: 192, 10: 468, 11: 155, 12: 98, 13: 61, 14: 119, 15: 88, 16: 73, 17: 85, 18: 57, 19: 62, 20: 109, 21: 755, 22: 22, 23: 11, 24: 50, 25: 11, 26: 7, 27: 5, 28: 6, 29: 1}`. Frozen cat_id tie-break prediction positions: `{0: 140, 1: 311, 2: 1068, 3: 85, 4: 387, 5: 183, 6: 144, 7: 153, 8: 202, 9: 194, 10: 469, 11: 156, 12: 97, 13: 62, 14: 118, 15: 90, 16: 73, 17: 85, 18: 57, 19: 62, 20: 110, 21: 760, 22: 22, 23: 10, 24: 50, 25: 11, 26: 7, 27: 5, 28: 8, 29: 1}`.
- Tied maxima: 117/5120 (2.29%); median unique score count 21.
- Ten most predicted labels (stable category IDs, counts): `[('Cash & ATM', 665), ('8590', 620), ('10', 288), ('8710', 276), ('16c', 250), ('8910', 154), ('16a', 149), ('Utilities & telecom', 114), ('8523', 113), ('Shopping & retail', 96)]`.
- Episode score-spread min/p25/median/p75/max: `[0.00021236552856862545, 0.029295531079696957, 0.11916092042156379, 0.622306644640048, 0.9984744971643522]`.
- Per-taxonomy most frequent label counts: `{'guide23-v1': {'label': 'Cash & ATM', 'count': 665, 'n': 1280}, 'schedc-v1': {'label': '10', 'count': 288, 'n': 1280}, 't2125-v1': {'label': '8590', 'count': 620, 'n': 1280}, 'delaware-mcc-v1': {'label': 'delaware-mcc:0247', 'count': 22, 'n': 320}, 'dc-mcc-v1': {'label': 'dc-mcc:0053', 'count': 14, 'n': 320}, 'ct-expcat-v1': {'label': 'ct-expcat:0213', 'count': 17, 'n': 320}, 'la-exptype-v1': {'label': 'la-exptype:0297', 'count': 59, 'n': 320}}`.
- Degenerate by majority label/position (global or within taxonomy) or median spread <1e-6: **True** (global dominance=False, taxonomy-local majority=True, flat=False). This diagnostic describes this task, not general model quality.

No new tests or full validation suite. Frozen eval modules were used for ranking/input contracts and the standard scorer; supplementary 95% intervals are computed from ledger sufficient statistics.

## Prompt-v1 to prompt-v2 deltas

| System | Slice | Top-1 delta pp | R@3 delta pp |
|---|---|---:|---:|
| rerank-0.6b | all | -1.70 | -0.41 |
| rerank-0.6b | k0 | -1.48 | -0.35 |
| rerank-0.6b | k4 | -1.91 | -0.47 |
| rerank-0.6b | canonical | -2.29 | -0.31 |
| rerank-0.6b | native | +0.08 | -0.70 |
| rerank-0.6b | original | -2.42 | +0.23 |
| rerank-0.6b | renamed | -0.98 | -1.05 |
| rerank-0.6b | shared-ID | -1.04 | +0.26 |
| rerank-0.6b | shared-ID/k0 | -1.04 | +1.04 |
| rerank-0.6b | ct-expcat-v1 | +0.00 | -1.25 |
| rerank-0.6b | dc-mcc-v1 | -0.62 | -0.62 |
| rerank-0.6b | delaware-mcc-v1 | -1.56 | -0.62 |
| rerank-0.6b | guide23-v1 | -4.14 | -0.08 |
| rerank-0.6b | la-exptype-v1 | +2.50 | -0.31 |
| rerank-0.6b | schedc-v1 | -1.48 | -1.56 |
| rerank-0.6b | t2125-v1 | -1.25 | +0.70 |
| rerank-0.6b | ct | -1.41 | +0.70 |
| rerank-0.6b | dc | -0.70 | -1.02 |
| rerank-0.6b | delaware | -1.80 | -1.48 |
| rerank-0.6b | la | -2.89 | +0.16 |
| rerank-4b | all | +1.31 | +4.37 |
| rerank-4b | k0 | +2.73 | +7.73 |
| rerank-4b | k4 | -0.12 | +1.02 |
| rerank-4b | canonical | +1.72 | +5.36 |
| rerank-4b | native | +0.08 | +1.41 |
| rerank-4b | original | +1.41 | +5.55 |
| rerank-4b | renamed | +1.21 | +3.20 |
| rerank-4b | shared-ID | +1.30 | +5.47 |
| rerank-4b | shared-ID/k0 | +3.12 | +11.46 |
| rerank-4b | ct-expcat-v1 | -3.44 | +0.00 |
| rerank-4b | dc-mcc-v1 | +0.31 | -0.31 |
| rerank-4b | delaware-mcc-v1 | +0.00 | +0.00 |
| rerank-4b | guide23-v1 | +4.22 | +8.67 |
| rerank-4b | la-exptype-v1 | +3.44 | +5.94 |
| rerank-4b | schedc-v1 | +0.78 | +1.88 |
| rerank-4b | t2125-v1 | +0.16 | +5.55 |
| rerank-4b | ct | -0.31 | +1.72 |
| rerank-4b | dc | +2.03 | +2.03 |
| rerank-4b | delaware | +1.87 | +2.97 |
| rerank-4b | la | +1.64 | +10.78 |
| tfidf | all | +0.00 | +0.00 |
| tfidf | k0 | +0.00 | +0.00 |
| tfidf | k4 | +0.00 | +0.00 |
| tfidf | canonical | +0.00 | +0.00 |
| tfidf | original | +0.00 | +0.00 |
| tfidf | renamed | +0.00 | +0.00 |
| tfidf | shared-ID | +0.00 | +0.00 |
| tfidf | shared-ID/k0 | +0.00 | +0.00 |
| tfidf | guide23-v1 | +0.00 | +0.00 |
| tfidf | schedc-v1 | +0.00 | +0.00 |
| tfidf | t2125-v1 | +0.00 | +0.00 |
| tfidf | ct | +0.00 | +0.00 |
| tfidf | dc | +0.00 | +0.00 |
| tfidf | delaware | +0.00 | +0.00 |
| tfidf | la | +0.00 | +0.00 |
| llm9b | all | -0.98 | +1.76 |
| llm9b | k0 | -1.17 | +3.12 |
| llm9b | k4 | -0.78 | +0.39 |
| llm9b | canonical | +0.52 | +3.12 |
| llm9b | native | -5.47 | -2.34 |
| llm9b | original | -2.34 | +1.56 |
| llm9b | renamed | +0.39 | +1.95 |
| llm9b | shared-ID | +0.52 | +3.12 |
| llm9b | shared-ID/k0 | +0.52 | +4.17 |
| llm9b | ct-expcat-v1 | -9.38 | -3.12 |
| llm9b | dc-mcc-v1 | -6.25 | -6.25 |
| llm9b | delaware-mcc-v1 | +0.00 | +0.00 |
| llm9b | guide23-v1 | +1.56 | +3.91 |
| llm9b | la-exptype-v1 | -6.25 | +0.00 |
| llm9b | schedc-v1 | +1.56 | +0.78 |
| llm9b | t2125-v1 | -1.56 | +4.69 |
| llm9b | ct | +0.00 | +2.34 |
| llm9b | dc | -3.91 | +2.34 |
| llm9b | delaware | +0.00 | +1.56 |
| llm9b | la | +0.00 | +0.78 |

Prompt contract: `{"prompt_version": "prompt-v2", "prompt_version_sha256": "3a18f4256becec42d25a474beefe030858712e9e2cccb9456a1df7dca3907323"}`. TF-IDF predictions reused unchanged.

Swap verification: 4,998/5,120 select queries are money out, exactly matching negative amounts; 122 are money in, zero are neutral. All 1,000 sampled mix prompts needed exactly one swap and matched source-episode re-rendering.

Day-0 prompt source is archived in `day0-v2prompt/prompt-source/`. Subsequent example-field parser hardening preserves non-direction JSON bytes and does not change these frozen inputs; its implementation hash is recorded separately in `prompt-v2-verification.json` and S3 receipts.
