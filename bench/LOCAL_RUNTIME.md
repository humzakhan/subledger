# Local extraction runtime — 2026-10-28

llama.cpp b11972: 0.8.0-dev, commit cf24317be, Windows x64 CUDA 12.4. Both archives matched GitHub release SHA256 digests. Exact URLs and hashes: runtime-receipt.json and models-verified.yaml. All artifacts are outside the repository. No private-file reads or paid API calls.

Setup used the existing Python 3.11 interpreter, with psutil 7.2.2/PyYAML 6.0.3 installed only under runtime/setup-python; project dependencies were untouched.

## Measured smoke results

Context 8192, one slot, 12 CPU threads, loopback only. --no-warmup: load time is start to health ready; first request includes compute initialization. Peak VRAM is sampled TOTAL device use, including the desktop (~2244 MiB baseline). RAM is sampled process RSS/working set, not committed memory or system total. Sampling interval is 0.25s plus nvidia-smi overhead and may miss brief peaks. One fictional text-only purchase request per model, no vision projector.

| Model | Load s | Prompt tok/s | Generate tok/s | Peak VRAM MiB | RSS GiB | Schema | 300 examples h | 1000 examples h |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| qwen3.5-4b | 3.7 | 320.04 | 130.71 | 5286 | 3.12 | True | 0.72 | 2.4 |
| qwen3.5-9b | 4.55 | 502.02 | 78.55 | 7829 | 5.34 | True | 0.85 | 2.84 |
| gpt-oss-20b | 10.24 | 13.54 | 12.62 | 8856 | 11.18 | True | 11.96 | 39.86 |
| gemma-4-26b-a4b | 155.47 | 3.48 | 5.54 | 9600 | 13.64 | True | 40.19 | 133.95 |
| qwen3.8-27b | 102.39 | 20.08 | 1.84 | 8825 | 18.15 | True | 32.56 | 108.53 |

Estimates = N * (1300/prompt_tok_s + 600/generation_tok_s) / 3600. They exclude load, IO, reasoning, retries and scheduling; prompt/context scaling may materially change throughput. These extrapolate short smoke requests, not 1300/600-token benchmark runs. Servers are stopped after each test.

### qwen3.5-4b

```powershell
& "F:/projects/finance-models-data/runtime/llama.cpp/b11972/llama-server.exe" "-m" "F:\projects\finance-models-data\models\qwen3.5-4b\Qwen3.5-4B-Q4_K_M.gguf" "-c" "8192" "-ngl" "99" "--host" "127.0.0.1" "--port" "18081" "--parallel" "1" "-t" "12" "--jinja" "--no-warmup"
```

Evidence: qwen3.5-4b-smoke.json, -server.log, -request.json, -response.json.
### qwen3.5-9b

```powershell
& "F:/projects/finance-models-data/runtime/llama.cpp/b11972/llama-server.exe" "-m" "F:\projects\finance-models-data\models\qwen3.5-9b\Qwen3.5-9B-Q4_K_M.gguf" "-c" "8192" "-ngl" "99" "--host" "127.0.0.1" "--port" "18081" "--parallel" "1" "-t" "12" "--jinja" "--no-warmup"
```

Evidence: qwen3.5-9b-smoke.json, -server.log, -request.json, -response.json.
### gpt-oss-20b

```powershell
& "F:/projects/finance-models-data/runtime/llama.cpp/b11972/llama-server.exe" "-m" "F:\projects\finance-models-data\models\gpt-oss-20b\gpt-oss-20b-MXFP4.gguf" "-c" "8192" "-ngl" "14" "--host" "127.0.0.1" "--port" "18081" "--parallel" "1" "-t" "12" "--jinja" "--no-warmup"
```

Evidence: gpt-oss-20b-smoke.json, -server.log, -request.json, -response.json.
### gemma-4-26b-a4b

```powershell
& "F:/projects/finance-models-data/runtime/llama.cpp/b11972/llama-server.exe" "-m" "F:\projects\finance-models-data\models\gemma-4-26b-a4b\gemma-4-26B-A4B-it-UD-Q4_K_M.gguf" "-c" "8192" "-ngl" "12" "--host" "127.0.0.1" "--port" "18081" "--parallel" "1" "-t" "12" "--jinja" "--no-warmup"
```

Evidence: gemma-4-26b-a4b-smoke.json, -server.log, -request.json, -response.json.
### qwen3.8-27b

```powershell
& "F:/projects/finance-models-data/runtime/llama.cpp/b11972/llama-server.exe" "-m" "F:\projects\finance-models-data\models\qwen3.8-27b\Qwen3.8-27B-Q4_K_M.gguf" "-c" "8192" "-ngl" "20" "--host" "127.0.0.1" "--port" "18081" "--parallel" "1" "-t" "12" "--jinja" "--no-warmup"
```

Evidence: qwen3.8-27b-smoke.json, -server.log, -request.json, -response.json.

## Line-up caveats

No official Qwen3.8 models with 4B–9B total parameters found. Flash-Next activates 6B but has 125B backbone plus additional weights; no small-model comparison to Qwen3.5 is possible. Qwen3.5 -Base repositories are the pretrained fine-tuning bases. Downloaded no-suffix GGUFs are post-trained inference models.

Gemma 31B was inventoried, not requested for download. gpt-oss-120b MXFP4 is 63.39GB with insufficient safe headroom. DeepSeek V4.1 Flash, GLM-5.3 and Kimi K3 are open-weight, but do not fit this PC; hosted endpoints are recorded instead. DeepSeek own current API serves Flash-1017, distinct from original Flash. Kimi own API prices could not be extracted; GLM logical parameter counts and DeepSeek exact total remain unresolved. Consult per-field evidence in the registry.

Downloads and hash reads overlapped some smoke tests; these are first-request measurements under session load, not idle sustained throughput. Generated-token rates include any reasoning tokens produced by the model.

Kimi own API: official July 22 announcement publishes $3 input/$15 output per million; registry records those rates with current-price verification false because the live table was not extractable.

## Benchmark identity correction
The installed Qwen3.5 no-suffix GGUFs are post-trained instruct weights. Bench IDs are qwen3.5-4b-instruct and qwen3.5-9b-instruct; no pretrained Base weights were downloaded. Qwen3.8 has no 4B�9B model, so the small baselines remain Qwen3.5. Local requests disable thinking via enable_thinking=false where supported; gpt-oss uses low reasoning effort. Tuning in progress; old smoke rates above are not tuned results.

## Tuned local benchmark settings
One cold request per setting, full frozen core300 prompt pack, row test:2333; 4,467 tokens on GPT-OSS (schema and few-shots make the requested ~1.3k tokens impossible without altering the pack). Output capped at 256 for tuning, not the production 8,192. Flash attention on and q8_0 K/V for every candidate. Dense IQ4_XS was downloaded from the URL and SHA256 in the existing offline inventory and compared after download completed. Single requests are noisy and are not sustained-throughput claims.
| Model | Original prompt/gen tok/s | Tuned prompt/gen tok/s | Flags |
|---|---|---|---|
| gpt-oss-20b | 13.54 / 12.62 | 461.88 / 21.39 | -ngl 99 --n-cpu-moe 16 |
| gemma-4-26b-a4b | 3.48 / 5.54 | 316.48 / 22.45 | -ngl 99 --n-cpu-moe 24 |
| qwen3.8-27b | 20.08 / 1.84 | 427.60 / 4.12 | -ngl 40 |
