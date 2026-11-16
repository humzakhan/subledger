# S2c parity, batching and frozen v1 data

2026-11-16, Windows desktop. No commits or pushes. No private folders, Statements or v7 fresh sources accessed. Raw Toronto reads were confined to etest.build; only counts and hashes were emitted. eval/, map/ and taxonomy/ were not edited.

Completed follow-up: official-format stock 0.6B rescore exactly reproduces 11.8976% top-1; frozen orientation A. Accepted five-minute throughput is 183648.90 pairs/hour (0.6B) and 37203.78 (4B). Final edev/etest and full training releases are built; see [s2c-data.md](s2c-data.md) for all manifest hashes and source/taxonomy/k counts. No pilots or v1 Day-0 ran.

## Frozen parity contract, 2026-11-16

The fixed edev-v0 diagnostic prefix is the first 300 guide23-v1 k=0 episodes in immutable file order (includes any renamed variants present). IDs and raw score arrays: F:/projects/finance-models-data/opencat/s2c-parity/. This population differs from the complete shakedown.

| Stock setup | Top-1 / 300 | Seconds |
|---|---:|---:|
| 0.6B bf16, batch 1, A | 0.00% | 429.297 |
| 0.6B bf16, batch 24, A | 0.00% | 31.390 |
| 0.6B fp32, batch 24, A | 0.00% | 72.563 |
| 0.6B bf16, batch 24, B | 1.33% | 31.594 |
| 4B bf16, batch 24, A | 44.33% | 152.437 |

No official-format bug established. Downloaded 0.6B model-card SHA256: 5bba8c734f6dd3ae48317b4139317e45a7fce48fc55e15670b23a0dd15492ab6. System prefix and empty-think assistant suffix match byte for byte. IDs: no=2152, yes=9693, each exactly one token. All paths now import the same experiments/opencat/reranker.py builder. Left padding and final position are retained; explicit log-softmax over [no,yes] replaces the mathematically equivalent sigmoid(yes-no). Original baseline and pair templates were identical. Default tokenizer body tokenization uses no added special tokens; envelope-preserving truncation is retained (stock diagnostic/baseline cap 1024, training/adapter scoring cap 512).

**Frozen orientation A:** query = transaction (descriptor, amount, direction, date, earlier examples); document = category label and description. Instruction remains `Given a business transaction, judge whether the category fits it`. Reversed orientation did not explain the gap. Scores are not bitwise batch invariant: maximum observed bf16 batch1/batch24 probability difference was 0.173627; both had zero correct predictions. These diagnostics establish weak 0.6B behavior on this prefix, not a general model-quality conclusion.

Batch trainer defaults: microbatch 16, accumulation 1, bounded 1024-pair length buckets, padding to each microbatch maximum, SDPA, all q/k/v/o/gate/up/down projections, LoRA r16 alpha32. Gradient checkpointing defaults off for 0.6B and on for 4B; CLI override available. Pointwise binary CE remains default. Optional listwise loss applies softmax CE to yes-minus-no margins within intact episode groups (one positive and up to seven negatives). Resume binds batching/loss/LoRA/prompt hash. No pilots or v1 Day-0 authorized or run.

Final training also excludes SHA256 vendor/agency identities generated exclusively by the etest builder. Reservation pass output: 865512 rows, 91619 vendor hashes, 138 agency hashes; reservation file SHA256 3101bd535cb5ffe1b3f3e482dc425447004e617ab6e376b72ee43c7f29c0c242. An initial pre-sealed training build was stopped before pair generation; its incomplete, unfrozen output must not be used.

Numerical top-ranked-candidate agreement: bf16 batch1 vs batch24 94.3333%; bf16 vs fp32 batch24 96.3333%. Maximum probability differences 0.173627 and 0.164040 respectively. Both A conditions still score 0/300. Full v0 rescore completed below; no v1 inference ran.

Full stock v0 rescore completed: 14339 predictions, 368633 candidate pairs, 1912.276 seconds. Unchanged scorer reports all top1 0.11897621870423321 and k0 0.12869164814226738 (n12596), zero missing. Exactly reproduces prior headline values. Prediction SHA256 d6627abc623a1c146c282e9262955da3c4270b51e40455e52d1c30a29e407207. See s0d-day0.md.

## Complete fixed-300 factorial matrix

| Model | Precision | Batch | Orientation | Correct / 300 | Top-1 | Seconds |
|---|---|---:|---|---:|---:|---:|
| 0.6B | bf16 | 1 | A | 0 | 0.0000% | 429.297 |
| 0.6B | bf16 | 24 | A | 0 | 0.0000% | 31.390 |
| 0.6B | fp32 | 1 | A | 0 | 0.0000% | 374.016 |
| 0.6B | fp32 | 24 | A | 0 | 0.0000% | 72.563 |
| 0.6B | bf16 | 1 | B | 5 | 1.6667% | 426.016 |
| 0.6B | bf16 | 24 | B | 4 | 1.3333% | 31.594 |
| 0.6B | fp32 | 1 | B | 4 | 1.3333% | 373.360 |
| 0.6B | fp32 | 24 | B | 4 | 1.3333% | 72.297 |
| 4B | bf16 | 24 | A | 133 | 44.3333% | 152.437 |

All eight 0.6B conditions and matched 4B are complete on identical IDs. Official downloaded cards for both models match prefix/suffix bytes and tokenizer-default body token IDs. 4B card SHA256 b7cf82b30d5e38cd1a02ca7cfd60c26c0e3664cb31b2c4b661550a93c9281bee. No scoring-format bug found. Orientation A remains frozen. Optional listwise and accumulation >1 were source reviewed but were not exercised by the pointwise accumulation-1 timing jobs.

## Historical S2c owner follow-up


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


## Pair-build formatting reuse

The pair miner now formats the transaction once per episode and passes it to the single prompt builder for each candidate. This changes neither the frozen prompt text nor orientation. On a fixed public long-context sample of 1000 episodes / 7192 pairs, mining plus canonical output hashing took 0.281 seconds before and 0.156 after. Output SHA256 was identical: cb131a7467cc103879df2bbae6097efa0146010223130df4e3c2e5ae307b4a62. This is a bounded authoring/profile check, not a full validation suite or corpus-wide throughput estimate. Boundary annotations and this formatting reuse change the source-file hash while preserving prompt bytes; final pair provenance binds the final builder source.


## Full-corpus pair I/O and bounded caches

New pairs default to gzip level-1 JSONL shards (`--no-gzip` keeps plain JSONL). The trainer streams both formats. Gzip timestamps are fixed; this is not a cross-version bitwise-reproducibility claim. On the bounded 7192-pair sample, 11724180 plain bytes became 342371 gzip bytes; decompressed bytes were identical (SHA256 3d3e345d66d231510ae3ec25aa9631795f554b4c759bcd79d0c83c1073a8952b).

Pair building verifies the episode SHA256 and row count while consuming the bytes, checks the small provenance inventory before/after, and checks that the input manifest, reservations and builder/prompt source snapshots remain unchanged before publishing its output manifest. This avoids redundant full input scans; mismatches leave only an unfrozen attempt. This path completed on the bounded 1000-episode / 7192-pair sample.

An 8192-entry token cache and once-per-episode overlap union avoid repeated category tokenization. The same 7192-pair canonical hash remained cb131a7467cc103879df2bbae6097efa0146010223130df4e3c2e5ae307b4a62; bounded sample time was 0.109 seconds, versus 0.281 initially and 0.156 after transaction formatting reuse alone. An early unfrozen pair attempt was stopped and retained as pairs-v1-precache-incomplete; the final attempt starts from the frozen episode manifest.

Disposable authoring manifests (not release datasets): pair-profile-set 364131e629a154b524d4351298309f7fbe3a95c71609d564bac9d80dd43049eb; pair-profile-built 79e1ffd087a91a0536fe6dd53b2ef625870af272b8dca40a4f4d440fec9c54cc; pair-profile-gzip da9e6b13101544bc9077894e4ba9f9ce904ea51902ab7d188739ac621091fd2c. All are under the external s2c-parity directory, using public training rows. No tests were added and no full validation suite was run.

Training-order limit: the full episode release is emitted by target, k and ledger; the trainer sorts lengths within bounded buckets but does not globally shuffle the corpus. A pairs-budget run consumes that ordered prefix. The accepted throughput jobs used the earlier disposable Delaware k0 prefix; they do not establish a representative full-corpus pilot mix. No pilot recipe or v1 Day-0 was run in this task.

Final handoff: all six release manifests are published. Full pairs:300582774 records,30059 gzip shards,12562750582 total file bytes; all41994042 input episodes matched the frozen checksum/row count, reserved version1 and zero violations. The gzip batch reader consumed two16-pair batches from the bounded public sample using the actual local tokenizer (no GPU/model training). Final builder/prompt source hashes match pair provenance. Protected-directory Git diffs remain empty; no commits or pushes. Full counts/hashes are in s2c-data.md and s2c-data-counts.json.
