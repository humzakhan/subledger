# S0d edev-v0 SHAKEDOWN (not plan section 9 Day-0)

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
