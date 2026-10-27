# Zero-shot local LLM categorizer fallback

- Status: ready
- Written: 2026-10-27 by Codex implementation agent
- Executor: Codex on Humza-Desktop, WSL local GPU/CPU
- Related: [patch 2](2026-10-27-categorizer-patch-2.md), [patch 3](2026-10-27-categorizer-patch-3.md); experiments/statement-trial/CATPATCH3_NOTES.md

## 1. Problem

Catpatch3 lookup is precise on probe hits (113/113) but misses 187/300 brands.
Char/e5 fallback lacks unseen-brand knowledge: F3 raw accuracy .480967 and F4 .402800.
A cheap zero-shot LLM experiment asks whether pretrained world knowledge helps.

## 2. First principles

The model receives normalized descriptor, amount_sign and account_type only, plus
one-line taxonomy definitions. It can recognize known brands but cannot recover
unknowable purchases or context. Pretraining overlap is unknown; no claim of
untouched real-bank generalization. Existing mapped synthetic labels are not human gold.

## 3. Decisions

Use official Qwen/Qwen3.5-4B (post-trained; no -Instruct suffix), Apache-2.0 per
https://huggingface.co/Qwen/Qwen3.5-4B; pin HF revision and hash every downloaded file.
Use local Transformers, trust_remote_code=False, BF16 GPU if available, CPU otherwise.
One fixed zero-shot prompt, no examples or training. Assign taxonomy options
single-token letters in sorted category order, rank their next-token logprobs;
confidence is softmax over those label tokens, not calibrated probability.
Disable thinking via the official chat template. Reject unavailable/invalid scores.
No full-string category likelihood comparison: unnecessary token-length bias/cost.
No new lookup construction, encoder retraining, or final-row-driven prompt changes.

## 4. Scope and constraints

Read only public/fictional v3.1-catpatch3 and the existing public fictional probe.
Never access finance-models-data/private or Documents/Statements. At most two heavy
processes, one inference process by default. Use /home/humza/tickmark-train/.venv/bin/python.
This PC experiment is explicitly authorized; OVH execution restriction does not apply.
Freeze lookup, mapping, normalization and inputs by SHA. No unit tests or full project
validation. Code/notes stay uncommitted in experiments/statement-trial; artifacts
in finance-models-data/synthetic/v3.1-llm-fallback. Only plan/index go to main.

## 5. Expected outcomes (pre-registered, do not edit after start)

| Metric | Population and measure | Target |
| --- | --- | --- |
| L1 | LLM accuracy on all catpatch3 F3 held-out-brand test rows | >=.75 |
| L2 | LLM accuracy on fixed-seed sample of 1,000 mapped DoDataThings rows missed by catpatch3 lookup | >=.75 |
| L3 | Lookup + LLM accuracy on same full catpatch3 F4 mapped set | >=.80 |
| L4 | Lookup + LLM accuracy on existing probe brand rows; historically viewed, report-only caveat | >=.85 |
| L5 | Warm batch-one uncached LLM mean wall latency on this PC, including normalization/tokenization/scoring, excluding model load; peak RSS and GPU memory reported | <=300 ms/row |

Report-only: confidence abstention curves at thresholds 0,.5,.6,.7,.8,.9,.95,.99,
with coverage, covered precision and correct/total accuracy. Lookup hits always answer.
Failure of L1/L2 falsifies the targeted unseen-brand fallback claim for this setup;
L3/L4 and L5 are separate usefulness/cost gates. No target moves or post-test tuning.

## 6. Procedure

1. Publish this registration to main via temporary worktree, commit and push before inference.
2. Inventory GPU/packages and download pinned official model, license and SHA manifest.
3. Build taxonomy from existing authored category contract. Sample up to 200 rows
   from heldout_val.jsonl using random.Random(20261027). Run the single prompt once;
   freeze prompt and selection hashes before reading final cohorts. No prompt search.
4. L1 uses f3_test.jsonl with model only. L2 uses random.Random(20261027).sample
   of 1,000 F4 mapped lookup misses in CSV order; fail explicitly if fewer than 1,000.
   L3 uses the unchanged complete mapped CSV with catpatch3 defaults negative,
   credit_card (amount_bucket omitted from LLM prompt). L4 filters probe_kind=brand.
5. Run deterministic scored inference, bounded batches (reduce only for memory),
   preserving row weights. Reuse identical descriptor/context predictions to save
   compute, but benchmark L5 without that cache on first 32 selected VAL rows after warmup.
6. Save per-row predictions/logprobs, sample IDs, frozen input/code/prompt hashes,
   aggregate metrics, abstention curves, warm latency, total time and peak memory.
   Never inspect final error rows or modify the prompt after final inference.
7. Fill sections 9-11, notes and README index; check section 5 byte invariance;
   commit and push results to main, preserving all unrelated work.

## 7. Acceptance gates

Score raw top-choice accuracy; invalid outputs count wrong. No abstention threshold
is used for headline metrics. Report each L gate separately and overall conjunction;
L4 remains historically exposed report-only evidence. Stop after reporting, including
negative results. Infrastructure-only fixes are documented without final-row tuning.

## 8. Deliverables

This plan, planning/plans/README.md index, local LLM_FALLBACK_NOTES.md, local
llm_fallback*.py runner and data-root reports/model manifest. Registration commit:
plans: pre-register LLM fallback test, with requested Claude Opus 5.5 coauthor trailer.

---

## 9. Results (filled after execution)

Pending.

## 10. Expected vs actual

Pending.

## 11. Deviations and follow-ups

Pending.
