# Synthetic v5 (fictional only)

`uv run --quiet --extra lab-train python -m finlab.lab.synth5 <command>`.
No network/model inference. Stdout contains aggregate counts/metrics; errors are
content-free. No default data-root discovery. Input paths are explicit. Outputs
are exclusively created (existing datasets are refused). Do not use holdouts.

```powershell
uv run --quiet --extra lab-train python -m finlab.lab.profile build --rows tests/fixtures/lab/diagnose-rows.jsonl --name synth5-fictional --output .synth5-profile.json
uv run --quiet --extra lab-train python -m finlab.lab.synth5 generate --profile .synth5-profile.json --persons 200 --months 12 --seed 20261031 --out .synth5-output
uv run --quiet --extra lab-train python -m finlab.lab.synth5 gate --out .synth5-output
uv run --quiet --extra lab-train python -m finlab.lab.synth5 gate --out .synth5-output --leak tests/fixtures/lab/diagnose-rows.jsonl
uv run --quiet --extra lab-train python -m finlab.lab.synth5 realism --real tests/fixtures/lab/diagnose-rows.jsonl --out .synth5-output --seed 20261031 --report .synth5-report.json
uv run --quiet --extra lab-train python -m finlab.lab.synth5 blind-sample --real tests/fixtures/lab/diagnose-rows.jsonl --out .synth5-output --seed 20261031 --dest .synth5-blind
```

Generation uses independent SeedSequence/PCG64 person streams, person-based 80/20
splits assigned before generation, stable output sorting and a receipt of input,
lexicon, taxonomy, code, lockfile, runtime versions and child spawn keys. Persons
2..1000, months 1..36, product <=10000; <=500k rows per input, 128 MiB per file.
The receipt's runtime versions are the replay pins, not a promise across library
versions. Install through the existing frozen uv.lock and lab-train extra.

Public lexicon: 909 public brands/billers/service descriptors, plus 128 seeded
fictional names. `author_lexicon.py` freezes general-knowledge additions over the
legacy repo inventory; `merchants.sha256` pins the YAML bytes, whose taxonomy
hash is checked on use. Historical brands and illustrative descriptors are
allowed; this is no claim that each spelling was observed on a bank statement.
Generated truncations can be ambiguous. No Claude audit was performed because
this task explicitly forbids Claude/hosted LLM calls. Category-guide overrides
older taxonomy mappings for bars. Mixed retailers map to retail; processors
alone map Other. Pharmacies use the guide's merchant convention, not item-level
knowledge. Public-income/transfer/payment/fee/ATM entries describe services,
not independent retail brands. FX rows use illustrative card boilerplate and
retain the original FX amount/rate in the descriptor; no currency conversion
claim or balance reconciliation is made.

Public priors: [Statistics Canada SHS 2023](https://www150.statcan.gc.ca/n1/daily-quotidien/250521/dq250521a-eng.htm)
reports shelter 32.1%, transportation 15.8%, food 15.7% of consumption. We split
transport into transport 9/fuel 6.8 and food into groceries 10.7/dining 5;
remaining shares in core.py are authored assumptions. Divide expenditure shares
by typical amounts to approximate transaction frequencies, then normalize.
This conversion is a modeling assumption, not a published frequency table.
Dirichlet concentration is 60; observed category counts receive 80% weight and
public frequency priors 20%. Missing features use priors. Housing and payroll
always use authored lognormal public assumptions (medians CAD 1650 and 2800,
log sigma .55); other medians are explicitly listed in core.py. These are
illustrative assumptions, not StatCan amount quantiles. Retained profile amount
quantiles are sampled and jittered +/-15%. All output money is quantized with
Decimal and serialized as strings; housing/payroll never use profile amounts.

**Contract gap:** finlab.profile.v1 has no per-category duplicate ratios, only
aggregate merchant repeat histograms. Exact duplicate matching is therefore
unavailable. The optional `duplicate_ratio_by_category` extension controls the
per-person merchant-reuse probability (default .65), not an exact output ratio.
Recurring merchants are fixed per person. These limits must be resolved before
claiming profile-matched duplicates. Recurring patterns, refunds and both legs
of own transfers/card settlements are emitted; matcher negatives are deliberately
unlinked lookalikes, not human-reviewed real negatives.

Gate exits 1 for flags, 2 for invalid input/output errors, 0 for clean rows.
Positive pairs alone require equal magnitude and opposite *normalized* signs;
negatives intentionally need not meet that condition. Leak checks exempt public
lexicon tokens/spellings only, not fictional long-tail names. Recurring exact
amounts require same merchant/account and exact signed amount 25..35 days apart.
Eight-character overlap is deliberately strict and can flag coincidental public
boilerplate crossing spelling boundaries. Counts are findings, not evidence
that private originals leaked.

Realism reuses the existing five-fold merchant-grouped TF-IDF/LR adversary and
500-draw merchant-cluster bootstrap, one native thread. It balances a seeded
synthetic sample to real count (max 10000), splits the real baseline by whole
statement, masks public names/truncations plus real merchant-key tokens while
retaining known location/processor boilerplate, and appends amount/date shapes.
This heuristic can overmask real keys containing boilerplate; source-asymmetric
mask quality and a saturated real-vs-real baseline weaken interpretation.
Masked AUC threshold is baseline + .10; JS feature thresholds also use the
real-vs-real distances + .10. Missing comparable JS features cannot pass.
Unmasked AUC and full profile comparisons are reported. The JS .10 tolerance
is an explicit provisional convention, not a calibrated statistical cutoff.

Blind output has 100 masked rows and a separate answer key. Below 50 real rows,
real sampling uses replacement and the count metric says so (minimum 10).
Do not interpret a repeated tiny fixture as a valid 100-independent-row human
study. No blind human/Claude accuracy is claimed.
