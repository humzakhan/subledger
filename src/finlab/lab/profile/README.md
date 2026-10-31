# Aggregate transaction profiles

Local only, work split only. No network calls, raw-row output, persisted models,
merchant names or descriptor tokens. Names are output filenames, never profile
metadata. Input is UTF-8 JSONL with `raw_description`, Decimal-string `amount`,
ISO `txn_date`, `account_type`, `category` (or `gold`), optional `merchant_key`.
Missing merchant keys use `finlab.lab.review.merchant_key`. Non-work rows and
holdout paths are refused. Input errors are content-free.

```powershell
uv run --quiet python -m finlab.lab.profile build --rows fictional.jsonl --name demo
uv run --quiet python -m finlab.lab.profile build --rows work.jsonl --name work --private
uv run --quiet python -m finlab.lab.profile build --rows work.jsonl --name work-summary --private --public-summary --output summary.json
uv run --quiet python -m finlab.lab.profile compare demo.json other.json --format json
uv run --quiet python -m finlab.lab.profile realism --real fictional-a.jsonl --synthetic fictional-b.jsonl --seed 42
```

Build writes `<name>.json` in the current directory, exclusively (no overwrite).
`--private` fixes output to `lab_root()/profiles/`; `--public-summary` permits an
explicit summary destination while retaining the private-source flag. Both modes
use identical suppression. The operator controls filesystem permissions; marking
an artifact private is metadata, not an access-control boundary.

Contract `finlab.profile.v1`: buckets need at least five supporting rows (merchant
repeat buckets need five merchants). Shape ngrams use per-row presence for each
1/2/3-token pattern, letters become A, digits 9, allowlisted ASCII punctuation
survives. Rates suppress both rare numerator and complement. No raw total or
suppressed residual is exported. Quantiles use absolute amounts, nearest lower
order statistic, two significant Decimal digits, at least ten category rows and
five observations on each side. There is no currency conversion or pooling
safety across currencies: supply a single-currency dataset. Directions are
arithmetic signs, not inferred income/expense semantics.

Categories use the review UI's fixed taxonomy (unknown labels become Unknown).
Account types: checking, chequing, savings, credit, credit_card, debit, investment,
loan, unknown. Other values become unknown. Month counts include observed months
only. Province/state suffix matching uses whitespace tokens and case folding.
French accent presence is a lexical proxy, not language identification.
Truncation is share at the modal length only when that length is also the maximum
for the account type; otherwise null. This is a heuristic, not truncation proof.
Recurrence marks both rows of same-merchant, same-account-type, same-sign pairs
25–35 days apart with amounts within max(1 unit, 5% of earlier amount).
Merchant repetition trusts the supplied keys; normalization is not identity proof.

Comparison uses base-2 Jensen-Shannon divergence on retained histograms, absolute
rate deltas, and quantile deltas divided by max absolute endpoint (floor .01).
Top ten ranks those dimensionless values together; they are different metrics,
not calibrated importance. Missing/suppressed features are omitted, never zero
imputed. Empty comparison evidence does not establish a match.

Realism needs the existing `lab-train` extra (scikit-learn). Five shuffled merchant-
grouped folds fit char 2–5 gram TF-IDF and logistic regression independently.
Shared keys stay together across sources. Only pooled out-of-fold AUC and 95%
percentile merchant-cluster bootstrap CI (500 draws) are returned. The CI is
conditional on these fitted folds, not a retraining uncertainty interval.
AUC .5 means indistinguishable by this discriminator; it does not prove realism.
Source confounding, mislabeled merchant groups and insufficient diversity can
invalidate interpretation. No calibration or real-data results are claimed.

Bounds: 64 MiB, 100k rows, 64 KiB lines, 512-character descriptors/keys,
amount exponents -12..15 and magnitude <=1e15, 2m recurrence pair inspections;
realism 50k combined rows, 30k vocabulary features, 300 solver iterations and one
native thread. Exceeding a limit fails closed. Exact histograms and repeated
queries can reveal information despite k suppression: this is not differential
privacy or a formal anonymization guarantee. Review before sharing summaries.

Verification: one temporary fictional end-to-end smoke; no real rows, holdout,
network LLM, full suite, or independent Claude review (explicitly prohibited).

Optional backward-compatible `account_descriptors` extension: canonical families
`card`, `chequing`, `savings`, `unknown` each have character `length` bins (1..80,
80 includes overflow), `tokens` bins (1..32, 32 includes overflow), `column_width`
and `truncation_share`. Bins require k=5 support. Width/share are null unless the
maximum-length frequency and its complement both have k support; maxima above
80 are suppressed. No raw descriptor text is exported. Existing v1 consumers
and profiles without the extension remain supported.
