# Zero-shot local LLM categorizer fallback

- Status: failed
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

Overall **FAIL** against the registered conjunction.
Registration `156eacb` was pushed before inference. No training, prompt revisions,
final error inspection, private data, unit tests, PDF/OCR or project validation.

Model `Qwen/Qwen3.5-4B`, revision `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`, license `apache-2.0`.
Official source: https://huggingface.co/Qwen/Qwen3.5-4B . All downloaded file
hashes and license text are local in `model_manifest.json` and `model/LICENSE`.
GPU: NVIDIA GeForce RTX 3080 Ti; BF16, Transformers 5.20.2, Torch 2.11.0+cu128.
The official post-trained repository has no -Instruct suffix.

One prompt candidate on 200 sampled VAL heldout-brand rows: accuracy 0.505000.
23 taxonomy categories, sorted, each assigned a single-token option letter;
next-token full-vocabulary logprobs restricted to those letters determine rank.
Confidence is conditional softmax over labels, uncalibrated. Thinking disabled.
Prompt/source/code hashes froze before final cohort reads. Batch size 8;
4601 unique descriptor/sign/account contexts including VAL.
Repeated rows retain their original scoring weights; reuse only saves compute.

Warm uncached batch-one mean 92.369 ms/row,
median 90.694, p95 100.222;
32 VAL timings, CUDA synchronized, includes normalization/template/tokenization/scoring.
Original model loading 41.867s excluded. Recovery run 59.043s.
Original logged inference: VAL 12.57s, L1 44.32s, L2/L3 285.96s, L4 13.57s;
original end-to-end wall was not saved before a reporting crash (see section 11).
Recovery-process peak RSS 10,292,789,248 bytes; GPU allocated peak
9,733,757,952 bytes; GPU reserved peak 9,967,763,456 bytes.
RSS includes native allocations; GPU numbers are PyTorch allocator peaks, not whole-system peaks.
Original-process peaks were not saved. These measured peaks cover the identical
model and batch-eight probe recovery, rather than the whole original evaluation.

Local root: `F:/projects/finance-models-data/synthetic/v3.1-llm-fallback/`.
Per-row predictions include label logprobs. `l2_selection.json` records the exact
1,000-row random-seed-20261027 sample; mapping/defaults are unchanged from catpatch3.
Full L3 population and lookup misses are scored once with the frozen prompt.

| Local artifact | SHA-256 |
| --- | --- |
| `eval.json` | `2c4bf28250f20ab7e59344105f393c4a96a482a0a092f674bdd7ecea3dbecd22` |
| `frozen.json` | `fedd966e8fe29f6f7da817720f3d07d85b81c2caf9b95e60d399737e14873a2c` |
| `recovery.json` | `409e7ce96947f61cc35cdfd92520866b44fead8e082fd9086938b01fdd54c2ec` |
| `postrun_integrity.json` | `92c8e7b18778b9557834a17011595b01fc43bcc7563ad49a910c508dd4f73d3c` |
| `prompt.json` | `e1ed9f90876ed733c33ac0cb52a316043c36b50ffae1488d8604304879927302` |
| `validation.json` | `9dbeb05dac5ef7de01fd4cfd15335cc61c0ba0899174735f3d43533fd3bf4f54` |
| `val_selection.json` | `11fdb0ad0c350b6a1152746d1986e40502d9b6c7946c62de444fe9b44677311e` |
| `l2_selection.json` | `582d79cc97fcab25c38ff4b6bed92a43e8ee9e24b26210b0934459edfadf15f5` |
| `model_manifest.json` | `ded9276667c81742a80c573bae606a4ad77164aece49d2b7b99b5fa1ce15e027` |
| `llm_fallback_run.py` | `e8936ba152dd356aface2e7353c48db607166e74dee7e196d3c715efe9bb2415` |
| `llm_fallback_recover.py` | `60437e61ddd0a505fe572d34d383d66890c719a6fd0309bb08f65785794701eb` |
| `model/model.safetensors-00001-of-00002.safetensors` | `26a93f066e1916adb13453dae5a0c707c0fbc71299ed98779571a907b8e74c61` |
| `model/model.safetensors-00002-of-00002.safetensors` | `cb544bd9bfae93dc59b0f22b292f5933573854a7f9b97835c67060d7d910e188` |

Report-only confidence curves (headline accuracy always uses all rows):

| Cohort | Threshold | Coverage | Covered precision | Correct / total |
| --- | --- | --- | --- | --- |
| L1 | 0.00 | 1.000000 | 0.538323 | 0.538323 |
| L1 | 0.50 | 0.688786 | 0.706871 | 0.486883 |
| L1 | 0.60 | 0.573560 | 0.785202 | 0.450360 |
| L1 | 0.70 | 0.490998 | 0.855422 | 0.420010 |
| L1 | 0.80 | 0.411265 | 0.871169 | 0.358282 |
| L1 | 0.90 | 0.280864 | 0.916667 | 0.257459 |
| L1 | 0.95 | 0.180556 | 0.935897 | 0.168981 |
| L1 | 0.99 | 0.065844 | 0.957031 | 0.063014 |
| L2 | 0.00 | 1.000000 | 0.671000 | 0.671000 |
| L2 | 0.50 | 0.799000 | 0.784731 | 0.627000 |
| L2 | 0.60 | 0.743000 | 0.825034 | 0.613000 |
| L2 | 0.70 | 0.676000 | 0.856509 | 0.579000 |
| L2 | 0.80 | 0.587000 | 0.887564 | 0.521000 |
| L2 | 0.90 | 0.444000 | 0.948198 | 0.421000 |
| L2 | 0.95 | 0.362000 | 0.975138 | 0.353000 |
| L2 | 0.99 | 0.117000 | 1.000000 | 0.117000 |
| L3 | 0.00 | 1.000000 | 0.712100 | 0.712100 |
| L3 | 0.50 | 0.835000 | 0.812096 | 0.678100 |
| L3 | 0.60 | 0.779800 | 0.852911 | 0.665100 |
| L3 | 0.70 | 0.716200 | 0.880061 | 0.630300 |
| L3 | 0.80 | 0.636700 | 0.911104 | 0.580100 |
| L3 | 0.90 | 0.511500 | 0.951124 | 0.486500 |
| L3 | 0.95 | 0.440700 | 0.968005 | 0.426600 |
| L3 | 0.99 | 0.235000 | 0.980851 | 0.230500 |
| L4 | 0.00 | 1.000000 | 0.776667 | 0.776667 |
| L4 | 0.50 | 0.866667 | 0.865385 | 0.750000 |
| L4 | 0.60 | 0.813333 | 0.905738 | 0.736667 |
| L4 | 0.70 | 0.773333 | 0.939655 | 0.726667 |
| L4 | 0.80 | 0.716667 | 0.953488 | 0.683333 |
| L4 | 0.90 | 0.660000 | 0.949495 | 0.626667 |
| L4 | 0.95 | 0.593333 | 0.955056 | 0.566667 |
| L4 | 0.99 | 0.423333 | 1.000000 | 0.423333 |

## 10. Expected vs actual

| Metric | Expected | Actual | Verdict |
| --- | --- | --- | --- |
| L1 | accuracy >= 0.75 | 0.538323 (2093/3888); lookup hits 0 | FAIL |
| L2 | accuracy >= 0.75 | 0.671000 (671/1000); lookup hits 0 | FAIL |
| L3 | accuracy >= 0.80 | 0.712100 (7121/10000); lookup hits 1315 | FAIL |
| L4 | accuracy >= 0.85 | 0.776667 (233/300); lookup hits 113 | FAIL |
| L5 | mean <=300 ms/row | 92.369 ms/row | PASS |

Compared with catpatch3 aggregates, F3 model-only raw accuracy rose
from .480967 to .538323 (+5.74 percentage points), and F4 pipeline raw
accuracy rose from .402800 to .712100 (+30.93 points). This is improvement
on these fixed synthetic cohorts, while all four registered accuracy targets
remain unmet. The single prompt/scored-output setup does not establish that
a different zero-shot setup would necessarily fail.

- L1 misses its frozen accuracy target. This prompt/model does not establish the registered performance claim on that cohort; no final-row diagnostics or tuning were performed.
- L2 misses its frozen accuracy target. This prompt/model does not establish the registered performance claim on that cohort; no final-row diagnostics or tuning were performed.
- L3 misses its frozen accuracy target. This prompt/model does not establish the registered performance claim on that cohort; no final-row diagnostics or tuning were performed.
- L4 misses its frozen accuracy target. This prompt/model does not establish the registered performance claim on that cohort; no final-row diagnostics or tuning were performed.

## 11. Deviations and follow-ups

- Exact model ID is Qwen/Qwen3.5-4B, the official post-trained ~4B release;
  the requested -Instruct-suffixed ID is not needed. No optional smaller comparison.
- PowerShell invoked WSL directly; the supplied MSYS_NO_PATHCONV setting is only
  needed from Git Bash. The requested WSL venv and /mnt/f paths were used.
- No prompt search or repair round. Fixed-prompt single-token letter scoring
  implements the allowed constrained/scored output; invalid scores count wrong.
- Original inference completed, but result construction failed on the probe's
  absent id field. Saved L1-L3 predictions were aggregated unchanged. The 187
  probe lookup misses were re-inferred with the original
  frozen model/prompt/scorer, assigning stable probe:<file-row-index> IDs for
  serialization only. No VAL/L1/L2/L3 inference was repeated, and no errors were
  inspected or used for tuning. Original code remains byte-identical to frozen
  hashes; recovery code and saved-cohort hashes are in recovery.json.
- Peak memory is measured in the recovery process; the original peak and total
  wall time were lost at reporting failure. Original L5 timings are retained.
- Historical probe exposure and unknown pretrained corpus overlap remain.
  L4 is report-only evidence. Public external data is synthetic, and its inherited
  category mapping is an implementation convention, not independently reviewed gold.
- No new dependencies were installed. No internet inference or private reads.
  Only public model weights were downloaded; local source inputs were reused.
- Transformers reported the reference PyTorch causal convolution path because
  causal_conv1d is absent; no kernel installation or post-final optimization.
- Only plan/index are committed. Experiment code, notes, model and result artifacts
  stay local. Any follow-up requires new preregistration; section 5 is unchanged.
