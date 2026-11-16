# S2c frozen v1 data

2026-11-16, Windows desktop. Completed local builds; no commits or pushes. No pilots or v1 Day-0 ran. No private folders, Statements or v7 fresh sources accessed. Raw Toronto reads occurred only inside etest.build, with counts and hashes emitted. eval/, map/ and taxonomy/ were not edited.

## Final release manifests

| Set | Episodes | Candidate/mined pairs | Manifest SHA256 |
|---|---:|---:|---|
| edev-select | 5120 | 112282 | `6f7262da6fee446d9044389cb46444465c910aaa4fa282dc9bc1b44de2935dca` |
| edev-calib | 5100 | 111576 | `1e36541849705f4a79106a96f354e895b59935d042d356900a07ee9ee8bcafc5` |
| etest-full | 3200 | 561600 | `86159b67f5e72111fa14cdca9ed0a068b220ea213b7cfef56fc2fb67d3ef3339` |
| etest-baseline | 600 | 14200 | `1b5555f32af49ae77937440b389145339a3764f6f0b63e95516ca2ddc6f7b920` |
| train-episodes | 41994042 | 596298162 | `5355323cf61be8d8baf9f44f1f888b56af8b5dc272c68b6d53bdd30fdfc3e6d8` |
| train-pairs | — | 300582774 | `d51a87d72f61335010a95c5c6ec5311a1860dbd461f222ea7237a35a1277657c` |

FROZEN.json SHA256: `a3be6d49e4d5bda4137736c397a30652eeb0d315ddf9cf30681531b35bd589ce`. Its inventory and every referenced map/taxonomy hash matched before every builder; the guard also pins the freeze inventory hash.

Edev used all four sources, base-rows 320 and native candidate cap 30. Select/calib are separate frozen sets. The separate sealed baseline contains only canonical k0 originals (600 total, below 3000); it overlaps the full sealed set and is not an additional unique test population.

## Training reservations, size and evidence

Full sources were streamed with no row limit. All 41994042 generated train episodes passed reserved agency/vendor checks, including SHA256 identities from Toronto. reserved.json version 1; violations 0; reserved file SHA256 `755b09a72e9619d5226a111a28bd4b9a9551614197be5568911ecbceeaa709ad`. Toronto reservation counts: 865512 rows, 91619 vendor hashes, 138 agency hashes. Sealed reservation-file SHA256 `3101bd535cb5ffe1b3f3e482dc425447004e617ab6e376b72ee43c7f29c0c242`.

Episode JSONL: 130538807342 logical bytes. Pair output: 300582774 pairs in 30059 gzip level-1 shards; 12558415363 stored shard bytes; 344873293074 uncompressed JSONL bytes. Entire pair directory: 12562750582 logical file bytes; 12562750582 on-disk file bytes reported by GetCompressedFileSizeW (excludes directory/MFT metadata; not a cluster-allocation measurement).

Pair input SHA256 and row count were checked while mining; input manifest, small provenance inventory, reservations, prompt and builder source snapshots were checked before output publication. The output manifest hashes every shard plus receipt/provenance. gzip files have null row counts in generic eval.manifest inventory; the frozen build receipt binds the actual pair total. The trainer reads both plain and gzip JSONL.

Peak episode-build RSS 3023892480 bytes; 3011 ledgers; largest ledger 1054293 rows / 597941150 bytes. This is the measured corpus, not a fixed memory ceiling for future sources.

## Episode counts by source, taxonomy and k

Counts below include original and renamed variants. Native training candidate lists are gold-included bounded subsets. Source labels are public proxies, not human-verified gold.

### Full train

| Source | Taxonomy | k0 | k4 | k8 |
|---|---|---:|---:|---:|
| delaware | guide23-v1 | 396728 | 396728 | 396728 |
| delaware | schedc-v1 | 242106 | 242106 | 242106 |
| delaware | t2125-v1 | 242106 | 242106 | 242106 |
| delaware | delaware-mcc-v1 | 492762 | 492762 | 492762 |
| dc | guide23-v1 | 49168 | 49168 | 49168 |
| dc | schedc-v1 | 32626 | 32626 | 32626 |
| dc | t2125-v1 | 32626 | 32626 | 32626 |
| dc | dc-mcc-v1 | 65798 | 65798 | 65798 |
| ct | guide23-v1 | 1526242 | 1526242 | 1526242 |
| ct | schedc-v1 | 2017078 | 2017078 | 2017078 |
| ct | t2125-v1 | 2017078 | 2017078 | 2017078 |
| ct | ct-expcat-v1 | 3026574 | 3026574 | 3026574 |
| la | guide23-v1 | 387692 | 387692 | 387692 |
| la | schedc-v1 | 452258 | 452258 | 452258 |
| la | t2125-v1 | 576420 | 576420 | 576420 |
| la | la-exptype-v1 | 2440752 | 2440752 | 2440752 |

### Edev

| Source | Taxonomy | Select k0 | Select k4 | Calib k0 | Calib k4 |
|---|---|---:|---:|---:|---:|
| delaware | guide23-v1 | 160 | 160 | 160 | 160 |
| delaware | schedc-v1 | 160 | 160 | 160 | 160 |
| delaware | t2125-v1 | 160 | 160 | 160 | 160 |
| delaware | delaware-mcc-v1 | 160 | 160 | 160 | 160 |
| dc | guide23-v1 | 160 | 160 | 160 | 160 |
| dc | schedc-v1 | 160 | 160 | 160 | 160 |
| dc | t2125-v1 | 160 | 160 | 160 | 160 |
| dc | dc-mcc-v1 | 160 | 160 | 160 | 160 |
| ct | guide23-v1 | 160 | 160 | 160 | 160 |
| ct | schedc-v1 | 160 | 160 | 160 | 160 |
| ct | t2125-v1 | 160 | 160 | 160 | 160 |
| ct | ct-expcat-v1 | 160 | 160 | 160 | 160 |
| la | guide23-v1 | 160 | 160 | 150 | 150 |
| la | schedc-v1 | 160 | 160 | 160 | 160 |
| la | t2125-v1 | 160 | 160 | 160 | 160 |
| la | la-exptype-v1 | 160 | 160 | 160 | 160 |

### Sealed Toronto

| Source | Taxonomy | k | Episodes |
|---|---|---:|---:|
| toronto | guide23-v1 | 0 | 400 |
| toronto | guide23-v1 | 4 | 400 |
| toronto | schedc-v1 | 0 | 400 |
| toronto | schedc-v1 | 4 | 400 |
| toronto | t2125-v1 | 0 | 400 |
| toronto | t2125-v1 | 4 | 400 |
| toronto | toronto-gl-v1 | 0 | 400 |
| toronto | toronto-gl-v1 | 4 | 400 |

Baseline originals: 200 per canonical taxonomy, k0 only. Full builder retained 865505 rows after empty-identity rejection; NSI matched 187273 rows. Normalized-label overlap 8/584, so native unseen-taxonomy status is not N/A. Input source SHA256 `d81aef252f81b05efdd74da40f432b3ea3e4506c6e909c48eff1d3cee1e17b41`. No sealed inference or scoring ran.

## Scope and non-release attempts

Training is emitted by target/k/ledger; a pairs-budget run consumes that ordered prefix with length sorting inside buckets. No globally balanced pilot recipe is claimed. Bounded authoring checks and requested runtime diagnostics were used; no tests were added and no full validation suite ran.

Incomplete, unfrozen attempts are retained separately as train-v1-presealed-incomplete and pairs-v1-precache-incomplete; neither feeds a final release. All final paths are under F:/projects/finance-models-data/opencat/.

Disposable authoring manifests (not release datasets):

| Sample | Manifest SHA256 |
|---|---|
| pair-profile-set | `364131e629a154b524d4351298309f7fbe3a95c71609d564bac9d80dd43049eb` |
| pair-profile-built | `79e1ffd087a91a0536fe6dd53b2ef625870af272b8dca40a4f4d440fec9c54cc` |
| pair-profile-gzip | `da9e6b13101544bc9077894e4ba9f9ce904ea51902ab7d188739ac621091fd2c` |

Those samples used 1000 public training episodes and produced 7192 mined pairs. They establish bounded byte/compression/integrity behavior, not full model validation. See s2c-code.md and s2c-throughput.md for implementation, parity, actual timing scope and source fingerprints.

Calibration has 5100 rather than the maximum 5120 episodes because the LA guide23 calibration stratum has 75 eligible originals per k instead of the 80-row quota. Sparse strata are not padded or duplicated.
