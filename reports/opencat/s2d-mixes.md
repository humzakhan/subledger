# S2d nested training mixes

2026-11-16. Seed 20261116; public frozen training inputs only. No E-test reads, commits or pushes.

| Mix | Pairs | Episode groups | Manifest SHA256 |
|---|---:|---:|---|
| mix-pilot-v1 | 2000006 | 280557 | `affa0dd2db25d0e1adb94f2a410759ae0f420b7ccdb27a18db0024d97ae4b499` |
| mix-full-v1 | 18555397 | 2605260 | `312cea1a2e9099842c4873a822233c9dd41f538af14112158b7d077b60ae7092` |

Input train-pairs manifest: `d51a87d72f61335010a95c5c6ec5311a1860dbd461f222ea7237a35a1277657c`.
Train episode manifest: `5355323cf61be8d8baf9f44f1f888b56af8b5dc272c68b6d53bdd30fdfc3e6d8`. Compressed pair shard hashes and complete episode stream hash/count were checked during construction.

Each stratum retains the lowest 29,000 seeded episode-ID hash priorities, capped at availability; sparse strata are not padded. A separate SHA256 orders all retained groups globally. Positives and up to seven negatives stay contiguous, including across shard boundaries. The pilot does not impose a second exact per-stratum quota: its actual counts come from the global shuffle prefix. Pilot is the exact full-order prefix ending at the first complete group reaching 2M pairs. The quota is in groups; pair totals vary with list size.

Time to shard-write completion (before manifest inventory hashing): 5924.953 seconds; process peak RSS: 725,999,616 bytes (Windows retained peak-working-set counter, sampled every 0.25s until exit). Builder receipt also preserves its coarser periodic RSS samples. Reservoir metadata is capped at 96 × 29K IDs; compressed payloads and global sorting use a 32 MiB-cache SQLite spool.

The receipt selected_groups field describes the full reservoir population in both mixes; actual_pairs is mix-specific. Group totals above are mix-specific. Gzip JSONL shards, receipts, provenance and manifests remain under the external opencat data root.

| Source | Taxonomy | k | Variant | Available groups | Full groups | Full pairs | Pilot pairs |
|---|---|---:|---|---:|---:|---:|---:|
| ct | ct-expcat-v1 | 0 | original | 1513287 | 29000 | 211074 | 22609 |
| ct | ct-expcat-v1 | 0 | renamed | 1513287 | 29000 | 210573 | 22854 |
| ct | ct-expcat-v1 | 4 | original | 1513287 | 29000 | 210686 | 21965 |
| ct | ct-expcat-v1 | 4 | renamed | 1513287 | 29000 | 210913 | 23031 |
| ct | ct-expcat-v1 | 8 | original | 1513287 | 29000 | 211003 | 22688 |
| ct | ct-expcat-v1 | 8 | renamed | 1513287 | 29000 | 211188 | 22575 |
| ct | guide23-v1 | 0 | original | 763121 | 29000 | 204175 | 22047 |
| ct | guide23-v1 | 0 | renamed | 763121 | 29000 | 204241 | 21770 |
| ct | guide23-v1 | 4 | original | 763121 | 29000 | 204090 | 22231 |
| ct | guide23-v1 | 4 | renamed | 763121 | 29000 | 204488 | 21920 |
| ct | guide23-v1 | 8 | original | 763121 | 29000 | 204487 | 22211 |
| ct | guide23-v1 | 8 | renamed | 763121 | 29000 | 203996 | 22115 |
| ct | schedc-v1 | 0 | original | 1008539 | 29000 | 207171 | 22077 |
| ct | schedc-v1 | 0 | renamed | 1008539 | 29000 | 208302 | 21932 |
| ct | schedc-v1 | 4 | original | 1008539 | 29000 | 207467 | 22587 |
| ct | schedc-v1 | 4 | renamed | 1008539 | 29000 | 207571 | 22161 |
| ct | schedc-v1 | 8 | original | 1008539 | 29000 | 207036 | 23031 |
| ct | schedc-v1 | 8 | renamed | 1008539 | 29000 | 207446 | 22384 |
| ct | t2125-v1 | 0 | original | 1008539 | 29000 | 203427 | 21461 |
| ct | t2125-v1 | 0 | renamed | 1008539 | 29000 | 202468 | 21425 |
| ct | t2125-v1 | 4 | original | 1008539 | 29000 | 203151 | 22595 |
| ct | t2125-v1 | 4 | renamed | 1008539 | 29000 | 203482 | 22773 |
| ct | t2125-v1 | 8 | original | 1008539 | 29000 | 203033 | 22198 |
| ct | t2125-v1 | 8 | renamed | 1008539 | 29000 | 203220 | 22584 |
| dc | dc-mcc-v1 | 0 | original | 32899 | 29000 | 210906 | 22471 |
| dc | dc-mcc-v1 | 0 | renamed | 32899 | 29000 | 210902 | 23287 |
| dc | dc-mcc-v1 | 4 | original | 32899 | 29000 | 211003 | 22884 |
| dc | dc-mcc-v1 | 4 | renamed | 32899 | 29000 | 211187 | 23577 |
| dc | dc-mcc-v1 | 8 | original | 32899 | 29000 | 211116 | 23429 |
| dc | dc-mcc-v1 | 8 | renamed | 32899 | 29000 | 211051 | 23068 |
| dc | guide23-v1 | 0 | original | 24584 | 24584 | 172760 | 18211 |
| dc | guide23-v1 | 0 | renamed | 24584 | 24584 | 172760 | 18020 |
| dc | guide23-v1 | 4 | original | 24584 | 24584 | 172760 | 18558 |
| dc | guide23-v1 | 4 | renamed | 24584 | 24584 | 172760 | 19263 |
| dc | guide23-v1 | 8 | original | 24584 | 24584 | 172760 | 18416 |
| dc | guide23-v1 | 8 | renamed | 24584 | 24584 | 172760 | 18708 |
| dc | schedc-v1 | 0 | original | 16313 | 16313 | 116798 | 12803 |
| dc | schedc-v1 | 0 | renamed | 16313 | 16313 | 116798 | 12483 |
| dc | schedc-v1 | 4 | original | 16313 | 16313 | 116798 | 12312 |
| dc | schedc-v1 | 4 | renamed | 16313 | 16313 | 116798 | 12312 |
| dc | schedc-v1 | 8 | original | 16313 | 16313 | 116798 | 12518 |
| dc | schedc-v1 | 8 | renamed | 16313 | 16313 | 116798 | 12385 |
| dc | t2125-v1 | 0 | original | 16313 | 16313 | 114056 | 12240 |
| dc | t2125-v1 | 0 | renamed | 16313 | 16313 | 114056 | 12359 |
| dc | t2125-v1 | 4 | original | 16313 | 16313 | 114056 | 11807 |
| dc | t2125-v1 | 4 | renamed | 16313 | 16313 | 114056 | 12469 |
| dc | t2125-v1 | 8 | original | 16313 | 16313 | 114056 | 12403 |
| dc | t2125-v1 | 8 | renamed | 16313 | 16313 | 114056 | 12692 |
| delaware | delaware-mcc-v1 | 0 | original | 246381 | 29000 | 210882 | 22735 |
| delaware | delaware-mcc-v1 | 0 | renamed | 246381 | 29000 | 210983 | 22815 |
| delaware | delaware-mcc-v1 | 4 | original | 246381 | 29000 | 211199 | 22467 |
| delaware | delaware-mcc-v1 | 4 | renamed | 246381 | 29000 | 211280 | 23235 |
| delaware | delaware-mcc-v1 | 8 | original | 246381 | 29000 | 210688 | 22378 |
| delaware | delaware-mcc-v1 | 8 | renamed | 246381 | 29000 | 210912 | 22733 |
| delaware | guide23-v1 | 0 | original | 198364 | 29000 | 203969 | 21653 |
| delaware | guide23-v1 | 0 | renamed | 198364 | 29000 | 204108 | 21603 |
| delaware | guide23-v1 | 4 | original | 198364 | 29000 | 204310 | 22278 |
| delaware | guide23-v1 | 4 | renamed | 198364 | 29000 | 204365 | 21355 |
| delaware | guide23-v1 | 8 | original | 198364 | 29000 | 204256 | 21775 |
| delaware | guide23-v1 | 8 | renamed | 198364 | 29000 | 204286 | 21585 |
| delaware | schedc-v1 | 0 | original | 121053 | 29000 | 208179 | 22296 |
| delaware | schedc-v1 | 0 | renamed | 121053 | 29000 | 207838 | 22473 |
| delaware | schedc-v1 | 4 | original | 121053 | 29000 | 208263 | 21504 |
| delaware | schedc-v1 | 4 | renamed | 121053 | 29000 | 207830 | 22596 |
| delaware | schedc-v1 | 8 | original | 121053 | 29000 | 208106 | 22709 |
| delaware | schedc-v1 | 8 | renamed | 121053 | 29000 | 207913 | 22386 |
| delaware | t2125-v1 | 0 | original | 121053 | 29000 | 202894 | 22201 |
| delaware | t2125-v1 | 0 | renamed | 121053 | 29000 | 202929 | 22189 |
| delaware | t2125-v1 | 4 | original | 121053 | 29000 | 203293 | 22347 |
| delaware | t2125-v1 | 4 | renamed | 121053 | 29000 | 202958 | 21697 |
| delaware | t2125-v1 | 8 | original | 121053 | 29000 | 203051 | 22004 |
| delaware | t2125-v1 | 8 | renamed | 121053 | 29000 | 203227 | 21858 |
| la | guide23-v1 | 0 | original | 193846 | 29000 | 203956 | 21639 |
| la | guide23-v1 | 0 | renamed | 193846 | 29000 | 204205 | 22560 |
| la | guide23-v1 | 4 | original | 193846 | 29000 | 204639 | 21733 |
| la | guide23-v1 | 4 | renamed | 193846 | 29000 | 203793 | 22360 |
| la | guide23-v1 | 8 | original | 193846 | 29000 | 204721 | 22156 |
| la | guide23-v1 | 8 | renamed | 193846 | 29000 | 204666 | 22132 |
| la | la-exptype-v1 | 0 | original | 1220376 | 29000 | 211539 | 23263 |
| la | la-exptype-v1 | 0 | renamed | 1220376 | 29000 | 210675 | 22693 |
| la | la-exptype-v1 | 4 | original | 1220376 | 29000 | 211244 | 22591 |
| la | la-exptype-v1 | 4 | renamed | 1220376 | 29000 | 210864 | 22498 |
| la | la-exptype-v1 | 8 | original | 1220376 | 29000 | 210817 | 21839 |
| la | la-exptype-v1 | 8 | renamed | 1220376 | 29000 | 210780 | 22728 |
| la | schedc-v1 | 0 | original | 226129 | 29000 | 207822 | 21983 |
| la | schedc-v1 | 0 | renamed | 226129 | 29000 | 207378 | 21740 |
| la | schedc-v1 | 4 | original | 226129 | 29000 | 207739 | 22303 |
| la | schedc-v1 | 4 | renamed | 226129 | 29000 | 207698 | 22603 |
| la | schedc-v1 | 8 | original | 226129 | 29000 | 207782 | 22433 |
| la | schedc-v1 | 8 | renamed | 226129 | 29000 | 207553 | 22228 |
| la | t2125-v1 | 0 | original | 288210 | 29000 | 202970 | 22007 |
| la | t2125-v1 | 0 | renamed | 288210 | 29000 | 202851 | 22354 |
| la | t2125-v1 | 4 | original | 288210 | 29000 | 202564 | 21863 |
| la | t2125-v1 | 4 | renamed | 288210 | 29000 | 203235 | 21727 |
| la | t2125-v1 | 8 | original | 288210 | 29000 | 202877 | 22016 |
| la | t2125-v1 | 8 | renamed | 288210 | 29000 | 202773 | 21786 |

## Two-minute 0.6B smoke
`--pairs F:/projects/finance-models-data/opencat/mix-pilot-v1/manifest.json --max-minutes 2 --pairs-budget 10000 --run-id s2d-mix-smoke --batch-pairs 4 --gradient-checkpointing --vram-limit-gib 10`. Training consumed 940 pairs in 120.344s including final save; 235 optimizer steps. GPU peak allocated/reserved 1830722560/3288334336 bytes.
Loader diagnostic read 10000 pairs in actual length-bucket order, representing 96 strata. Distribution: external `runs/s2d-mix-smoke/loader-first-10000.json` (SHA256 `ea2d063cb04977551f5e0832a9a063c7438783aaf25787efd04c68863c1c216a`). Receipt separately records the actual training-consumed prefix distribution; loader reads are not optimizer updates.
The initial default batch-16/checkpointing-off smoke completed 416 pairs / 26 steps in 128.922s but allocated 15,129,050,624 and reserved 19,648,217,088 GPU bytes on a 12 GiB card (shared-memory spill). Its receipt is retained in runs/s2d-mix-smoke-spill; it is not the bounded result above. Do not extrapolate the earlier ordered-prefix throughput to the balanced mix.
No new tests or full validation suite. Runtime evidence is confined to mix construction, requested smoke, and Day-0 jobs.
