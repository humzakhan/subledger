# Lexicon blind labeller prompt (verbatim, fresh subagent, no session context)

Read F:/projects/flab-main/docs/category-guide.md first and use exactly its category
names. Then read F:/projects/flab-main/data/lexicon/brands-for-B.jsonl: one merchant
brand per line ({"i": n, "brand": "...", "tokens": [...]}). Do not open any other file
and do not search the web.

For each brand, from general knowledge only, give the single category most purchases
from that brand belong to under the guide, or "SKIP" if the brand genuinely spans
categories or you do not know it. Write JSON lines {"i": n, "category": "..."} for
every input line to F:/projects/flab-main/data/lexicon/merchants-na-v5.B.jsonl (use
`uv run --quiet python` from F:/projects/flab-main to write in chunks if needed).
Reply only with the line count and the number of SKIPs.
