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
  dedicated reranker entry without `rerank_confidence`. It is not a step and claims no gain.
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

You need a monthly Classify replay, an NVIDIA GPU that fits the 4B encoder and the 4B reranker,
both models in the local cache, and the `train` and `cuda` extras. You do not need the owner
diagnostics.

### 1. Write the pair

Save this as `candidates.yaml` inside the project. The two entries differ only in the name and
the last line. The first entry is the reference.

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

If your baseline uses other settings, copy them into both entries. Keep the labels, the lookup
route, the task's `max_accepted_error`, the dataset, the seeds and the replay flags the same.
Write down before the run what result would make you keep the option.

### 2. Run it

```bash
uv run --locked --no-dev --extra train --extra cuda subledger replay run --task TASK --dataset DATASET_ID --file PROJECT/candidates.yaml --project PROJECT --json
uv run --locked --no-dev subledger replay show --run RUN_ID --project PROJECT --json
```

### 3. Check that the option was used

Open `runs/RUN_ID/replay/rerank_confidence.json` in the project. Each window of the
`calibrated` entry says `fitted` or `fallback`.

- **History.** With 2 tune months, the fit for scored month `m` uses months `m-6` to `m-3`.
  They are answered by models trained on still earlier rows. A missing month is not replaced.
- **Fallback.** A window without enough history keeps the baseline confidences, threshold and
  filing exactly. It needs, among other things, two history months and 50 model-answered rows
  with both right and wrong answers.
- A fitted window that lacks a signal on a test row fails with `E_CHECK_FAILED`.

If every window says `fallback`, the pair tells you nothing about the option. Stop, or come back
with more months of history.

### 4. Compare

Compare the two entries month by month and in total: filed rows, wrong filed rows and the error
share against `max_accepted_error`. Count the `fitted` months apart from the `fallback` months.
`replay show` also gives the replay's choice.

**Reused months** are months that you, or a decision, have already read. That includes any month
behind the advice that sent you here. A result on them is development evidence only. It is not a
pass, even when the replay names a winner.

**Fresh evaluation** uses later months that no decision has read. The final holdout and
promotion stay separate: a replay does neither.

1. Before the run, freeze the file and write down the exact fresh months, such as `2027-03`.
2. When they are labelled, run the same pair again. Set `--confirm-months` to the number of
   months you wrote down.
3. Before you call the result fresh, run `replay show --run RUN_ID --project PROJECT --json`.
   `data.choice.confirm_months` must match your list exactly, and both entries must have every
   month in it. Then judge only those months.

`--confirm-months N` takes the last `N` usable months of the replay, not the months you have in
mind. A skipped month can bring in an older month that was already read. On any mismatch the
result is inconclusive, even when the replay names a winner. Do not change your list or `N`
afterwards to make them match.

Example with invented months: you write down `2027-03`, `2027-04` and `2027-05`, and set
`--confirm-months 3`. April has too few rows, so the replay skips it and lists it in
`data.passed_over`. `data.choice.confirm_months` is `["2027-02", "2027-03", "2027-05"]`.
February was already read, so the result is inconclusive.

### 5. Stop

Stop and keep the baseline when any of these is true:

- Every window fell back.
- The calibrated entry does not file more rows than the baseline.
- Its wrong filed share is over `max_accepted_error`, or its filed accuracy is lower than the
  baseline's.
- It does not pass on the fresh months. An inconclusive result is not a pass.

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
