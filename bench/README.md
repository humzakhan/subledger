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
finlab bench run --model qwen3.5-4b-base --set core300 --usd-cap 0
finlab bench run --model qwen3.5-9b-base --set full --usd-cap 0
finlab bench run --model claude-sonnet-5.5 --set cat --usd-cap 10
finlab bench score
finlab bench report
```

A model/set log is resumed only with an identical registry/runtime/file identity.
Use distinct model IDs for distinct configurations. Failed calls are completed misses.
A crash may leave a lock or truncated JSONL: inspect it before manual recovery.
Never delete cost reservations when resuming. The hard cap counts conservative
maximum token reservations for every attempt, including failures with unknown billing;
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
lexemes; an empty field-map prediction receives rate 1. Lower error rates are better.
Scalar answers can be calculated, so substring hallucination does not apply to them.
Intervals cluster statement derivatives/repeated merchants, not independent rows.
Categorizer macro-F1 averages gold-supported labels, missing labels are misses.

Data lives exclusively in `F:/projects/finance-models-data/bench/bench-v1`.
The committed manifest records all joint strata (format/language/layout/split/task),
source hashes, seed and nested subset counts. Sampling is proportional largest
remainder, not equal-sized strata; unseen-layout share is explicit in split counts.
Core cannot cover every full joint stratum at 300 rows; zero-quota strata are omitted.
Categorizer is equal by requested split. Two fixed extraction examples come from
train and are used for every model, including categorizer runs. The pack does not
contain a complete category taxonomy; improving that requires a new benchmark version.
Do not compare stub accuracy to model results; report excludes stub runs.

No real/private statements may enter these commands. Resolved paths and private path
segments are rejected before any provider request. Frozen input hashes are verified
at run/score/report time. Do not modify a frozen set in place.
