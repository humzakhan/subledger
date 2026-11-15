# Chain list (rc3 step 6b)

- Generated: 2026-11-14, by Claude (Sonnet 5.5) from world knowledge only; no real statement data was read.
- Prompt: `experiments/rc3/chain_list_prompt.md` (written before generation).
- Category ids: the 23 `CATEGORY_KEYS` in `experiments/real-extract/profile_contract.py` (guide: `docs/category-guide.md`).
- Source: `chain_list_src/*.txt`, compiled by `build_chain_list.py` into `chain_list.jsonl`
  (one JSON object per line: brand, variants, category, ambiguous, country).
- Total: 4034 brands (above the 1,500-3,000 target; includes generic fee/transfer descriptors), 265 ambiguous.
  Countries: CA only 1838, US only 1588, both 608.
- Validation: every category in the guide set; no duplicate brands (normalized); duplicates merged, cross-category
  conflicts resolved by a fixed preference and flagged ambiguous (21 merges).
- Known choices: gyms are personal_care (guide has no fitness class) and flagged ambiguous in most cases;
  H&R Block/TurboTax split professional_services/subscriptions_software; theme parks are entertainment, hotels/airlines travel.

| category | brands | ambiguous |
| --- | --- | --- |
| dining_coffee | 426 | 4 |
| shopping_retail | 421 | 38 |
| subscriptions_software | 278 | 8 |
| entertainment | 262 | 51 |
| travel | 256 | 9 |
| groceries | 252 | 11 |
| professional_services | 246 | 6 |
| education | 245 | 1 |
| utilities_telecom | 219 | 14 |
| gifts_donations | 194 | 1 |
| transportation | 187 | 51 |
| fees_interest | 178 | 2 |
| insurance | 155 | 1 |
| government_taxes | 142 | 1 |
| health_pharmacy | 131 | 21 |
| fuel | 114 | 21 |
| housing | 112 | 2 |
| personal_care | 85 | 20 |
| income | 39 | 2 |
| credit_card_payment | 36 | 0 |
| cash_atm | 21 | 0 |
| internal_transfer | 18 | 0 |
| other | 17 | 1 |

Rule: generated once; never edited after its CV hit rate is seen.
