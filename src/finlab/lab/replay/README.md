# Product replay

Replay measures the product cost of categorization: questions and silent errors
as statement cycles arrive. It is descriptive work evaluation, not a release
verdict or evidence of real performance from fictional smoke runs.

```powershell
python -m finlab.lab.replay --root $WORK_EXPORT --predictions $PREDICTIONS --thresholds 0.5 0.7 0.9 --out $OUT
```

`--root` defaults to the shared real root for user-operated runs. Agents verify
only fictional roots. Inputs use the [evaluate contracts](../evaluate/README.md):
ledger receipt/accounts, category suggestions and review.csv. Mixed splits and
holdout paths are refused through shared `check_split`/`check_path` guards.
Predictions are JSONL `{txn_id, category, confidence}` for reviewed rows only;
missing/unknown categories abstain, confidence must be numeric in [0,1]. Without
predictions all model stacks behave like memory+rules. No inference is launched.

```python
from finlab.lab.replay import replay
# predictor receives a source row without gold, returns the JSONL record shape.
replay(predictor, predictor_version='immutable-predictor-version',
       root=work_export, out=output)
```

Each stack starts empty. Order is ISO cycle close (`cycle_id`), `statement()`
identity for tied closes, then ISO `sort_date` and original ledger order for tied
transactions. This models statement arrival, not a global transaction-date sort.
Memory is shared across accounts within a stack, keyed by the existing normalized
raw-description `merchant_key`; it is exact, not semantic merchant resolution.
Empty keys are never remembered. Memory precedes generic rules (the shared
`no_ml` rule branch with historical gold lookup disabled), then mapped model
category at confidence >= threshold, then ASK. ASK learns the reviewed gold
immediately, including later rows in the same cycle. Auto-answers never teach or
correct memory. A wrong remembered answer is also a silent error. Gold comes
only from the reviewed adapter (`reviewed=yes`); unreviewed rows are counted for
coverage but do not participate, ask, or teach memory.

Default stacks are memory+rules, memory+rules+model at .5/.7/.9, and
ask_everything. The latter deliberately bypasses memory/rules and asks every
reviewed row. First-time questions mean no earlier reviewed transaction had
that key; repeats mean an earlier transaction did, even if it was auto-answered.
Repeat questions can thus follow a previous auto-answer or an unusable empty key,
not solely a failure to recall a previous user answer.

Each cycle reports all/reviewed counts, coverage, questions, automatic answers,
silent errors, first/repeat question counts/shares and cumulative questions.
Overall metrics use reviewed transactions: questions per 100, auto-coverage,
silent errors / automatic answers, mean questions per cycle, and first/repeat
shares of questions. Zero denominators are null. Zero-reviewed cycles remain in
the cycle population. Cycle ordinals expose no dates, account or statement IDs.

The shared bootstrap computes 2,000 seeded cycle-group draws and paired differences
against memory+rules. It resamples observed cycle totals, conditional on realized
memory history; it does not rerun shuffled histories. Longitudinal dependence
limits inference. Fewer than 20 cycles are explicitly insufficient; even larger
samples are descriptive. No per-cycle CI or cumulative-curve CI is claimed.
Silent-error shapes reuse evaluate's allowlisted buckets and suppress counts <5.

report.json and report.md contain aggregates only, input/code hashes, code version,
seed and thresholds. Callable versions are hashed. Errors use a fixed content-free
message. No detailed/private output option exists. Operators must supply a frozen
work-only export and versioned, non-leaking predictions; guards are not OS isolation.
The release gate must not let product replay regress; gate enforcement and the
acceptable question/error tradeoff require a separate agreed release policy.
