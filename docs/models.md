# Tickmark model strategy

> **Superseded as the target by [NORTHSTAR.md](../NORTHSTAR.md) (2026-11-19).** This page is the history of the private-app four-model plan.

Status: decided by the user, 2026-10-26 (LLM tiers) and 2026-10-27 (categorizer
design). Update this file when a decision changes. Do not re-derive it from chat.

## Product

Tickmark is a fully offline desktop app for an accountant with many client
statements. Its job: complete ledger, categorize, match transfers, reconcile,
answer questions, export. A deterministic code core owns Decimal arithmetic,
reconciliation, gaps and exports. Models never do the arithmetic.

## The four models

Live status and scores: [STATUS.md](../STATUS.md). The status column below is the 2026-10-27 snapshot.

| Model | Type | Use case | Status (2026-10-27) |
| --- | --- | --- | --- |
| Qwen3.5-9B (main) | LoRA fine-tuned LLM | Statement extraction to the schema, merchant cleaning, explanations, Q&A via tool calls | Not trained yet |
| Qwen3.5-4B (flash) | LoRA fine-tuned LLM | Same tasks, faster and smaller, for weaker machines | Not trained yet. Untrained, it was tested as categorizer fallback |
| Matcher | Small trained classifier | Links transfers, card payments and duplicates so money is not double counted | Ready. v3.1 test F1 .997 |
| Categorizer | Lookup → confident LLM → ask user → remember | Spending/tax categories for budgets, summaries, bookkeeping buckets | Not ready. See below |

**LLM tier rule:**
- Both tiers train in the same cloud session on the fictional export only, 4B first.
- The 9B ships only if it clearly beats the 4B on the user's real held-out statements, evaluated locally.
- No 27B, except possibly as a cloud-only reference.
- Private and real-derived data never leaves the machine.

## Why fine-tune at all (our edge)

The edge is not being smarter than frontier cloud models. It is the combination:

1. **Private and offline.** Client statements never leave the machine. For an accountant this is often a legal and trust requirement. Cloud models are better readers but cannot be used on client files.
2. **Narrow and reliable.** One job only: CA/US statements, EN/FR, exact transactions in our schema, tool calls instead of mental arithmetic. Specialisation should let a 4B–9B model match a large general model on this one task.
3. **Small enough for a normal PC.** It runs locally. The 4B measured ~92 ms/row on an RTX 3080 Ti.

Untrained small models typically break the output format, drop or merge rows on multi-page statements, mishandle signs and French number formats (`1 234,56 $`), and attempt arithmetic. The fine-tune targets exactly these failures.

**Not yet proven.** Fine-tuning has not been shown to beat the untrained model.

**Required gate before and after cloud training:**
1. Run the untrained 4B and 9B locally on the real held-out statements as the baseline.
2. The fine-tuned models must clearly beat that baseline.

If the baseline is already near ceiling, shrink or skip the fine-tune.

## Categorizer: what we learned (catpatch1–4)

Plans and results: `planning/plans/2026-10-27-categorizer-*.md`.

- A brand lookup (OSM name-suggestion-index + Wikidata, 3,551 keys) is 100% precise when it hits. It covered only ~38% of probe brands.
- Char TF-IDF and e5-small models cannot infer what an unseen brand sells (≤55%). More synthetic data does not fix this.
- Untrained Qwen3.5-4B as fallback: lookup + LLM got 71% on an external set. With a 0.8 confidence threshold it reached ~91% precision at 64% coverage.
- **Design:** lookup → LLM only when confident → otherwise ask the user → remember the answer as a merchant rule. Non-merchant rows (transfers, fees, interest) use the char model (99.7%).
- The fine-tuned 9B is the preferred fallback candidate once trained.
- **Real accuracy needs the user's reviewed real labels.** The latest 6 months per bank stay held out.

## Decision 2026-10-27

Download open place data, normalize it locally, and use it both for runtime
merchant lookup and for generating categorizer data. Support maximum categories
through one fine-grained hierarchical taxonomy, rolled up into multiple views:
personal budgets and bookkeeping (CRA T2125/T776). Tax treatment requires client
context and review; merchant identity alone does not establish deductibility.
Implementation and frozen targets: [places reference and taxonomy v2](../planning/plans/2026-10-27-places-reference-taxonomy.md).

Places reference experiment status (2026-10-27): T1 FAIL; T2 PASS; T3 PASS; T4 PASS; T5 PASS; T6 PASS. L3 98.807238%; unmapped 155,296; hierarchy/views 15/71/338. top1 0.899917; precision 0.999103; coverage 0.836083; L1 0.999900. p95 TEST 12.322 / control 13.094 ms on verified native WSL replica; canonical DB 22,513,672,192 bytes (20.967 GiB), plus same-size native cache. Direct latest FSQ remains gated; Canadian coverage is limited by unknown operating status. See the linked plan for frozen metrics, hashes and limitations. No new categorizer model was trained.

## 2026-10-29 — Local encoder experiment

On Humza-Desktop the validation-selected multilingual-e5-small (MIT, 117.7M
parameters with head) plus v0 blend reached fictional cat-1k L3 .7450
[.6905,.7948], below .79. CPU 58.79 rows/s. This experiment does not replace the
lookup/confident fallback/user design. See [report](../bench/reports/categorizer-encoder-cat-1k.md)
for provenance, split/gold caveats and artifact hashes. No private holdout was opened.

## Final model path (2026-11-03)

The models Tickmark uses live in one private folder,
`F:/projects/finance-models-data/private/lab/models/final/` (outside the repo,
files read-only, `FINAL.json` records source release, commit, sha256 and size):

| Model | Source release | model.pkl sha256 prefix |
| --- | --- | --- |
| `household-cat-rc2` | rc2 | `666656da` |
| `matcher-rc2` | rc2 | `e5d0bf5e` |
| `business-cat-rc1` | rc1 | `740db0ac` |

Replace only by copying a newer, scored release in and updating `FINAL.json`;
archive the previous final under `models/final-archive/<date>/`. Never train into
this folder. Fresh tests (`experiments/fresh/`, [protocol](fresh-tests.md))
verify these hashes before scoring.

## Interim release rc2.1 (2026-11-15, packaged, not yet scored on a fresh set)

Checkpoint B of [the rc3 plan](../planning/plans/2026-11-15-rc3-v3.md) shipped an interim
**rc2.1**, not rc3: the rc2 household categorizer + H0 memory provenance and
confirmed-only calibration + the H3 local 9B reranker (suggest-only; it only
reorders what the app shows). `models/final/` stays rc2. rc2.1 lives in
`private/lab/models/rc2.1/` (copies of the rc2 household, matcher and business
models, the frozen H3 prompt, chain list and category guide; `RC21.json` pins
every file, the Qwen3.5-9B GGUF and llama-server by sha256, the replay inputs, the
git blob of each rc3 module and the confirm-03 ticket). H0 and H3 are code in
`experiments/rc3/`. Its tune and confirm evidence is `reports/rc3/`; confirm-03
(749 confirm rows, paired) gave silent precision 96.68%, coverage 76.50%
and top-1 including suggestions 85.58% -> 87.32% with the reranker. A fresh test
of rc2.1 is described in [fresh-tests](fresh-tests.md#rc21).
