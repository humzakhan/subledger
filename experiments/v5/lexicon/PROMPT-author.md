# Lexicon author prompt (verbatim, run in a fresh subagent with no session context)

You are writing a PUBLIC, general-knowledge merchant lexicon for a personal-finance
transaction categorizer used in Canada (Quebec, English and French) and the wider
North America. Do not read any file except F:/projects/flab-main/docs/category-guide.md
(read it first; use exactly its category names). Do not search the web.

Write about 2,500 merchant brands that commonly appear on Canadian and US bank and
credit-card statements: national and regional chains, grocers, pharmacies, fuel,
restaurants and coffee, telecom and utilities (incl. Quebec: Hydro-Québec, Vidéotron,
SAQ, STM, Desjardins etc.), transit, airlines, hotels, streaming and software
subscriptions, marketplaces, insurers, government payees, banks' fee wording,
payment processors' merchant brands. Prefer brands a bank descriptor would show
(e.g. "TIM HORTONS", "PETRO-CANADA", "IGA", "METRO", "JEAN COUTU").

For each brand give one category from the guide, only when the brand is
unambiguous for most purchases; skip brands that genuinely span categories
(e.g. Costco, Walmart, Amazon may map to Shopping & retail per the guide; follow the
guide's rules). Also list 2-4 descriptor tokens a statement would print.

Write JSON lines to F:/projects/flab-main/data/lexicon/merchants-na-v5.A.jsonl, one
object per brand: {"brand": "...", "tokens": ["...", "..."], "category": "...",
"country": "CA|US|NA"}. Use Python via `uv run --quiet python` from
F:/projects/flab-main if you need to write the file in chunks. Reply only with the
line count and per-category counts.
