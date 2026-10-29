# Multi-turn categorization export: stopped at documentation gate

Checked Together's official documentation on 2026-10-29 before changing the
exporter or reading/exporting source data. The requested all-assistant-loss gate
could not be satisfied for the configured Qwen3.5 models.

Source: https://docs.together.ai/docs/fine-tuning/reasoning

> When fine-tuning reasoning models on conversational data, only the last assistant message is trained on by default.

That page explicitly lists both `Qwen/Qwen3.5-4B` and `Qwen/Qwen3.5-9B` as
reasoning fine-tuning models. It recommends splitting multi-turn conversations
into separate examples ending at each assistant response. This loses the desired
taxonomy-prefix amortization. The generic conversational-data section at
https://docs.together.ai/docs/fine-tuning/data-preparation describes assistant-only
loss, but the reasoning-specific exception prevents treating that as confirmation
that every assistant response trains for these models.

The merged `src/finlab/train/together.py` configures these Qwen3.5 model IDs and
`train_on_inputs='auto'`. The exporter uses the local Qwen3.5-4B tokenizer with
thinking disabled; a tokenizer rendering option does not establish the hosted
trainer's loss-mask behavior. No provider override or change of model was assumed.

Per the user's explicit stop condition, no multi-turn export was produced and
`export_llm_cat_sft.py` was not changed. Existing v4 and round-1 v5 data were not
opened or modified. New chats, labeled rows and added tokens: zero; combined
train/val totals, maximum chat length, leakage assertions and 20-turn inspection
were not recomputed. No new samples are available. Round-1 numbers in the prior
report are historical and do not establish acceptance of the requested revision.

To proceed, obtain provider confirmation of an all-assistant loss-mask setting
for these exact model IDs and non-reasoning conversation shape, or authorize a
different training representation/model. No tests, suites, inference, uploads,
or private paths were accessed.

Git setup: the requested feature branch was occupied by another worktree, so
this checkout used `impl/llm-cat-sft-multiturn` from the same remote feature head.
Merged origin/main; the sole conflict in notebook/timeline.md was resolved by
retaining both append-only entries. Publication targets the requested feature
branch without force; no merge to main.
