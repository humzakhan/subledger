# Smoke fix: requested LLM checks PASS; matcher FAIL

Offline, public fictional data only; existing adapter, no retraining. Original 106-example cohort: 44 regenerated/model, 62 unchanged cached outputs/model.

| Metric | Base | Adapter |
| --- | ---: | ---: |
| JSON parse | 0.4623 | 0.9811 |
| Schema valid | 0.0000 | 0.9623 |
| Summary exact | 0.0000 | 0.9306 |
| Row F1 (full extraction only) | 0.0000 | 0.8074 |
| QA exact | 0.0000 | 0.5556 |

- Row fix: primary available ISO date + exact Decimal value + normalized descriptor; retain year. Cached F1 0.1413 -> 0.2974; month/day-only diagnostic 0.9442. Printed header context fixes unsupported year guessing.
- Full-output p95/cap p95: old 1144.5/1619.2; new 1319.8/2205.5. Full-extraction cap stops: 0.
- Original adapter JSON failures: 2 QA truncations, 0 invalid escapes. New types: {"truncation": 2}; QA overruns 2572/2640-token caps with unrequested rows through indices 122/125. Rebuilt targets remove these lists. Other schema errors: quoted nulls and invalid dates. Three fictional mismatched rows: smoke_diagnosis.json.
- Categorizer accuracy seen/unseen/heldout: val 0.9968/0.9919/1.0000; test 0.9970/1.0000/1.0000. Heldout n=96/436; unusually easy, no categorizer change.
- Balanced matcher P/R/F1/hard-negative FPR: val 0.1667/0.5000/0.2500/0.5000; test 0.1667/1.0000/0.2857/1.0000. Identical-input contradictory labels remain unresolved; do not advance matcher to full build.
- Rebuilt public LLM n / token p50,p95,max: train 2335 / 1234,1903,2048; val 119 / 1451,2012,2042; test 314 / 1445,1907,2043; ood_test 227 / 1204,1866,2039. Zero overlength drops; every selected source/task group retained.
- Rerun wall 1561.4s; sampled device peak 8553 MiB. Original training: 1756.8s, 1106 input tokens/s; unchanged weights and original evidence archived in reports/smoke_round1.
- >=99% adapter JSON: False. No-arithmetic architecture and real usefulness remain unproven. No private access, commits or pushes.
