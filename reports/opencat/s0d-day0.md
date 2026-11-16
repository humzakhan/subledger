# S0d edev-v0 SHAKEDOWN (not v1 Day-0)

## Stock 0.6B rescore, 2026-11-16

Fresh official-format rescore reproduced **11.89762187% top-1 on all 14,339 select episodes**, and **12.86916481% on 12,596 k=0 episodes**, exactly matching the prior headline values. Missing predictions: zero. Canonical-only top-1 1.165821% (7291), native 29.145638% (5548), renamed 0.266667% (1500). These are dev shakedown results, not release-quality conclusions.

Shared frozen orientation A: transaction query, category document; official system prefix, empty-think suffix, yes=9693/no=2152, left padding, last position, explicit log-softmax over [no,yes]. No official-format/scoring bug established. Matched first 300 guide23 k0 episodes: 0.6B A 0/300 under bf16 single, bf16 batch24 and fp32 batch24; 0.6B B 4/300; stock 4B A 133/300 (44.3333%). Full factorial diagnostics and token audit: s2c-code.md and external s2c-parity/.

Rescore: 368633 pairs / 1912.276 seconds = 192.77185 pairs/s; bf16 SDPA, 1024-token cap, episode candidate batches of 23 or 30. Base weights only. Frozen select manifest SHA256 bb01874779a6ba4678358af710f94ae31122c0a4382051274e0484e6389eca88. Predictions: F:/projects/finance-models-data/opencat/s2c-parity/edev-v0-stock06.jsonl; SHA256 d6627abc623a1c146c282e9262955da3c4270b51e40455e52d1c30a29e407207. Unchanged eval.score aggregated the complete select into s2c-parity/scored/report.json. Exact headline reproduction does not imply bitwise probability parity. No v1 scoring, sealed scoring, 9B run or pilot training ran.

## Earlier historical comparison


2026-11-16. Real Day-0 will run on edev-v1 after maps freeze. Stock-model historical predictions only; these are not the smoke adapters. No 9B run. Remaining Day-0 wrapper/reranker processes stopped before GPU smokes; 448 complete 4B predictions retained.

The unchanged experiments/opencat/eval/score.py scored each system only on its eligible IDs, in separately frozen subsets. Pair comparisons use shared-ID intersections. Missing partial-4B/native TF-IDF predictions never count as failures. Original select manifest verified: 14,339 episodes, SHA256 bb01874779a6ba4678358af710f94ae31122c0a4382051274e0484e6389eca88.

| System | Eligible n | All top-1 | k=0 n | k=0 top-1 |
|---|---:|---:|---:|---:|
| rerank-0.6b | 14,339 | 11.8976% | 12,596 | 12.8692% |
| tfidf | 8,791 | 75.0313% | 7,048 | 74.9291% |
| rerank-4b | 448 | 49.1071% | 399 | 47.8697% |

TF-IDF trained on 235,393 Delaware rows excluding reserved agencies OR vendors, under frozen legacy public-map-1. Its 8,791 eligible episodes are canonical/renamed guide23-v1; 5,548 native/unseen episodes skipped. Historical identities remain unchanged; NSI migration is accepted for future builds.

| Comparison: first minus second | Shared n | All top-1 delta | k=0 delta |
|---|---:|---:|---:|
| rerank-0.6b minus rerank-4b | 448 | -37.5000% | -35.3383% |
| rerank-0.6b minus tfidf | 8,791 | -74.0189% | -74.8723% |
| rerank-4b minus tfidf | 272 | -31.6176% | -32.7354% |

Full slice metrics and paired ledger bootstrap CI90 (B=2000): F:/projects/finance-models-data/opencat/s2c-owner/day0-scored/. Collected scopes: day0-summary.json. Use intersections for comparisons across systems. The unusually low 0.6B canonical result is reported as observed; historical predictions were not rebuilt and inference parity is unestablished. No release-quality conclusion. No sealed/private/fresh data opened.
