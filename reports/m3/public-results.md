# M3 public build results

The public dev and seen-family diagnostic manifests are hash-pinned. The
independent dev gold review approved the sampled gold with fixes. Those fixes
are applied below. Focused re-review, owner approval and sealed custody are
pending. The Windows baseline queue was configured against the earlier dev
snapshot.
[Protocol and permissions](public-protocol.md)

## Public cohorts

| Measure | Dev | Public seen-family diagnostic |
| --- | ---: | ---: |
| Parents | 120 | 120 |
| Inputs | 240 | 240 |
| Truth rows per input type | 2621 | 2652 |
| Multi-page parents | 88 | 88 |
| Multi-account parents | 48 | 48 |
| FX parents | 88 | 88 |
| FX rows per input type | 176 | 176 |
| Pages per input type | 240 | 240 |
| Recorded parent failures | 0 | 0 |

Each cohort has 30 parents in each EN/FR × CAD/USD cell. Each cell contains
8 ledgers of family f01, 8 banded statements of family f02, 7 compact statements
of family f03 and 7 dual-date statements of family f04. Dev additionally has
40 independent fictional histories and 200 code-gold questions, 50 in each
language/currency cell.

| Evidence-aligned truth field | Dev native | Dev OCR | Diagnostic native | Diagnostic OCR |
| --- | ---: | ---: | ---: | ---: |
| Transaction date | 2621 | 2621 | 2652 | 2640 |
| Description | 2619 | 2612 | 2651 | 2647 |
| Posted amount | 2619 | 2618 | 2651 | 2648 |
| Original FX amount | 176 | 176 | 176 | 176 |

Counts refer to resolved observations. Full source truth and the intake and
target sidecars are kept separately. PDF rendering, text extraction, degradation,
OCR and alignment took 608.2 seconds across dev parents and
583.6 seconds across diagnostic parents, measured as sums of
per-parent recorded durations. WSL used one render/OCR worker and the CPU ONNX
provider. The worker's sampled Linux high-water RSS reached 1,069,848 KiB
during the rebuilt dev run. Runtime versions are bound in each extraction
manifest.

### Independent gold review fixes

The follow-up scanned all 120 pinned OCR targets per cohort, comprising 2,621
dev and 2,652 diagnostic rows. Rebuilding from the existing OCR text resolved
30 dev descriptions across 25 parents, including the 10 sampled defects,
and 28 diagnostic descriptions across 23 parents. The rebuilt descriptions
retain the original OCR spans. Nine dev and five diagnostic descriptions
remain null. Target review metadata records five substitutions and four
deletions in dev, and three substitutions and two deletions in the diagnostic
cohort. The null-description scorer fallback requires a unique remaining
account and date scope and complete row exactness checks the null reasons.
Targeted checks used synthetic predictions on affected rows.

### Phenomena by input type

Each cell gives the number of parents with a visible instance over the number
constructed with the phenomenon.

| Phenomenon | Dev native | Dev OCR | Diagnostic native | Diagnostic OCR |
| --- | ---: | ---: | ---: | ---: |
| credit suffix | 63/64 | 64/64 | 64/64 | 64/64 |
| fee | 120/120 | 120/120 | 120/120 | 120/120 |
| fx | 88/88 | 88/88 | 88/88 | 88/88 |
| interleaved columns | 32/32 | 32/32 | 32/32 | 32/32 |
| ligature | 0/120 | 0/120 | 0/120 | 0/120 |
| missing year | 120/120 | 120/120 | 120/120 | 120/120 |
| nbsp | 0/32 | 0/32 | 0/32 | 0/32 |
| refund | 119/120 | 120/120 | 119/120 | 120/120 |
| repeat | 120/120 | 120/120 | 120/120 | 120/120 |
| repeated header | 69/69 | 69/69 | 68/68 | 68/68 |
| split token | 120/120 | 120/120 | 120/120 | 120/120 |
| thin space | 0/28 | 0/28 | 0/28 | 0/28 |
| trailing minus | 60/60 | 60/60 | 60/60 | 60/60 |
| wrapped | 120/120 | 120/120 | 120/120 | 120/120 |

The two literal non-breaking space characters and the ligature glyph had no
literal occurrences in the intake text. The rendered cases remain in the
denominator. The extractor or OCR produced the ordinary character equivalents.

## Artifact pins

The public root is F:/projects/finance-models-data/bench/reading-v1/public.

| Artifact | SHA-256 |
| --- | --- |
| dev.manifest.json | 1233e5c10e1cebd8305d44303a77ea40791ecd51e265f0e9c5b5f1e016ae50da |
| seen-family-public.manifest.json | f3e3ec33f999845f74861a0c0c0f8006f971c844b3ad9cb099ebaf01362b58aa |
| rows-v1 to bench-json-1 adapter | 2804d808badf12f5758ab8db5896f9013d764d108bf5d08f2f78f7f00bc9fb60 |

The original public exclusion inventory had 2,003 content hashes and 280
statement/ledger fingerprints. The custodian owns the refresh for the revised
public pins. The bench-v1 section inventories 416
test and 834 unseen-layout parents from the five pinned
exported batches. The split allocation itself also lists a sixth, unexported
batch. The adapter is available for the pinned legacy scorer. No new bench-v1
model run was performed. The custodian slot is ready for the sealed hashes.
[Exclusion inventory](../../configs/reader/m3-exclusions-v1.json)

## Local dev baselines

| Arm | Headline | Recall | Precision | Strict JSON | Valid tool calls / traces | Exact supported history answers |
| --- | --- | --- | --- | --- | --- | --- |
| Stock Qwen3.5-9B Instruct Q4_K_M | Pending | Pending | Pending | Pending | Pending | Pending |
| v5.3 fictional LoRA on Qwen3.5-4B Q4_K_M | Pending against ≤0.30 | Pending | Pending | Pending | Pending | Pending |

The base GGUF hashes and converted v5.3 adapter hash matched the registry and
conversion receipt. The original local supervisor PID was 458224. It started at
2026-11-19T23:31:56Z. The stock arm reported 466 MiB of free GPU memory
against its 6,800 MiB launch threshold when the cohort inventory was assembled.
The queue ordered stock first and set a 4,800 MiB threshold for the v5.3 arm.
Each arm writes its raw predictions, score, timing and sampled resource receipts under
the public runs directory. The queue waits up to six hours for each arm.
Any baseline reporting against the revised gold requires the new dev pin and
scorer revision.
The code parser has zero eligible issuer formats in the public cohorts.
The DeepSeek comparator remains halted for user budget and access.

The scorer was exercised on generated public samples with copied code targets,
missing responses and deterministic tool replay. These checks exercised the
denominators, paired comparison and tool support. Model baseline scores are
pending. The counts-only local interface has no real-data run.

## Deviations for plan §11

- The requested public seen-family split is a diagnostic with separate seeds,
  parents and accounts. The 240-statement sealed extraction design and sealed
  history design remain a separate handoff.
- The first dev render is archived outside Git. Evidence review found dropped
  dash placeholders and unintended text wraps. The hash-pinned rebuild uses
  N/A in the empty debit/credit cell and wider description columns.
- Independent gold review prompted a pinned-text rebuild for OCR ligature
  splits in both public cohorts and a scorer correction for unique rows with
  null descriptions. Model baseline scores against the revised gold are pending.
- The public baseline prompt uses compact raw lexical observations. The
  deterministic harness compiles them into rows-v1 and preserves the original
  response for strict JSON. Direct rows-v1 predictions remain supported.
- The Windows installation lacked Pango. Rendering used the existing local
  WSL WeasyPrint 66.0 environment. Native PDF and OCR versions matched the
  pinned intake policy. The exact v5 detection and Latin recognition release
  terms and human gold approval still need closure before public release.
- Local model scores await GPU availability. No issuer-owned supplemental
  samples were admitted. The fresh local result remains pending.

The sealed builder owns f05–f08, the sealed seen/unseen statement cohorts and
sealed histories. The custodian verifies review and permissions, inserts the
sealed hash receipt, checks overlap with M4 and runs the one-time unlock
against a frozen candidate and frozen baselines.
