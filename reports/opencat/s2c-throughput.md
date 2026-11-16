# S2c desktop throughput

## Batched five-minute results, 2026-11-16

4B accepted run: `s2c-batched-4b-final`, batch-pairs 32, grad-accum 1, allocator cap 9 GiB, all seven projections r16 alpha32, NF4 double quantization, SDPA, checkpointing enabled. 3136 pairs / 98 optimizer steps in 303.453 seconds including final checkpoint: **37203.78 pairs/hour** versus prior 6352.25 (5.86x). Peak allocated 7469920256 bytes (6.957 GiB), reserved 9655287808 bytes (8.992 GiB). Latest device sampling during the run was 9451 MiB total used; reserved allocator peak bounds Torch's maximum, not all desktop/native allocations.

Batch sizing probes: 4B batch8 5.55 pairs/s, batch16 8.61, batch32 8.93, each three short steps. Larger probing was ended after spilling into shared memory. An orphaned first timing child overlapped the first capped attempt briefly; both timings were discarded, both processes stopped, and this accepted run used one model job only.

0.6B first uncapped run: 15248 pairs / 300.625 seconds, 182595.59 pairs/hour, peak allocated 8217664512 bytes and reserved 11630804992 bytes. **Rejected for the headroom requirement**, despite the throughput gain. The accepted capped repeat is recorded below.

As before, the timing stream is the disposable Delaware k0 prefix, with observed token lengths 106..154. These are measured short-context desktop rates, not long-context or final-corpus throughput. No pilots or v1 Day-0 ran. Adapters created solely by throughput measurements are disposable.

0.6B accepted capped repeat: `s2c-batched-06-final`, batch-pairs 16, grad-accum 1, allocator cap 9 GiB, bf16, all seven projections r16 alpha32, SDPA, checkpointing off. **15328 pairs / 958 optimizer steps / 300.469 seconds including checkpoint = 183648.90 pairs/hour**, versus prior 9690.27 (18.95x). Peak allocated 8222665728 bytes (7.658 GiB), reserved 9663676416 bytes (9.000 GiB). Allocator cap plus observed desktop/native usage leaves approximately 1.5 GiB or more of physical headroom; Torch's cap does not independently constrain other processes. Only one model job ran during the accepted measurement.

| Model | Before pairs/hour | Accepted after pairs/hour | Microbatch | Accumulation | Peak allocated GiB | Peak reserved GiB |
|---|---:|---:|---:|---:|---:|---:|
| 0.6B | 9690.27 | 183648.90 | 16 | 1 | 7.658 | 9.000 |
| 4B QLoRA | 6352.25 | 37203.78 | 32 | 1 | 6.957 | 8.992 |

Accepted run commands add `--vram-limit-gib 9 --max-minutes 5 --pairs-budget 1000000` to the prior timing-pairs input. Compare these measured configurations as a combined batching/LoRA/checkpointing change; this is not a controlled attribution of the gain to batching alone. CPU data builds overlapped, as they did in the prior measurements.

## Historical single-pair measurements


2026-11-16. RTX 3080 Ti 12 GiB, external day0 environment. GPU jobs ran one at a time. Each timing run trained for 15 minutes (900.532 seconds including checkpoint writes; excludes model loading and manifest verification). Optimizer: AdamW, one pair per step, LoRA r=8/alpha=16 on q_proj/v_proj, gradient checkpointing, maximum sequence length 512.

| Model | Precision | Pairs | Seconds | Pairs/hour | Peak allocated GiB | Peak reserved GiB |
|---|---|---:|---:|---:|---:|---:|
| 0.6B | bf16 LoRA | 2,424 | 900.532 | 9,690.27 | 1.164 | 1.186 |
| 4B | NF4 double-quant QLoRA, bf16 compute | 1,589 | 900.532 | 6,352.25 | 3.408 | 4.039 |

VRAM uses torch.cuda.max_memory_allocated/max_memory_reserved. It excludes desktop display and CUDA allocations outside the Torch allocator. CT CPU processing overlapped 0.6B and the first part of 4B; these are measured desktop rates, not isolated GPU kernel ceilings.

| Model | Min tokens | p10 | Median | p90 | p95 | Max | Mean |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.6B | 106 | 116 | 122 | 131 | 136 | 154 | 122.99 |
| 4B | 106 | 116 | 122 | 131 | 135 | 153 | 123.06 |

These are actual post-truncation prompt tokens including reranker prefix/suffix, not padded token counts. The ordered pair stream begins with guide23 k=0 prompts; both jobs consumed prefixes of that stream. These rates do not establish throughput for long k=4/8 prompts or saturated 512-token sequences. Full histograms are in each receipt.

Disposable timing material: Delaware first 100,000 normalized rows, --base-rows 10000; 240,000 episodes, 1,709,252 mined pairs. No pair exhaustion; no repetition needed. Pair manifest SHA256: 679861047fb7218063952e2861b0046db306c6caf0a99d510b0a5ad6e139ccfc. No final training release was built.

Commands (repository root, external Python):

```powershell
$py='F:/projects/finance-models-data/opencat/day0-env/Scripts/python.exe'
$d='F:/projects/finance-models-data/opencat'
& $py -m experiments.opencat.episodes.build --mode train --sources delaware --limit 100000 --base-rows 10000 --out "$d/s2c-owner/timing-episodes"
& $py -m experiments.opencat.pairs.build --set "$d/s2c-owner/timing-episodes/train" --reserved "$d/s2c-owner/timing-episodes/reserved.json" --out "$d/s2c-owner/timing-pairs"
& $py -m experiments.opencat.train.run --size 0.6b --pairs "$d/s2c-owner/timing-pairs" --run-id s2c-owner-time06 --pairs-budget 1000000 --max-minutes 15
& $py -m experiments.opencat.train.run --size 4b --pairs "$d/s2c-owner/timing-pairs" --run-id s2c-owner-time4 --pairs-budget 1000000 --max-minutes 15
```

Both runs used --checkpoint-minutes 10 (default), with successful periodic and final saves. 0.6B: 1,614 pairs at 600.313 seconds, final 2,424. 4B: 1,048 at 600.219 seconds, final 1,589. Checkpoint generation logs, config/version/source SHA and receipts: F:/projects/finance-models-data/opencat/runs/s2c-owner-time06/ and s2c-owner-time4/. Sequential command script and logs: F:/projects/finance-models-data/opencat/s2c-owner/.

Edev planning: default --base-rows 320 produces at most 5,120 select and 5,120 calib episodes with adequate source strata. Native lists use seeded gold-included subsets capped by --native-candidate-cap 30; canonical lists are complete (at most 26 candidates). Even the conservative 30-candidate upper bound is 307,200 pairs for both sets: 118.2 minutes at the earlier five-episode stock-4B scoring rate of 43.3075 pairs/s. This is a sizing estimate using a short inference measurement, not the training rates above and not a demonstrated full-set runtime. Actual native subset sizes average below the cap. The final sets remain unbuilt.
