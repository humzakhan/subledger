# OCR v3.1 interface and progress

## CHECKPOINT

### URGENT CUDA 13 RUNTIME FIX ? 2026-10-27 01:29 UTC

**INT: runtime ready; GPU lock released.** Existing OCR launcher works without
an LD_LIBRARY_PATH change. Keep `--backend rapidocr --device cuda`, existing
model directory and full-build `--fax-preprocess median3`. ORT pin remains
**onnxruntime-gpu==1.31.0**, RapidOCR remains 3.10.0. No engine, model, OCR
parameter, preprocessing algorithm, gate or field-status rule changed.

**Runtime smoke PASS; requested exact CPU-pilot text parity NOT fully met.**
20 fresh captures / 38 pages, five per fax/scan/photo/rotated, completed with
**CUDAExecutionProvider first in every detection/classification/recognition
session**, no model-wide CPU fallback. 31.17s OCR / 39.30s stage wall.
All 20 had pilot OCR available: **11/20 text-identical; 9/20 differ (20 line
positions)**. These outputs are retained exactly as recognized, with full
per-line comparisons in scratch. Same input hashes, model hashes and OCR
options except requested CPU -> CUDA device; no simulated edits. The smoke
used pilot-matching `--fax-preprocess none` to keep this comparison like-for-like;
the existing opt-in full-build median3 flag remains unchanged.

| Same 20 captures | Pilot CPU | New CUDA 13 runtime |
| --- | ---: | ---: |
| Content CER | 4122/41501 = 9.9323% | 4107/41501 = 9.8961% |
| Amount exact | 629/843 = 74.6145% | 626/843 = 74.2586% |
| Wrong amounts resolved | 0 | 0 |

Provider numerical differences were already observed during the earlier CUDA
benchmark. Exact CPU/GPU text equivalence cannot be claimed here. This is a
runtime repair, not an OCR-quality pass or a change to acceptance thresholds.

**Torch preservation verified after installation:** Torch **2.7.1+cu128**,
`torch.cuda.is_available() == True`; CUDA 32x32 ones matmul returned 32;
cuDNN convolution returned 18 as expected, cuDNN version 90701. Every
pre-existing package version is unchanged. Every recorded shared-library SHA256
for Torch, torchvision and all pre-existing NVIDIA cu12 packages was checked
against its original wheel RECORD and matches. Driver 610.57.01 / KMD610.88,
CUDA UMD13.3, RTX3080Ti.

**Exact environment change, renderer OCR env only:**
`/home/humza/statement-trial/.venv`. Extras resolution for
`onnxruntime-gpu[cuda,cudnn]==1.31.0` added:

| Runtime package | Pin | Installation |
| --- | --- | --- |
| nvidia-cublas | 13.8.1.7 | normal OCR-env site-packages |
| nvidia-cuda-nvrtc | 13.4.92 | normal OCR-env site-packages |
| nvidia-cuda-runtime | 13.4.92 | normal OCR-env site-packages |
| nvidia-cufft | 12.4.0.43 | normal OCR-env site-packages |
| nvidia-curand | 10.4.4.72 | normal OCR-env site-packages |
| nvidia-nvjitlink | 13.4.92 | normal OCR-env site-packages |
| nvidia-cudnn-cu13 | 9.27.0.42 | `.venv/ort-cu13` isolated target |

**Packaging collision handled:** cu12 and cu13 cuDNN wheels share
`nvidia/cudnn/lib` and 22 file paths. Installing extras globally initially
replaced those files; the cu13 package was moved to the isolated target and
removed globally, and the original **nvidia-cudnn-cu12==9.7.1.26** was reinstalled
without dependency changes. Original cu12 shared-library hashes verified above.
Do not reinstall the cu13 cuDNN wheel globally into this mixed Torch env.
`ocr_stage.py` now preloads CUDA from `nvidia/cu13/lib` and cuDNN from the
explicit isolated target, recording its path, loader hash and runtime package
versions in engine provenance. Missing isolated cuDNN fails explicitly.
Torch's loader/search environment is unchanged; no shell-wide LD_LIBRARY_PATH.

Safe replay of the final arrangement (not needed on this repaired machine):

```sh
uv pip install --python /home/humza/statement-trial/.venv/bin/python \
 'onnxruntime-gpu==1.31.0' 'nvidia-cublas==13.8.1.7' \
 'nvidia-cuda-nvrtc==13.4.92' 'nvidia-cuda-runtime==13.4.92' \
 'nvidia-cufft==12.4.0.43' 'nvidia-curand==10.4.4.72' 'nvidia-nvjitlink==13.4.92'
uv pip install --target /home/humza/statement-trial/.venv/ort-cu13 \
 --no-deps 'nvidia-cudnn-cu13==9.27.0.42'
```

**Hashes / handoff:**
- `ocr_stage.py`: `afa85cf0b2380475d1bea833624c69d85738e44a90c33c731900ce3eeccb043e`
- `ocr_align.py` unchanged: `06b0292f829b21721def2541cefcf3c7b26cb3249d74b53e9f3e3511b590857e`
- `capture_ocr_edges.py` unchanged: `c783cfacac09f455fa729f35973840478adb3ec48212afaf502b80c238a6b85d`
- `runtime-manifest.json`: **`28312bb9d7bc5536352d294dc2d8cedb7cf69a81f25b617de0df8474afc03519`**

Scratch root: `synthetic/v3.1-ocr-cuda13-runtime-fix/`. Manifest includes all
seven installed runtime versions/locations and actual shared-library SHA256s;
`env-before.json`, `install.log`, `torch-smoke.json`, `selection.json`,
`smoke-comparison.json` and `smoke-cuda/reports/ocr_metrics.json` retain evidence.
Only scratch OCR output was written. The 20 selected pilot OCR file hashes were
checked unchanged. No full-build OCR was launched by this task. No commits,
uploads, training, new test files or unrelated source edits.

Exact smoke command (completed):

```sh
/home/humza/statement-trial/.venv/bin/python \
 /mnt/f/projects/finance-models-lab/experiments/statement-trial/ocr_stage.py \
 --root /mnt/f/projects/finance-models-data/synthetic/v3.1-ocr-cuda13-runtime-fix/smoke-inputs \
 --output-root /mnt/f/projects/finance-models-data/synthetic/v3.1-ocr-cuda13-runtime-fix/smoke-cuda \
 --limit 20 --backend rapidocr --device cuda \
 --model-dir /home/humza/statement-trial/ocr-prefetch/rapidocr5 --fax-preprocess none
```

INT can resume its existing full-build OCR command using `--ocr-device cuda
--fax-preprocess median3`; renderer/source/checkpoint identities are unaffected.
If exact CPU-pilot text identity is a strict launch prerequisite, this comparison
has not satisfied it; do not describe the nine differences as identical.

### FAX TASK COMPLETE / flag ready — 15:55 UTC

Completed within the 30-minute budget using **one OCR process at a time**.
Recommended full-build OCR flag: **`--fax-preprocess median3`**. Default remains
`none`; fax-only 3x3 median filtering follows the existing 300dpi preparation.
No engine, model, RapidOCR option, field-status rule, metric or gate changed.

**Final same-provider CPU comparison, all 35 fax captures / 60 pages:**

| Metric | Recorded pilot CPU baseline | Integrated CPU median3 |
| --- | ---: | ---: |
| Content CER | 12668/85317 = **14.8482%** | 10828/85317 = **12.6915%** |
| Amount exact | 891/1821 = **48.9292%** | 974/1821 = **53.4871%** |
| Wrong amounts resolved | **0** | **0** |
| Unresolved amounts retained | 930 | 847 |

That is **83 more exact amounts**, **+4.56 percentage points** amount accuracy,
and **-2.16 points** CER. This is a useful improvement, **not a 5% CER pass**.
The GPU-controlled comparison shows the same gain (890 -> 974 exact amounts),
with CER improving on 31/35 captures; amount counts improve on 21, worsen on 9,
and tie on 5. The flag is opt-in because improvement is not universal.

All **601 original pilot OCR JSON files remain hash-identical**, checked after
the five-variant experiment and again after the integrated CPU stage. Pilot
`ocr/` was never an output root. CPU integration used copied/hash-preserving
fictional PDF/sidecar inputs under scratch, read its native printed references,
and published only to scratch. No private files or truth ledgers were opened.

Flag/API:

```sh
# Add to the full-build OCR subprocess argv; INT owns full_build.py forwarding.
--fax-preprocess median3
```

```python
run_stage(root, backend='rapidocr', device='cpu', fax_preprocess='median3')
```

Full OCR command (use only when the full-build stage is authorized to run):

```sh
/home/humza/statement-trial/.venv/bin/python \
 /mnt/f/projects/finance-models-lab/experiments/statement-trial/ocr_stage.py \
 --root /mnt/f/projects/finance-models-data/synthetic/v3.1-full \
 --backend rapidocr --device cpu \
 --model-dir /home/humza/statement-trial/ocr-prefetch/rapidocr5 \
 --fax-preprocess median3
```

Only sidecar `capture.kind == 'fax'` triggers the filter. Non-fax images and
`none` retain their original pixels. The manifest engine identity records
`fax-pixels-1`, profile, placement and kernel; actual per-capture/per-page
application is included in OCR, aligned outputs and manifest entries. A profile
change invalidates cache reuse. No simulated OCR strings, character replacement,
arithmetic recovery or changes to null-with-reason handling.

**Checks:** 35-capture/60-page real CPU `run_stage` execution, same engine/model
hashes/options as baseline; metadata/profile propagation; matching denominators;
zero-wrong-resolved assertion; bounded non-fax pixel identity and median impulse
checks; syntax parsing and concrete source diff review. No test files added or
full validation effort. Source hashes:

- `ocr_stage.py`: `61266bc15e22010f06b45540c52b60dd6391f8c6bd51ba24bab9d88f0a1f41f8`
- `capture_ocr_edges.py`: `c783cfacac09f455fa729f35973840478adb3ec48212afaf502b80c238a6b85d`
- `ocr_align.py`: `06b0292f829b21721def2541cefcf3c7b26cb3249d74b53e9f3e3511b590857e` (**byte-for-byte unchanged**)

Artifacts under `synthetic/v3.1-ocr-fax-shakedown/`: `final-comparison.json`,
`paired-median3.json`, all five variant reports and capture outputs,
`integrated-cpu-median3/reports/ocr_metrics.json`, and
`pilot-output-integrity.json`. CPU integrated OCR took 202.81s; stage wall
221.59s. No more OCR work is running from this task. No commits or uploads.

### Fax-only preprocessing timebox — 15:40 to 16:10 UTC

**15:51 UTC:** all five fixed comparisons completed on 35 captures / 60 pages,
one process. All **601 pilot OCR JSON files are hash-identical**. RapidOCR,
printed references, metric definitions, field rules and gates were unchanged.

| Fax pixels, same GPU provider | Content CER | Amount exact | Wrong resolved |
| --- | ---: | ---: | ---: |
| Identity control | 14.8224% | 890/1821 = 48.8742% | 0 |
| Median 3x3 | **12.6880%** | **974/1821 = 53.4871%** | **0** |
| Median 5x5 | 11.5897% | 905/1821 = 49.6980% | 0 |
| Median3 + Otsu | 13.6116% | 924/1821 = 50.7414% | 0 |
| Median3 + Otsu + 2x2 ink dilation | 16.5301% | 840/1821 = 46.1285% | 0 |

**Selected median3:** strongest amount improvement while also reducing CER.
Median5 has lower character error but gives up most of the amount gain. The
recorded original **CPU pilot** baseline is 14.8482% CER and 891/1821 = 48.9292%
amount exact; the CUDA identity control above exposes the small provider drift.
No subset/illegibility exclusions; all 1821 printed targets retained throughout.

**Authored opt-in flag for the full-build OCR command:**
`--fax-preprocess median3`, or Python `run_stage(..., fax_preprocess='median3')`.
Default is **none**. Filter applies only when the capture sidecar type is
exactly `fax`, after existing 300dpi/contrast preparation, before RapidOCR.
It performs RGB-to-gray conversion and an OpenCV 3x3 median, no text edits.
Profile/version/kernel and actual per-capture application are recorded in
manifest, OCR, aligned output and page metadata. Cache identity includes the
profile, and previous pilot outputs are not rewritten by this experiment.
INT owns full_build.py and must forward the flag in that driver's OCR argv if
selected; the driver was not edited by OCR. Compatibility capture adapter also
accepts the flag.

`ocr_align.py` and every field-status/metric rule are **unchanged**. Syntax and
bounded pixel checks passed: none/non-fax paths return identical image pixels.
A real CPU `run_stage` check with the flag on a copied, hash-preserving 35-fax
input subset is running in scratch; no pilot OCR outputs are written. Final CPU
numbers and source hashes will follow before the 30-minute deadline. The change
does **not** claim the 5% CER gate is met.

User authorizes one process, GPU if free, on the 35 fax captures in the current
`v3.1-pilot`. Pilot OCR outputs are **read-only**. Scratch root:
`synthetic/v3.1-ocr-fax-shakedown`. Original OCR JSON hashes captured before work;
they will be checked after. RapidOCR models/options, metrics, gates and field
rules are fixed. CUDA was free at start; only one benchmark process is launched.

Pilot fax baseline: **35 captures, 60 pages; content CER 12668/85317 = 14.8482%;
amount exact 891/1821 = 48.9292%; wrong resolved 0**. Recompute a CUDA identity
control on those same 35 so CPU/GPU differences cannot be attributed to the
pixel transform. Then fixed candidates: median 3x3, median 5x5, median3+Otsu,
median3+Otsu+2x2 black-ink dilation. These are pixel-only operations after the
existing 300dpi preprocessing. Every variant retains every reference amount.
No production flag or default change unless a complete 35-capture comparison
shows a clear win. No simulated OCR edits or label/rule/threshold changes.

### INT HANDOFF / GPU SLOT RELEASED — 10:42 UTC

**RapidOCR CPU production adapter is ready. The 40-capture single-process CUDA
run finished before 10:43; shared OCR lock is free. No more OCR-owner heavy
jobs will compete with pilot OCR. Use the already configured explicit CPU CLI.**
Current source hashes: stage `82e22dc2d85d3f43cca5e007a00ee633ad7da4de822c8df05ab56b014ae19e4b`;
aligner `06b0292f829b21721def2541cefcf3c7b26cb3249d74b53e9f3e3511b590857e`;
edge adapter `b9bb6e33c2131874d59548f2e6e8e8e1412f0be5f4756d8bc0454d22814bd557`.
JPY integer fix and exact/null guards are included. The actual CUDA stage run
also exercised the new adapter, engine provenance, publication and manifest.

### RapidOCR CUDA benchmark — actual 40 captures / 45 pages

Same first 28 capture hashes plus the next 12 in fixed receipt order. RapidOCR
3.10.0, ONNX Runtime GPU 1.31.0, same PP-OCRv5 Latin mobile model SHA256s,
pixel preprocessing and strict alignment. **One OCR process and one GPU job**;
three INT CPU render workers were active under the parent-approved extra slot.
Therefore GPU execution was exclusive, but this was **not a machine-isolated
CPU/wall-time benchmark**. An isolated timing after pilot remains distinct.

| Capture type | Captures | Amount exact | Content CER |
| --- | ---: | ---: | ---: |
| scan | 12 | 219/316 = 69.30% | 7.80% |
| rotated | 11 | 195/297 = 65.66% | 10.13% |
| photo | 6 | 97/263 = 36.88% | 22.82% |
| fax | 11 | 151/359 = 42.06% | 16.05% |
| all | 40 | **662/1235 = 53.60%** | **13.42%** |

Inclusive CER **30.87%**. All 573 unmatched amounts remain null with
`ocr_error_or_unreviewed_image`; zero wrong-resolved. No illegibility exclusions.
All loaded detector/classifier/recognizer sessions were checked for actual
`CUDAExecutionProvider`; an unavailable/CPU-only session fails the stage rather
than being misreported as GPU execution.

**Timing:** pixel preparation + OCR **55.4145s**, **1.38536s/capture**,
**1.23143s/page** -> **69.27 minutes / 3000** at this mix. Full stage wall
**109.8882s** -> **137.36 minutes / 3000**, including native references,
alignment, hashes, publication and startup under concurrent rendering.
**Only the OCR portion meets 75 minutes; no end-to-end <=75-minute claim.**
This is a 40-capture extrapolation, not a full-build run or a representative
quality guarantee. Full-stage overhead/contention remains a separate throughput
issue for the parent; two-process CPU scaling is not measured or implemented
by this single-writer stage.

Artifacts: `synthetic/v3.1-ocr-rapid-gpu40/reports/ocr_metrics.json` and
`gpu_benchmark_context.json`; manifest plus 40 hashed OCR/aligned outputs.
The context artifact records per-type seconds/capture, actual provider checks,
the common first-28 subset, package wheels and isolated CUDA library hashes.

**Reproducible GPU CLI for a future freed slot** (do not start during pilot):

```sh
LD_LIBRARY_PATH=/home/humza/statement-trial/ocr-prefetch/cuda13/root/nvidia/cu13/lib:/home/humza/statement-trial/ocr-prefetch/cuda13/root/nvidia/cudnn/lib:/usr/local/cuda/targets/x86_64-linux/lib \
 /home/humza/statement-trial/.venv/bin/python \
 /mnt/f/projects/finance-models-lab/experiments/statement-trial/ocr_stage.py \
 --root /mnt/f/projects/finance-models-data/synthetic/v3-full \
 --output-root /mnt/f/projects/finance-models-data/synthetic/v3.1-ocr-rapid-gpu-isolated40 \
 --limit 40 --backend rapidocr --device cuda \
 --model-dir /home/humza/statement-trial/ocr-prefetch/rapidocr5
```

The first attempt failed on missing `libcublasLt.so.13`/CUDA 13 runtime; DirectML
is not exposed by the WSL ORT provider catalog. The updated driver supports CUDA
13.3. Retried with separately extracted, SHA256-verified **cuBLAS 13.0.2.14**,
**CUDA runtime 13.0.96**, **cuDNN 9.14.0.64**. No system libraries or Torch CUDA
12 files were overwritten. The library path was scoped to the GPU subprocess;
CPU pilot requires no LD_LIBRARY_PATH change. All package/model prefetch records
are local under `~/statement-trial/ocr-prefetch/`; no uploads/training/commits.
RapidOCR/ORT CPU/ORT GPU/pytesseract wheel files now have verified PyPI SHA256s
in `ocr-prefetch/packages/prefetch-manifest.json`, completing the earlier missing
wheel-file inventory.

### READY FOR INT: RapidOCR production default — 10:33 UTC

**10:38 UTC update:** explicit zero-decimal original_amount (JPY) handling fixed
in the owned aligner. Exact integer text can resolve without requiring a decimal
AMOUNT token. It additionally requires the entire numeric-token sequence of its
aligned reference/OCR evidence to match, preventing a correct account/extra
number from concealing an OCR-wrong amount. Decimal-field behavior and the
wrong-resolved assertion are unchanged. Lightweight fictional checks: exact
`JPY 100` read; `1000`, `-100`, or wrong `1000` plus unrelated `account 100`
all null. New `ocr_align.py` SHA256:
`06b0292f829b21721def2541cefcf3c7b26cb3249d74b53e9f3e3511b590857e`.
Stage hash remains `82e22dc2d85d3f43cca5e007a00ee633ad7da4de822c8df05ab56b014ae19e4b`.

GPU setup is separate: ONNX Runtime GPU **1.31.0** installed (CPU execution
remains selectable). Initial CUDA attempt correctly failed actual-provider
validation because CUDA 13 libraries were absent; no false GPU result accepted.
Driver reports CUDA 13.3 support. Hashed CUDA 13.0 runtime/cuBLAS and cuDNN 9.14
were prefetched/extracted in a separate directory, without overwriting Torch's
CUDA 12 libraries. A single-process 40-capture retry is running under the parent
one-slot authorization, with the library path scoped to that subprocess. Shared
lock will be released before **10:43 UTC** for INT. CPU pilot requires none of
these additional library-path settings.

**Parent decision applied. `run_stage` now defaults to RapidOCR PP-OCRv5 Latin
mobile, ONNX Runtime CPU, one process and one native inference thread. EasyOCR
is selectable fallback only. INT may start the pilot OCR subprocess now.**
No heavy work was run while authoring this switch. Syntax authoring checks and
installed-source API review only; the new adapter itself awaits INT's runtime
pilot. The earlier actual 28-capture RapidOCR benchmark used the same model,
settings, pixel preprocessing and field/status alignment.

Checkpoint SHA256:

- `ocr_stage.py`: `82e22dc2d85d3f43cca5e007a00ee633ad7da4de822c8df05ab56b014ae19e4b`
- `ocr_align.py`: `7e3f4e25312af621cb956cdafa3e422943a0ecf8edcb07d12395183c6a1d5e81` (**unchanged**)
- `capture_ocr_edges.py`: `b9bb6e33c2131874d59548f2e6e8e8e1412f0be5f4756d8bc0454d22814bd557`

**Existing INT command works without changes**, including its old explicit
`--model-dir /home/humza/.EasyOCR/model`: that one known compatibility value
maps to `/home/humza/statement-trial/ocr-prefetch/rapidocr5`. Other explicitly
supplied directories are honored and must contain the pinned RapidOCR files.
Preferred explicit CLI:

```sh
/home/humza/statement-trial/.venv/bin/python \
 /mnt/f/projects/finance-models-lab/experiments/statement-trial/ocr_stage.py \
 --root /mnt/f/projects/finance-models-data/synthetic/v3.1-pilot \
 --backend rapidocr --device cpu \
 --model-dir /home/humza/statement-trial/ocr-prefetch/rapidocr5
```

Existing `run_stage(root, output_root=..., limit=..., model_dir=..., gpu=True)`
callers remain compatible. For RapidOCR, production defaults to **CPU even if
legacy gpu=True is present**. Optional new `backend='rapidocr'|'easyocr'` and
`device='cpu'|'cuda'|'directml'` select an explicit backend/provider. Accelerated
providers must be available and actually initialize in each loaded model;
otherwise fail rather than silently claiming acceleration. EasyOCR fallback:
`--backend easyocr --model-dir /home/humza/.EasyOCR/model` (GPU unless --cpu).

Normal RapidOCR startup checks package **3.10.0**, ONNX Runtime **1.31.0** and
all three model SHA256 pins **before** creating the backend. Explicit local
Det/Rec/Cls model paths are supplied, so inference does not take RapidOCR's
automatic model-download path. The pinned recognizer contains its character
dictionary. Only `--prefetch` invokes explicit model setup. Models and hashes
are listed in the comparison section below.

**Provenance:** manifest top-level engine/current_engine_identity/preprocessing
and an `engines` identity registry; each capture entry includes engine/version/
model hashes/options/preprocessing. Both OCR JSON (`engine`) and aligned JSON
(`engine`, `engine_identity`, `preprocessing`, actual runtime providers) record
the selection. The same hash-addressed paths and line IDs remain. Backend/code
identity changes invalidate old EasyOCR cache receipts, so they are rerun.

**Strict status logic is unchanged, byte-for-byte in ocr_align.py.** No OCR
repair or relaxed matching. Incorrect/unmatched amounts stay null with
`ocr_error_or_unreviewed_image`; full truth and `scoring_rows` stay separate.
RapidOCR uses the benchmark's native detector/recognizer outputs, not EasyOCR's
extra numeric crop pass; preprocessing provenance explicitly records that pass
as false. All other pixel preprocessing is preserved.

**Throughput follow-up:** latest parent override authorizes one heavy engine
benchmark while INT has three render workers. Prepare a single-process,
40-capture ONNX GPU benchmark only under that one-slot allocation, no second
heavy process. Keep pilot's OCR start and shared lock coordinated. If GPU cannot
qualify, parent accepts a later two-process CPU full build (about 90 minutes);
no two-process stage or scaling pass is claimed by current code.

### Engine comparison authorized — 10:10 UTC, deadline 10:50 UTC

**DEFERRED FOR ACTIVE PILOT at INT/orchestrator instruction, 10:20 UTC.**
Process inventory showed only INT's full_build coordinator and its 3 render
workers; both OCR benchmark processes had already finished inference on all
28 captures before this stop was handled. No OCR benchmark/GPU job remains.
No new heavy work will start until INT releases a slot. The new requirement is
one heavy OCR process at a time when released. **Production source is unchanged:
INT's pilot still uses the frozen EasyOCR stage. No backend switch is wired or
claimed yet.** Authoring/status only while pilot owns the machine slots.

### Completed engine measurements (same 28 inputs, unchanged metrics)

All runs use the same saved 300dpi deskewed/percentile-normalized pixel images,
the same 28 input capture hashes, native reference and strict amount alignment.
No amount corrections, allowlists, threshold changes or illegibility exclusions.
Both new engines beat EasyOCR on amount exact, but **none has demonstrated the
required 3000 captures in <=75 minutes**. Timing below includes reading the
prepared PNG and OCR, not regenerating pixels/references or complete publication.
These one-thread-per-engine measurements were collected with two benchmark
processes concurrently, as initially authorized, and the pilot beginning; they
are contended timings, not isolated single-process throughput measurements.

| Engine / capture | Amount exact | Content CER | Seconds/capture |
| --- | ---: | ---: | ---: |
| RapidOCR PP-OCRv5 / scan | 84/130 = 64.62% | 11.33% | 3.020 |
| RapidOCR PP-OCRv5 / rotated | 181/271 = 66.79% | 10.28% | 3.703 |
| RapidOCR PP-OCRv5 / photo | 78/248 = 31.45% | 25.58% | 5.452 |
| RapidOCR PP-OCRv5 / fax | 45/97 = 46.39% | 17.67% | 2.955 |
| **RapidOCR PP-OCRv5 / all** | **388/746 = 52.01%** | **15.48%** | **3.571** |
| Tesseract 5 PSM 6 / scan | 86/130 = 66.15% | 30.60% | 2.521 |
| Tesseract 5 PSM 6 / rotated | 160/271 = 59.04% | 27.15% | 3.010 |
| Tesseract 5 PSM 6 / photo | 43/248 = 17.34% | 63.43% | 2.779 |
| Tesseract 5 PSM 6 / fax | 27/97 = 27.84% | 71.90% | 3.584 |
| **Tesseract 5 PSM 6 / all** | **316/746 = 42.36%** | **45.50%** | **2.981** |
| Tesseract 5 PSM 4 / scan | 87/130 = 66.92% | 34.15% | 2.703 |
| Tesseract 5 PSM 4 / rotated | 159/271 = 58.67% | 26.39% | 2.971 |
| Tesseract 5 PSM 4 / photo | 30/248 = 12.10% | 60.02% | 2.413 |
| Tesseract 5 PSM 4 / fax | 32/97 = 32.99% | 52.26% | 2.761 |
| **Tesseract 5 PSM 4 / all** | **308/746 = 41.29%** | **41.12%** | **2.762** |

EasyOCR same 28: **121/746 = 16.22%**, content CER **28.88%**, full pixel/OCR
3.803s/capture (see frozen report below; its timing scope includes preprocessing).
Inclusive CER for new engines: Rapid **33.40%**, Tess PSM6 **45.77%**, PSM4
**41.87%**. Zero wrong-resolved amounts asserted for all new-engine captures.

Observed per-process projections for 3000: Rapid **178.54 min**, Tess PSM6
**149.03 min**, PSM4 **138.12 min**, before missing pipeline overhead. Ideal
two-worker division is not a measured scaling result, is currently prohibited,
and would put PSM6 at 74.52 min before overhead (no feasible-time claim).

**Decision so far:** RapidOCR PP-OCRv5 Latin mobile is the accuracy leader and
preferred next candidate, **not yet an accepted production engine**. Its CPU
timing does not qualify. After INT releases a slot, the bounded next step is
one-process RapidOCR GPU/ONNX or a faster CPU configuration benchmark, then
integrate only a qualifying candidate behind `run_stage`; no engine/source
switch while pilot is active. Tesseract PSM6 beats PSM4 on amount exact but
also misses the measured throughput requirement. Report the constraint honestly
if no further run fits the remaining 40-minute timebox.

**Artifacts:** `synthetic/v3.1-ocr-engine-compare/inputs.json` pins the identical
28 captures and 30 hashed prepared PNGs. Each engine directory (`rapidocr5`,
`tesseract5-psm6`, `tesseract5-psm4`) contains 28 actual OCR/alignment JSONs
and `report.json`. Rapid completed all inference, then its summary writer
failed because an enum had been inserted into in-memory prefetch metadata.
The aggregate report was recovered from the 28 saved JSONs without OCR rerun;
it explicitly records `report_recovered_from_saved_capture_outputs=true`.

**Prefetch/setup:** Tesseract **5.5.1** is actually executed from
`/home/humza/statement-trial/ocr-prefetch/tesseract5/root/usr/bin/tesseract`,
using its prefetched `libtesseract5`, eng+fra traineddata, --dpi 300, --psm 6/4,
OMP_THREAD_LIMIT=1 and OMP_NUM_THREADS=1. System Tesseract 4 is untouched.
Its `prefetch-manifest.json` records SHA256-verified downloaded .deb packages,
repository package index and eng/fra model hashes. RapidOCR **3.10.0** / ONNX
Runtime **1.31.0** uses **PP-OCRv5 mobile detector + Latin mobile recognizer**,
CPU provider, intra/inter op threads 1, max_side_len 3500, detection max-side
1600. Model prefetch was triggered explicitly using fictional setup text and
completed before timed runs. No remote inference or uploads.

Rapid model pins at `~/statement-trial/ocr-prefetch/rapidocr5`:

- `ch_PP-OCRv5_det_mobile.onnx`: `4d97c44a20d30a81aad087d6a396b08f786c4635742afc391f6621f5c6ae78ae`
- `latin_PP-OCRv5_rec_mobile.onnx`: `b20bd37c168a570f583afbc8cd7925603890efbcdc000a59e22c269d160b5f5a`
- `ch_ppocr_mobile_v2.0_cls_mobile.onnx`: `e47acedf663230f8863ff1ab0e64dd2d82b838fceb5957146dab185a89d6215c`

Model hashes and dependency versions are recorded. Explicit wheel-file hash
inventory, offline-failure guards and production adapter remain to author; do
not claim those integration/prefetch safeguards complete yet. Repo source
changes in this comparison: **none**; only this progress note and external
fictional benchmark/setup artifacts. No commits, uploads or training.

Official setup references consulted: [Tesseract installation](https://tesseract-ocr.github.io/tessdoc/Installation.html)
and [RapidOCR parameters](https://rapidai.github.io/RapidOCRDocs/main/install_usage/rapidocr/parameters/).

Orchestrator supersedes the EasyOCR freeze for a strict 40-minute comparison of
RapidOCR PP-OCRv4/v5 ONNX and Tesseract **5**, PSM 6 and 4, eng+fra, 300dpi on
the **identical 28 capture hashes**. Metrics/reference/alignment stay fixed.
At most 2 CPU workers; no competing GPU job. INT should not launch the old
engine during this short comparison; same `run_stage` paths/callable are retained.
System Tesseract is 4.1.1; prefetched Tesseract **5.5.1** Jammy packages from
the Tesseract-documented PPA are hash-verified and extracted under the user's
`~/statement-trial/ocr-prefetch/tesseract5` (no sudo/system replacement).
RapidOCR 3.10.0, ONNX Runtime 1.31.0, pytesseract 0.3.13 installed in the renderer
environment. Packages/models/engine hashes are being recorded before benchmark.

### FROZEN / READY FOR INT — 2026-10-26 10:06 UTC

**Source freeze is effective now, ahead of 10:10. No OCR/GPU process remains
from this owner; GPU lock confirmed free after the final run. INT may run the
published CLI for pilot OCR. No further code edits or GPU experiments during
the pilot without coordination. Historical paused/provisional entries below
are superseded by this section.**

Frozen source SHA256:

- `ocr_stage.py`: `d8161b31c3097a23a7f36e02af4cf2679385235fccd26b22008af9169819f36c`
- `ocr_align.py`: `7e3f4e25312af621cb956cdafa3e422943a0ecf8edcb07d12395183c6a1d5e81`
- `capture_ocr_edges.py`: `0fffeff985e87f22ab76acf6c1155dfcfde1a5e25b012987505ed2dd77d9feeb`

**Frozen settings:** EasyOCR 1.7.2, en+fr Latin generation 2, GPU, pinned CRAFT
and latin_g2 weights listed below. Greedy, batch 16, workers 0, paragraph false,
canvas 3500, mag_ratio 1, text_threshold .6, low_text .3, link_threshold .4,
min_size 5, width_ths .5, contrast_ths .1, **allowlist=None**. Invert declared
capture page turn, pixel-only projection deskew, bounded Lanczos upscale to
300dpi, percentile .5/99.5 contrast normalization. Y-overlap grouping requires
at least half the shorter box, using median row position. Numeric-shaped OCR
regions get two actual unallowlisted crop-recognition passes; select by engine
confidence, retain original and alternate observations/boxes. No English-model
probe is used in production. No reference/ledger is available to recognition.

**Measured 28 captures / 30 pages**, original 8 plus 20 additional captures,
fixed sorted receipt order from read-only fictional v3-full, all four types:

| Capture type | Captures | Printed amount exact | Content CER | Inclusive CER |
| --- | ---: | ---: | ---: | ---: |
| scan | 8 | 36/130 = 27.69% | 21.79% | 41.44% |
| rotated | 9 | 76/271 = 28.04% | 18.65% | 35.21% |
| photo | 4 | 3/248 = 1.21% | 54.13% | 60.17% |
| fax | 7 | 6/97 = 6.19% | 26.40% | 45.33% |
| all | 28 | **121/746 = 16.22%** | **28.88%** | **43.99%** |

**Quality targets are not met.** 625 unresolved printed amounts remain null
with `ocr_error_or_unreviewed_image`; zero wrong-resolved amounts. No human
image-illegibility reviews were supplied, so confirmed image-illegible count
is zero and no failures were excluded. These denominators audit printed
decimal tokens; they are not a claim of end-to-end row/account/currency accuracy.
INT's explicit printed-field requests and separate `scoring_rows` remain the
task/scoring path. Full truth was never consulted by OCR or alignment.

Frozen first 8: **59/152 = 38.82%** exact vs initial baseline **12/152 = 7.89%**.
Control on all 28, restoring the retained original recognizer observations and
using identical grouping/alignment, gave **70/746 = 9.38%**; the crop pass raised
this to **121/746**. All variants are preserved in `synthetic/v3.1-ocr-ablation`.
The larger 4096 canvas/finer detection and CLAHE experiments were worse than
the selected settings; they were not retained. The 28 sample remains a small
development sample and is not a representative full-build quality estimate.

**Updated timing:** 106.477 seconds OCR / 28 captures, **3.803 s/capture**,
**3.549 s/page**; full stage **133.341 s**. Naive page-mix extrapolation:
**150 = 9.51 min OCR** (about 11.91 min end-to-end at sample wall rate);
**3000 = 190.14 min = 3.17 hours OCR** (about 3.97 hours end-to-end). This
supersedes the early 47-minute full-build estimate. 150 remains feasible in a
30-minute pilot machine budget, but the full-build schedule is now tighter.

Actual artifacts: `synthetic/v3.1-ocr-frozen28/ocr/manifest.json` and hashed
OCR/reference/alignment outputs; `reports/ocr_metrics.first-run.json` preserves
the measured fresh run; `reports/no-crop-control.json` records the fixed-observation
control. The normal `reports/ocr_metrics.json` now records the resume check:
**28 verified cache hits, 0 new OCR**, 16.402s wall. Output hashes, engine/code,
reference and capture-sidecar identities are required for reuse.

**Checks completed:** actual GPU OCR on 28 captures; cache-only resume; independent
audit of resolved values and evidence-ID membership in those artifacts; syntax
parsing of all three files; small fictional wrong-value/null/repeated-print
recovery/image-review cases; 500 small exact Levenshtein comparisons against a
separate dynamic implementation. Watchdog subprocess exited **124** at its
deadline. These are bounded functional checks, not a full validation effort.
No tests added, no training, uploads, commits or private access.

**Watchdog and limits:** default **180 seconds per capture**, configurable CLI
`--timeout-seconds` (0 < value <= 3600). Timer ends the entire OCR subprocess
with exit 124, including native/GPU work; OS releases its GPU lock. Attempts
are recorded at `ocr/attempts/<hash>.json`; only atomically committed manifests
are reused. Bytes 80MiB/capture, 32 pages, original raster 3M pixels/page and
48M total; normalized OCR image 12M/page and 192M total; 20k detections/page,
4k lines/page, 20k captures. Resume after a timeout reruns the unfinished capture;
INT should inspect the attempt and choose whether to retry/quarantine it.

**Interface refinement:** aligner returns printed lexemes only. Optional
`target.value`, if supplied, must equal `printed_text`; semantic sign/date/
currency interpretation belongs downstream with printed context. INT confirmed
it supplies printed-text requests without canonical values. Shared native
grouping is one implementation: `chunking.native_pages()` delegates directly
to `ocr_stage.printed_reference()`.

**Remaining ownership:** INT runs the pilot and decides on low-quality capture
inclusion; no quality pass or pilot pass is claimed by OCR. Start the same CLI
below with `--root .../v3.1-pilot --model-dir /home/humza/.EasyOCR/model`, omitting
`--limit` to OCR every pilot capture. Missing/mismatched model SHA256 fails before
ordinary loading; downloads remain disabled. No further OCR-owner action is
required for the pilot unless INT reports a concrete integration issue.

### Resume progress, 09:58 UTC (not final settings)

**INT coordination (10:02 UTC): source freeze targeted 10:10 UTC; GPU released
before the 10:15-10:30 pilot OCR window. Do not start OCR before the freeze note.
Current defaults are provisional and will be changed once to the selected
Latin-model settings before freeze. After freeze no source edits during pilot;
any necessary fix will be announced with the affected cache identities.**

Same original 8 captures, strict printed character amount exact unchanged:

- 300dpi + percentile contrast: **13/152 = 8.55%**, content CER **24.39%**.
- Larger canvas 3500 / text_threshold .6 / low_text .3: **15/152 = 9.87%**,
  content CER **22.48%**.
- Unallowlisted cropped-region recognition, selecting by OCR confidence only,
  with y-overlap grouping: **57/152 = 37.50%**, content CER **22.74%**.
  Per type: scan **1/30**, rotated **54/97**, photo **2/17**, fax **0/8**.
- Separate English recognizer probes (downloaded/prefetched english_g2 hash
  `e2272681d9d67a04e2dff396b6e95077bc19001f8f6d3593c307b9852e1c29e8`):
  English numeric crops with Latin body **60/152**; full English OCR **74/152**.
  These are experiments, not selected production models; French accents degrade.
- Bounded dynamic-programming line alignment improves the same saved Latin
  crop observations to **59/152**, without changing OCR or CER. Matching ignores
  separator runs/case only for locating lines; field resolution remains strict.
- Hard watchdog behavior checked in a lightweight subprocess: terminates at the
  deadline with exit **124**. Stage writes running/completed/failed/timeout
  attempts; committed capture receipts remain resumable. GPU lock is OS-released
  on process exit. Integration of this path is authored, final runtime check due.

Quality is still poor, especially `$` read as `5`, tiny scan fonts and cell rules
confused with brackets in numeric crops. No characters are substituted from
reference; incorrect amounts stay null. Continuing permitted settings/crops,
then extending to 28 captures and freezing within the 60-minute deadline.

**RESUMED 2026-10-26 09:48 UTC** under the user's desktop authorization.
Current deadline about 10:48 UTC. Resume work is comparing contrast and larger
detection canvases on the identical original 8 captures, then extending to 28.
Each new variant is preserved under `synthetic/v3.1-ocr-ablation/<variant>/`.
All OCR still uses no allowlist. Hard timeout implementation and model-hash
verification have been added; integration/behavior checks are pending.

**PAUSED at orchestrator request, 2026-10-26 about 09:44 UTC. Do not resume
OCR/GPU work until the user finishes machine updates and explicitly resumes.**
All launched OCR jobs completed before the pause. A nonblocking lock probe
confirmed the OCR GPU lock is free; the probe released its temporary lock.

**Done:** read V31_PLAN, V31_SPRINT, V31_CONTRACTS and V31_NOTES_INT; published
exact callable/JSON/CLI interface below; installed EasyOCR 1.7.2 and CUDA
Torch 2.7.1+cu128 / torchvision 0.22.1+cu128 in the existing renderer environment;
prefetched and hashed CRAFT + latin_g2 models. Authored bounded single-GPU,
hash-verified/resumable OCR, exact native printed reference with INT's flags,
fuzzy line alignment, conservative read/recoverable/null fields, CER and amount
metrics, separate reviewed image illegibility, and a wrong-resolved assertion.
Retired simulated character edits in the owned capture adapter. Ran actual GPU
OCR repeatedly on the same 8 fictional v3-full captures (9 pages, all 4 types).
Checked Levenshtein against 500 independently computed small cases and exercised
fictional wrong-amount/null/repeated-evidence recovery/image-review guards.
No new test files, commits, uploads, training or private content access.

**In progress / limitations:** OCR quality is failing the gate. Final settings
are not selected. Per-capture hard wall-time watchdog is not yet implemented;
bytes/pages/pixels/detections/native threads are bounded. Source review and
resume/tamper checks remain. INT still needs to route its owned pilot_tasks
capture path through actual OCR and construct field requests from printed text.
No full pilot run or pilot pass is claimed.

**Best permitted measured amount settings so far:** initial baseline, 150dpi
PDF rasterization, EasyOCR 1.7.2 en+fr latin_g2, greedy, batch_size=16,
workers=0, paragraph=False, canvas_size=2560, mag_ratio=1, min_size=5,
text_threshold=.7, low_text=.4, link_threshold=.4, no allowlist, no deskew,
top-based grouping. **12/152 = 7.89% amount exact**, inclusive CER **44.75%**,
7.528s OCR / 8 captures, 0.941s/capture; 23.244s end-to-end. The content-CER
definition was frozen later, so this baseline has no measured content CER yet.
Projection: 150 similar captures 2.35 min OCR; 3000 47.05 min OCR. This small
sample is not representative of full-build page mix.

**Other measured changes:** deskew + vertical-center grouping + original-pixel
resolution: 7/152 = 4.61% amount exact, inclusive CER 42.55%, 7.433s OCR.
A numeric allowlist experiment got 26/152 = 17.11%, but was **retired per
orchestrator direction**; no allowlist remains in current code. Pixel-only
gray/sharpen/Otsu/adaptive probes on 2 samples did not establish an amount gain;
none was adopted. The last current-code run uses deskew, 300dpi bounded Lanczos
upscale, no contrast normalization, no allowlist, width_ths=.5,
contrast_ths=.1, mag_ratio=1, vertical-center grouping. **9/152 = 5.92% amount
exact; headline content CER 25.73%; secondary inclusive CER 43.34%.**
Per-type current amount exact/content CER: scan **1/30, 36.24%**; photo
**0/17, 14.08%**; rotated **8/97, 18.52%**; fax **0/8, 38.30%**.
Zero wrong-resolved amounts; all 143 unresolved printed amounts retained.
No images have been human-certified illegible, so none was excluded.
Current timing: 15.348s OCR, 1.918s/capture, 29.566s end-to-end. Projection:
150 = 4.80 min OCR; 3000 = 95.92 min OCR. 150 remains feasible for the pilot.

**Files touched:** only `ocr_stage.py`, `ocr_align.py`,
`capture_ocr_edges.py`, `V31_NOTES_OCR.md` in this checkout. Environment install
and model prefetch outside checkout as above. Runtime outputs only under
`F:/projects/finance-models-data/synthetic/v3.1-ocr-benchmark/`; v3-full untouched.
Latest actual report is `reports/ocr_metrics.json` under that benchmark root.
Earlier report summaries are recorded here; repeated runs replaced those
benchmark artifacts, so do not pretend the earlier raw outputs remain preserved.

**Exact next step after explicit resume:** preserve the current report, run
the permitted pixel contrast-normalization ablation on the same 8 captures in
a separate benchmark output root, compare amount exact by type, retain only
improvements. Then test y-overlap grouping/settings, select best configuration,
add hard timeout and resume checks, and hand ready CLI to INT. WSL command:

```sh
/home/humza/statement-trial/.venv/bin/python - <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, '/mnt/f/projects/finance-models-lab/experiments/statement-trial')
import ocr_stage as stage
stage.PREPROCESSING['contrast'] = 'percentile'
report = stage.run_stage(
    Path('/mnt/f/projects/finance-models-data/synthetic/v3-full'),
    output_root=Path('/mnt/f/projects/finance-models-data/synthetic/v3.1-ocr-benchmark-contrast'),
    limit=8, model_dir=Path('/home/humza/.EasyOCR/model'), gpu=True)
print(json.dumps(report))
PY
```

The CLI/interface below is available, but current quality remains poor. Do not
block the pilot waiting for an unclaimed quality pass; unresolved targets stay
null with reasons for the orchestrator's decision.

## Interface frozen for INT (2026-10-26)

### Ready CLI for INT

```sh
/home/humza/statement-trial/.venv/bin/python \
  /mnt/f/projects/finance-models-lab/experiments/statement-trial/ocr_stage.py \
  --root /mnt/f/projects/finance-models-data/synthetic/v3.1-pilot \
  --model-dir /home/humza/.EasyOCR/model
```

Use this **subprocess**, not an in-process import under tickmark-train's env.
No installs needed in the training/integration environment. Model files are
prefetched; normal invocation has downloads disabled. `--limit 150` is optional;
omit it to process every pilot capture. Same command for `v3.1-full`.
GPU lock fails fast if another OCR job holds it. OCR root and output root default
to the same pilot root. To benchmark read-only v3-full, additionally pass
`--output-root /mnt/f/projects/finance-models-data/synthetic/v3.1-ocr-benchmark`.

Model SHA256 pins:

- `craft_mlt_25k.pth`: `4a5efbfb48b4081100544e75e1e2b57f8de3d84f213004b14b85fd4b3748db17`
- `latin_g2.pth`: `aaa95be1c4a9cb3496879bed7c520886ce1164f89e026f0c54488394e74e8c55`

Normal startup verifies EasyOCR **1.7.2** and records Torch **2.7.1+cu128** /
torchvision **0.22.1+cu128**. No repo dependency-file changes. Python **3.12.14**.

Only fictional synthetic roots are accepted. `v3-full` is read-only: benchmark
outputs must go to a separate `v3.1-ocr-benchmark` root. No private paths, uploads,
commits or training. One OCR process holds a machine-local GPU lock.

```python
from ocr_stage import run_stage, ocr_capture, printed_reference
from ocr_align import align_capture, summarize_metrics

# receipt artifacts from pilot_render; engine loaded lazily, once per stage
run_stage(root: Path, *, output_root: Path | None = None,
          limit: int | None = None, model_dir: Path | None = None,
          gpu: bool = True) -> dict
# OCR and alignment go under output_root, default root.
ocr_capture(capture_path: Path, *, reader: object,
            capture_sha256: str | None = None) -> dict
printed_reference(pdf_path: Path) -> dict
align_capture(ocr: dict, reference: dict, *,
              targets: list[dict] | None = None,
              image_reviews: list[dict] | None = None) -> dict
summarize_metrics(aligned: list[dict]) -> dict
```

`run_stage` discovers capture artifacts in `docs/*/*/*.json`, verifies capture and
clean-render hashes from sidecars, and writes:

- `ocr/<capture_sha256>.json`: schema `tickmark-ocr-1`, input_sha256, engine
  version/options/model SHA256s, pages, wall_seconds. `pages` is
  `[{page:1,width:...,height:...,lines:[{id:'p1l1',text:'...',bbox:[x0,y0,x1,y1],confidence:...}]}]`.
  Boxes use top-left image pixel coordinates after the recorded orientation
  normalization. Each line retains detected token boxes and raw OCR text.
- `ocr/reference/<clean_sha256>.json`: schema `tickmark-printed-reference-1`,
  input_sha256, pdfplumber version/options, pages in the same line shape, with
  boxes in PDF points. Contains every printed line including headers/footers.
- `ocr/aligned/<capture_sha256>.json`: schema `tickmark-ocr-aligned-1`,
  input_sha256, reference_sha256, pages (actual OCR only), line_alignment,
  fields, metrics. `line_alignment` maps reference line IDs to OCR line IDs,
  similarity and status. `fields` entries contain `target_id`, `field`,
  `status` (`read`, `recoverable`, `illegible`), `value` (string or null),
  `reason`, `evidence_refs` (actual OCR line IDs), `reference_refs` and
  `observed_text`. Hidden truth is never accepted by the aligner.
- `ocr/manifest.json`: input hash -> output paths/hashes and engine identity;
  resumed outputs require matching code/options/models and verified output hashes.
- `reports/ocr_metrics.json`: actual measured throughput, per-type CER and
  printed-amount exact match, unresolved OCR errors, separately reviewed image
  illegibility, and a hard zero-wrong-resolved assertion.

`targets` is optional: `{target_id,field,reference_refs:[...],printed_text,
value?:str,recovery_refs?:[...]}`. INT must construct these solely from printed
reference evidence; never pass ledger-derived hidden values. Without targets,
all printed monetary tokens are audited automatically. `value`, when supplied,
is a printed-evidence interpretation, not a recovery source. Recovery requires
an exact OCR match at explicitly supplied alternate printed reference locations.
No fuzzy amount correction or arithmetic recovery is allowed.

OCR confidence/alignment disagreement does not prove image illegibility.
`image_reviews` optionally records `{reference_ref,field?,reason,reviewer}` for
visually reviewed unreadability. Unreviewed failures stay null with reason
`ocr_error_or_unreviewed_image`; reports keep this separate from confirmed image
illegibility. Full source truth stays in the existing truth layer, outside these
artifacts. Serialization is delegated to INT's `chunking.py`: `[p1l1] text`,
page joiner `\n\f\n`.

## Progress

### Metric definition amendment, preregistered 09:40 UTC

Per orchestrator direction, before additional benchmark results: headline CER
is **content CER**. Apply the same fixed regex to both printed reference and
actual OCR, removing a run of at least three characters drawn from
`. … · • _ = - ─ ━ — – | +`, permitting horizontal spaces between them:
`(?:[.\u2026\u00b7\u2022_=\-\u2500\u2501\u2014\u2013|+][ \t]*){3,}`.
Then NFC and collapse whitespace, preserving case/digits/decimal punctuation.
Short punctuation, decimal separators and masked account asterisks remain.
Inclusive CER (same NFC/whitespace policy, without the regex) stays secondary.
This records the orchestrator's metric definition; the 5% threshold is unchanged.
Earlier measurements above are inclusive CER under the original definition.

Permitted ablations on the same eight captures: deskew, approximately 300dpi
upscale, pixel contrast normalization, EasyOCR mag_ratio/width_ths/contrast_ths,
and y-overlap line grouping. Numeric allowlist second-pass experiment is
retired per orchestrator direction; final OCR uses **allowlist=None**.

### Early measured throughput (09:35 UTC)

Actual RTX 3080 Ti run on 8 read-only v3-full captures (9 pages; scan/photo/fax/
rotated): **7.528 seconds GPU OCR**, **0.941 s/capture**, **0.836 s/page**.
End-to-end stage 23.244 s including imports, model startup, native-reference
extraction, alignment and publication. Naive extrapolation: **150 captures =
2.35 min OCR**, **3000 = 47.05 min OCR**; end-to-end is slower and page mix
matters. **150 captures is feasible within the 30-minute pilot allocation** at
this observed size mix. These are tiny-sample timing estimates, not a full-build
measurement. Do not claim quality success: initial inclusive CER **44.75%** and
printed amount exact **7.89%**. Investigating line order/recognition now; no
threshold or exclusion changes. Zero wrong-resolved amounts; 140 unresolved
amounts retained, image illegibility remains unreviewed, not assumed.

Benchmark outputs: `synthetic/v3.1-ocr-benchmark/`; source backup untouched.
Both contracts and INT notes read; implementation follows their interface.

Quality diagnosis: OCR drops printed dot leaders and separator rules (included
in the frozen printed-reference CER), and skew shifts right-hand amounts across
visual rows. The initial failure is real. Adding pixel-only deskew and improving
OCR line grouping; no truth-driven edits or metric exclusions. Even excellent
field OCR may fail 5% CER where long printed dot leaders are not recognized.

- `ocr_stage.py` is authored. `printed_reference()` is the shared native path:
  pdfplumber **0.11.10**, exact INT flags `x_tolerance=3,y_tolerance=3,
  use_text_flow=False,keep_blank_chars=False,split_at_punctuation=False,
  expand_ligatures=True`; lines anchor on first word top within 3pt and sort x.
- EasyOCR **1.7.2**, Torch **2.7.1** and torchvision **0.22.1** CUDA 12.8
  dependencies are installing in the existing WSL renderer environment. Repo
  dependency files are untouched (ownership); runtime records exact versions.
- 150-capture feasibility is pending measured throughput, not assumed. Stage
  processes one page at a time with a 16-crop recognition batch on the GPU.

- Read both binding sprint documents and existing capture/render/task code.
- Existing WSL environment: Python 3.12.14, pdfplumber 0.11.10,
  pypdfium2 5.14.0; RTX 3080 Ti visible. EasyOCR and Torch are absent there.
- Dependency/model setup and measured v3-full capture benchmark pending.
- Existing `pilot_tasks.py` uses `clean_proxy` and single-character synthetic
  noise. INT owns that file and must route capture inputs through the above
  OCR/alignment outputs; OCR will replace the legacy edge adapter.
