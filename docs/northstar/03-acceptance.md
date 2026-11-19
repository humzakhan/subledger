# 03 · Acceptance: what "done" means

Back to [NORTHSTAR.md](../../NORTHSTAR.md). Bars are fixed before training.
A milestone plan may make a bar stricter, never looser, without a user decision.
A fictional score alone never counts as done.

## tm-reader-9b ("number one")

| Test | Bar | Where scored |
| --- | --- | --- |
| bench-v1 core300 extraction (fictional) | ≥ 0.87 headline, beating every model measured (best open: DeepSeek V4.1 Flash 0.867 on core300) | Public, reproducible |
| Row recall / precision | ≥ 0.98 each | bench-v1 and reading bench |
| Unsupported (hallucinated) rows | ≤ 0.001 per row | bench-v1 and reading bench |
| Strict JSON | ≥ 0.99 | all |
| Unseen layouts | Headline within 0.03 of seen layouts | bench-v1 unseen split |
| Reading bench, public split | Beats stock Qwen3.5-9B and the best open model measured; paired CI90 lower bound > 0 | Public (M3) |
| Real statements, local only | Row recall/precision ≥ 0.98, signed amount exact ≥ 0.99 on matched rows, ≥ 90% of statements reconcile in code. **"Wins"** = beats stock Qwen3.5-9B with separated CIs, and is not worse than the code parser on banks the parser knows. Cloud models are never run on real data | User's machine, counts only, on a fresh set. The fresh-N tooling ([fresh-tests](../fresh-tests.md)) scores only cat/matcher today; an extraction fresh-set scorer is part of M3 |
| History Q&A | Tool-call validity ≥ 0.99; answers exact (code computes) ≥ 0.95. Proposed; frozen in the M3 plan before any reader training | Reading bench |

## tm-cat-0.6b

From the [open-cat plan](../../planning/plans/2026-11-16-open-cat-line.md) §6–§7:

- S4 go: best pilot ≥ max(stock 9B, TF-IDF+LR) + 3 pts top-1 with CI90 lower bound > 0 on E-dev; no R1-dev drop > 1 pt vs zero-shot 4B.
- Release (fixed 2026-11-19): plan §7's model gate applied to `tm-cat-0.6b`, because the 4B transfer failed:
  ≥ +5 pts top-1 over stock 9B and TF-IDF+LR on the canonical k0 slice of the frozen shared baseline subset of
  E-test, paired CI90 lower bound > 0.
- Real domain: score on a fresh real set locally (counts only) and report silent precision and coverage with CIs.
  This blocks claims ("works on real statements"), not the release. The private app's real bar (precision ≥ 0.95 at
  coverage ≥ 0.70, archived goal) applies to the private categorizer line, not to Open v0 (D-014).

## tm-gate

At the threshold frozen on E-dev-calib, on E-test: silent precision ≥ 0.95,
Clopper-Pearson lower bound ≥ 0.93, ≥ 200 silent rows, silent coverage ≥ 15%.
If it fails, v0 ships suggest-only (no silent filing). Real-domain silent
precision/coverage is reported with the tm-cat real-domain score above.

## Release-wide

- Licence evidence for every source and base model, plus a NOTICE file.
- Zero private rows in any training set; privacy string scan finds 0 private tokens.
- Third-party PII review of every public benchmark, with counts recorded.
- Claims match evidence: "preview"; no bank or region coverage claimed beyond what was tested.
