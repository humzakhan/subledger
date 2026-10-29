# OpenRouter bench-v1 cost research — 2026-10-28

Retrieved 2026-10-29T02:45:38+00:00. USD token charges; public unauthenticated GETs only. No inference, paid API, private-directory access, repo code changes or commits. No benchmark was executed. Prices are a live snapshot, not a quote.

## Executive recommendation

Use core300 plus cat-1k across diverse families first. Cache the unchanged taxonomy, pin an endpoint, and disable optional thinking. Mandatory thinking is the biggest uncertainty, particularly Kimi and Sonnet. The tables include a transparent 512 reasoning-token/request planning allowance, not a measured ceiling.

## Local evidence and estimation

The requested runner is absent from the shared checkout on `experiment/statement-trial` (HEAD `2b78244`). Source inspected read-only in the existing bench-v1 worktree: `C:/Users/humza/.t3/worktrees/finance-models-lab/t3-e48c9387/src/finlab/bench/run.py`, lines 28 onward. No worktree was created or modified.

Only explicit files under `F:/projects/finance-models-data/bench/bench-v1` were read. No path under `private` was read or searched. The active qwen3.5-4b run was growing: the first observation contained 825 rows (4,653,839 input / 720,930 output tokens); the estimation read captured 826 usable rows. Thus these are a partial-run snapshot, not a completed benchmark. Actual token usage was joined by example ID; unobserved outputs use the serialized gold answer wrapped in `answer`/`answer_reason` as an output-length proxy, not a claim of model correctness.

Unobserved prompts were tokenized with tiktoken `cl100k_base`, reconstructing system/schema/few-shot messages from prompt.json, with 4 tokens/message and a small final-message allowance. Temporary research-only tiktoken installation was outside the repo; no lockfile/dependencies changed. The extraction prefix is 4,253 tokens. The actual cat system string is 46,087 characters and **10,921 cl100k tokens / 11,382 o200k tokens**, materially below the approximate 24k in the brief. Tables use the actual file; a 24k stress scenario appears below. Cross-tokenizer range is 1.0–1.2× both measured/proxy input and visible output. This is a planning assumption, not a guaranteed tokenizer bound.

| Workload | Rows | Input tokens (base) | Visible output tokens (base) | Rows with actual usage | Repeated prefix/request |
|---|---:|---:|---:|---:|---:|
| full1000 | 1,000 | 5,479,265 | 885,037 | 826 | 4,253 |
| core300300 | 300 | 1,638,500 | 272,628 | 246 | 4,253 |
| cat1000 | 1,000 | 10,999,156 | 30,289 | 0 | 10,921 |
| cat5000 | 5,000 | 55,004,798 | 154,942 | 0 | 10,921 |

cat-1k means the first 1,000 rows in file order; it is not a newly sampled balanced subset. core300 overlaps full, and cat-1k overlaps cat-5k: do not add subset and parent unless intentionally repeating calls.

## Cost contract and caching

`uncached = (input × input_price + (visible_output + reasoning) × output_price)/1M`. Lower table endpoint: base tokens, no added reasoning. Upper endpoint: 1.2× base tokens plus 512 reasoning tokens/request for mandatory thinkers. Optional thinkers are priced with reasoning off. Lower endpoints for mandatory thinkers are arithmetic floors, not expected bills. Extra 1,000 reasoning tokens/request adds `N × output_price / 1000` dollars. Reasoning can exceed the allowance; use low effort and a total completion cap including reasoning. Excluding reasoning from returned text does not stop billing.

Cached estimates assume one cold prefix then every later prefix hits, within TTL and on the same endpoint. Cache writes use the endpoint write price where advertised (conservatively applied to all uncached input); otherwise regular input price. Only the common prefix receives savings, never all input. Cold starts, TTL expiry, concurrent warm-up, schema overhead and retries can raise costs. No hit rate was measured. If no cache-read rate is published, cached cost equals uncached. The endpoint `supports_implicit_caching=false` does not by itself mean caching is unsupported: explicit cache controls may be required.

The runner sends `cat_system` unchanged as the first system message, then the varying transaction user message; cat_few_shot is empty. Extraction uses the system/schema plus two fixed few-shot exchanges before the changing input. Therefore prefix reuse can apply. The source sends **no `cache_control`, provider pin, session key, or reasoning setting**. Claude/Alibaba explicit caching needs request changes before the cached scenario applies; OpenAI is automatic per OpenRouter documentation even when the endpoint metadata implicit flag is false. Pin provider/quantization and disable fallback for comparable runs. Record actual cached/reasoning tokens and billable usage; the runner currently prices total input at the ordinary input rate and does not preserve cache-detail accounting.

[OpenRouter caching documentation](https://openrouter.ai/docs/guides/best-practices/prompt-caching). Endpoint price fields take precedence over generic documentation examples. Rates below are USD per 1M tokens, not per token. Free and batch SKUs are excluded from interactive routes: free quotas are unsuitable for a guaranteed 5k job; batch is a separate execution contract. Flex endpoints are allowed for offline research with flexible latency. No provider reliability or extraction accuracy was tested.

## Model availability and route policy

[Live model registry](https://openrouter.ai/api/v1/models) was searched by ID and family. Largest listed Gemma 4 is 31B. Qwen3.8 2.4T-A95B is the explicit open-weight large MoE; Max 0902 is a 2.4T snapshot and Max Prime a more expensive serving SKU. Flash/Omni Flash are also included for completeness, but the registry does not establish their total parameter counts. No non-Flash **V4.1** appears in the registry; V4 Pro exists but is a different generation and was not silently substituted.

At most three extra open baselines: Qwen3.5-397B-A17B (previous-generation MoE control), Llama 4 Maverick (400B/17B MoE family diversity), Mistral Large 3 / 2512 (675B/41B MoE, European model family). They are comparison candidates, not measured quality recommendations.

A single stable route per model minimizes the **uncached full + cat-5k upper scenario** among eligible live endpoints (status 0, ≥32k context, JSON response format AND structured output). Known fp8/bf16/fp16 is preferred; unknown is used when no known ≥8-bit structured route exists. This makes prices comparable across all four workloads; the optimum provider can differ for extraction-only or cached-only use. The raw cheapest row uses the same workload objective without the precision preference. FP8 is itself quantized: the separate full-precision fallback means bf16/fp16/fp32. Unknown never means unquantized. Discounts already embedded in API prices are not subtracted again.

### OpenAI: gpt-oss-20b

Model ID: `openai/gpt-oss-20b`. [Endpoint evidence](https://openrouter.ai/api/v1/models/openai/gpt-oss-20b/endpoints).

**Chosen:** Darkbloom (`darkbloom/fp8`); fp8; input 0.018, output 0.09, cache-read 0.009. Context **131,072**; JSON **yes**; structured output **yes**. Implicit cache flag **True**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** Darkbloom (`darkbloom/fp8`); fp8; input 0.018, output 0.09, cache-read 0.009. 

**Cheapest full-precision alternative:** DekaLLM (`dekallm/bf16`); bf16; input 0.029, output 0.14, cache-read 0.029

**Reasoning:** mandatory=True; default effort=medium; supported efforts=high, medium, low. Set low; upper cost includes 512 extra tokens/request.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $0.18–$0.26 | $0.14–$0.21 |
| core300300 | $0.05–$0.08 | $0.04–$0.06 |
| cat1000 | $0.20–$0.29 | $0.10–$0.17 |
| cat5000 | $1.00–$1.44 | $0.51–$0.85 |

### OpenAI: gpt-oss-120b

Model ID: `openai/gpt-oss-120b`. [Endpoint evidence](https://openrouter.ai/api/v1/models/openai/gpt-oss-120b/endpoints).

**Chosen:** DekaLLM (`dekallm/bf16`); bf16; input 0.03, output 0.18, cache-read 0.03. Context **131,072**; JSON **yes**; structured output **yes**. Implicit cache flag **True**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** Near AI (`near-ai/fp4`); fp4; input 0.03, output 0.15, cache-read 0.015. 4-bit route flagged; prefer chosen route for baseline fidelity.

**Cheapest full-precision alternative:** DekaLLM (`dekallm/bf16`); bf16; input 0.03, output 0.18, cache-read 0.03

**Reasoning:** mandatory=True; default effort=medium; supported efforts=high, medium, low. Set low; upper cost includes 512 extra tokens/request.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $0.32–$0.48 | $0.32–$0.48 |
| core300300 | $0.10–$0.15 | $0.10–$0.15 |
| cat1000 | $0.34–$0.49 | $0.34–$0.49 |
| cat5000 | $1.68–$2.47 | $1.68–$2.47 |

For the raw cheapest route above (precision caveat applies):

| Workload | Without caching | With caching |
|---|---:|---:|
| full1000 | $0.30–$0.43 | $0.23–$0.36 |
| core300300 | $0.09–$0.13 | $0.07–$0.11 |
| cat1000 | $0.33–$0.48 | $0.17–$0.28 |
| cat5000 | $1.67–$2.39 | $0.85–$1.41 |

### Google: Gemma 4 26B A4B 

Model ID: `google/gemma-4-26b-a4b-it`. [Endpoint evidence](https://openrouter.ai/api/v1/models/google/gemma-4-26b-a4b-it/endpoints).

**Chosen:** DeepInfra (`deepinfra/fp8`); fp8; input 0.07, output 0.34, cache-read 0 (not advertised). Context **262,144**; JSON **yes**; structured output **yes**. Implicit cache flag **False**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** Darkbloom (`darkbloom`); unknown; input 0.042, output 0.22, cache-read 0.021. Precision unknown; flag for interpretation.

**Cheapest full-precision alternative:** NextBit (`nextbit/bf16`); bf16; input 0.0765, output 0.255, cache-read 0.0425

**Reasoning:** mandatory=False; default effort=unspecified; supported efforts=unspecified. Disable optional reasoning for the quoted budget; otherwise add billed reasoning separately.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $0.68–$0.82 | $0.68–$0.82 |
| core300300 | $0.21–$0.25 | $0.21–$0.25 |
| cat1000 | $0.78–$0.94 | $0.78–$0.94 |
| cat5000 | $3.90–$4.68 | $3.90–$4.68 |

For the raw cheapest route above (precision caveat applies):

| Workload | Without caching | With caching |
|---|---:|---:|
| full1000 | $0.42–$0.51 | $0.34–$0.40 |
| core300300 | $0.13–$0.15 | $0.10–$0.12 |
| cat1000 | $0.47–$0.56 | $0.24–$0.29 |
| cat5000 | $2.34–$2.81 | $1.20–$1.44 |

### Google: Gemma 4 31B

Model ID: `google/gemma-4-31b-it`. [Endpoint evidence](https://openrouter.ai/api/v1/models/google/gemma-4-31b-it/endpoints).

**Chosen:** Crusoe (`crusoe/bf16`); bf16; input 0.14, output 0.4, cache-read 0.14. Context **262,144**; JSON **yes**; structured output **yes**. Implicit cache flag **True**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** CoreWeave (`coreweave/fp4`); fp4; input 0.1, output 0.34, cache-read 0.1. 4-bit route flagged; prefer chosen route for baseline fidelity.

**Cheapest full-precision alternative:** Crusoe (`crusoe/bf16`); bf16; input 0.14, output 0.4, cache-read 0.14

**Reasoning:** mandatory=False; default effort=unspecified; supported efforts=unspecified. Disable optional reasoning for the quoted budget; otherwise add billed reasoning separately.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $1.12–$1.35 | $1.12–$1.35 |
| core300300 | $0.34–$0.41 | $0.34–$0.41 |
| cat1000 | $1.55–$1.86 | $1.55–$1.86 |
| cat5000 | $7.76–$9.32 | $7.76–$9.32 |

For the raw cheapest route above (precision caveat applies):

| Workload | Without caching | With caching |
|---|---:|---:|
| full1000 | $0.85–$1.02 | $0.85–$1.02 |
| core300300 | $0.26–$0.31 | $0.26–$0.31 |
| cat1000 | $1.11–$1.33 | $1.11–$1.33 |
| cat5000 | $5.55–$6.66 | $5.55–$6.66 |

### Qwen: Qwen3.8 27B

Model ID: `qwen/qwen3.8-27b`. [Endpoint evidence](https://openrouter.ai/api/v1/models/qwen/qwen3.8-27b/endpoints).

**Chosen:** Chutes (`chutes/fp8`); fp8; input 0.039, output 1.25, cache-read 0.0039. Context **262,144**; JSON **yes**; structured output **yes**. Implicit cache flag **True**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** Chutes (`chutes/fp8`); fp8; input 0.039, output 1.25, cache-read 0.0039. 

**Cheapest full-precision alternative:** DeepInfra (`deepinfra/bf16`); bf16; input 0.15, output 1.875, cache-read 0.0375

**Reasoning:** mandatory=False; default effort=xhigh; supported efforts=xhigh, medium, low, none. Disable optional reasoning for the quoted budget; otherwise add billed reasoning separately.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $1.32–$1.58 | $1.17–$1.41 |
| core300300 | $0.40–$0.49 | $0.36–$0.43 |
| cat1000 | $0.47–$0.56 | $0.08–$0.10 |
| cat5000 | $2.34–$2.81 | $0.42–$0.51 |

### Qwen: Qwen3.8 2.4T A95B

Model ID: `qwen/qwen3.8-2.4t-a95b`. [Endpoint evidence](https://openrouter.ai/api/v1/models/qwen/qwen3.8-2.4t-a95b/endpoints).

**Chosen:** SiliconFlow (`siliconflow/fp8`); fp8; input 2, output 6, cache-read 0.25. Context **1,048,576**; JSON **yes**; structured output **yes**. Implicit cache flag **True**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** Novita (`novita`); unknown; input 2, output 6, cache-read 0.25. Precision unknown; flag for interpretation.

**Cheapest full-precision alternative:** none advertised among eligible endpoints; unknown routes are not proof of full precision.

**Reasoning:** mandatory=True; default effort=xhigh; supported efforts=xhigh, medium, low. Set low; upper cost includes 512 extra tokens/request.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $16.27–$22.59 | $8.83–$13.67 |
| core300300 | $4.91–$6.82 | $2.69–$4.15 |
| cat1000 | $22.18–$29.69 | $3.09–$6.78 |
| cat5000 | $110.94–$148.49 | $15.40–$33.84 |

For the raw cheapest route above (precision caveat applies):

| Workload | Without caching | With caching |
|---|---:|---:|
| full1000 | $16.27–$22.59 | $8.83–$13.67 |
| core300300 | $4.91–$6.82 | $2.69–$4.15 |
| cat1000 | $22.18–$29.69 | $3.09–$6.78 |
| cat5000 | $110.94–$148.49 | $15.40–$33.84 |

### Qwen: Qwen3.8 Max (0902)

Model ID: `qwen/qwen3.8-max-0902`. [Endpoint evidence](https://openrouter.ai/api/v1/models/qwen/qwen3.8-max-0902/endpoints).

**Chosen:** Alibaba (`alibaba`); unknown; input 2, output 6, cache-read 0.25. Context **1,000,000**; JSON **yes**; structured output **yes**. Implicit cache flag **False**; cache write **2.5**.

**Raw cheapest eligible route:** Alibaba (`alibaba`); unknown; input 2, output 6, cache-read 0.25. Precision unknown; flag for interpretation.

**Cheapest full-precision alternative:** none advertised among eligible endpoints; unknown routes are not proof of full precision.

**Reasoning:** mandatory=True; default effort=xhigh; supported efforts=xhigh, high, medium, low, minimal. Set low; upper cost includes 512 extra tokens/request.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $16.27–$22.59 | $9.45–$14.41 |
| core300300 | $4.91–$6.82 | $2.87–$4.37 |
| cat1000 | $22.18–$29.69 | $3.13–$6.83 |
| cat5000 | $110.94–$148.49 | $15.60–$34.09 |

### Qwen: Qwen3.8 Max Prime

Model ID: `qwen/qwen3.8-max-prime`. [Endpoint evidence](https://openrouter.ai/api/v1/models/qwen/qwen3.8-max-prime/endpoints).

**Chosen:** Alibaba (`alibaba`); unknown; input 4, output 12, cache-read 0.5. Context **1,000,000**; JSON **yes**; structured output **yes**. Implicit cache flag **True**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** Alibaba (`alibaba`); unknown; input 4, output 12, cache-read 0.5. Precision unknown; flag for interpretation.

**Cheapest full-precision alternative:** none advertised among eligible endpoints; unknown routes are not proof of full precision.

**Reasoning:** mandatory=True; default effort=xhigh; supported efforts=xhigh, high, medium, low, minimal. Set low; upper cost includes 512 extra tokens/request.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $32.54–$45.19 | $17.67–$27.34 |
| core300300 | $9.83–$13.63 | $5.37–$8.29 |
| cat1000 | $44.36–$59.38 | $6.17–$13.55 |
| cat5000 | $221.88–$296.97 | $30.80–$67.68 |

### Qwen: Qwen3.8 Flash

Model ID: `qwen/qwen3.8-flash`. [Endpoint evidence](https://openrouter.ai/api/v1/models/qwen/qwen3.8-flash/endpoints).

**Chosen:** Alibaba (`alibaba/us-east-1`); unknown; input 0.15, output 0.47, cache-read 0.016. Context **1,000,000**; JSON **yes**; structured output **yes**. Implicit cache flag **True**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** Alibaba (`alibaba/us-east-1`); unknown; input 0.15, output 0.47, cache-read 0.016. Precision unknown; flag for interpretation.

**Cheapest full-precision alternative:** none advertised among eligible endpoints; unknown routes are not proof of full precision.

**Reasoning:** mandatory=False; default effort=unspecified; supported efforts=unspecified. Disable optional reasoning for the quoted budget; otherwise add billed reasoning separately.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $1.24–$1.49 | $0.67–$0.80 |
| core300300 | $0.37–$0.45 | $0.20–$0.24 |
| cat1000 | $1.66–$2.00 | $0.20–$0.24 |
| cat5000 | $8.32–$9.99 | $1.01–$1.21 |

### Qwen: Qwen3.8 Omni Flash

Model ID: `qwen/qwen3.8-omni-flash`. [Endpoint evidence](https://openrouter.ai/api/v1/models/qwen/qwen3.8-omni-flash/endpoints).

**Chosen:** Alibaba (`alibaba`); unknown; input 0.15, output 0.47, cache-read 0.016. Context **1,000,000**; JSON **yes**; structured output **yes**. Implicit cache flag **True**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** Alibaba (`alibaba`); unknown; input 0.15, output 0.47, cache-read 0.016. Precision unknown; flag for interpretation.

**Cheapest full-precision alternative:** none advertised among eligible endpoints; unknown routes are not proof of full precision.

**Reasoning:** mandatory=False; default effort=unspecified; supported efforts=unspecified. Disable optional reasoning for the quoted budget; otherwise add billed reasoning separately.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $1.24–$1.49 | $0.67–$0.80 |
| core300300 | $0.37–$0.45 | $0.20–$0.24 |
| cat1000 | $1.66–$2.00 | $0.20–$0.24 |
| cat5000 | $8.32–$9.99 | $1.01–$1.21 |

### DeepSeek: DeepSeek V4.1 Flash

Model ID: `deepseek/deepseek-v4.1-flash`. [Endpoint evidence](https://openrouter.ai/api/v1/models/deepseek/deepseek-v4.1-flash/endpoints).

**Chosen:** Morph (`morph/fp8`); fp8; input 0.044, output 0.383, cache-read 0.004. Context **1,048,576**; JSON **yes**; structured output **yes**. Implicit cache flag **True**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** OpenInference (`open-inference/fp4`); fp4; input 0.0099, output 0.917, cache-read 0.00747. 4-bit route flagged; prefer chosen route for baseline fidelity.

**Cheapest full-precision alternative:** none advertised among eligible endpoints; unknown routes are not proof of full precision.

**Reasoning:** mandatory=False; default effort=high; supported efforts=max, high, low, none. Disable optional reasoning for the quoted budget; otherwise add billed reasoning separately.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $0.58–$0.70 | $0.41–$0.49 |
| core300300 | $0.18–$0.21 | $0.13–$0.15 |
| cat1000 | $0.50–$0.59 | $0.06–$0.07 |
| cat5000 | $2.48–$2.98 | $0.30–$0.35 |

For the raw cheapest route above (precision caveat applies):

| Workload | Without caching | With caching |
|---|---:|---:|
| full1000 | $0.87–$1.04 | $0.86–$1.03 |
| core300300 | $0.27–$0.32 | $0.26–$0.32 |
| cat1000 | $0.14–$0.16 | $0.11–$0.13 |
| cat5000 | $0.69–$0.82 | $0.55–$0.66 |

### Z.ai: GLM 5.3

Model ID: `z-ai/glm-5.3`. [Endpoint evidence](https://openrouter.ai/api/v1/models/z-ai/glm-5.3/endpoints).

**Chosen:** Baidu (`baidu/fp8`); fp8; input 0.28, output 0.88, cache-read 0.052. Context **1,048,576**; JSON **yes**; structured output **yes**. Implicit cache flag **True**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** Wafer (`wafer/us`); fp4; input 0.0699, output 1.4, cache-read 0.0689. 4-bit route flagged; prefer chosen route for baseline fidelity.

**Cheapest full-precision alternative:** none advertised among eligible endpoints; unknown routes are not proof of full precision.

**Reasoning:** mandatory=True; default effort=max; supported efforts=max, high, low. Set low; upper cost includes 512 extra tokens/request.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $2.31–$3.23 | $1.34–$2.06 |
| core300300 | $0.70–$0.97 | $0.41–$0.63 |
| cat1000 | $3.11–$4.18 | $0.62–$1.19 |
| cat5000 | $15.54–$20.90 | $3.09–$5.96 |

For the raw cheapest route above (precision caveat applies):

| Workload | Without caching | With caching |
|---|---:|---:|
| full1000 | $1.62–$2.66 | $1.62–$2.66 |
| core300300 | $0.50–$0.81 | $0.49–$0.81 |
| cat1000 | $0.81–$1.69 | $0.80–$1.68 |
| cat5000 | $4.06–$8.46 | $4.01–$8.39 |

### MoonshotAI: Kimi K3

Model ID: `moonshotai/kimi-k3`. [Endpoint evidence](https://openrouter.ai/api/v1/models/moonshotai/kimi-k3/endpoints).

**Chosen:** Morph (`morph/fp8`); fp8; input 1.15, output 14.626, cache-read 0.324. Context **1,048,576**; JSON **yes**; structured output **yes**. Implicit cache flag **True**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** Sail Research (`sail-research/fp4/us`); fp4; input 0.23, output 11, cache-read 0.115. 4-bit route flagged; prefer chosen route for baseline fidelity.

**Cheapest full-precision alternative:** none advertised among eligible endpoints; unknown routes are not proof of full precision.

**Reasoning:** mandatory=False; default effort=max; supported efforts=max, high, low, none. Disable optional reasoning for the quoted budget; otherwise add billed reasoning separately.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $19.25–$23.09 | $15.74–$18.88 |
| core300300 | $5.87–$7.05 | $4.82–$5.79 |
| cat1000 | $13.09–$15.71 | $4.08–$4.90 |
| cat5000 | $65.52–$78.63 | $20.43–$24.51 |

For the raw cheapest route above (precision caveat applies):

| Workload | Without caching | With caching |
|---|---:|---:|
| full1000 | $11.00–$13.19 | $10.51–$12.61 |
| core300300 | $3.38–$4.05 | $3.23–$3.88 |
| cat1000 | $2.86–$3.44 | $1.61–$1.93 |
| cat5000 | $14.36–$17.23 | $8.08–$9.69 |

### OpenAI: GPT-6 Luna

Model ID: `openai/gpt-6-luna`. [Endpoint evidence](https://openrouter.ai/api/v1/models/openai/gpt-6-luna/endpoints).

**Chosen:** OpenAI (`openai/flex`); unknown; input 0.05, output 0.25, cache-read 0.005. Context **1,050,000**; JSON **yes**; structured output **yes**. Implicit cache flag **False**; cache write **0.0625**.

**Raw cheapest eligible route:** OpenAI (`openai/flex`); unknown; input 0.05, output 0.25, cache-read 0.005. Precision unknown; flag for interpretation.

**Cheapest full-precision alternative:** none advertised among eligible endpoints; unknown routes are not proof of full precision.

**Reasoning:** mandatory=False; default effort=medium; supported efforts=max, xhigh, high, medium, low, none. Disable optional reasoning for the quoted budget; otherwise add billed reasoning separately.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $0.50–$0.59 | $0.32–$0.38 |
| core300300 | $0.15–$0.18 | $0.10–$0.12 |
| cat1000 | $0.56–$0.67 | $0.07–$0.08 |
| cat5000 | $2.79–$3.35 | $0.34–$0.40 |

### Anthropic: Claude Haiku 5.5

Model ID: `anthropic/claude-haiku-5.5`. [Endpoint evidence](https://openrouter.ai/api/v1/models/anthropic/claude-haiku-5.5/endpoints).

**Chosen:** Google (`google-vertex/global`); unknown; input 0.1, output 0.5, cache-read 0.01. Context **1,000,000**; JSON **yes**; structured output **yes**. Implicit cache flag **False**; cache write **0.125**.

**Raw cheapest eligible route:** Google (`google-vertex/global`); unknown; input 0.1, output 0.5, cache-read 0.01. Precision unknown; flag for interpretation.

**Cheapest full-precision alternative:** none advertised among eligible endpoints; unknown routes are not proof of full precision.

**Reasoning:** mandatory=False; default effort=medium; supported efforts=max, xhigh, high, medium, low, none. Disable optional reasoning for the quoted budget; otherwise add billed reasoning separately.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $0.99–$1.19 | $0.64–$0.77 |
| core300300 | $0.30–$0.36 | $0.19–$0.23 |
| cat1000 | $1.12–$1.34 | $0.14–$0.16 |
| cat5000 | $5.58–$6.69 | $0.67–$0.81 |

### Anthropic: Claude Sonnet 5.5

Model ID: `anthropic/claude-sonnet-5.5`. [Endpoint evidence](https://openrouter.ai/api/v1/models/anthropic/claude-sonnet-5.5/endpoints).

**Chosen:** Google (`google-vertex/global`); unknown; input 2, output 10, cache-read 0.1. Context **1,000,000**; JSON **yes**; structured output **yes**. Implicit cache flag **False**; cache write **2.5**.

**Raw cheapest eligible route:** Google (`google-vertex/global`); unknown; input 2, output 10, cache-read 0.1. Precision unknown; flag for interpretation.

**Cheapest full-precision alternative:** none advertised among eligible endpoints; unknown routes are not proof of full precision.

**Reasoning:** mandatory=True; default effort=high; supported efforts=max, xhigh, high, medium, low. Set low; upper cost includes 512 extra tokens/request.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $19.81–$28.89 | $12.35–$19.94 |
| core300300 | $6.00–$8.74 | $3.77–$6.06 |
| cat1000 | $22.30–$31.88 | $1.62–$7.06 |
| cat5000 | $111.56–$159.47 | $8.04–$35.24 |

### Qwen: Qwen3.5 397B A17B

Model ID: `qwen/qwen3.5-397b-a17b`. [Endpoint evidence](https://openrouter.ai/api/v1/models/qwen/qwen3.5-397b-a17b/endpoints).

**Chosen:** DeepInfra (`deepinfra/fp8`); fp8; input 0.45, output 3, cache-read 0.22. Context **262,144**; JSON **yes**; structured output **yes**. Implicit cache flag **True**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** DeepInfra (`deepinfra/fp8`); fp8; input 0.45, output 3, cache-read 0.22. 

**Cheapest full-precision alternative:** none advertised among eligible endpoints; unknown routes are not proof of full precision.

**Reasoning:** mandatory=False; default effort=unspecified; supported efforts=unspecified. Disable optional reasoning for the quoted budget; otherwise add billed reasoning separately.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $5.12–$6.14 | $4.14–$4.97 |
| core300300 | $1.56–$1.87 | $1.26–$1.52 |
| cat1000 | $5.04–$6.05 | $2.53–$3.04 |
| cat5000 | $25.22–$30.26 | $12.66–$15.19 |

### Meta: Llama 4 Maverick

Model ID: `meta-llama/llama-4-maverick`. [Endpoint evidence](https://openrouter.ai/api/v1/models/meta-llama/llama-4-maverick/endpoints).

**Chosen:** Parasail (`parasail/fp8`); fp8; input 0.35, output 1, cache-read 0.17. Context **524,288**; JSON **yes**; structured output **yes**. Implicit cache flag **True**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** DigitalOcean (`digitalocean`); unknown; input 0.1875, output 0.6525, cache-read 0.05. Precision unknown; flag for interpretation.

**Cheapest full-precision alternative:** none advertised among eligible endpoints; unknown routes are not proof of full precision.

**Reasoning:** mandatory=False; default effort=unspecified; supported efforts=unspecified. Disable optional reasoning for the quoted budget; otherwise add billed reasoning separately.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $2.80–$3.36 | $2.04–$2.45 |
| core300300 | $0.85–$1.02 | $0.62–$0.74 |
| cat1000 | $3.88–$4.66 | $1.92–$2.30 |
| cat5000 | $19.41–$23.29 | $9.58–$11.50 |

For the raw cheapest route above (precision caveat applies):

| Workload | Without caching | With caching |
|---|---:|---:|
| full1000 | $1.60–$1.93 | $1.02–$1.22 |
| core300300 | $0.49–$0.58 | $0.31–$0.37 |
| cat1000 | $2.08–$2.50 | $0.58–$0.70 |
| cat5000 | $10.41–$12.50 | $2.91–$3.49 |

### Mistral: Mistral Large 3 2512

Model ID: `mistralai/mistral-large-2512`. [Endpoint evidence](https://openrouter.ai/api/v1/models/mistralai/mistral-large-2512/endpoints).

**Chosen:** Mistral (`mistral/zdr`); unknown; input 0.5, output 1.5, cache-read 0.05. Context **262,144**; JSON **yes**; structured output **yes**. Implicit cache flag **True**; cache write **0** (not advertised; ordinary input used).

**Raw cheapest eligible route:** Mistral (`mistral/zdr`); unknown; input 0.5, output 1.5, cache-read 0.05. Precision unknown; flag for interpretation.

**Cheapest full-precision alternative:** none advertised among eligible endpoints; unknown routes are not proof of full precision.

**Reasoning:** mandatory=False; default effort=unspecified; supported efforts=unspecified. Disable optional reasoning for the quoted budget; otherwise add billed reasoning separately.

| Workload | Without caching | With warm-prefix caching |
|---|---:|---:|
| full1000 | $4.07–$4.88 | $2.16–$2.59 |
| core300300 | $1.23–$1.47 | $0.66–$0.79 |
| cat1000 | $5.55–$6.65 | $0.64–$0.76 |
| cat5000 | $27.73–$33.28 | $3.17–$3.80 |

## Recommended sets and totals

**Core budget set:** core300 + cat-1k for these nine: GPT-OSS-120B, Gemma-4-31B, Qwen3.8-27B, Qwen3.8-2.4T-A95B, DeepSeek V4.1 Flash, GLM-5.3, GPT-6 Luna, Claude Haiku 5.5, Claude Sonnet 5.5. This covers dense/MoE, several open families, and two proprietary reference families. Kimi is held for the full set because of output-token cost.

**Full set:** full-1k + cat-5k for all priced models except duplicate Max 0902, Max Prime, and Omni Flash serving variants: 16 models. No separate core300 or cat-1k rerun charged.

| Set | Uncached token estimate | Warm-prefix estimate |
|---|---:|---:|
| Core | $65.19–$89.59 | $15.64–$30.12 |
| Full | $488.33–$638.68 | $141.03–$221.93 |

A $20–40 core allocation should be treated as a hard spend envelope, not a requirement to spend the entire amount. Compare the upper token estimate above with the envelope; reserve 20% for retries/tokenizer variance beyond the modeled range. If it exceeds the envelope without caching, make cache setup a prerequisite or drop the 2.4T/Sonnet pair from cat before starting. Cached totals are conditional, not a promised bill.

## 24k taxonomy stress scenario

Replace the measured 10,921-token shared prefix with exactly 24,000 base tokens; retain the measured varying suffix/output and the same 1.0–1.2× range. This protects against a different prompt version or tokenizer materially beyond the planning margin.

| Set | Uncached | Warm-prefix caching |
|---|---:|---:|
| Core | $126.44–$163.09 | $23.48–$39.53 |
| Full | $970.36–$1217.11 | $236.20–$336.12 |

Funding/payment fees, tax, model retries, invalid-JSON retries, and provider-side schema serialization are excluded. No claimed runtime pass or accuracy evidence. Before spending, refresh endpoint availability/prices and enforce a per-model dollar cap.

## Reproducibility notes

Public GET snapshots were held temporarily outside the checkout; the report embeds selected endpoint metadata and direct API links. Local inputs were not uploaded. Input hashes for the static benchmark files:

- `full.jsonl` SHA-256 `25f7d2e53b9541079bd81923fbce9083a8d3088a7f43b201bfd3b45c32f3f228`
- `core300.jsonl` SHA-256 `b1c2e7bda1f87242a0dd40553c667269054d22f15f9d88db0a4c24a36295e4e1`
- `cat.jsonl` SHA-256 `a9467b499da744a4dfbecdbef7dea1635fad8dbcb58319d694fb6b73725ac029`
- `prompt.json` SHA-256 `526ac5e55f0dc8fa5d16ca4faa8b2e54580b287a8aaf9252c98dde91008d6de9`
