# Step 0 fictional diagnostic smoke run

Run from the repository root after `uv sync --frozen --no-dev --extra lab-train`.
No hosted LLM, private data, or test suite was used.

```
uv run --no-sync python -m finlab.lab.diagnose lexicon --out tests/fixtures/lab/diagnose-lexicon.json
uv run --no-sync python -m finlab.lab.diagnose cv tests/fixtures/lab/diagnose-rows.jsonl
uv run --no-sync python -m finlab.lab.diagnose cv tests/fixtures/lab/diagnose-train.jsonl --dev tests/fixtures/lab/diagnose-dev.jsonl --labels tests/fixtures/lab/diagnose-labels.jsonl
uv run --no-sync python -m finlab.lab.diagnose keys tests/fixtures/lab/diagnose-rows.jsonl --out tests/fixtures/lab/diagnose-merges.json
uv run --no-sync python -m finlab.lab.diagnose matcher-baseline tests/fixtures/lab/diagnose-rows.jsonl --pairs tests/fixtures/lab/diagnose-pairs.jsonl
```

Observed: lexicon 375 entries; 40-row/4-statement CV TF-IDF accuracy .5,
coverage .5, precision at coverage 1; lookup 0 coverage; lexicon .1 coverage
and accuracy, precision 1. CV go=true; separate 10-row dev go=false.
Keys: 40 to 10 groups, .75 compression, purity 1 before/after, zero conflicting
merged groups, 10 sampled merge groups (fewer than requested 30 exist).
Matcher: 2 positives, 4 candidates, recall 1, 2 candidates per positive,
all 4 candidates have the keyword bonus. Real precision is not estimable.

Conventions: accuracy includes abstentions as incorrect; coverage is non-abstained
rows / rows; precision is correct / covered. Each model has its own go calculation;
top-level go uses TF-IDF. Lexicon remaining errors evaluate the lexicon on those
same unseen error rows. Dev scoring uses only explicitly labelled rows, never
learns their labels, and rejects overlapping train/dev statements.

Limitations: v4 sources are not embedded under src/finlab or configs in this
checkout. The v4 scripts refer to external public Overture SQLite data; this tool
never opens that database. The available repo-authored public brand lexicon at
experiments/statement-trial/merchant_lexicon.yaml supplies the baseline instead.
Its older category names use an explicit crosswalk recorded in the artifact;
L3_TO_REAL, category taxonomy and source are hashed. This is not a completed v4
L3 merchant inventory or independent crosswalk audit. Ambiguous mixed retailers,
processors and plain Uber abstain. Lookup uses fold-local, unanimous labels only.

Merchant key v2 is conservative and locality-limited, not universal address parsing.
Uber/Eats, marketplace/Prime, Apple billing/store and Walmart/pharmacy remain
separate services because their purposes differ. Under-merges need merchant
identity gold; `under_merge_proxy` counts remaining punctuation/numeric variants,
not all true missed identities. Same category does not establish shared identity.
Sample files contain descriptors and must remain local for real inputs. The
fixture samples are fictional. No human spot-check or real-data conclusion is claimed.
Matcher bonus marks candidates for ranking but does not relax amount/date guards;
recall measures candidate generation, not selected matches. Amounts must already
use a common currency: the input contract has no FX conversion.
