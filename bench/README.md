# bench-v1 operator guide

Use Python 3.12.14 and uv 0.12.11. Core already includes httpx/PyYAML; lock unchanged.
All commands run from the repository root. No cloud call or model download occurs at freeze.

```powershell
uv sync --frozen --no-dev
finlab bench freeze
finlab bench sanity
finlab bench run --model echo --set core300 --stub --limit 3 --usd-cap 0
```

Fill and independently verify a registry entry before setting `verified: true`.
`base_url` includes `/v1`; loopback addresses are local, all others are cloud.
Local entries require a model file, quantization, runtime version and server PID.
Prices are USD per million tokens. For Together use its OpenAI-compatible URL.
Keys come only from the configured environment variable. Anthropic uses `/messages`.
Choose `output_mode: json_schema` only on endpoints supporting the supplied schema;
otherwise `prompt` explicitly records the fallback. Automatic schema fallback is
avoided because a failed request may already incur cost. Anthropic uses prompt mode.
The field map has dynamic property names: some OpenAI strict-schema endpoints may
reject it; use prompt mode on those endpoints and disclose the difference.

```powershell
finlab bench run --model qwen3.5-4b-instruct --set core300 --usd-cap 0
finlab bench run --model qwen3.5-9b-instruct --set full --usd-cap 0
finlab bench run --model claude-sonnet-5.5 --set cat --usd-cap 10
finlab bench score
finlab bench report
```

A model/set log is resumed only with an identical stable registry/runtime/file identity; server PID, endpoint, key environment name, file location and scheduling deadline are session metadata. Model file hash remains in the stable identity.
Use distinct model IDs for distinct configurations. Retryable exhausted calls are error rows and score as misses; --retry-errors retries them on resume. Non-429 4xx abort without persisting an error prediction row. Successful malformed outputs are parse misses.
A crash may leave a lock or truncated JSONL: inspect it before manual recovery.
Never delete cost reservations when resuming. The hard cap counts conservative
prompt-specific UTF-8 byte token upper bounds plus maximum output token reservations for every attempt, including failures with unknown billing;
actual returned usage is separately logged. Providers with non-token charges or
non-byte tokenizers require a separate verified billing bound before use. No prompt
caching discounts are assumed. Shared settings: temperature 0, seed 20261028,
8192 maximum output tokens, 180s request timeout, three attempts, 1s/2s backoff.
Anthropic cannot accept seed; this is recorded. Concurrency defaults to 1 local/4 cloud.
Run caps are per model/set ledger, not a shared organization account limit.

Row matching is a duplicate-preserving multiset join on account index, exact date,
Decimal amount and NFKC/casefold/whitespace-normalized description. Signs are scored
as fields but not row keys. Field exact match includes value, raw and reason and
penalizes extra paths. Parse/shape failures and missing predictions score zero on
accuracy. Metrics are macro averages over eligible examples. Balance roll is
opening plus signed transactions equals closing, eligible only where gold has all
needed data; no missing amounts are inferred. Hallucination measures unsupported normalized value
lexemes; no emitted non-null values gives an unavailable (null) rate; invalid JSON is excluded. Lower error rates are better.
Scalar answers use strict canonical Decimal parsing (-?(0|[1-9][0-9]*)(.[0-9]+)? with a literal decimal point); finite numeric strings compare by Decimal value, other answers compare exactly. answer_reason is scored separately. Scalar substring hallucination does not apply.
Intervals cluster statement derivatives/repeated merchants, not independent rows.
Categorizer macro-F1 averages gold-supported labels, missing labels are misses.

Data lives exclusively in `F:/projects/finance-models-data/bench/bench-v1`.
The committed manifest records all joint strata (format/language/layout/split/task),
source hashes, seed and nested subset counts. Sampling is proportional largest
remainder, not equal-sized strata; unseen-layout share is explicit in split counts.
Core cannot cover every full joint stratum at 300 rows; zero-quota strata are omitted.
Categorizer is equal by requested split. Two fixed extraction examples come from train, both from one EN PDF layout. Categorizer runs use no few-shots and receive the complete L2/L3 taxonomy from categorizer-v4.5 contracts; schema enums contain every identifier.
Do not compare stub accuracy to model results; report excludes stub runs.

No real/private statements may enter these commands. Resolved paths and private path
segments are rejected before any provider request. Frozen input hashes are verified
at run/score/report time. Do not modify a frozen set in place.

Output extraction is identical across providers (bench-json-1): remove complete <think> blocks, strip Markdown fences, scan the first balanced JSON object respecting quoted strings/escapes, then parse strict JSON. Do not search later objects if the first object is malformed. Strict-JSON-valid measures the original response as one JSON object, before cleanup; extracted validity and schema validity are separate. finish_reason is recorded. All prompts request output only the JSON.

Leaderboard headline extraction accuracy is the unweighted mean of test and test_unseen_layout field exact scores. Both split columns are shown. Unseen evidence covers two layout families only. Incomplete runs are marked unranked and their headline is suppressed.

bench-v1 was re-frozen following independent review before any model/API run; only an earlier three-example echo plumbing run existed and was archived under the Tier A benchmark root.

The registry input limit is a conservative UTF-8-byte token bound (262144), not a claim that the server has that context configured. Verify actual server context fits the full taxonomy prompt before a cat run. Per-call reservations include the complete assembled prompt including schema/taxonomy/shots and a 32-token/message framing bound. Re-verification is required for endpoints whose tokenizer/framing cannot satisfy this byte bound.

Cat context requirement: the complete taxonomy appears once in the system prompt; its schema enums are sent separately only when constrained output is enabled. Across all 5000 frozen cat rows, the maximum assembled prompt is 46,357 characters. Using an explicitly approximate estimate of one Qwen token per three characters plus 128 framing tokens gives 15,581 input tokens; adding the 8,192-token output allowance gives 23,773 tokens. Provision at least a **32,768-token context** in prompt mode. This is an estimate, not a Qwen-tokenizer measurement; constrained-output schema overhead requires additional headroom. Verify tokenizer/server context before production runs. Every gold L2/L3 value in all 5,000 cat rows was checked against its schema enum: zero violations.

Local desktop baseline policy (2026-10-28): installed Qwen3.5 weights are post-trained instruct models, not pretrained Base weights. Thinking is disabled via `chat_template_kwargs.enable_thinking=false` where supported; GPT-OSS uses low reasoning effort. Local-only `request_timeout_s` is bounded at 1,800 seconds (baseline setting 1,200); non-OpenRouter hosted timeout stays 180. `run_order_seed=20261028` shuffles frozen row order deterministically before applying `--limit`; resuming skips completed IDs in the same order. Reduced extraction subsets remain partial/unranked; their sizes and IDs follow the updated time budget below. See LOCAL_RUNTIME.md for measured settings and evidence.

Current local baseline scope: Qwen3.5 4B/9B instruct full runs and the same cat-1k subset (250 per split). Large-model local baselines are deferred to a later OpenRouter task. Versioned ID lists under bench/subsets are checksum-pinned in each run configuration; subset scoring uses only those IDs and includes missing selected rows as misses. Reduced extraction sets remain partial/unranked. An optional local stop_before_epoch stops queueing new examples; requests already in flight or queued finish normally.

OpenRouter campaign: use `--registry bench/openrouter.yaml` and pass an existing restricted credential file with `--key-file`, or set the named key environment variable in memory. No credential contents or key-file path enter run artifacts. Models pin exactly one endpoint and quantization with fallback disabled and a price ceiling; optional reasoning is off and mandatory reasoning is low. Completion caps include reasoning. Usage accounting retains real cost, cache reads/writes and reasoning tokens. The shared `openrouter-budget.sqlite` atomically reserves worst-case uncached/write-priced input plus total completion allowance before each attempt across every model/set/process, then releases only the difference confirmed by returned actual cost. Unknown charges keep their full reservation. Never delete this database or cost journals to resume. The global hard cap is $19.50; model caps are about twice the report's cached upper estimates. Key balance is checked before every run and must remain at least $0.50. Concurrency does not create separate budgets.

Reported seconds/example sum all recorded response latencies (including retries and prior failed rows) and divide by unique attempted examples. Concurrent wall time is a separate quantity. Token distributions use the last recorded result for each example; actual campaign spend includes all known billed attempts.

For OpenRouter, `--usd-cap` is shared across both sets for that model, not independently replenished per set. The campaign coordinator starts with the registry recommended cap; an explicit revised cap is session metadata and may be used after a measured cost projection changes. The $19.50 campaign ceiling remains fixed across all overrides.

After all API runs are quiescent, stable authenticated key-usage snapshots may checkpoint the aggregate debit for the completed reservation prefix. Original reservations and unresolved per-attempt costs are retained; only global admission substitutes the verified account debit, preventing double-counting already settled account exposure. New attempts still reserve their full worst-case cost. For each model, account-covered unresolved charges are bounded by the entire unattributed account balance plus a conservative nano-dollar per attempt rounding allowance; no individual unknown charge is relabeled as zero. New unresolved attempts retain their original reservations. Receipts hash the ledger prefix and numeric account snapshots, never credentials.

OpenRouter requests default to a bounded 600-second HTTP timeout so long structured replies are not cut off by the generic 180-second cloud default. The effective timeout and concurrency are session metadata; output/reasoning token caps and routing remain unchanged.

`--min-interval-s` optionally spaces request starts (0..60 seconds). Spacing stays fixed; capacity-related 429s do not accumulate extra spacing. Retry-After is honored (numeric or HTTP date), with a 10/20-second default on 429. Timing settings are session metadata and do not change prompts or sampling.

The user raised the campaign budget on 2026-10-29: $15 key limit, $14.50 total spend cap, $0.50 balance floor. Finish the original nine API models before adding Sonnet 5.5 core300, then Qwen3.8 2.4T A95B core300 while budget permits. Additional core-only models do not run cat. Historical checkpoints retain their original $9 policy notes.

Sonnet core300 also marks the last shared few-shot assistant message as an explicit cache breakpoint (`cache_shared_fewshot: true`). This caches the fixed examples as well as the system/schema, without changing any message text or role. The variable final user case stays outside the cache boundary. Original nine-model configurations remain unchanged. Cache eligibility and reads/writes are checked from returned smoke usage, following [OpenRouter prompt caching](https://openrouter.ai/docs/guides/best-practices/prompt-caching).

Latest approved override (2026-10-29): $20 key limit, $19.50 total campaign cap, unchanged $0.50 balance floor. Reuse completed Sonnet/Qwen core300 outputs; add Sonnet cat-1k, then Qwen3.8 2.4T cat-1k, then Kimi K3 core300 while the cap allows. All cat runs share the original committed subset. Run identity now retains only the selected set subset reference (including hash); unrelated new sets do not invalidate a completed core run. Existing metadata is normalized the same way for comparison; prompt, sampling, model and selected-data identity remain guarded.

Final wrap-up: local core300 leaderboard rows are scoring-only views of existing full predictions, selected by identical frozen IDs/input/gold/slice/group and carrying source prediction/selection hashes. No derived inference files or new requests are created. Tiers are local baselines, size peers, official popular closed models, large references, and frontier-scale references. The frontier Qwen cat run is partial; Kimi and the proposed additional peers were not run. API inference and polling are stopped by user instruction.
