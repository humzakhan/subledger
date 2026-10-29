# Gas-station to apparel investigation

V0 has 12 gas-station → fashion_and_apparel_store errors. Five fictional
statement descriptors from the frozen cohort are:

| Descriptor | Largest positive apparel fragments (weighted contributions) |
|---|---|
| `DEBIT Valero | TAFT TX` | `aft` .268, `ft ` .233, `o | ` .149 |
| `DEBIT Valero` | `bit ` .160, `bit` .155, `deb` .152, `vale` .145 |
| `DEBIT Valero TERM 330972 | MISSION TX` | `ion` .155, `ion ` .140, `| m` .121 |
| `POS Tom Thumb STORE #7005 | Cottondale FL` | `dal` .185, `pos ` .135, ` to` .132 |
| `DEBIT Valero TERM 115563 | Laredo TX` | `do ` .256, `o tx` .108, ` tx` .104 |

Cause: character-feature generalization and incidental descriptor fragments;
no feature-column or class-index bug was found in source review. The 120k
reservoir contains 4,845 gas and 5,192 apparel rows. All ten retained descriptors
containing Valero are correctly labeled gas_station and explicitly include
“Gas Station”; Tom Thumb has zero retained rows. There is no observed train-side
Valero-to-apparel label corruption to fix. This is a targeted diagnosis, not a
complete audit of the 120k labels.

Gold caveat: the inspected Valero parents have original/proposed gas_station and
source gas_station categories. Tom Thumb parent 11762379 has original convenience_store,
source convenience_store, and proposed gas_station via brand-identity mapping.
That label is ambiguous; apparel is unsupported either way. Frozen gold is
unchanged, and a brand-level model audit is not independent human gold review.

Split caveat: the ten retained “Valero Gas Station” examples have null chain IDs,
whereas unseen-chain bare Valero parents have alias:valero. The exact v0 loader
excludes declared identities, not all semantic aliases. Both runs retain this
limitation to preserve requested sample identity; do not interpret the slice as
perfectly brand-disjoint. No holdout-derived mapping or descriptor rule is added.

Reproduction: `categorizer_encoder_audit.py` uses the hash-bound local v0 bundle,
the frozen cohort, shared training loader, and weighted n-gram coefficients.
Parent evidence was read only from fictional `merchant_parents.jsonl`.
