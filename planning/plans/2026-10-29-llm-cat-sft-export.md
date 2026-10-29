# Categorization SFT export

- Status: registered before implementation
- Executor: Desktop implementation sub-agent

## Problem and decisions

READY llm-v4-full has no categorization task. Reuse the frozen benchmark
messages builder, system taxonomy and L2/L3 JSON shape with v4.5 train/val only.
Never change the original export or read private inputs. One CPU process,
local cached tokenizer, no new tests or full suites, no training or upload.

## Expected outcomes (pre-registered)

Target 10,000 added train examples and proportional validation, subject to an
approximately 10M added train token budget. The measured system prompt alone is
10,909 tokens, so both targets cannot hold simultaneously. Budget takes priority
unless the user chooses otherwise. Preserve all original train/val messages.
Zero scored benchmark row or merchant/correlation-group overlap; zero added
train/val group overlap. Twenty random examples reviewed for plausibility and
valid taxonomy leaves. Record actual counts, hashes and tokens in a new manifest.

## Procedure and gates

Hash READY manifests, frozen prompt, benchmark and source shards. Bind benchmark
IDs back to source rows to recover identity keys. Exclude connected identity
groups conservatively (including city), then reservoir-sample each permitted
split. Use exact benchmark messages; measure complete chats with Qwen3.5,
thinking disabled. Shuffle together with original rows using seed 20261029.
Publish into a new exclusive directory only after overlap and budget checks.
Commit code/documentation only and push the feature branch; parent owns review.

## Results

User revised the target before generation: about 1,500 packed examples, at most
17M added train tokens, complete examples below 16,000 tokens, training sequence
length raised to 16,384 with no truncation. Exporter uses four labeled
transactions per chat and stops before the train token budget is exceeded.
The original expected outcome above is retained as registered history.

Built `F:/projects/finance-models-data/synthetic/llm-v5-cat-sft` on Desktop.
See [handoff](../reports/2026-10-29-llm-cat-sft-export.md).

## Expected vs actual

| Metric | Revised target | Actual | Result |
| --- | --- | --- | --- |
| Added train examples | about 1,500 | 1,497 | met |
| Added train tokens | <=17M | 16,998,123 | met |
| Largest complete chat | <16,000 | 11,393 | met |
| Benchmark row/group overlap | zero | zero | met |
| Eyeball review | 20 chats | 20 chats / 80 transactions | completed; not verified gold |

No tests, full suite, inference or training ran. Original v4 was unchanged.
Parent independent review remains pending; no merge authorized.
