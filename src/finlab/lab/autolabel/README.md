# Local autolabel

Run on the user's machine with explicit FINLAB_REAL_ROOT and FINLAB_DATA_ROOT.
Only work-only ledger exports are accepted; mixed work/holdout files are refused.
Never upload private evidence without separate authorization. The Claude backend
sends prompts through Claude CLI; it is implemented but was not invoked by the agent.

```
python -m finlab.lab.autolabel run --labeler fake --max-calls 100 --batch 40
python -m finlab.lab.review --queue <lab-root>/autolabel/review.csv
python -m finlab.lab.autolabel import-review <lab-root>/autolabel/review.csv
python -m finlab.lab.autolabel status
python -m finlab.lab.autolabel publish --version v1
```

Stages execute once in order. Batch bounds scheduling (up to 40 groups); each
group receives two independent calls, with one retry for invalid output. Models
are configurable via --model-a/--model-b. The cap includes retries and pair judges.
Cache keys include prompt, guide, evidence, role and model; fake cache is isolated
by frozen contract. Invalid replies are cached unresolved. Cap exhaustion is not
cached, so another run can continue. Snapshot/contract changes require a fresh
autolabel workspace. OS locks serialize writers; JSONL events/cache append with
fsync, derived files replace atomically. A torn append causes fail-closed parsing
and requires operator recovery from backup; it is never silently discarded.

Input limits: 100,000 rows / 64 MiB per input, 1,200 description characters,
100,000 candidates, 180 seconds per Claude invocation, 1 MiB reply parsing.
All CLI results/errors are counts only. Local files contain sensitive evidence.
Review rows are formula-escaped. Audit drafts are blank and require an explicit
category. Audit is seeded weighted sampling without replacement of up to 60
accepted groups. Status counts fully reviewed groups; 3/n is shown only with
zero errors. Correlated weighted groups do not establish a calibrated population CI.

Legacy match candidates are filtered to equal opposite signs, known same currency,
different accounts, wording on both sides and at most three days. Card payments
with two negative ledger signs therefore do not qualify under this task contract.
Ambiguous pairs receive an independent A judgment and remain unresolved; false
labels on those records are placeholders, not reviewed negatives. Category CSV
review does not approve pairs. Edit pairs-review.csv separately with label
true/false and reviewed=yes, then use import-review on that CSV. It includes IDs
only; inspect endpoint evidence locally in transactions.jsonl. The category UI
is not a pair review UI. Unresolved pairs are excluded from the matcher view;
unique auto pairs enter as silver. Pair judgments are advisory label events.

Publication stores immutable payloads under registry/releases/real-gold/vN and
registers categorizer rows as real-gold/vN. Gold means user-reviewed; silver has
weight .3 and reviewed=false, eval_eligible=false. Registry row loading works;
the existing training normalization still refuses unreviewed silver by design.
Explicit silver-training support requires a later training contract change.
Work rows retain work split; do not relabel as train without grouped split design.
Registry manifest is the commit marker; partial publication can be retried with
identical bytes. Never edit released files. Keep this dataset private.
