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
- Each option `summary` says how to find its rows. `RUN_ID` is `replay.run_id`, "this entry" is
  `replay.entry`, and the dataset ids are in `runs/RUN_ID/config.json`. Read the rows on the machine
  that holds the project, and copy none of them out.
- `replay.current_isolation_tier` and `current_scorer_hash` are those of today. The report records
  neither for the replay itself, so both `replay_` fields say `unavailable`.
- A table with a count under 5 rows for each seed is left out and named in `replay.withheld`.
  A missing item is then not a pass. `replay show` still gives the exact counts.

The rules are in [SPEC-018 section 1.6](../spec/SPEC-018-improve-target-check.md).
