# Next steps from a monthly replay

`improve diagnose` also reads a finished replay. It turns the counts of one entry into a few
steps for a person, each with a rule for when to stop. It trains nothing and reads no row.

```bash
subledger improve diagnose --task TASK --run RUN_ID --project PATH --json
subledger improve diagnose --task TASK --run RUN_ID --entry NAME --project PATH --json
```

`RUN_ID` is the run of `replay run`. Without `--entry` the reference entry is used. The MCP
tool `improve_diagnose` takes the same `entry` field.

## Synthetic example

These numbers are invented. One entry, one seed, gate coverage 0.8, error limit 0.01:

| Rows | All | Filed | Filed and wrong | Right answer |
|---|---|---|---|---|
| repeat group key | 600 | 500 | 25 | 525 |
| new group key | 400 | 100 | 5 | 295 |

The advice, shortened:

```json
{
  "state": "development_only",
  "symptoms": [
    {"id": "filed_errors_over_limit",
     "measured": {"filed_errors": 30, "filed_rows": 600, "share": 0.05, "limit": 0.01,
                  "repeat_key_filed_errors": 25, "new_key_filed_errors": 5}},
    {"id": "right_but_deferred",
     "measured": {"right_held_rows": 250, "held_rows": 400, "share": 0.625}},
    {"id": "new_keys_deferred",
     "measured": {"new_key_held_rows": 300, "held_rows": 400, "share": 0.75}}
  ],
  "options": ["check_filed_errors", "check_deferred", "label_new_keys"]
}
```

In the real result each item also has a `stop` text, and each option is an object with its
summary.

## How to read it

- `development_only`: the months of a replay are read. Nothing here says that the target is
  met, and no setting or threshold should be chosen from these months. Check a fix on a later
  month that no decision has read.
- `cannot_tell`: a month or a seed is missing or failed, or the counts are too small. Finish
  the replay with `replay run --resume RUN_ID` or use more rows.
- `repeat` and `new` say whether the group key was in train. They do not say whether the lookup
  or the model answered.
- The counts do not say why an answer was wrong or held. The person finds that out.
- `right_but_deferred` may hold `guide`, a pointer to the exercise below. It appears only for a
  dedicated reranker entry without `rerank_confidence`. It is not a step and claims no gain. The
  exercise waits for fresh months. It does not change the stop rule of the item.
- Each option `summary` says how to find its rows. `RUN_ID` is `replay.run_id`, "this entry" is
  `replay.entry`, and the dataset ids are in `runs/RUN_ID/config.json`. Read the rows on the machine
  that holds the project, and copy none of them out.
- `replay.current_isolation_tier` and `current_scorer_hash` are those of today. The report records
  neither for the replay itself, so both `replay_` fields say `unavailable`.
- A table with a count under 5 rows for each seed is left out and named in `replay.withheld`.
  A missing item is then not a pass. `replay show` still gives the exact counts.

The rules are in [SPEC-018 section 1.6](../spec/SPEC-018-improve-target-check.md).

## Paired replay with evidence confidence

This exercise compares a dedicated reranker entry with the same entry plus
`rerank_confidence: evidence_logistic_v1`. The option replaces the confidence of model-answered
rows with a value fitted on earlier months. It does not change any label, so it cannot fix a
wrong answer. It may file more rows, fewer rows or the same rows. The rules are in
[SPEC-016 section 1.19](../spec/SPEC-016-replay-and-label-review.md#119-evidence-confidence-for-the-dedicated-reranker).

**Wait before you run it.** The `right_but_deferred` stop rule says to change no setting and no
threshold on the months behind the advice. So change none of your original settings, and make no
tuning choice, because of those months. The exercise compares a separate pair, fixed before it
runs. Run it only when the months you declare for it are labelled and no decision has read them.
Until then, do the person step of the advice. A month that you or a decision has read, also in an
exploratory replay, is never fresh.

You need a monthly Classify replay, an NVIDIA GPU that fits the 4B encoder and the 4B reranker,
both models in the local cache, and the `train` and `cuda` extras. You do not need the owner
diagnostics.

### 1. Declare the fresh months

Before the run, and before anyone reads a result for them, write down:

- the exact fresh months, such as `2027-03`, and their number `N`,
- what result on those months would make you keep the option.

If you have no such labelled month, stop here.

### 2. Write the pair

Save this as `candidates.yaml` inside the project and do not change it afterwards. The two entries
differ only in the name and the last line. The first entry is the reference.

```yaml
runs:
- name: baseline
  rung: qwen3-embedding-4b
  backend: local-cuda
  seed: 1337
  lookup_first: true
  params: {encoder_dtype: float16, batch_size: 2, max_length: 256, c_milli: 100000}
  category_rerank: qwen3_4b_fp16_v1
- name: calibrated
  rung: qwen3-embedding-4b
  backend: local-cuda
  seed: 1337
  lookup_first: true
  params: {encoder_dtype: float16, batch_size: 2, max_length: 256, c_milli: 100000}
  category_rerank: qwen3_4b_fp16_v1
  rerank_confidence: evidence_logistic_v1
```

If your baseline uses other settings, copy them into both entries. Both run in one replay, so they
share the data, the months and the flags. Keep the labels, the lookup route, the task's
`max_accepted_error` and the seeds the same.

**Settings count.** `rerank_confidence` is part of the settings hash, and the name and seed are
not. So the two entries have different hashes. `n_settings_tried` counts the different hashes in
all replays of the task, also unfinished ones. The first replay of the calibrated setting raises
it by one for that entry, and by one more if the baseline settings are new to the task. Running
the same settings again does not raise it. A higher count means more tries on the task's data.

### 3. Run it

`N` must be smaller than `--windows`, which is 8 by default.

```bash
uv run --locked --no-dev --extra train --extra cuda subledger replay run --task TASK --dataset DATASET_ID --file PROJECT/candidates.yaml --confirm-months N --project PROJECT --json
uv run --locked --no-dev subledger replay show --run RUN_ID --project PROJECT --json
```

### 4. Check that the result is fresh

Do this before you read any count as fresh:

- `data.choice.confirm_months` must match your list exactly.
- Both entries must be complete: every month in your list, for every seed, with no failure.

`--confirm-months N` takes the last `N` usable months of the replay, not the months you have in
mind. A skipped month can bring in an older month that was already read. On any mismatch the
result is inconclusive, even when the replay names a winner. Do not change your list or `N`
afterwards to make them match.

Example with invented months: you write down `2027-03`, `2027-04` and `2027-05`, and set
`--confirm-months 3`. April has too few rows, so the replay skips it and lists it in
`data.passed_over`. `data.choice.confirm_months` is `["2027-02", "2027-03", "2027-05"]`.
February was already read, so the result is inconclusive.

### 5. Check that the option was used

Open `runs/RUN_ID/replay/rerank_confidence.json` in the project. Each window of the
`calibrated` entry says `fitted` or `fallback`.

- **History.** With 2 tune months, the fit for scored month `m` uses months `m-6` to `m-3`.
  They are answered by models trained on still earlier rows. A missing month is not replaced.
- **Fallback.** A window without enough history keeps the baseline confidences, threshold and
  filing exactly. It needs, among other things, two history months and 50 model-answered rows
  with both right and wrong answers.
- A fitted window that lacks a signal on a test row fails with `E_CHECK_FAILED`.

If every month in your list says `fallback`, the pair tells you nothing about the option.

### 6. Compare

Compare only the months in your list, month by month and in total: filed rows, wrong filed rows
and the error share against `max_accepted_error`. `data.entries[].windows` has these counts.
Count the `fitted` months apart from the `fallback` months.

The replay may also cover older months, including months behind the advice. Keep two questions
apart:

- **What the replay selects.** The older months, listed in `data.choice.choose_months`, **do**
  decide whether `calibrated` qualifies. Only a qualified candidate is then checked on your list.
  `data.choice.winner` needs both.
- **What you may call fresh.** Only the counts of the months in your list, after step 4. The older
  months are never fresh, and a winner alone is not a fresh result.

Do not change the pair or your original settings because of what the older months show. A replay
never replaces the final holdout or promotion.

### 7. Stop

Stop and keep the baseline when any of these is true:

- The result is inconclusive.
- `data.choice.winner` is not `calibrated`.
- Every month in your list fell back.
- On those months the calibrated entry does not file more rows than the baseline.
- On those months its wrong filed share is over `max_accepted_error`, or its filed accuracy is
  lower than the baseline's.

Do not try more variants on the same months to get a better number.

### Limits

- The option works in monthly replay only. `run batch` refuses it.
- The fitted confidence is not saved with any model, also with `--keep-heads`. The calibrated
  entry is not a model to import or serve.
- The fit uses little data and may not hold in later months.

### Export the result

From the checkout, write the aggregate report into a new directory inside the project:

```bash
uv run --locked --no-dev python -m tools.replay_export --project PROJECT --run RUN_ID --output-dir NAME
```

A run with `rerank_confidence` is written as schema version 2, with the calibrated candidate
marked `replay_only`. Version 1 is refused. The report is `local_only`: keep it on your machine.
See [SPEC-016 section 1.17](../spec/SPEC-016-replay-and-label-review.md#117-local-aggregate-experiment-report).
