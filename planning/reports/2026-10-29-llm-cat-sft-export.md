# Fictional categorization SFT export

Built on Humza-Desktop with one CPU process, Python 3.12.14 and the cached
Qwen3.5-4B tokenizer. No weights, inference, private reads, tests or full suites.
Independent parent review pending. Output:
`F:/projects/finance-models-data/synthetic/llm-v5-cat-sft`.

| Split | Added chats | Labeled rows | Added tokens | Combined chats | Combined tokens | Max tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| train | 1,497 | 5,988 | 16,998,123 | 21,501 | 48,942,272 | 11,393 |
| val | 187 | 748 | 2,123,315 | 2,683 | 6,103,734 | 11,391 |

**Training max_seq_length must be 16384. The earlier plan's 8192 truncates these
examples and must not be used. No example was truncated.** Measurements include
the entire Qwen chat template, thinking disabled, no generation prompt.

The exact frozen benchmark system/taxonomy prefix comes through
`finlab.bench.run.messages`. A user instruction wraps four benchmark input objects
and four matching `{l2,l3}` answers in ordered arrays. The current benchmark
scorer consumes individual objects. No inference or scoring code was changed.

All 1,000 cat-1k IDs were bound to hashed v4.5 evaluation source rows. Connected
closure over row IDs, normalized descriptors, repetition groups, merchant/source/
place/chain/audit identities and group_ids (including city) stabilized in five
passes. Excluded 168,152 train and 71,540 val rows; eligible populations were
695,353 and 33,719. Assertions found zero benchmark row overlap, zero connected
benchmark group-key overlap and zero added train/val identity-key overlap.
This is identity-based exclusion, not proof of zero semantic similarity.

Original v4 train/val messages are preserved and shuffled with seed 20261029.
Original holdouts remain in v4. The new manifest records input/tokenizer/generator
hashes, task counts, token totals/maxima and output hashes. Local provenance
sidecars retain selected source IDs and keys. No data artifacts are committed.

Train SHA256: `80638ca4acbd0175bdf0630807d7bcc44f1b8f8a759f478b76f0c04a0e38edda`.
Val SHA256: `bc0d5bd553d3f5888a742ba0f961784370966127e01d01958c0583a65e4e3617`.

## Plausibility read and gaps

Read all 20 seeded random chats in `eyeball-20.jsonl` (80 transactions), including
EN/FR accents, Chinese merchant text, payment wrappers, utilities, subscriptions
and transit. All target leaves/parents were checked during generation. Descriptors
look like merchant/payment strings rather than gibberish. This does not establish
semantic label accuracy: Lindt -> casual_eatery and Showcase ->
hardware_home_and_garden_store remain inherited ambiguities; a Walmart Grocery
Pickup descriptor lacks a city. No sample-driven source repairs were made.

Five sampled transactions:

- PURCHASE WALGREENS PHARMACY | Jerseyville IL -> shopping.pharmacies / pharmacy_and_drug_store
- DEBIT JD Sports | Langhorne PA -> shopping.clothing_and_beauty / fashion_and_apparel_store
- RECURRING PAYMENT MICROSOFT*365 -> digital_services.software_and_media / software_subscription
- PURCHASE RYAN BROS COFFEE STORE #729400 | San Marcos CA -> food_and_drink.coffee_and_beverages / coffee_shop
- ACHAT OAKVILLE UNITED TAXI | Oakville ON -> travel_and_transportation.ground_transport / taxi_or_ride_share_service

V4 retains its declared known defects; its subordinate review-pending manifest is
stale. V4.5 READY supersedes older notes: independent review recorded 1.3% WRONG
and 9.3% MINOR, accepted with MINOR threshold relaxed to 10%. Conservative closure
can change task coverage. No real-bank accuracy or fine-tuning gain is claimed.

Reproduce with `PYTHONPATH=src` using the cached research environment's Python:
`experiments/statement-trial/export_llm_cat_sft.py --tokenizer <local-Qwen-tokenizer>
--output <new-directory-under-synthetic>`. Output must not exist. Inputs are hashed
before use and checked again before publication. Interrupted writes may leave an
incomplete new directory; there is no resume or READY claim for it.

## Round 3: single-turn compact and full prompts (2026-10-29)

This round supersedes round 1's rejected arrays and round 2's blocked multi-turn
proposal. Parent authorized local export/tokenizer execution on Humza-Desktop;
no tests, full suites, inference, uploads or private reads. Independent parent
review remains pending. Existing exports are untouched.

`FT_CAT_SYSTEM_COMPACT` is defined in
`experiments/statement-trial/export_llm_cat_sft.py`:

> Categorize the financial transaction. Return only a JSON object with exactly the keys "l2" and "l3", using the learned taxonomy labels.

COMPACT requires a second benchmark registry variant using this exact constant.
FULL uses the frozen `cat_system` verbatim. The frozen pack has zero categorization
few-shot examples. Both variants use the bench's single-transaction input object
and exactly one assistant `{l2,l3}` object. Registry/runtime behavior is unchanged.
Training samples come from v4.5 train; validation preserves v4.5 val. Per-leaf
reservoirs (400 rows maximum each) feed round-robin L3 allocation. The first 300
training rows use FULL; subsequent distinct rows use COMPACT. Conservative
train-key collisions are removed from validation before assigning its variants.
Counts and L3 histograms are recorded per variant in the manifest.

Token totals use the official local Qwen3.5-4B tokenizer, identical to preflight's
pinned tokenizer/config/template hashes, with `enable_thinking=False` and
`add_generation_prompt=False`. Assistant loss estimates count content tokens
without protocol delimiters, empty think blocks or other template overhead:
all assistant-content tokens except the final assistant's tokens are counted as
lost under the documented default. These are local estimates, not hosted mask
measurements. Combined data retain the original v4 messages unchanged.

Together audit source (checked 2026-10-29):
[Reasoning fine-tuning](https://docs.together.ai/docs/fine-tuning/reasoning).

> only the last assistant message is trained on by default.

> Each assistant message should carry the chain of thought

The page lists both Qwen3.5-4B and 9B. How Together templates Qwen3.5 assistant
messages lacking a `reasoning` field, including insertion of an empty think block:
**not documented** on that page; targeted official-doc search found no additional
specification. Local Hugging Face rendering does not establish hosted behavior.

`bench/LOCAL_RUNTIME.md` records `--chat-template-kwargs` with
`{"enable_thinking":false}`; `bench/models.yaml` likewise sets
`chat_template_kwargs.enable_thinking: false` for both local Qwen variants.
The completed assistant tail is identical with thinking disabled and default
settings; the generation prompt differs: disabled supplies a closed empty think
block while default opens `<think>\n`. Thus the disabled generation prompt matches
the local bench. Hosted template/masking and missing-reasoning handling remain a
mismatch risk requiring provider confirmation before training. No settings changed.

Implementation source was reviewed directly; no independent child review was
started because this task is itself an implementation sub-agent assignment.
The parent's supplied round-3 decision was the advance specification; no separate
pre-registered repository plan was authored before implementation. The report
records this deviation rather than presenting a retrospective plan as preregistered.

### Measured round-3 results

Output: `F:/projects/finance-models-data/synthetic/llm-v5.1-cat-sft`. Status: `BUILT_PENDING_PARENT_REVIEW`.

| Split | Variant | Examples | Tokens | Max tokens |
| --- | --- | ---: | ---: | ---: |
| train | full | 300 | 3,308,065 | 11,045 |
| train | compact | 28,000 | 4,156,839 | 170 |

| val | full | 37 | 407,969 | 11,045 |
| val | compact | 3,494 | 519,308 | 174 |

Combined train: 48,304 examples; 39,409,053 tokens. Added: 7,464,904 tokens.

Combined val: 6,027 examples; 4,907,696 tokens. Added: 927,277 tokens.


Added train is below 10M at one epoch. Validation is proportional (3,531 vs 28,300 chats). Combined train+val: 44,316,749 tokens. Maximum sequence length remains 16384; never truncate.

All 1,000 benchmark IDs bound; connected closure stabilized in five passes. Zero benchmark row overlap, zero benchmark connected-group key overlap, zero added train/val key overlap. Excluded train/val: 168,152 / 71,540. Eligible: 695,353 / 33,719. No validation rows were removed for train-key collisions in this run. Distinct source rows are partitioned across variants. These guards apply to added categorization data; unchanged base-v4 leakage is not newly certified.

| Split | Data | Examples | Multi-assistant examples | Assistant-content tokens | Lost tokens | Lost share |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| train | added | 28,300 | 0 | 630,535 | 0 | 0.0% |
| train | base | 20,004 | 0 | 16,103,336 | 0 | 0.0% |
| train | combined | 48,304 | 0 | 16,733,871 | 0 | 0.0% |
| val | added | 3,531 | 0 | 77,653 | 0 | 0.0% |
| val | base | 2,496 | 0 | 2,004,964 | 0 | 0.0% |
| val | combined | 6,027 | 0 | 2,082,617 | 0 | 0.0% |

Exact completed assistant tail, **identical** for `enable_thinking=False` and default with no reasoning field (the final line has a trailing newline):

```text
<|im_start|>assistant
<think>

</think>

{"l2": "shopping.hobbies_and_gifts", "l3": "musical_instrument_and_pro_audio_store"}<|im_end|>
```

Five seeded samples (fictional; inherited labels, not newly reviewed gold):

```json
{"input": {"descriptor": "PURCHASE NYC GUITAR LESSONS STORE #488126 | Brooklyn NY", "amount": "1389.01", "currency": "USD", "sign": "negative", "date": "2025-05-24", "account_type": "chequing", "country": "US", "language": "en"}, "output": {"l2": "shopping.hobbies_and_gifts", "l3": "musical_instrument_and_pro_audio_store"}}
```
```json
{"input": {"descriptor": "POS HALAL CITY MARKET | Falls Church VA", "amount": "50.98", "currency": "USD", "sign": "negative", "date": "2026-02-26", "account_type": "chequing", "country": "US", "language": "en"}, "output": {"l2": "shopping.food_retail", "l3": "market"}}
```
```json
{"input": {"descriptor": "POS Sparrow Pond Family Campground | Waterford PA", "amount": "51.99", "currency": "USD", "sign": "negative", "date": "2025-06-30", "account_type": "chequing", "country": "US", "language": "en"}, "output": {"l2": "lodging.camping", "l3": "campground"}}
```
```json
{"input": {"descriptor": "DEBIT Ticket King", "amount": "294.3", "currency": "USD", "sign": "negative", "date": "2025-07-09", "account_type": "credit_card", "country": "US", "language": "en"}, "output": {"l2": "arts_and_entertainment.events_and_performance", "l3": "ticket_office_or_booth"}}
```
```json
{"input": {"descriptor": "ACHAT FIRE AND FLOWER | Guelph ON", "amount": "565.27", "currency": "CAD", "sign": "negative", "date": "2025-01-02", "account_type": "credit_card", "country": "CA", "language": "fr"}, "output": {"l2": "health_care.primary_and_specialist", "l3": "medical_service"}}
```

The FIRE AND FLOWER -> medical_service sample is a source-label plausibility concern; no sample-driven repair or semantic-accuracy claim. Parent review should assess it.

Output hashes:

- `eyeball-20.jsonl`: `2c9800d3b8a28749c59f5f8a7641503680cb186e3206b8477d1b2307d57d7b6c`
- `train-categorization-provenance.jsonl`: `2ab0dd15a57aba8d7001c5cd5e914bed6793463a65597674109f47d0dc25eaee`
- `train.jsonl`: `6fa70c6940cdc93a874760a5804efbcd8ea4a7016787eb38ce28e1d11a6d18cb`
- `val-categorization-provenance.jsonl`: `946f68864d7799de32597ff1d9cb3d261f91a9b246e6451259d68365834c4f70`
- `val.jsonl`: `838981225d36103c489cfc6ed7eeb7d0f018f9f829636b839cbba33770e1c97c`

Measured generation-prefix suffixes: disabled `assistant\n<think>\n\n</think>\n\n`; default `assistant\n<think>\n` (each preceded by `<|im_start|>`). A separate local tokenizer rendering confirmed these strings; no inference.
