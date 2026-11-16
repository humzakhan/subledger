# Draft native maps and vendor keys

Run from the repository root with Python 3.12.14 and existing PyYAML:

```powershell
.venv/Scripts/python experiments/opencat/map/prepare.py
.venv/Scripts/python experiments/opencat/map/author.py
.venv/Scripts/python experiments/opencat/map/build.py
```

`prepare.py` is a bounded public setup/inventory utility, never training code.
It uses the generic User-Agent, pins the NSI commit on first retrieval, and
reuses cached evidence on subsequent runs. Delete nothing to update a version:
a new source version should have a separate evidence directory. Cached download
hashes are recorded; current-run consistency is reviewed before handoff. Each
request has a 120-second timeout and a byte cap. No dependency or GPU job runs.

`author.py` enumerates exact native label keys in each versioned YAML. Authoring
families are recorded by rule_id; runtime only uses exact entries and defaults
to U. No new vendor regex overrides are supplied. Tax classifications do not
inherit guide23 vendor guesses. Mixed retailers and broad accounting lines stay
U unless the native label identifies an expense kind. Generic supplies are
Schedule C supplies / T2125 other, with no inventory or capital inference.

`build.Mapper(source).apply(native_label, vendor_raw)` returns all three target
IDs plus rule IDs. Delaware/DC guide23 delegates to unchanged public-map-1 data:
exact legacy payee key, first matching raw uppercase family regex, then canonical
MCC label, then U. The legacy two-token key is reproduced from the narrow source
function rather than importing modules that load unrelated datasets. The YAML
records the original map SHA-256. Its categories and documented exceptions are
preserved. New maps remain draft pending audit, even though the legacy map is frozen.

`build.VendorKeys().vendor_key(vendor_raw)` returns an NSI brand ID for an exact
normalized alias match, otherwise the normalized name. `build.vendor_key` is a
cached convenience API. Normalization folds accents/case, removes punctuation,
legal suffix tokens, standalone/store numbers, trailing attached store numbers,
and SQ/TST/SP/PayPal processor prefixes. No substring or fuzzy brand match is
used. NSI names, language variants, short/official/alternate names and matchNames
supply aliases. Only explicit US/CA/subdivision/worldwide location sets qualify;
geometry-only sets and ambiguous brands are omitted. Equivalent IDs with the
same brand Wikidata entity select the lexicographically first NSI ID. These
choices can merge different merchants and miss truncated descriptors; vendor
disjointness needs audit before splits. Empty normalized names remain empty and
must never become a shared vendor group downstream.

`build.py` opens only the four named unsealed normalized files. It reads Toronto
coverage from label counts, and refuses vendor input for Toronto. The Toronto
NSI rate is deliberately unavailable under the current vendor-reading ban.
Output CSV has exactly the requested fields; `audit_target` in rule_id records
the target stratum. Reservoir selection is bounded by label cardinality, with
one row per source/target/label/U stratum. Selection draws 260 mapped and 40 U
target strata, balances sources and targets, and weights label volumes by square
root. This is a review sample; do not interpret its raw error fraction as an
unbiased corpus estimate. No reviewed answer is inserted into training data.

Outputs: `reports/opencat/s2b-{maps.md,receipt.json,audit-sample.csv}`. Receipt
records source input hashes, coverage, NSI rates and seed. No sealed rows, private
folders, fresh ledgers, evaluation code, baselines, models, or processes are used.

Frozen maps change only through a new version and a new audit.
