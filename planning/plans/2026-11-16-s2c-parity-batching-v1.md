ï»¿# S2c parity, batching and frozen v1 build

- Status: done
- Written: 2026-11-16
- Executor: implementation agent
- Related: reports/opencat/s2c-code.md

## 1. Problem
Stock 0.6B scored 11.9% on edev-v0; prior training used one pair per step.
## 2. First principles
Check official local model-card formatting and numerical parity before freezing the prompt.
## 3. Decisions
One shared prompt builder; SDPA; all seven LoRA projections r16 alpha32; pointwise CE default.
## 4. Scope and constraints
User-authorized Windows GPU diagnostics and five-minute timings only. No pilots, v1 scoring, commits, pushes, private/fresh data, eval/map/taxonomy edits. Toronto builder alone reads sealed input.
## 5. Expected outcomes (pre-registered, do not edit after start)
No numerical target preregistered: parity diagnostics began before this plan record. Expect batching to improve measured throughput; require frozen hashes and zero reserved identities in training.
## 6. Procedure
1. Compare fixed 300 episodes across batches, precision and orientations.
2. Measure five minutes per model with 1.5 GiB headroom.
3. Build edev-v1, sealed etest-v1 and full train episodes/pairs.
## 7. Acceptance gates
No changed frozen contract; counts and hashes only from Toronto; no reported success without receipts.
## 8. Deliverables
Shared prompt, batched trainer, diagnostic runner and updated S2c reports. No commits.
## 9. Results

All requested work completed locally without commits or pushes. Official prompt prefix/suffix/token IDs match both downloaded cards. All eight 0.6B combinations used the same fixed 300 guide23 k0 IDs: A 0/300 in every combination; B 4..5/300. Matched stock 4B A scored 133/300. Full stock 0.6B rescore: 14339 episodes, top1 0.11897621870423321, k0 0.12869164814226738 (12596), zero missing; prior headline reproduced exactly. Prompt/orientation A frozen.

Accepted five-minute timings: 0.6B 183648.90 pairs/hour, batch16; 4B QLoRA 37203.78, batch32. Both accumulation1 and allocator cap9 GiB. Peak reserved 9.000/8.992 GiB. Timings use short disposable k0 prefixes; no full-corpus or long-context throughput claim.

Final releases: edev select5120/calib5100; sealed etest full3200/baseline600; full training41994042 episodes and300582774 mined pairs,30059 gzip shards. Pair directory12562750582 file bytes. All episode bytes/row counts and reserved identities checked during mining; reserved v1 violations0. Every final manifest SHA256, FROZEN hash and source/taxonomy/k count is in reports/opencat/s2c-data.md and s2c-data-counts.json.

Reports: s2c-code.md, s2c-throughput.md, s0d-day0.md, s2c-data.md. Source fingerprints and runtime configurations remain under the external opencat/s2c-parity and runs directories. No tests added; no full validation suite, pilots, v1 Day-0, private/fresh sources, or forbidden-directory edits.

## 10. Expected vs actual

| Metric | Expected | Actual | Verdict |
|---|---|---|---|
| Stock parity | Diagnose, no numeric target preregistered | Official format matches; 11.8976% reproduced | Complete |
| Batching | Improve measured throughput | 18.95x / 5.86x accepted gains | Met in measured short-context scope |
| Frozen data | All four full sources, sealed test, zero reserved keys | Six final manifests,41994042 training episodes,300582774 pairs,zero violations | Met |
| Edev cap | Up to5120 per split | Select5120/calib5100; sparse LA guide23 calib | Met without padding |
| Scope | No pilots/v1 Day-0/commits/pushes | None performed | Met |

## 11. Deviations and follow-ups
Plan record authored after diagnostics began; no retroactive numerical expectations claimed. Initial uncapped0.6B timing missed headroom and was repeated with a9 GiB cap. Two overlapping4B timing attempts were discarded and stopped before the accepted isolated run. An initial training attempt preceded sealed identity reservations; it was stopped and retained unfrozen. Toronto reservation hashes were generated only inside etest.build, then final training rebuilt with exclusions. Bounded heap selection replaced full etest episode sorting. Early pairs were stopped for content-preserving bounded token caching. Final pairs use gzip and streaming input integrity verification to avoid repeated130 GB scans. Disposable sample builds checked exact pair/compression bytes; their manifests are recorded in s2c-data.md. Optional listwise and accumulation>1 were source-reviewed but not runtime-exercised. All final app jobs finished successfully. No commit because the user explicitly prohibited commits/pushes.
