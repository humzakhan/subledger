# SPEC-018 Target check and next steps

- ID: SPEC-018
- Status: draft
- Serves: [OUT-03](../01-outcomes.md#out-03), [OUT-04](../01-outcomes.md#out-04)
- Milestone: M3
- Built by: S-M3-29 and S-M3-37 (section 1.6). Sections 1.1 to 1.5 describe code that was already on `main`.

`improve diagnose` says whether a finished run meets the dev target and what a person or an agent may try next. For a replay
run it gives development advice from the counts of the replay. It trains nothing and writes nothing.

The text of sections 1.1 to 1.5 and of REQ-018-02 to REQ-018-10 was rebuilt from the tracked code and tests. No tracked code
or test cites REQ-018-01, REQ-018-04 or REQ-018-08. Those numbers must not be used again.

## 1 Contract

Code: `src/subledger/improve/`. It takes facts and returns a result. It opens no project. `subledger.api.improving` reads the
run and passes the facts in.

### 1.1 Target check

The check compares the serving rung of a normal run with the gate of the task, on dev metrics:

| Check | Met when |
|---|---|
| each floor | the lower bound of the metric, or its value when it has no bound, is at least the floor |
| `coverage` | a row is filed and the filed share is at least the gate coverage |
| `baseline_margin` | the primary metric is at least the best comparator plus the margin |
| `units` | dev holds at least `min_units` different group keys |

The state is `too_few_rows` when `units` fails. Otherwise it is `meets_target` when every check is met and `below_target`
when not.

### 1.2 Result

The result holds the state, the checks, at most 5 symptoms, at most 5 options and one fixed sentence `next`. The options of
the first symptom come first. Within a symptom an available option comes before one that needs a person, is not built, is
blocked or was tried. An available option holds the call to make. Symptoms are found only for a run below the target.
Without a symptom, that run gets the fallback options of the menu. A run that meets the target has no symptoms and no
options. A run with `too_few_rows` has no symptoms, and its one option is `label_more`.

### 1.3 Symptoms of dev rows

A symptom is a count over the dev rows: new group keys held, right answers held, a confused pair, a rare label, or a
plateau of the runs so far. A count from 1 to 4 is the text `fewer than 5`. A total or a share is left out when it gives a
small group back by subtraction. The plateau item counts every held row, so it is such a total: it then states
`not shown`.

### 1.4 Menu

`menu.yaml` names the symptoms, their numbers and every option with its fixed summary. The loader refuses an unknown
symptom, option, operation, argument or parameter.

### 1.5 Operation

| Operation | CLI | MCP (profile `research`) | Mutating |
|---|---|---|---|
| `improve.diagnose` | `improve diagnose --task T --run ID [--entry NAME]` | `improve_diagnose` | no |

`run start` and `run batch` add the same result for the run that they made. A fault of the check does not fail the run.

### 1.6 Advice for a replay

`--run` may name a monthly replay of [SPEC-016](SPEC-016-replay-and-label-review.md). The advice reads the stored
`replay/report.json` of the run and the gate of the task. It reads no prediction file, no row, no holdout and no sidecar
aggregate. `--entry` names one entry of the replay. Without it the reference entry is taken. Another run refuses `--entry`.

The state is one of:

| State | Meaning |
|---|---|
| `development_only` | the counts were read. Every month of a finished replay counts as read, so nothing here is a target claim |
| `cannot_tell` | the report lacks the evidence: see below. There are no symptoms and no options |

`checks` is always empty. The result also holds `replay`: the run ID, the entry, the number of months and seeds, the number
of settings tried on the task, the current isolation tier and scorer code hash, and the names of withheld tables.

The current tier and hash are those at the time of the advice. `report.json` records neither for the replay, so
`replay_isolation_tier` and `replay_scorer_hash` are always `unavailable`. The advice reads no protected data to rebuild them.

The state is `cannot_tell` when a seed of the entry failed or lacks a month of the replay, or when the counts of filed and
held rows cannot be shown. A missing report is `E_JOB_NOT_FINISHED`. A report that does not match its run, or whose counts
do not add up, is `E_VALIDATION`. It matches when the run ID, task, `dataset_hash`, file hash and reference are those of the
run, and each entry has the place, name, rung, seed and settings hash that the run config gives it.

Counts are summed over every month and every seed of the entry. Each item of `symptoms` has its counts, exactly one option
that needs a person, and a fixed stop rule. The rules, in this order:

| Item | Fires when | Step |
|---|---|---|
| `filed_errors_over_limit` | wrong filed rows are more than `max_accepted_error` of filed rows | `check_filed_errors` |
| `right_but_deferred` | filing is under the gate coverage, at least 20 rows and 40% of held rows have the right answer | `check_deferred` |
| `new_keys_deferred` | filing is under the gate coverage, at least 20 rows and 60% of held rows have a new group key | `label_new_keys` |

The numbers of the last two rules are those of section 1.3. They are starting values and were not measured.

A **repeat** row has a group key that is in the train part of its window. A **new** row has one that is not. This is not the
route that answered the row: the report does not say whether the lookup or the model answered.

Each step says how to find its rows on the project machine: the rows of the entry in `replay/predictions.parquet` of the
run, matched by `row_id` to the visible rows of the dataset or to `corrections.jsonl`. The advice itself opens none of these.
A step names only commands that exist.

The advice states counts. It does not say why a count is as it is, and it never asks for a change of a setting or a
threshold on these months.

**Guide pointer.** The `right_but_deferred` item holds `guide`, the fixed text
`docs/exercises/replay-advice.md#paired-replay-with-evidence-confidence`, when every run config entry of the selected name
sets `category_rerank: qwen3_4b_fp16_v1` and none sets `rerank_confidence`. It names a document for a person. It is not a
step, it asks for no change on these months and it claims no gain. The field is left out in every other case: another entry,
another item, a withheld `held_right` table or `cannot_tell`. It changes no count, option, stop rule or sentence.

The stop rule of the item stays: no setting of the run, no threshold and no tuning choice changes because of the months of
this advice. The named exercise compares a separate pair, fixed before it runs. It waits until the months declared for it
are labelled and no decision has read them.

The replay of the pair may also cover older months, also those of this advice. Those months **do** decide whether a
candidate qualifies in the choice of the replay. They never count as fresh. A result is fresh only when its months were
written down before the run, the confirmation months equal them exactly and both entries have every one of them. A month
read before, also in an exploratory replay, is never fresh.

**Small counts.** With `s` seeds the floor is `5 * s`, because one row is counted once for each seed. A count is shown when
it and its complement are each 0 or at least the floor:

| Table | Cells | Needs |
|---|---|---|
| `filed` | filed, held | the floor on all rows too |
| `filed_errors` | wrong filed, right filed | `filed` |
| `held_right` | right held, wrong held | `filed` and `filed_errors` |
| `repeat_new` | the four cells of filed or held by right or wrong, for repeat and for new rows | all eight cells |

A rule does not fire on a withheld table. The names of withheld tables are listed, and `next` then says that a missing item
is not a pass. These rules cover one result. `replay show` gives the exact counts of the same report, and these rules do not
cover what a comparison with it, with another entry or with another run gives.

Example with synthetic counts, one seed, gate coverage 0.8 and error limit 0.01: 1000 rows, 600 filed, 30 of them wrong,
400 held, 250 of those with the right answer. Both `filed_errors_over_limit` (30 of 600) and `right_but_deferred` (250 of
400) fire. With 3 wrong filed rows instead of 30, `filed_errors` is withheld, no error item appears and `right_but_deferred`
is withheld too.

## 2 Requirements

- **REQ-018-02** `[M3]` The target check MUST report `below_target` for a run that misses only the gate coverage.
- **REQ-018-03** `[M3]` The planner MUST continue for a run that meets the metric floors and files less than the gate coverage.
- **REQ-018-05** `[M3]` The check MUST return no row content, and MUST name no class for a `local_only` task or run.
- **REQ-018-06** `[M3]` A symptom MUST NOT give a count from 1 to 4, nor a total or share that gives one back by subtraction.
- **REQ-018-07** `[M3]` The same facts MUST give the same result in the same order.
- **REQ-018-09** `[M3]` The menu loader MUST refuse an unknown parameter, every offered call MUST be accepted by its request model, and a run without a ladder model MUST NOT be offered the lookup.
- **REQ-018-10** `[M3]` A fault of the check MUST NOT fail `run start`: the result is left out and a warning with fixed text is added.
- **REQ-018-11** `[M3 · S-M3-29]` `improve diagnose` MUST accept a replay run on the CLI and MCP with the reference entry or the one `--entry` names, MUST refuse `--entry` for another run or an unknown name, and MUST leave the result of a normal run unchanged.
- **REQ-018-12** `[M3 · S-M3-29]` Replay advice MUST hold for each item the counts, a stop rule and one person step of the menu that says how to find its rows in local files, MUST label repeat and new rows as group keys and not as the lookup route, MUST give the tier and scorer hash as current and those of the replay as `unavailable`, and MUST NOT claim that the target is met.
- **REQ-018-13** `[M3 · S-M3-29]` Replay advice MUST withhold the tables of section 1.6 under the floor of 5 rows for each seed, with their complements, and no rule MUST fire on a withheld table.
- **REQ-018-14** `[M3 · S-M3-29]` Replay advice MUST give `cannot_tell` with no item when a seed lacks a month or failed, and MUST refuse a missing or inconsistent report, or one whose run, data, reference, entry names, seeds or settings hashes differ from the run config.
- **REQ-018-15** `[M3 · S-M3-37]` Replay advice MUST give the fixed `guide` of section 1.6 on the `right_but_deferred` item only, only when that item fires and the selected entry sets `category_rerank: qwen3_4b_fp16_v1` without `rerank_confidence`, and MUST change no other part of the result.

## 3 Acceptance

- **AC-018-02** `[REQ-018-02]` `tests/improve/test_target.py::test_req_018_02_coverage_only_miss_is_below`
- **AC-018-03** `[REQ-018-03]` `tests/improve/test_target.py::test_req_018_03_planner_continues_below_target`
- **AC-018-05** `[REQ-018-05]` `tests/improve/test_privacy.py::test_req_018_05_planted_row_text_never_appears`, `tests/improve/test_privacy.py::test_req_018_05_local_only_output_names_no_class`
- **AC-018-06** `[REQ-018-06]` `tests/improve/test_symptoms.py::test_req_018_06_small_groups_are_not_given_back`
- **AC-018-07** `[REQ-018-07]` `tests/improve/test_symptoms.py::test_req_018_07_same_facts_same_result`
- **AC-018-09** `[REQ-018-09]` `tests/improve/test_menu.py::test_req_018_09_every_call_validates`, `tests/improve/test_menu.py::test_req_018_09_the_lookup_needs_a_ladder_model`, `tests/pipelines/test_run.py::test_req_018_09_a_pipeline_run_is_not_offered_the_lookup`
- **AC-018-10** `[REQ-018-10]` `tests/improve/test_run_result.py::test_req_018_10_diagnosis_fault_keeps_run`
- **AC-018-11** `[REQ-018-11]` `tests/improve/test_replay_advice.py::test_req_018_11_cli_mcp_and_entry_selection`
- **AC-018-12** `[REQ-018-12]` `tests/improve/test_replay_advice.py::test_req_018_12_items_have_a_person_step_and_no_target_claim`
- **AC-018-13** `[REQ-018-13]` `tests/improve/test_replay_advice.py::test_req_018_13_small_tables_are_withheld`
- **AC-018-14** `[REQ-018-14]` `tests/improve/test_replay_advice.py::test_req_018_14_missing_evidence_fails_closed`
- **AC-018-15** `[REQ-018-15]` `tests/improve/test_replay_advice.py::test_req_018_15_guide_only_for_an_uncalibrated_dedicated_rerank`

## 4 Failure modes

- [RISK-02](../risks.md#risk-02) Holdout leakage. The advice reads dev rows of a run or the counts of a replay of visible rows.
- [RISK-17](../risks.md#risk-17) Many tries on the same visible rows. Replay advice asks for person steps only.
- The check fails. The run is kept and the result is left out (REQ-018-10).

## 5 Out of scope

- A promotion decision or a final pass. Only the scorer on the holdout decides.
- Telling fresh months from read ones. The project records no month use.
- Causes of errors or of held rows. The diagnostics of SPEC-016 section 1.10 count more, and the owner runs them.

## 6 Open questions

- **Q-018-1** Are 20 rows with 40% and 60% good rule numbers for replay counts? Owner: coordinator. Due: M3.
- **Q-018-2** Should a later slice record which months a decision has read? Owner: coordinator. Due: M3.
