# Chain list generation prompt (rc3 step 6b)

Committed before generation. The resulting `chain_list.jsonl` is generated once and
must not be edited after its cross-validation hit rate is seen.

Category ids (exact, from `docs/category-guide.md` / `experiments/real-extract/profile_contract.py`
`CATEGORY_KEYS`, 23 classes): income, internal_transfer, credit_card_payment, groceries,
dining_coffee, transportation, fuel, shopping_retail, housing, utilities_telecom,
subscriptions_software, entertainment, travel, health_pharmacy, personal_care, education,
insurance, fees_interest, government_taxes, gifts_donations, professional_services,
cash_atm, other.

Guide rules to respect: bars/pubs/nightclubs are entertainment; restaurants, cafes and
prepared-food delivery are dining_coffee; Uber Eats/DoorDash/SkipTheDishes are dining_coffee;
Uber/Lyft rides are transportation; parking and transit are transportation; fuel purchases
are fuel (gas-station convenience stores flagged ambiguous); airfare and hotels are travel;
telecom, internet, energy, water are utilities_telecom; Costco, Walmart, Amazon, Target,
Shoppers/Rexall (pharmacy plus general merchandise), Canadian Tire, Dollarama etc. that sell
across categories are flagged ambiguous with their most common category.

Task. From world knowledge only (no real statement data, no private data), list chain
brands and merchants that commonly appear on Canadian (including Quebec, with French names
and accents-stripped forms) and US bank and credit-card statements. Cover: grocery,
restaurants and fast food, coffee, bars, gas, pharmacy, clothing and general retail,
big-box, home improvement, electronics, pets, telecom, internet, utilities, insurance,
transit, rail, airlines, car rental, hotels, travel agencies, streaming and subscriptions,
software and cloud, gaming, ride-hailing and delivery, banks and bank fees, government
(CRA, Revenu Quebec, SAAQ, Service Canada, Hydro-Quebec, municipal, IRS, DMV, USPS),
charities and non-profits, fitness, personal care, education, medical and dental chains,
professional services, housing (property management, real estate), cinemas and events.

For each brand output: brand name; 1-4 common statement descriptor variants as they appear
on statements (uppercase tokens, processor prefixes such as SQ *, TST*, PAYPAL *, PP*,
AMZN Mktp, store numbers and city fields stripped); one category id from the 23; an
`ambiguous` flag (true when the brand sells across categories or the category depends on
the transaction); and country list (CA, US or both). Do not invent brands; omit
payment processors with no underlying merchant. One category per brand. Target 1,500 to
3,000 brands, no duplicate brands.

Output schema, one JSON object per line:
{"brand","variants":[...],"category","ambiguous":bool,"country":["CA","US"]}
