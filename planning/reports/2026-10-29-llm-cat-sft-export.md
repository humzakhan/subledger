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
