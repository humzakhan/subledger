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
The installed Qwen3.5 no-suffix GGUFs are post-trained instruct weights. Bench IDs are qwen3.5-4b-instruct and qwen3.5-9b-instruct; no pretrained Base weights were downloaded. Qwen3.8 has no 4B–9B model, so the small baselines remain Qwen3.5. Local requests disable thinking via enable_thinking=false where supported; gpt-oss uses low reasoning effort. The tuned measurements below supersede the old smoke rates for runtime selection.



## Tuned local benchmark settings

One cold request per setting, full frozen core300 prompt pack, row test:2333; 4,467 tokens on GPT-OSS (schema and few-shots make the requested ~1.3k tokens impossible without altering the pack). Output capped at 256 for tuning, not the production 8,192. Flash attention on and q8_0 K/V for every candidate. Dense IQ4_XS was downloaded from the URL and SHA256 in the existing offline inventory and compared after download completed. Single requests are noisy and are not sustained-throughput claims.

| Model | Original prompt/gen tok/s | Tuned prompt/gen tok/s | Flags |

|---|---|---|---|

| gpt-oss-20b | 13.54 / 12.62 | 461.88 / 21.39 | -ngl 99 --n-cpu-moe 16 |

| gemma-4-26b-a4b | 3.48 / 5.54 | 316.48 / 22.45 | -ngl 99 --n-cpu-moe 24 |

| qwen3.8-27b | 20.08 / 1.84 | 427.60 / 4.12 | -ngl 40 |



qwen3.5-4b-instruct full: smoke 20 examples, extracted JSON 100.0%; estimated 1.31h at 4.71s/example. Seeded random order 20261028; frozen files untouched. Command: ["F:/projects/finance-models-data/runtime/llama.cpp/b11972/llama-server.exe", "-m", "F:\\projects\\finance-models-data\\models\\qwen3.5-4b\\Qwen3.5-4B-Q4_K_M.gguf", "-c", "32768", "--host", "127.0.0.1", "--port", "18081", "--parallel", "1", "-t", "12", "--jinja", "--no-warmup", "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0", "--chat-template-kwargs", "{\"enable_thinking\":false}", "-ngl", "99"]



## OpenRouter readiness: source inspection only

The OpenAI adapter posts to base_url.rstrip('/') + '/chat/completions', sends the configured model ID and uses Bearer credentials from key_env for non-loopback HTTPS endpoints. Thus https://openrouter.ai/api/v1 targets the correct route. No OpenRouter request or paid API call was made. Future setup needs verified OpenRouter model slugs/prices/context/output-mode support and a configured key environment variable outside git. The optional provider routing object is not currently forwarded by the request builder; supporting it requires a small code change, not just a registry value. It was deliberately not built in this task.



Only qwen3.5-4b-instruct and qwen3.5-9b-instruct full plus shared cat-1k run locally. The three large-model baseline runs were skipped before starting; their local tuning measurements remain tuning evidence only.



## Revised eight-hour remaining budget

Qwen3.5 full runs and shared cat-1k (250 per split) protected. No large-model cat runs. All local large-model baselines are now deferred to a future OpenRouter task; none was started. Only the two small instruct models run locally. Actual IDs, planned IDs, seeds, parent hashes and split counts are recorded under bench/subsets. Local scheduling deadlines stop new work; already queued/in-flight requests finish. The old coordinator deliberately refused its obsolete full-cat step at handoff; the 4B full run was uninterrupted.



qwen3.5-4b-instruct runtime command: ["F:/projects/finance-models-data/runtime/llama.cpp/b11972/llama-server.exe", "-m", "F:\\projects\\finance-models-data\\models\\qwen3.5-4b\\Qwen3.5-4B-Q4_K_M.gguf", "-c", "32768", "--host", "127.0.0.1", "--port", "18081", "--parallel", "1", "-t", "12", "--jinja", "--no-warmup", "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0", "--chat-template-kwargs", "{\"enable_thinking\":false}", "-ngl", "99"]



qwen3.5-4b-instruct cat: smoke/observed 20 responses, extracted JSON 100.0%; target 1000; UTC 2026-10-29T03:04:37.790675+00:00



qwen3.5-4b-instruct cat: attempted 1000/1000; split counts {'not_in_db_control': 250, 'test_fr_qc': 250, 'test_unseen_chain': 250, 'test_unseen_city': 250}; mean 0.26s/example; IDs in bench/subsets/qwen3.5-4b-instruct-cat-completed.json.


<!-- local-model-results:start -->

## Revised eight-hour remaining budget
Qwen3.5 full runs and shared cat-1k (250 per split) protected. No large-model cat runs. All local large-model baselines are now deferred to a future OpenRouter task; none was started. Only the two small instruct models run locally. Actual IDs, planned IDs, seeds, parent hashes and split counts are recorded under bench/subsets. Local scheduling deadlines stop new work; already queued/in-flight requests finish. The old coordinator deliberately refused its obsolete full-cat step at handoff; the 4B full run was uninterrupted.

## Revised eight-hour remaining budget
Qwen3.5 full runs and shared cat-1k (250 per split) protected. No large-model cat runs. All local large-model baselines are now deferred to a future OpenRouter task; none was started. Only the two small instruct models run locally. Actual IDs, planned IDs, seeds, parent hashes and split counts are recorded under bench/subsets. Local scheduling deadlines stop new work; already queued/in-flight requests finish. The old coordinator deliberately refused its obsolete full-cat step at handoff; the 4B full run was uninterrupted.

qwen3.5-9b-instruct runtime command: ["F:/projects/finance-models-data/runtime/llama.cpp/b11972/llama-server.exe", "-m", "F:\\projects\\finance-models-data\\models\\qwen3.5-9b\\Qwen3.5-9B-Q4_K_M.gguf", "-c", "32768", "--host", "127.0.0.1", "--port", "18081", "--parallel", "1", "-t", "12", "--jinja", "--no-warmup", "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0", "--chat-template-kwargs", "{\"enable_thinking\":false}", "-ngl", "99"]

qwen3.5-9b-instruct full: smoke/observed 20 responses, extracted JSON 100.0%; target 1000; UTC 2026-10-29T03:14:55.444207+00:00

qwen3.5-9b-instruct full: attempted 1000/1000; split counts {'test_unseen_layout': 664, 'test': 336}; mean 12.13s/example; IDs in bench/subsets/qwen3.5-9b-instruct-full-completed.json.

qwen3.5-9b-instruct cat: smoke/observed 20 responses, extracted JSON 100.0%; target 1000; UTC 2026-10-29T06:33:30.730729+00:00

qwen3.5-9b-instruct cat: attempted 1000/1000; split counts {'not_in_db_control': 250, 'test_fr_qc': 250, 'test_unseen_chain': 250, 'test_unseen_city': 250}; mean 0.39s/example; IDs in bench/subsets/qwen3.5-9b-instruct-cat-completed.json.

<!-- local-model-results:end -->

<!-- openrouter-model-results:start -->

## OpenRouter campaign
User authorized concurrent API calls alongside local GPU runs. Hard shared cap $9; before each model/run key remaining must be >=$1. Provider and quantization pinned with fallback disabled, optional reasoning off / mandatory low, actual usage accounting, shared cat-1k IDs. Five core smoke calls and a five-row cat cache/cost probe are reused in each final set. No key contents are persisted.

gpt-oss-20b-openrouter: key remaining before model $10; endpoint darkbloom/fp8; cap $0.46.

deepseek-v4.1-flash-openrouter: key remaining before model $10; endpoint morph/fp8; cap $0.44.

gpt-6-luna-openrouter: key remaining before model $10; endpoint openai/flex; cap $0.40.

deepseek-v4.1-flash-openrouter: 5 core smoke examples; extracted JSON 20.0%; known actual smoke cost $0.000229336.

deepseek-v4.1-flash-openrouter: PARTIAL, stopped on ValueError; prediction and reservation artifacts retained. No fallback provider selected.

gpt-oss-120b-openrouter: key remaining before model $10; endpoint dekallm/bf16; cap $1.28.

gpt-6-luna-openrouter: 5 core smoke examples; extracted JSON 100.0%; known actual smoke cost $0.0023038125.

gpt-oss-120b-openrouter: 5 core smoke examples; extracted JSON 100.0%; known actual smoke cost $0.00138888.

gpt-oss-20b-openrouter: 5 core smoke examples; extracted JSON 100.0%; known actual smoke cost $0.000750492.

gpt-oss-20b-openrouter: core300 attempted 300/300.

gpt-6-luna-openrouter: core300 attempted 300/300.

gpt-oss-120b-openrouter: core300 attempted 300/300.

gpt-6-luna-openrouter: cat-1k attempted 1000/1000; same committed subset IDs as local models.

gpt-6-luna-openrouter: actual spend / unresolved holds: {"actual_usd": "0.1999263675", "unknown_attempts": 1, "held_usd": "0.003294125"}

gemma-4-26b-a4b-openrouter: key remaining before model $9.375959974; endpoint deepinfra/fp8; cap $2.38.

gemma-4-26b-a4b-openrouter: 5 core smoke examples; extracted JSON 100.0%; known actual smoke cost $0.00334008.

gpt-oss-20b-openrouter: cat-1k attempted 1000/1000; same committed subset IDs as local models.

gpt-oss-20b-openrouter: actual spend / unresolved holds: {"actual_usd": "0.157386114", "unknown_attempts": 0, "held_usd": "0"}

claude-haiku-5.5-openrouter: key remaining before model $9.153927174; endpoint google-vertex/global; cap $0.78.

claude-haiku-5.5-openrouter: 5 core smoke examples; extracted JSON 100.0%; known actual smoke cost $0.0058595.

gpt-oss-120b-openrouter: cat-1k attempted 1000/1000; same committed subset IDs as local models.

gpt-oss-120b-openrouter: actual spend / unresolved holds: {"actual_usd": "0.44660982", "unknown_attempts": 56, "held_usd": "0.17154570"}

qwen3.8-27b-openrouter: key remaining before model $8.972618594; endpoint chutes/fp8; cap $1.06.

qwen3.8-27b-openrouter: 5 core smoke examples; extracted JSON 100.0%; known actual smoke cost $0.005819324.

claude-haiku-5.5-openrouter: core300 attempted 300/300.

gemma-4-26b-a4b-openrouter: core300 attempted 300/300.

claude-haiku-5.5-openrouter: cat-1k attempted 1000/1000; same committed subset IDs as local models.

claude-haiku-5.5-openrouter: actual spend / unresolved holds: {"actual_usd": "0.575601210", "unknown_attempts": 0, "held_usd": "0"}

gemma-4-31b-openrouter: key remaining before model $7.758807525; endpoint crusoe/bf16; cap $4.54.

gemma-4-31b-openrouter: 5 core smoke examples; extracted JSON 100.0%; known actual smoke cost $0.00562314.

gemma-4-26b-a4b-openrouter: cat-1k attempted 1000/1000; same committed subset IDs as local models.

gemma-4-26b-a4b-openrouter: actual spend / unresolved holds: {"actual_usd": "1.08992802", "unknown_attempts": 0, "held_usd": "0"}

glm-5.3-openrouter: key remaining before model $7.294798561; endpoint baidu/fp8; cap $3.64.

glm-5.3-openrouter: 5 core smoke examples; extracted JSON 100.0%; known actual smoke cost $0.00998116.

qwen3.8-27b-openrouter: core300 attempted 300/300.

gemma-4-31b-openrouter: core300 attempted 300/300.

gemma-4-31b-openrouter: cat-1k dropped before bulk execution to protect all model extraction runs; projected total exceeded $9.

gemma-4-31b-openrouter: actual spend / unresolved holds: {"actual_usd": "0.26365166", "unknown_attempts": 301, "held_usd": "1.74196680"}

glm-5.3-openrouter: core300 attempted 300/300.

glm-5.3-openrouter: cat-1k attempted 85/1000; same committed subset IDs as local models.

glm-5.3-openrouter: actual spend / unresolved holds: {"actual_usd": "0.316383744", "unknown_attempts": 173, "held_usd": "3.28229996"}

qwen3.8-27b-openrouter: cat-1k attempted 1000/1000; same committed subset IDs as local models.

qwen3.8-27b-openrouter: actual spend / unresolved holds: {"actual_usd": "0.431738119", "unknown_attempts": 0, "held_usd": "0"}

## Pinned-route recovery after account reconciliation
The first API phase became quiescent. Three authenticated account snapshots agreed on $3.485482994 usage versus $3.4854833125 returned usage (billing-rounding difference only). Receipt account-reconciliation-1.json and its ledger-prefix hash are retained in the data root. Global admission now uses that confirmed debit for the completed prefix; all original reservations and unresolved individual attempt costs remain. No limits were reset. Remaining transport errors and missing examples are retried at concurrency 1 per provider, up to three models concurrently; successful malformed JSON is never retried for accuracy. Original per-model caps and the $9 campaign cap remain in force. Previously deferred cat-1k runs can fit the confirmed remaining budget, so they are restored after extraction recovery.

glm-5.3-openrouter core300: transport-only recovery with concurrency 1; 300/300 unique examples, 4 outstanding errors. Existing successful outputs, including malformed JSON, were retained. Same model/provider/quantization/seed/reasoning/output cap. Original attempts remain in the journal.

Follow-up transport recovery completed GPT-OSS-120B cat-1k: all 1,000 examples now have returned responses and zero outstanding transport errors. Four remaining GLM core300 transport errors also recovered; all 300 core examples now have returned responses. These retries retained the original provider, quantization, prompt, seed/reasoning policy and token cap; successful malformed JSON was not retried.

gemma-4-31b-openrouter core300: transport-only recovery with concurrency 1; 300/300 unique examples, 0 outstanding errors. Existing successful outputs, including malformed JSON, were retained. Same model/provider/quantization/seed/reasoning/output cap. Original attempts remain in the journal.

deepseek-v4.1-flash-openrouter core300: transport-only recovery with concurrency 1; 300/300 unique examples, 0 outstanding errors. Existing successful outputs, including malformed JSON, were retained. Same model/provider/quantization/seed/reasoning/output cap. Original attempts remain in the journal.

gemma-4-31b-openrouter cat: transport-only recovery with concurrency 1; 179/1000 unique examples, 10 outstanding errors. Existing successful outputs, including malformed JSON, were retained. Same model/provider/quantization/seed/reasoning/output cap. Original attempts remain in the journal.

deepseek-v4.1-flash-openrouter cat: transport-only recovery with concurrency 1; 322/1000 unique examples, 0 outstanding errors. Existing successful outputs, including malformed JSON, were retained. Same model/provider/quantization/seed/reasoning/output cap. Original attempts remain in the journal.

glm-5.3-openrouter cat: transport-only recovery with concurrency 1; 231/1000 unique examples, 19 outstanding errors. Existing successful outputs, including malformed JSON, were retained. Same model/provider/quantization/seed/reasoning/output cap. Original attempts remain in the journal.

## Paced transport recovery
All API requests drained before account reconciliation 2: confirmed debit $4.101045651. Original unknown-cost attempts and reservations remain intact. Resume only transport errors or missing rows, serial per model, up to three models concurrently. Gemma31 and GLM use adaptive pacing starting at three seconds. Successful malformed JSON remains unchanged. Same frozen subset IDs and model settings, original per-model caps and global $9 cap.

deepseek-v4.1-flash-openrouter cat: transport-only recovery with concurrency 1; 1000/1000 unique examples, 0 outstanding errors. Existing successful outputs, including malformed JSON, were retained. Same model/provider/quantization/seed/reasoning/output cap. Original attempts remain in the journal.

GLM adaptive pacing reached long gaps without eliminating provider 429s. Two separately accounted diagnostic requests observed a generic upstream 429 with no Retry-After, followed by a successful reply costing $0.000635712. Diagnostic predictions are excluded from benchmark scoring; campaign spend includes them. New admissions are paused to drain and reconcile, then GLM will resume serially with the existing 10/20-second retry backoff, without adaptive spacing; Gemma31 retains its working three-second pacing. All benchmark successes and original reservation records are preserved.

gemma-4-31b-openrouter cat: transport-only recovery with concurrency 1; 416/1000 unique examples, 0 outstanding errors. Existing successful outputs, including malformed JSON, were retained. Same model/provider/quantization/seed/reasoning/output cap. Original attempts remain in the journal.

glm-5.3-openrouter cat: transport-only recovery with concurrency 1; 231/1000 unique examples, 7 outstanding errors. Existing successful outputs, including malformed JSON, were retained. Same model/provider/quantization/seed/reasoning/output cap. Original attempts remain in the journal.

## Serial recovery after rate diagnostics
Quiescent key reconciliation is recorded before this run. GLM uses serial requests and the existing 10/20-second default 429 retry delays, without adaptive spacing. Gemma31 keeps three-second initial spacing. Retry only transport errors or missing rows; preserve successful malformed JSON, all original costs and reservations, the same pinned route and frozen cat IDs. Original per-model caps and the global $9 cap remain in force.

gemma-4-31b-openrouter cat: transport-only recovery with concurrency 1; 417/1000 unique examples, 1 outstanding errors. Existing successful outputs, including malformed JSON, were retained. Same model/provider/quantization/seed/reasoning/output cap. Original attempts remain in the journal.

Observed timing showed adaptive intervals accumulating to 60 seconds after intermittent capacity 429s, even when ordinary retries later succeeded. Remove the adaptive heuristic: retain fixed request-start spacing and numeric/date Retry-After or 10/20-second fallback. Drain before resuming; Gemma31 will use four workers with fixed three-second spacing, GLM one worker without extra spacing. Same frozen cases, prompts, provider pins, token caps and $9 accounting guards; no successful outputs are retried.

glm-5.3-openrouter cat: transport-only recovery with concurrency 1; 606/1000 unique examples, 1 outstanding errors. Existing successful outputs, including malformed JSON, were retained. Same model/provider/quantization/seed/reasoning/output cap. Original attempts remain in the journal.

gemma-4-31b-openrouter: serial cat recovery finished with 419/1000 successful responses; same frozen subset, route, sampling and token cap. Missing-cost requests retain original reservations and are not treated as free.

glm-5.3-openrouter: fixed-spacing recovery 1000/1000 successful responses; workers 1, minimum interval 0s, unchanged 10/20-second 429 backoff. Same frozen subset, model/provider/quantization, sampling and token cap. Unknown costs keep their original reservations; successful malformed JSON never retried.

## User-approved budget increase ? 2026-10-29
The key now has a $15 limit; authenticated receipt budget-raise-receipt.json recorded $5.506746042 usage and $9.493253958 remaining. New total campaign cap $14.50, remaining-balance floor $0.50, replacing the old $9/$1 policy. Keep original attempts and checkpoints. Finish all original nine models; then Sonnet 5.5 core300, then Qwen3.8 2.4T A95B core300 while the cap permits. Both additional routes were refreshed from the public endpoint API; provider, quantization and prices match the planning report. Mandatory reasoning low, Sonnet explicit system-prefix caching, no additional cat runs.

Sonnet cache setup before its first request: core system/schema alone is 1,083 UTF-8 bytes; full fixed system+few-shot prefix is 12,581 bytes. Earlier Haiku core usage showed no cached tokens. Add an opt-in cache breakpoint after the last shared assistant example for Sonnet only, retaining every text and role and keeping the varying final case outside the boundary. Configuration records the cache policy. Existing nine-model request configurations and results are untouched.

gemma-4-31b-openrouter: fixed-spacing recovery 936/1000 successful responses; workers 4, minimum interval 3s, unchanged 10/20-second 429 backoff. Same frozen subset, model/provider/quantization, sampling and token cap. Unknown costs keep their original reservations; successful malformed JSON never retried.

## Expanded campaign execution
Fresh workers use the approved $14.50 global cap and $0.50 balance floor. Current Gemma transport recovery uses eight workers, fixed three-second start spacing, and a revised model admission ceiling of $14.50 within the same unchanged shared campaign ceiling. This operational revision avoids the obsolete model reservation ceiling stopping recovery; it does not create a new budget. Original nine models finish before extra core-only reference models. All old attempts, IDs, successful malformed JSON, provider pins and token caps remain unchanged.

gemma-4-31b-openrouter: expanded campaign checkpoint {"phase": "cat", "status": "complete", "completed": 1000}. Current spend {"actual_usd": "2.11457236", "unknown_attempts": 755, "held_usd": "0.03096538"}

## Expanded campaign execution
Fresh workers use the approved $14.50 global cap and $0.50 balance floor. Current Gemma transport recovery uses eight workers, fixed three-second start spacing, and a revised model admission ceiling of $14.50 within the same unchanged shared campaign ceiling. This operational revision avoids the obsolete model reservation ceiling stopping recovery; it does not create a new budget. Original nine models finish before extra core-only reference models. All old attempts, IDs, successful malformed JSON, provider pins and token caps remain unchanged.

claude-sonnet-5.5-openrouter: cached tokens in smoke [0, 5991, 0, 0, 0]; cache writes [5991, 0, 5991, 5991, 5991]. 5 smoke responses; extracted JSON 100.0%; returned usage cost $0.1172691; mandatory reasoning low and total output cap 8192. Shared system-prefix caching enabled explicitly for Sonnet.

claude-sonnet-5.5-openrouter: expanded campaign checkpoint {"phase": "core300", "status": "complete", "completed": 300}. Current spend {"actual_usd": "3.5703636", "unknown_attempts": 0, "held_usd": "0"}

qwen3.8-2.4t-a95b-openrouter: cached tokens in smoke [0, 4224, 4224, 4224, 4224]; cache writes [0, 0, 0, 0, 0]. 5 smoke responses; extracted JSON 100.0%; returned usage cost $0.073732; mandatory reasoning low and total output cap 8192. Shared system-prefix caching enabled explicitly for Sonnet.

qwen3.8-2.4t-a95b-openrouter: expanded campaign checkpoint {"phase": "core300", "status": "complete", "completed": 300}. Current spend {"actual_usd": "3.111736", "unknown_attempts": 0, "held_usd": "0"}

## Second user-approved budget increase
The key now has a $20 limit; budget-raise-2-receipt.json records $12.808910522 spent and $7.191089478 remaining. New shared cap $19.50, floor $0.50. Completed core300 outputs are reused. Remaining order: Sonnet cat-1k, Qwen3.8 2.4T A95B cat-1k, Kimi K3 core300. Kimi Morph FP8 endpoint/prices refreshed; optional reasoning off. Same seed and frozen cat subset, no additional cat sampling. Budget-limited runs remain partial and unranked.

## Final budget extension execution
Approved shared cap $19.50 and $0.50 balance floor. Reuse all completed core300 results. Sonnet cat-1k then Qwen2.4T cat-1k use eight workers, the identical committed seed20261028 subset, existing routing/quantization, mandatory reasoning low and 8192 total output cap. Their expanded per-model admission ceiling is the same $19.50 global ceiling; no separate budget is created. Kimi core300 follows on Morph FP8 with optional reasoning disabled, six workers, original recommended $11.58 model cap within the same $19.50 campaign cap. Unknown costs/reservations remain intact; accounting receipts are quiescent. Budget-limited results are partial/unranked.

claude-sonnet-5.5-openrouter cat: 5 smoke responses, parsed JSON 100.0%, returned cost $0.0586412, cached tokens [0, 19248, 19248, 19248, 19248]; same frozen prompt/IDs and recorded reasoning policy.

claude-sonnet-5.5-openrouter: expanded campaign checkpoint {"phase": "cat", "status": "complete", "completed": 1000}. Current spend {"actual_usd": "6.1232488", "unknown_attempts": 46, "held_usd": "0"}

qwen3.8-2.4t-a95b-openrouter cat: 5 smoke responses, parsed JSON 100.0%, returned cost $0.041510, cached tokens [0, 10496, 10496, 10496, 10496]; same frozen prompt/IDs and recorded reasoning policy.

qwen3.8-2.4t-a95b-openrouter: expanded campaign checkpoint {"phase": "cat", "status": "partial: bounded-request admission", "completed": 582}. Current spend {"actual_usd": "6.166778", "unknown_attempts": 0, "held_usd": "0"}

kimi-k3-openrouter core300: 0 smoke responses, parsed JSON 0.0%, returned cost $0, cached tokens []; same frozen prompt/IDs and recorded reasoning policy.

kimi-k3-openrouter: expanded campaign checkpoint {"phase": "core300", "status": "partial: smoke or bounded admission", "completed": 0}. Current spend {}

## Final user wrap-up
API inference and balance polls stopped. Retain Qwen2.4T core300 and its cancelled cat partial (582/1000 successful) as frontier-scale references, not peers. Kimi and all newly proposed small-peer additions were not run. GPT-6 Luna, Haiku5.5 and Sonnet5.5 completed OpenRouter results are official in the Popular closed models tier. Local4B/9B matched core300 rows are derived by scoring existing full predictions only. Last confirmed debit $18.416837722; recorded returned usage $18.4168380405, a sub-micro-dollar billing-rounding difference. Original unknown-cost attempts remain unchanged. No llama-server is running. Final stop receipt retained in data root.

Final matched-set scoring completed: {"qwen3.5-4b-instruct": {"completed": 300, "total": 300, "headline_macro": 0.4899422677616324, "source": {"run": "qwen3.5-4b-instruct-full", "prediction_sha256": "ffb0ad1cb3b8de2f2fae6b4fa385a24b6f15a74627479f25ab4c80b3ec38ba9f", "selection_sha256": "b1c2e7bda1f87242a0dd40553c667269054d22f15f9d88db0a4c24a36295e4e1", "method": "filter existing full predictions by frozen core300 IDs", "new_inference": false}}, "qwen3.5-9b-instruct": {"completed": 300, "total": 300, "headline_macro": 0.746519434601999, "source": {"run": "qwen3.5-9b-instruct-full", "prediction_sha256": "44a6c9918c7b9f786e6ce5723a105e9b923720224094a49e8d8fb35174154957", "selection_sha256": "b1c2e7bda1f87242a0dd40553c667269054d22f15f9d88db0a4c24a36295e4e1", "method": "filter existing full predictions by frozen core300 IDs", "new_inference": false}}}. Official closed tier retained; frontier Qwen cat partial. Last settled key debit $18.416837722; recorded returned usage $18.4168380405. No further API calls or polling.

<!-- openrouter-model-results:end -->
