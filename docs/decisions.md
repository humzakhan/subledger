# Decision log

Settled decisions, newest last. Do not re-argue one without new evidence; add a
new entry that supersedes it. Each entry: date, decision, why, source.

| ID | Date | Decision | Why | Source |
| --- | --- | --- | --- | --- |
| D-001 | 2026-10-26 | Two LLM tiers, Qwen3.5-9B and 4B, LoRA on fictional data only; 4B first (scope narrowed for categorizer/matcher by D-009) | Small enough for a normal PC; real data never leaves the machine | [models.md](models.md) |
| D-002 | 2026-10-27 | Categorizer = lookup → confident model → ask user → remember | Models cannot infer what unseen brands sell (≤ 55%) | [models.md](models.md) |
| D-003 | 2026-10-29 | Stop training the LLM on full-taxonomy categorization (`cat_full`) | It took 23% of tokens and cut continuation to 39.3; v5.3 without it recovered to 92.2 | [v53 pilot](../planning/reports/2026-10-29-v53-pilot.md) |
| D-004 | 2026-10-29 | Together quotes need a 30% buffer | Quote $13.28 billed $16.81 | [v53 full report](../planning/reports/2026-10-29-v53-full-4b.md) |
| D-005 | 2026-10-30 | **Real statements are the only test that decides.** Fictional bench = smoke test | v5.3 4B: fictional 0.981, real 0/1,112 rows | [real eval](../planning/reports/2026-10-30-real-eval-4b.md) |
| D-006 | 2026-10-30 | For known banks, a deterministic code parser is the primary reader; LLMs are proposed as fallback (pending user confirmation) | Code parser reconciles 33/33 work and 12/12 holdout statements; Amex CSV 100% | `experiments/real-extract/RESULTS.md` |
| D-007 | 2026-10-30 | No training spend until a real-data benchmark exists and a plan is agreed | User instruction | [GOAL.md](../GOAL.md) |
| D-008 | 2026-10-30 | Training inputs must look like real extracted PDF text, not pre-structured fields | FT emitted null dates/amounts/signs on raw text | branch `t3/fix-real-eval-harness` |
| D-009 | 2026-10-30 | Models trained on real rows are private derivatives: local only, never uploaded/published or sent to Together. Mixed categorizer/matcher training is local; LLM extraction stays fictional-only unless user approves local real-data LoRA | Preserve the private-data boundary while learning from reviewed real-train | [playbook](playbook.md#privacy-consequences-as-decisions) |
| D-010 | 2026-10-30 | Real-dev decides; frozen holdout runs once per release candidate after the dev gate; fictional smoke cannot decide; permission-check external evaluation | Prevent holdout tuning and synthetic-only acceptance | [playbook](playbook.md#eval-tiers) |
| D-011 | 2026-11-02 | Business categorizer = client memory → lookup → review tier (ledger-aware M2 ≥ 0.90, filed with a review flag) → ask with M2 top-3; no silent M2 filing yet | Simulated on fresh public clients: silent 0.964, review 0.961, top-3 0.863, questions −57% with memory; per-client M2 silent 0.935 < 0.95 | [per-client plan](../planning/plans/2026-11-02-per-client-tiers.md) |
| D-012 | 2026-11-02 | Matcher: exact-amount rule with one-to-one assignment proposes links; the user confirms (no silent auto-match). Business clients: no household/synthetic lookup for silent filing (B0); public business lookup only as review suggestions (B1) | Work split 26/26, 0 errors, CP lb 0.868 < 0.99 (n too small); public F2 silent precision 0.9745 -> 0.9987 with B0, B1 review 0.988 | [matcher-proof plan](../planning/plans/2026-11-02-matcher-proof.md) |
| D-013 | 2026-11-14 | rc3 primary metric = burden per 100 rows (ask 1/2/4 by suggestion rank, silent wrong 20) in a forward-chained replay, with silent precision >= 95% as a hard gate; rc1 holdout is spent and may train rc3+ but is never quoted again; matcher targets restated: recall >= 95% needs 59 zero-miss pairs, precision >= 99% needs ~300 predicted pairs | Two Fable 5.1 reviews + Opus-high plan review; headline coverage ignored ask cost and silent-error propagation | [rc3 plan](../planning/plans/2026-11-14-rc3.md) |
| D-014 | 2026-11-19 | North star = **Tickmark Open v0**: tm-reader-9b (flagship), tm-cat-0.6b, tm-gate, benchmarks, harness; released weights from public + fictional data only; matcher out of v0; GOAL.md retired | User wants to go public with what was trained on public data; real-trained models stay private (D-009). v0 categorizer/gate bars are the public E-test gates; real-domain cat results are reported and gate claims only. The archived real cat ≥0.95@0.70 and matcher bars stay with the private line | [NORTHSTAR.md](../NORTHSTAR.md) |

Note 2026-11-02 on D-012: the 26/26 evidence was row-order-dependent; order-independent abstain-on-ties gives 22/26, 0 FP (see `reports/rc1-not-fresh.md`). The decision stands.

Note 2026-11-03 (rc1 holdout): the user authorized Claude Opus 5.5 to label the holdout on their behalf; holdout numbers are agreement with the Claude labelling policy, not user gold. See `planning/plans/2026-11-02-rc1-train-and-bench.md` section 11.
