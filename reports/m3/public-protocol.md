# M3 public reading benchmark

## Scope and freeze

Public artifacts live under F:/projects/finance-models-data/bench/reading-v1/public.
The cohort manifests bind native PDFs, degraded JPEG pages, exact intake, source
truth, evidence-aligned rows, seeds and local packages. Dev is the only baseline
split. The public seen-family diagnostic is a disjoint cohort using the same
four structural designs. The milestone's seen and unseen tests belong to the
sealed build. Every generated parent has one native and one actual OCR input.

This work establishes a hash-pinned public snapshot. The manifests mark the
automated evidence alignment and record that human gold review is pending.
Source review used the M4 inventory at revision af0ccf3. Review the representative
pages, ambiguities, FX and noisy cases before accepting the snapshot as the
benchmark release. [M4 audit](../m4/generator-audit.md)

## Visibility and statistics

The local baseline sees the raw page text with the pinned separator and a
fixed output instruction. Its compact response contains raw observations in
arrays. Code maps it to rows-v1 and owns date and signed amount interpretation.
The scorer also accepts an original full rows-v1 object from a checkpoint or
external harness. M4 targets and the official shared evidence format are rows-v1.
The compact transport is scoped to the public fixture conventions. Local real
predictions should contain rows-v1 from the frozen owner-operated harness.

Strict JSON means the entire original response parses as a strict object for
every input window. Duplicate keys, non-finite constants, text fences, and
missing windows fail. The model response and schema-validity counts are
separate. Every parent and question stays in its denominator. Row matching
first uses account, transaction date, normalized description and fixed
occurrence order. A gold row with a null description can then pair by account
and transaction date if exactly one gold row and one prediction remain in
that scope. Leave the candidate unmatched if its normalized identity was
already used in keyed matching. Collisions stay unmatched. Amount has no role
in either join.
Complete row exactness requires matching values and a matching reason for
each null. Signed exact uses
Decimal value and currency on matched rows. Reconciliation tests the posted
deltas and balances for every visible account, with opaque account IDs
retained only in public artifacts.

OCR description alignment accepts the reviewed horizontal breaks `fi lm`,
`fi l` and `Offi ce` inside the words `film`, `fil` and `Office`. A unique
match for the expected description on its aligned OCR line supports the
joined spelling. Its span still addresses the original characters and spaces.
Description scoring applies the same allowlist. Characters lost or substituted
by OCR leave the exact description null. The extraction index stores reviewed
losses in the variant's `target_review.description_null_subtypes`, keyed by
one-based target row number. The index's `target_review` also identifies the
base manifest and the exact aligner used for the reviewed rebuild. The rows-v1
null reason remains `illegible`.
The compact transport uses that reason for a null description because every
public fixture transaction has a printed description.

The headline is the equal-weight mean of seen and unseen parent means where
both strata exist. Within each parent, each observed input type has equal
weight. Field exactness counts every known target field, including a known
description predicted as null or missed entirely. A populated prediction for
a null gold description is wrong and adds one to the denominator, even when
the row pairs by account and date. A null prediction on a null target is
scored separately for exact abstention and its reason. Other unsupported
populated fields on matched records also add one to the denominator. Each
unmatched emitted transaction row adds the full rows-v1 field width (15),
including invalid emitted rows. With only the seen stratum on
dev, the headline reports that stratum's macro mean and unseen loss is
undefined. Bootstrap draws use 2,000 whole-statement samples with replacement
and seed 2026111904, stratified by seen/unseen. The same draws apply to both
arms when paired. History clusters by ledger. CI90 uses interpolated 5th and
95th percentiles. A denominator that is undefined in any draw withholds the
interval. The JSON reports counts, intervals and slices.

History tools replay against each question's fictional ledger from an empty
session. Validity checks tool names, arguments, scope, pagination, complete
result handles and the eight-call and 180-second limits. A final exact answer
must cite a scoped tool result. The independent code gold requires exact
status, reason, currency and Decimal value, and the declared row-ID set.
Missing or failed answers count as misses. Routing tools use explicit
deterministic fixtures when provided.

## Permission and source ledger

| Source | Access and evaluation | Training | Redistribution |
| --- | --- | --- | --- |
| M3-authored fixture rules, fictional statements and ledgers | Local evaluation authorized. Authored ranges and vocabulary have no historical or real-data inputs. | Cohorts, noise presets, questions and reserved vocabulary excluded by design. The shared f01–f04 descriptors are separately pinned. | Pending owner approval and gold review. |
| Liberation Sans Regular and DejaVu Serif | Bundled license notices and binary hashes accompany the generator. | Permitted for rendering under the applicable font terms. | Include required font notices if distributing font assets or embedded fonts. [Liberation terms](../../src/finlab/synth/assets/licenses/liberation-fonts.copyright.txt), [DejaVu terms](../../src/finlab/synth/assets/licenses/dejavu-fonts.copyright.txt) |
| RapidOCR 3.10.0, ONNX Runtime 1.31.0, prefetched PP-OCR models | Code and installed model registry used offline. All three ONNX hashes checked before OCR. RapidOCR includes Apache-2.0 terms. Its bundled model notice explicitly binds the classifier hash and lists v6 detection and recognition weights. The v5 detection and Latin recognition hashes match the installed registry. | M3 artifacts excluded. Exact v5 weight terms require a release receipt for any later separate training use. | No OCR binaries in the dataset. Exact v5 redistribution terms remain unresolved. |
| Historical bench-v1 | Source and split pins used to inventory exclusions. No source examples or outputs included in the M3 cohorts. | Reserved tests and unseen layouts excluded. | Historical artifacts are outside this deliverable. |
| Stock 9B and v5.3 control | Existing local GGUF and verified conversion receipt. Quantized stock and fine-tuned control used for public diagnostics. | Baselines only. | No model redistribution in this build. [Local model registry](../../bench/models.yaml), [Runtime receipt](../../bench/LOCAL_RUNTIME.md) |

RapidOCR installed LICENSE SHA-256 is
3e0af25fdd06aa9586ae97adb00ea927ebe5a3805ac77d2d3a81ce5f55693333.
The installed MODEL_LICENSES.md SHA-256 is
c5fd0e8603d3df743355b546121e6fe0f4ef8ff455c5a85c1681fd3ae520e153.
The weights and package metadata came from the existing local prefetch.
The project did not obtain new terms or files over the network.

## Commands

The checkout uses Python 3.12 and the locked reading-bench extra for scoring.
Generation uses the existing WSL Python, Pango, PDFium, RapidOCR and CPU ONNX
provider with locally prefetched weights.

```powershell
# Once per split using the installed WSL interpreter and prefetched weights
wsl --cd /mnt/f/projects/flab-main -- env PYTHONPATH=src /home/humza/statement-trial/.venv/bin/python -m finlab.reading_bench.generate --weights /home/humza/statement-trial/ocr-prefetch/rapidocr5 --split dev

# From the checkout using the installed Windows interpreter
$env:PYTHONPATH = "$PWD/src"
.\.venv\Scripts\python.exe -m finlab.reading_bench.freeze --split inventory

# Run both local models after the public dev manifest has been created
finlab reading-bench baseline --manifest <path> --manifest-sha256 <sha256> --out <run-dir> --arm both

# Invoke immediately after a local checkpoint is complete
finlab reading-bench checkpoint --manifest <path> --manifest-sha256 <sha256> --checkpoint <adapter.gguf> --checkpoint-sha256 <sha256> --out <run-dir>

# Score an already frozen model run, optionally against a paired control
finlab reading-bench score --manifest <path> --manifest-sha256 <sha256> --predictions <jsonl> --checkpoint <sha256> --split dev --out <report-dir>
```

The runner caches raw predictions by model, base, manifest, prompt and runtime
hashes. Checkpoint completion emits a receipt only when every expected
observation was attempted, inference returned no runtime failures, and the
headline is defined. Production promotion gates remain the milestone's
statistical thresholds. The runner and scorer use local files and loopback only.
The existing issuer-specific code parser has no applicable cases in the public
fictional cohort. The comparator remains halted for budget and access.

## Owner-local interface

The owner runs the following in an offline account with private storage access.

```powershell
finlab reading-bench local-score --receipt <owner-local-freeze.json> --counts-only --offline
```

The receipt version is reading-v1-local-receipt, with an opaque hexadecimal
freeze_id and true reviewed_gold and owner_offline flags. Its runtime_sha256
map comes from finlab.reading_bench.local.runtime_pins. model_sha256 maps each
selected arm name (stock, parser, candidate) to the frozen model artifact hash.
statements pins a JSON array of statement objects with opaque id, intake and
targets artifact pins and a parser_supported boolean. predictions maps each
arm to a pin for a JSON object keyed by opaque statement ID. A pin contains a
relative path, SHA-256, and byte count. pinned_imports can additionally bind
owner-local parser and model import-closure artifacts to their hashes.

Scoring creates an exclusive started file keyed by freeze ID. It leaves a spent
receipt even if scoring fails. The command prints aggregate counts and
intervals only. All source files, raw predictions and receipts stay in the
owner's local storage. The process denies socket operations and subprocesses.
The operator's account and network policy enforce the actual isolation.
The local scorer has not been run against real statements.
