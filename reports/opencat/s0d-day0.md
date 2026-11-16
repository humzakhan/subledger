# S0d Day-0: full run in progress

2026-11-16. All four runners completed five public E-dev-select episodes.
The select manifest verified: 14,339 episodes, SHA256
`bb01874779a6ba4678358af710f94ae31122c0a4382051274e0484e6389eca88`.
No sealed/private/fresh data was opened. No commits or pushes.

| GPU smoke | Precision | pairs | seconds | pairs/s |
|---|---|---:|---:|---:|
| Qwen3-Reranker-0.6B | bf16 | 129 | 3.8151 | 33.8127 |
| Qwen3-Reranker-4B | bf16 | 129 | 2.9787 | 43.3075 |

These short measurements include cold kernels and are not steady-state budgets.
TF-IDF trained on 235,393 Delaware rows excluding reserved agencies OR vendors;
the five-episode smoke skipped two native episodes. Local 9B smoke completed via
llama.cpp b11972, Qwen3.5-9B Q4_K_M, three constrained picks without replacement.
No new 9B weights downloaded. p_correct is null for ordinal 9B output.

A separate CUDA environment was installed at
`F:/projects/finance-models-data/opencat/day0-env` (Torch 2.11.0+cu128;
transformers 5.21.0). Repository environment and lockfile were not changed.
An initial CPU reranker attempt was stopped; no CPU throughput result is claimed.

Full sequential run launched with:

```powershell
F:/projects/finance-models-data/opencat/day0-env/Scripts/python.exe -m experiments.opencat.baselines.run_day0 --out F:/projects/finance-models-data/opencat/day0 --resume
```

Outputs are under `F:/projects/finance-models-data/opencat/day0`.
The orchestrator writes scorer results and replaces this report after completion.
**No full Day-0 scores or confidence intervals are claimed yet.**
TF-IDF native/unseen omissions and 9B's 3,000-episode cap must not count as
eligible accuracy failures; the final report uses eligible predictions and
shared-ID paired comparisons (ledger bootstrap CI90, B=2000).

Open questions: provisional vendor keys and the public-map-1 mapping remain
unaudited; Delaware government-card rows do not establish small-business quality.
