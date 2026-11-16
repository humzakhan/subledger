# S2c implementation: owner follow-up complete

2026-11-16, Windows desktop. No commits or pushes. Private folders, Statements, v7 fresh sources and sealed Toronto etest-src were not accessed. map/, taxonomy/ and eval/ were not edited. KV reuse and ticketed sealed-gate application remain deferred.

## Owner follow-up, 2026-11-16 (desktop)

Owner accepted S2b NSI-or-name vendor identities and the legacy/new reservation union. Delaware vendor assignments may change; agency hashing remains unchanged. No commit or push authorized or performed.

CLI full-source processing now streams each normalized source once, hashes the bytes consumed (limited-prefix scope is explicit), and partitions mapped rows into per-source/agency JSONL ledger shards in a temporary directory with at most 32 open writers. Iteration loads and sorts one ledger at a time; episode history is released at ledger boundaries. Reservation identity sets remain in RAM. The largest ledger must fit in RAM; this is not a fixed RSS ceiling. Temporary shards are cleaned on ordinary success/failure.

Edev defaults: --base-rows 320 across sources for each target/k/split, giving at most 5,120 episodes per split (four targets, k=0/4, original/twin). --native-candidate-cap defaults to 30 (allowed 2..30), always includes gold and samples a seeded random subset. Source quotas are equal with integer floor; sparse sources are not padded. Canonical edev lists remain complete. These are configurable caps, not a final built release. Full edev-v1, etest-v1 and final training pairs remain unbuilt pending map freeze; the timing pairs are disposable Delaware-only material.

Training now saves every --checkpoint-minutes (default 10), at step boundaries, and at invocation completion. Saves stage a complete adapter/tokenizer/optimizer/RNG state before rotating checkpoint to checkpoint.previous and publishing staging. Resume recovers the previous checkpoint if interrupted between directory renames. checkpoints.jsonl records completed saves. Hard termination during staging leaves the prior checkpoint intact; power-loss durability is not established. Receipts record CUDA peak allocated/reserved bytes and the actual truncated token-count histogram (sequence cap 512).

Executed fresh small Delaware train dry-run: 480 episodes, 3,446 mined pairs. Both one-step GPU train smokes passed; 0.6B resumed from one to two total optimizer steps. Each adapter scored 20 disposable select episodes. CPU bf16 safe merge and local b11972 GGUF conversion succeeded after installing sentencepiece 0.2.3 into the external day0 environment. No GGUF inference/parity claim. Converter: F:/projects/finance-models-data/runtime/llama.cpp/source-b11972/convert_hf_to_gguf.py. GGUF: F:/projects/finance-models-data/opencat/s2c-owner/merged06-bf16.gguf.

The shakedown is now in reports/opencat/s0d-day0.md; unchanged frozen scorer used eligible IDs per system and intersections for paired comparisons. No 9B or sealed data run. Existing baselines/rerank.py changes were preserved.

Full 15-minute throughput: 0.6B 9,690.27 pairs/hour (2,424 pairs), peak Torch allocated/reserved VRAM 1.164/1.186 GiB; 4B 6,352.25 pairs/hour (1,589 pairs), 3.408/4.039 GiB. Both took 900.532 seconds. Actual token distributions and limitations: [s2c-throughput.md](s2c-throughput.md). Periodic checkpoints occurred at ten minutes on both sizes. These short k=0 timing prefixes do not establish long-context overnight throughput.

Full CT normalized-source run completed using disk shards: peak RSS 2,999,898,112 bytes (2.794 GiB); 2,554 ledgers; largest ledger 1,054,293 rows and 597,941,150 serialized bytes (570.24 MiB). Command: episodes.build --mode train --sources ct --base-rows 4 --out F:/projects/finance-models-data/opencat/s2c-owner/ct-memory. Full source processed, only a small disposable episode reservoir emitted (96 episodes); no final training pairs built from CT. Receipt: ct-memory/build-receipt.json. Windows psutil peak_wset is the process high-water resident working set, not Python-only allocation tracking. Largest ledger sorting succeeded on this host; corpus-wide identity sets remain in RAM.

Shakedown all-episode top-1: 0.6B 11.8976% on 14,339; TF-IDF 75.0313% on 8,791 eligible canonical/renamed episodes; partial 4B 49.1071% on 448. Headline k=0 and shared-ID comparisons are in [s0d-day0.md](s0d-day0.md). Differing populations must not be compared directly. Real Day-0 still requires edev-v1.

No requested run remains blocked. GGUF inference/parity is untested (conversion only). No final edev-v1, etest-v1 or final training pairs were built; map freeze is pending. Source/diff and syntax authoring checks were performed; no new tests or full validation suite. The original pre-follow-up notes below are historical and their missing-GPU/disk/checkpoint/cap statements are superseded above.

---

## Historical report at 0dfabf4

Ã¯Â»Â¿# S2c implementation and local dry-runs

2026-11-16. Uncommitted implementation in F:/projects/flab-main. No final edev-v1, etest-v1 or training release was built. Toronto's sealed source was never opened. Map/taxonomy and eval directories were not edited by this task; concurrent map-v2 edits belong to another task.

## Modules

- episodes/build.py: four-source normalized input, agency/source ledgers, seeded split, canonical/native taxonomies, seeded list subsets, deterministic rule twins, k=0/4/8 training variants, k=0/4 dev variants. Chronological memory uses date then row_id, reads the prefix before updating, retains 256 recent examples and full-prefix vendor counts/Welford amount statistics. U rows are excluded per target. Empty normalized vendor identities are dropped. Amount serialization stays string decimal; z-score is a floating statistical feature.
- etest/build.py: exclusive Toronto reader, requires map-v2, canonical and native lists, exact normalized label-set overlap against every training list, N/A only above 50%, NSI matched/total counts, sealed full and separate canonical k0 baseline manifests (maximum 600 with current cap, below 3,000). Fixture mode uses a named fictional file. CLI exceptions are suppressed to a count-only failure receipt.
- pairs/build.py: positive plus at most seven same-list negatives; five lexical/category-description neighbours plus random remainder. Reservation and train-split rejection before serialization, JSONL shards, frozen manifest. No independent category-parent hierarchy is available, so semantic sibling mining currently uses lexical overlap of category descriptions.
- train/run.py: bf16 LoRA 0.6B, NF4 double-quantized QLoRA 4B, gradient checkpointing, 512-token envelope preserving reranker prefix/suffix, final-position binary CE, pair/time/step budgets, adapter and optimizer/RNG checkpoint, explicit resume, seed/config/git SHA and throughput receipt.
- score/run.py: base or adapter, bounded candidate batches, Prediction JSONL, manifest verification. Sealed inference consumes eval.ticket authorization before loading episodes; use a subsequent authorized ticket use for eval.score aggregation. Shared KV caching is not implemented: variable truncation and adapter/training cache behavior have not been verified. Prefix tokenization and candidate batching are reused; metadata explicitly records prefix_reuse=false.
- gate/fit.py and apply.py: six features (top score, margin, four memory fields), logistic and logistic-plus-isotonic arms, FrozenThreshold JSON from calibration only. Fit/apply worked on fabricated outcomes. Pickles are trusted local artifacts only. Application currently rejects sealed sets; ticketed sealed gate application remains a release-workflow integration item.
- export/merge.py: CPU bf16 merge, safe_merge, safetensors, tokenizer and SHA-256 inventory. Not executed. GGUF commands below.

## Split compatibility

Seed 20261116 and sha256 modulo-100 domains are unchanged. Delaware agencies retain their exact legacy unit hash. Other sources namespace agency units by source. Agency thresholds remain 70/15/15 and vendors 80/20; train requires both train agency and train vendor. reserved.json v1 unions observed reserved agencies/vendors with edev-v0 reservations. Train vendor identities are also retained for E-test unseen-vendor flags. S2b NSI keys replace provisional two-token keys: vendor assignments can change when identity changes; claiming identical Delaware vendor assignments would be incorrect. Map/source/taxonomy/NSI/builder hashes accompany reservations. Dry-run reservations cover only the limited slice and MUST NOT be reused for final training.

## Executed evidence

Environment: Python 3.12; torch 2.11.0+cu128, transformers 5.21.0, peft 0.21.3 (installed here), bitsandbytes 0.50.2 (already installed), scikit-learn 1.9.1. Repository dependencies/lock were not changed; this is the explicitly authorized external day0 environment.

- `python -m experiments.opencat.episodes.smoke --out F:/projects/finance-models-data/opencat/s2c-smoke/fictional-final`: passed 9 assertions, 3 fictional episodes, 48 fictional E-test episodes. Checks earlier-only counts/examples, changed-future invariance, amount z-score, pair count, frozen harness schema, >50% N/A and exactly-50% boundary. No real Toronto rows used.
- Delaware first 2,000 normalized rows, edev mode, 20 sampled base rows per target: 320 episodes / 25,680 candidate pairs for each of select and calib. Both passed frozen eval.score.load_episodes. Final dry-run manifests: select e189a7bbda705c631f6f9aa77d94abc0a6b666ecd14f40f638564cb603bdd44a; calib 9530e05835e9b9bf25f39598edac0bb81ac0563a5c2b5272a3188cf015dbb110. These precede the last provenance-only addition.
- Earlier Delaware train dry-run: 480 episodes, 3,452 pairs with reservation assertions. This preceded the empty-key rejection and maps changing concurrently; regenerate before GPU smoke. No model trained on it.
- gate.fit on fabricated alternating correct/incorrect scores over dry-run calib; gate.apply on separate select: passed after fixing empty normalized vendor keys found by the frozen harness. Fabricated outcomes provide no calibration-quality evidence.
- Syntax parsing: 16 Python files passed before the final provenance-only addition; no runtime validation claim for model paths.

GPU work NOT executed: one training step each, model scoring of 20 episodes, export, and both 15-minute throughput measurements. nvidia-smi listed Python PID 67540. Read-only process inspection identified `experiments.opencat.baselines.rerank --size 4b --resume` on Day-0 select. It was left running. No throughput was measured.

## Edev-v1 cap estimate

Default maximum 80 base rows per target/k/split, balanced as up to 20/source. Four targets, two k values, original and twin: maximum 1,280 episodes per split, 2,560 total. Using native list sizes 250/342/352/318 and canonical sizes 23/26/22 yields at most 123,680 candidate pairs per split, 247,360 total. At the assumed 40 pairs/s, both sets take 6,184 seconds (103.1 minutes). This is arithmetic, not measured throughput; loading, token lengths and sparse eligibility affect actual time. No padding or duplicate sampling when strata are sparse.

## Commands (PowerShell, repository root)

All commands use the external environment. Final builds remain on hold pending explicit map-freeze authorization.

```powershell
$py = 'F:/projects/finance-models-data/opencat/day0-env/Scripts/python.exe'
$d = 'F:/projects/finance-models-data/opencat'
# Permitted small public dry-run; choose fresh output directory names.
& $py -m experiments.opencat.episodes.build --mode train --sources delaware --limit 2000 --base-rows 20 --out "$d/s2c-next/episodes"
& $py -m experiments.opencat.pairs.build --set "$d/s2c-next/episodes/train" --reserved "$d/s2c-next/episodes/reserved.json" --out "$d/s2c-next/pairs"
# Run only after nvidia-smi shows no other Python GPU user.
& $py -m experiments.opencat.train.run --size 0.6b --pairs "$d/s2c-next/pairs" --run-id s2c-smoke-06 --pairs-budget 1 --max-steps 1 --max-minutes 5
& $py -m experiments.opencat.train.run --size 4b --pairs "$d/s2c-next/pairs" --run-id s2c-smoke-4 --pairs-budget 1 --max-steps 1 --max-minutes 5
& $py -m experiments.opencat.score.run --size 4b --adapter "$d/runs/s2c-smoke-4/checkpoint" --set "$d/s2c-smoke/edev-final/select" --out "$d/s2c-next/score20.jsonl" --max-episodes 20 --batch-size 4
# Throughput: ensure enough pairs exist to sustain the full 15 minutes;
# regenerate a larger Delaware-only dry-run (--limit 100000 --base-rows 10000).
& $py -m experiments.opencat.train.run --size 0.6b --pairs "$d/s2c-timing/pairs" --run-id s2c-time-06 --pairs-budget 1000000 --max-minutes 15
& $py -m experiments.opencat.train.run --size 4b --pairs "$d/s2c-timing/pairs" --run-id s2c-time-4 --pairs-budget 1000000 --max-minutes 15
# Resume uses same run id and input manifest:
& $py -m experiments.opencat.train.run --size 4b --pairs "$d/s2c-timing/pairs" --run-id s2c-time-4 --pairs-budget 1000000 --max-minutes 15 --resume
& $py -m experiments.opencat.export.merge --size 0.6b --adapter "$d/runs/s2c-smoke-06/checkpoint" --out "$d/exports/s2c-06"
# User-managed llama.cpp checkout; convert script is <llama.cpp>/convert_hf_to_gguf.py.
& $py C:/tools/llama.cpp/convert_hf_to_gguf.py "$d/exports/s2c-06" --outfile "$d/exports/s2c-06-bf16.gguf" --outtype bf16
C:/tools/llama.cpp/build/bin/Release/llama-quantize.exe "$d/exports/s2c-06-bf16.gguf" "$d/exports/s2c-06-Q4_K_M.gguf" Q4_K_M
Get-FileHash "$d/exports/s2c-06-Q4_K_M.gguf" -Algorithm SHA256 | ConvertTo-Json | Set-Content "$d/exports/s2c-06-Q4_K_M.sha256.json"
```

llama.cpp checkout/converter existence, model support, binary path and GGUF reranker yes/no parity are unverified. No GGUF export is claimed.

## Open implementation limits

- Full normalized source rows are currently materialized in RAM for sorting; examples/reservoirs and pair shards are bounded, but a disk-backed external sort is needed before large full-corpus builds. No full-corpus memory measurement exists.
- Checkpoints save at normal/time/pair completion and Python exceptions through finally, not periodically; hard process termination can lose that invocation's progress. Resume traverses the same immutable shard order and restores optimizer/Torch RNG.
- Map v2 is being edited concurrently. No final artifacts should be built until the owner freezes it. Current fixtures/public dry-runs are disposable. LA secondary labels now pass through the read-only mapper API.
- Strict preservation of provisional vendor assignments conflicts with adopting NSI identities. Agency hash compatibility is preserved, reservations union legacy and new identities, but the owner should acknowledge the vendor-key migration before freeze.
- Isotonic uses logistic output as its scalar input, so it incorporates all six features through that model. Thresholds fitted on the same calibration outcomes are descriptive calibration, not independent precision guarantees.
- No GPU smoke, actual throughput, full-data build, merged model or GGUF runtime parity has been established. No commits or pushes.
