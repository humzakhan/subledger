# Runbook: replace a categoriser you already have

Train on your own categorised rows and find out whether the result beats the model you use now, on the same
rows. The carve, the lock and the tiers are those of the [real export runbook](real-export-runbook.md).

**Who runs this: the owner, on the owner's machine.** No agent runs a step on real rows, and no agent sees the
export, the comparison file, the project directory or the protected store. Keep them all outside the checkout.
Clear `SUBLEDGER_AGENT` first: the carve of real rows and `eval compare` refuse an agent session.

## 1. The rows

`data carve` reads CSV, Parquet or JSON Lines (`.jsonl`, one flat object on each line). It **moves the file and
deletes the original**, so give it a copy. Amounts must be text in JSON Lines (`"12.50"`), never a JSON fraction.
If the file has no currency column, or its columns have other names, add a mapping file:

```yaml
inputs:
  date: date
  description: raw_description
  amount: {amount_column: amount, currency_const: CAD}
labels: {category: my_label}
```

Name every input of the task in it, and pass it with `--mapping-file` to `data carve` and to `eval compare`.

## 2. The task

Cut by date, so that the holdout is the same period you measured the current model on:

```yaml
split: {method: time, dev_from: '2026-02-01', holdout_from: '2026-06-01', time_field: date}
```

Quote the dates. Train holds the days before `dev_from`, dev the days before `holdout_from`, and the holdout the
rest. Set `gate` to numbers worth having before the carve, which freezes them with the dates and the labels.

## 3. Train several settings

```yaml
runs:
- {rung: tfidf_logreg, params: {c_milli: 1000}}
- {rung: tfidf_logreg, params: {c_milli: 4000}, lookup_first: true}
```

```
uv run subledger run batch --project <project> --task <task> --dataset <ds_id> --file runs.yaml
```

With `lookup_first` the payee lookup answers where it is sure and the model answers the other rows. Choose
between runs on dev only. `n_accepted` and `accepted_errors` of each `served` rung are what to compare.

## 4. The current model's answers

Make one file with the **same columns as the carve file** and two more: the category the current model gives,
and `true` or `false` for whether it would file the row without a review. Leave no row of the split out.

The current model must not have learned from the rows you compare on. For dev, train it on the days before
`dev_from`; for the holdout, on the days before `holdout_from`. Otherwise it has seen the answers and the
comparison says nothing.

```
uv run subledger eval compare answers.jsonl --project <project> --task <task> --run <run_id> --split dev \
  --label-column old_category --accepted-column old_accepted --mapping-file mapping.yaml
```

`beats_reference` is true when the run files more rows and is at least as accurate on the rows it files. Read
`difference` with it: when its interval includes 0, the rows do not settle the question.

## 5. The holdout, once

When dev has chosen one run, `eval run` it, then compare with `--split holdout`. Each of the two uses one
evaluation of the holdout budget. Try the comparison file on dev first: a holdout comparison that fails because
rows are missing has still used its evaluation. Do not go back and tune on the holdout result.
