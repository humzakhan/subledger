# Real-anchored variants

`variants.py` builds fictional `statement-truth-3` records from work-split PDF
extractions only. It joins the local category labels through ledger source-row
references and never opens holdout extraction files.

Each seed is SHA-256 of the master seed, `variant`, source statement ID, and
variant index. Sidecars record the seed, source ID, tier, and fictional knobs.
Names, addresses, and account numbers are replaced. Descriptor token lengths,
casing, separators, and number placement are retained while merchant text is
rewritten within its category. Amounts use log-normal jitter, keep their sign
and cent ending, and fail if over 20% remain unchanged. Dates shift by weeks
around a month shift, preserving weekdays and period length. Row edits are
bounded to 10%, drawn from the source category mix; account sections remain.

Truth is rendered and checked by the unchanged extractor and validator using a
private-only staging manifest. Outputs are tier `private-mix` under
`private/real-v1/variants/`; no public-tier copy is made. Record seeds are
repeatable, while PDF bytes depend on renderer and font versions. Passing these
checks would show template compatibility, not bank authenticity or model
quality on the holdout.
