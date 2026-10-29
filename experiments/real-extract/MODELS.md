# Local model installation and fictional smoke record

Run on the user's Windows desktop in WSL Ubuntu 22.04.2 (`Humza-Desktop`),
2026-10-24. Model downloads, installation, inference, and smoke inputs were
authorized for this machine. Only the v2 fictional fixture `s000001` and
made-up merchant strings were used. The protected real-statement locations were
not accessed. Nothing was committed.

## Selected stack

| Role | Installed choice | Notes |
|---|---|---|
| Visual transaction extraction and merchant categorization | Qwen3.5-9B Q4_K_M GGUF with the Qwen3.5-9B F16 mmproj on llama.cpp CUDA | Same model serves both roles. Projector is required for images. llama.cpp server uses JSON Schema output, reasoning disabled, 4096 context, and binds to `127.0.0.1:18080`. |
| OCR fallback | Tesseract 4.1.1, `eng+fra` | CPU OCR; no model interpretation of extracted text. English/French traineddata packages use Apache-2.0. |

The chosen GGUF repository README says the files follow the original Qwen3.5-9B
Apache-2.0 license. The quantized artifacts are publisher-provided GGUF files
from repository revision `5032137e231885dbd88e43b118c87b804b461a61`.

## Installed artifacts

| Artifact | Local path | Bytes | SHA-256 | Source URL and revision | License |
|---|---|---:|---|---|---|
| Qwen3.5-9B Q4_K_M GGUF | `/mnt/d/models/qwen35-9b/Qwen3.5-9B-Q4_K_M.gguf` | 5,780,091,008 | `ef6f244d63abcba4f8d30b7cbd9369e9e798fc33cf21109889373f59af329c93` | [GGUF file](https://huggingface.co/SoAIHQ/Qwen3.5-9B-GGUF/resolve/5032137e231885dbd88e43b118c87b804b461a61/Qwen3.5-9B-Q4_K_M.gguf), repo revision above | Apache-2.0 per [publisher README](https://huggingface.co/SoAIHQ/Qwen3.5-9B-GGUF/blob/5032137e231885dbd88e43b118c87b804b461a61/README.md) |
| Qwen3.5-9B F16 vision projector (`mmproj`) | `/mnt/d/models/qwen35-9b/mmproj-Qwen3.5-9B-f16.gguf` | 918,165,952 | `97f420245a85ce129bb764e86a5e21e27d782fe6d6056c6839b9c5fdb8f38289` | [mmproj file](https://huggingface.co/SoAIHQ/Qwen3.5-9B-GGUF/resolve/5032137e231885dbd88e43b118c87b804b461a61/mmproj-Qwen3.5-9B-f16.gguf), same repo revision | Apache-2.0 per publisher README |
| Tesseract English traineddata | `/usr/share/tesseract-ocr/4.00/tessdata/eng.traineddata` | 4,113,088 | `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2` | Ubuntu Jammy package `tesseract-ocr-eng` `1:4.00~git30-7274cfa-1.1`; upstream [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) | Apache-2.0 per `/usr/share/doc/tesseract-ocr-eng/copyright` |
| Tesseract French traineddata | `/usr/share/tesseract-ocr/4.00/tessdata/fra.traineddata` | 1,130,365 | `ced037562e8c80c13122dece28dd477d399af80911a28791a66a63ac1e3445ca` | Ubuntu Jammy package `tesseract-ocr-fra` `1:4.00~git30-7274cfa-1.1`; upstream [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) | Apache-2.0 per package copyright |
| Tesseract orientation/script traineddata (`osd`, installed dependency; not used for the OCR call) | `/usr/share/tesseract-ocr/4.00/tessdata/osd.traineddata` | 10,562,727 | `9cf5d576fcc47564f11265841e5ca839001e7e6f38ff7f7aacf46d15a96b00ff` | Ubuntu Jammy package `tesseract-ocr-osd` `1:4.00~git30-7274cfa-1.1`; upstream [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) | Apache-2.0 per package copyright |

The Qwen hashes were checked against the publisher's `SHA256SUMS` at the pinned
revision and matched. The downloaded repo inventory also contained an unused
Q8 model and an imatrix; neither was installed. `/mnt/d/models/README.md` and
`SHA256SUMS` retain the publisher's metadata locally.

## Runtime and wrapper

- NVIDIA WSL CUDA toolkit: `cuda-toolkit-12-8` version `12.8.2-1`. Installed
  from NVIDIA's official WSL Ubuntu repository; `nvcc` is
  `/usr/local/cuda/bin/nvcc`.
- llama.cpp was cloned from `https://github.com/ggml-org/llama.cpp` at
  `d327bf1f0780f87b8c01b367b61853b0c291d7c4`, then built in
  `/mnt/d/models/llama.cpp` with GNU 11.4 and CUDA 12.8:

  ```bash
  CUDACXX=/usr/local/cuda/bin/nvcc cmake -B build \
    -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=86 \
    -DCMAKE_BUILD_TYPE=Release
  cmake --build build --config Release -j 8 --target llama-server
  ```

- Server launch used the local model and projector, `--ctx-size 4096`,
  `--n-gpu-layers 99`, `--threads 8`, `--parallel 1`,
  `--reasoning off`, and `--host 127.0.0.1 --port 18080`. Model loading and
  multimodal initialization took about 32.3 seconds from server start until
  the listening log line.
- The build reports llama.cpp `0.7.0-dev`, commit `d327bf1`. The CUDA backend
  compiled and loaded the model and projector. It warned that image grounding
  tasks need at least 1024 image tokens; the tested transaction extraction did
  not request grounding.
- Added [`localmodel.py`](localmodel.py), exposing `start_server`,
  `stop_server`, `vlm_rows(png_path, schema) -> dict`, and
  `classify(texts, labels) -> list`. It fixes the endpoint to loopback only,
  applies server readiness, request, startup, and shutdown timeouts, limits PNG
  size and classification batch size, and uses caller-provided schema or label
  enums. Its start/classify/stop path was exercised successfully.
- Tesseract install command:
  `sudo apt-get install tesseract-ocr tesseract-ocr-eng tesseract-ocr-fra`.
  Installed engine package is `4.1.1-2.1build1`; language data package versions
  are listed above. `tesseract --list-langs` showed `eng`, `fra`, and `osd`.

## Fictional smoke results

Fixture: `F:\projects\finance-models-data\synthetic\v2\train\s000001.pdf`
and matching `.json`, split `train`, one page, English, three transaction rows.
The page was rendered with `pypdfium2` from
`~/statement-trial/.venv` at 2x (1224 x 1584 PNG) to
`/mnt/d/models/qwen35-9b/smoke/s000001.png`. Truth comparison used
`printed.rows`, not unprinted fields. Inputs and outputs stayed outside this
repository except for the summary below.

| Check | Result |
|---|---|
| VLM transaction extraction | JSON Schema-constrained output; 3/3 rows exactly matched date, printed amount including CR/DR, and description (100%). No missing or extra rows. Prompt 1,962 tokens; output 150 tokens. Generation 106.2 tokens/s; request wall time 3.33 s; sampled peak 9,090 MiB. |
| Merchant categorization | 20 made-up merchant strings, 12 supplied categories, JSON Schema-constrained output; 20/20 labels valid and matched the preassigned obvious category (100%). Prompt 204 tokens; output 90 tokens. Generation 99.2 tokens/s; request wall time 1.22 s; sampled peak 9,111 MiB. This is a small plausibility smoke, not a general accuracy estimate. |
| Tesseract OCR | `eng+fra` on the same PNG. Compared the three printed date + description + amount/direction strings against truth: 101 reference characters, edit distance 0, CER 0.00%. Command wall time 0.56 s including process/model startup. Tokens/s and VRAM are not applicable to this CPU OCR run. |
| Load time | llama.cpp model plus mmproj: 30.3 s from the last cold server start to the listening log line (another start was 32.3 s). Tesseract command including OCR: 0.56 s. Categorization reused the already-loaded llama.cpp server. |

GPU peaks were sampled separately at 100 ms intervals around each request using
`nvidia-smi --query-gpu=memory.used`. These are total GPU memory reported by the
driver, not process-isolated measurements.

The 20 made-up input strings were: Maple Leaf Supermarket, Bistro du Canal,
Metro Transit Fare, Northstar Gas Station, Hydro Quebec Bill, Pine Street
Property Rent, City Pharmacy #18, Harbour Department Store, Cineplex Tickets,
Air Canada Flight, Monthly Account Service Fee, Payroll Deposit ACME, Fresh
Fields Produce, Cafe Lune Montreal, Uber Trip Downtown, Shell Fuel Stop, Bell
Internet Service, Rent Payment April, Shoppers Drug Mart, and Spotify Premium.
Categories were Groceries, Restaurants & Cafes, Transportation, Fuel,
Utilities, Housing, Health & Pharmacy, Shopping, Entertainment, Travel,
Financial Fees, and Income & Transfers.

### Network-isolated inference

After all downloads completed, ran a second local llama-server and a constrained
categorization request inside a Linux network namespace using root's
`unshare -n`. The namespace's loopback was brought up; llama-server bound to
`127.0.0.1:18080`; no external interface was present in the namespace. The
request returned `{"category":"Utilities"}` for “Hydro Quebec Bill” (12
completion tokens). This was an OS network-namespace isolation check; no
`HF_HUB_OFFLINE` setting was relied on. No downloads were attempted during the
isolated run.

## Reproduction commands

```bash
# CUDA toolkit, from the NVIDIA WSL Ubuntu apt repository
sudo apt-get install cuda-toolkit-12-8

# Pinned model artifacts (already downloaded to /mnt/d/models/qwen35-9b)
cd /mnt/d/models/qwen35-9b
wget -c https://huggingface.co/SoAIHQ/Qwen3.5-9B-GGUF/resolve/5032137e231885dbd88e43b118c87b804b461a61/Qwen3.5-9B-Q4_K_M.gguf
wget -c https://huggingface.co/SoAIHQ/Qwen3.5-9B-GGUF/resolve/5032137e231885dbd88e43b118c87b804b461a61/mmproj-Qwen3.5-9B-f16.gguf
sha256sum Qwen3.5-9B-Q4_K_M.gguf mmproj-Qwen3.5-9B-f16.gguf

# Tesseract OCR
tesseract /mnt/d/models/qwen35-9b/smoke/s000001.png stdout -l eng+fra

# GPU memory sample during inference
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -lms 100

# Offline proof invocation (executed after downloads as root; temporary helper removed)
unshare -n -- bash /mnt/f/projects/finance-models-lab/experiments/real-extract/_offline_inner.sh
# The helper brought up lo, started the local server, and sent one constrained
# request to 127.0.0.1:18080 inside the namespace.
```

The build used a direct shallow clone of the GitHub repository and the commands
above summarize the executed flags. `localmodel.py` requires WSL/Linux because
its model and server paths are fixed under `/mnt/d/models`.

## Limits and open issues

- This smoke covers one clean one-page English fictional statement. It does not
  measure French statements, scans, wrapped rows, other layouts, low-quality
  images, or real statements.
- Exact row matching compares the printed `DD/MM` date, printed amount and CR/DR,
  and description. It does not test date interpretation, amount signing,
  balances, currencies beyond the visible CAD fixture, or reconciliation.
- Category plausibility used intentionally obvious made-up merchants and a
  preassigned list. It is not a representative classifier benchmark.
- The VRAM number is aggregate `nvidia-smi` usage sampled at 100 ms and includes
  any other GPU consumers; WSL process-attribution reporting was unavailable.
- llama.cpp emitted a non-blocking warning that grounding tasks require a
  minimum of 1024 image tokens. Assess that requirement before any grounding
  use; the current wrapper is intended for page-to-rows extraction.
- The VLM remains a fallback after native PDF text extraction. Preserve source
  evidence and have deterministic code handle financial semantics and review
  uncertain or missing fields.
