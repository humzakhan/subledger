# SPEC-016 Replay and label review

- ID: SPEC-016
- Status: draft
- Serves: [OUT-03](../01-outcomes.md#out-03), [OUT-04](../01-outcomes.md#out-04)
- Milestone: M3
- Built by: S-M3-14, S-M3-18, S-M3-22, S-M3-23, S-M3-24, S-M3-25, S-M3-26, S-M3-27, S-M3-28

A replay trains a pipeline on the past and scores it on the next month, several times. It answers "which model would have
done better?" without a look at the holdout. A label review uses the stored predictions to list rows whose label may be wrong.

Decision behind this spec: [ADR-030](../adr/ADR-030-replay-and-out-of-sample-evidence.md). It uses the pipeline file of
SPEC-015 section 1.1 (branch `docs/match-pipelines-plan`).

Sources: `2103.03098`, `2211.14238`, `1807.07838`, `cawley2010`, `2606.11045` (replay), `1911.00068`, `2103.14749` (label
review). Keys are listed in the [bibliography](../research/BIBLIOGRAPHY.md).

## 1 Contract

Code: `src/subledger/replay/`. It plans windows and folds, and counts results. It trains nothing and opens no project.
`subledger.api.replay` opens the data, runs the pipeline executor and passes the results in. The import layer of
`subledger.replay` is directly below `subledger.planner`. It must not import `subledger.scoring`, `subledger.data.holdout` or
`subledger.storage.protected`.

### 1.1 Rows

A replay uses the train and dev rows that `select_rows` returns for the datasets in the pipeline file. It ignores which of
the two a row was in, except where section 1.3 says so. It never opens the holdout and never says how many rows it holds.

### 1.2 Mode `months`

A month is a calendar month of the task's `split.time_field`. This mode needs a task with a `time` split. For each test month:

| Part | Rows | Used for |
|---|---|---|
| test | the test month | counting only |
| tune | the `tune_months` calendar months before it (default 2) | what the pipeline uses dev rows for, such as the threshold |
| train | every earlier row | training |

The test months are the last `windows` months that hold a visible row (default 5, from 2 to 24). A window is **skipped** when a part has
fewer than `min_rows` rows (default 100, at least 30) or when train has fewer than two labels. A skipped window is listed with
its reason and row counts. With fewer than two usable windows the replay is refused. The defaults are starting values. They were not measured.

Worked example. Visible rows run from January to September. With `windows` 3 and `tune_months` 2:

| Test | Tune | Train |
|---|---|---|
| July | May, June | January to April |
| August | June, July | January to May |
| September | July, August | January to June |

### 1.3 Mode `payees`

Each payee is in one of `folds` folds (default 5, from 2 to 10). The fold is `int(sha256(f"{seed}:{key}").hexdigest()[:8], 16) % folds`,
where `key` is the `payee_key` of the row, or its row ID when that key is empty. With seed 1337 and 5 folds, `blue bottle` is in fold 3,
`uber` in fold 2 and `delta air` in fold 0.

For each fold, the pipeline trains on the train rows outside the fold. It tunes on the dev rows whose payee is not in the fold. It
is tested on the train rows of the fold. So every train row gets one prediction from a model that never saw its payee.

This mode is harder than real use, where most payees repeat. A payee lookup files nothing in it. Use `months` to choose a model.
Use `payees` to see new-payee quality and to feed the label review.

### 1.4 Result

```
runs/<run_id>/config.json                 purpose "replay", mode, settings, seeds, task, dataset_hash, pipeline file and its hash
runs/<run_id>/replay/predictions.parquet  row_id, window, seed, rung, predicted_json, confidence, threshold, filed (bool)
runs/<run_id>/replay/report.json
```

`rung` is `chain` or a comparator of the pipeline. For each window, seed and rung, the report has integer counts: `n_rows`,
`n_filed`, `filed_errors` and `n_correct`. It has the same counts for repeat payees (the payee is in that window's train rows) and new payees.
Each rate is computed from these counts when it is shown. The report also has `n_other_pipelines`: how many different
pipeline hashes were replayed before on the same task, on any `dataset_hash`. A corrected label changes the hash but not the lesson learned.

Seeds are `seed`, `seed + 1` and so on, for `--seeds N` (default 1, at most 10). Model files are deleted when a window has been counted, except the heads that section 1.14 keeps on request.

The job store ties each job to a run. So a replay owns exactly one run record, with `purpose` `"replay"`. The record exists to hold its jobs.
It has no frozen chain, and every operation that scores, promotes or serves a run refuses it. A run config without `purpose` is a normal run.

A replay reads the isolation tier of its task once, right after the binding check
([ADR-017](../adr/ADR-017-isolation-tiers.md)). It is `T1` when the sealed source copy has the
recorded digest, and `T0` when that copy is missing or altered. The local summaries that name a
tier (`experiment.json`, `agreement.json` and `rerank_confidence.json`) and the captured
evidence of section 1.18 name this one value. The tier changes no prediction, count, threshold,
binding check or scorer code hash. `report.json` holds no tier.

### 1.5 Compare two replays

Both replays must have the same task, `dataset_hash`, mode, settings and seeds. For each window and seed, the first replay **wins** when it files
more rows and its accuracy among filed rows is not lower, decided on integers as in REQ-007-47. The result has the counts of both sides,
the wins of each side, and the number of windows. It gives no probability. Windows share training rows, so they are not independent tests.

### 1.6 Label review

It takes a `payees` replay with one seed, so each train row has one prediction. For each label `c`, `t_c` is the mean confidence of the rows that the chain predicts as `c`. A row is
a **suspect** when the prediction differs from its label and its confidence is at least `t_c` of the predicted label. Suspects are ranked by
confidence minus `t_c`, then by row ID. This is a shorter form of confident learning (`1911.00068`): a predictor returns one confidence, not one for each label.

`data review-labels` writes a CSV with the top `n` suspects and `n` random other rows (default 50 each), mixed in the order of
`sha256(f"{review_id}:{row_id}")`. Columns: `row_id`, the input fields, `current_label`, and an empty `decision`. The file does not say
which rows are suspects, and it does not show the model's label. This keeps the person's judgement independent.

The person writes `ok` or the right label in `decision`. `data review-apply` sends each different label through `data.correct`.
It compares `decision` with the label that is stored now, not with the CSV, and skips a row that already has it. It returns counts: for suspects and for random rows, how many were decided and how many were wrong.

```
data/<task>/label_reviews/<review_id>.csv     the file for the person
data/<task>/label_reviews/<review_id>.json    which rows are suspects, and the run ID of the replay
```

### 1.7 Operations

| Operation | CLI | MCP (profile `research`) | Mutating |
|---|---|---|---|
| `replay.run` | `replay run --file PATH [--mode months\|payees] [--windows N] [--tune-months N] [--folds N] [--min-rows N] [--seeds N]` | `replay_run` | yes |
| `replay.show` | `replay show --run ID` | `replay_show` | no |
| `replay.compare` | `replay compare --run ID --against ID` | `replay_compare` | no |
| `data.readiness` | `data readiness --task T` | none | no |
| `data.review_labels` | `data review-labels --run ID [--rows N]` | `data_review_labels` | yes |
| `data.review_apply` | `data review-apply --review ID` | `data_review_apply` | yes |

Errors use `E_VALIDATION` with a fixed message. A pipeline fault is `E_PIPELINE_INVALID`, as in SPEC-015.

### 1.8 Replay candidate with a correctness score

The batch-format candidate file accepted by the monthly replay CLI may set
`fallback_confidence: top_gap_logistic_v1` on an entry. This option requires a local
`lookup_first: true` Classify candidate with the frozen `embedding_head` method and its
multinomial `logreg` head, with no blend. The ordinary entry omits the option. The two
entries can use the same seed and model settings in one replay. The option is part of
the replay settings hash. Omitting it preserves the existing config, hash and resume format.
`run batch` refuses the replay-only option.

For each outer window, reserve the latest occupied calendar month of outer train for
correctness fitting. Use the preceding calendar month as inner tune and all earlier outer
train rows as the inner training prefix. Train the inner lookup and base on that prefix.
Tune the inner lookup using inner tune. Score the reserved month through the inner routing
rule and fit a CPU logistic regression on model-routed rows only. Its inputs are the raw
top class probability and its difference from the second class probability. The binary
target is whether the unchanged top label was right. Use an intercept and L2 penalty with
`C=1`. Use raw confidence if there is no inner tune, the inner train prefix has fewer than two
labels, or the routed fit rows do not contain both a correct and an incorrect prediction.

Refit the ordinary lookup and base on full outer train. Tune the lookup as usual on outer
tune. On every outer tuning row keep the ordinary routed label. Use confidence 1.0 for
lookup answers and apply the fitted correctness score to the base route. Fit one combined
threshold with the existing task limit and threshold rule on all outer tuning rows.
Apply the same routing and confidence rule on outer test. The correctness model can change
only the confidence of a base prediction. With raw fallback, the ordinary combined
threshold and filing decisions apply.

The local prediction file adds raw confidence, the top-two gap, route, threshold and
correctness fit status for the opted-in entry. Gaps and rank diagnostics apply to model
answers. The local `replay/confidence.json` gives counts per entry, month and seed of the
correct and incorrect fit examples and of top-three and top-five hits among model answers.
Rank ties keep task label order. The CLI report continues to expose aggregate replay counts.
The opted-in result is replay evidence only.

### 1.9 Replay candidate with a top-five category rerank

An entry of the same file may set `category_rerank: top5_neighbour_logit_v1`. It has the
conditions of section 1.8, is part of the settings hash when set, and `run batch` refuses it.
An entry must not set it together with `fallback_confidence`. `run batch` refuses both keys
even when their value is null.

The base answers with its five most probable categories and their probabilities `p_j`. Only
model-routed rows are reranked. Evidence comes from labelled earlier rows, found on the CPU
by the cosine of IDF-weighted hashed counts of the task's text fields: words, word pairs and
pieces of 3 to 5 characters, accents kept, `2^18` features. The IDF is counted on those
earlier rows only. For category `j` of the shortlist:

- `n_j` is the highest cosine to an earlier row of category `j`, or 0;
- `s_j` is the part of the summed cosine of the 10 nearest earlier rows, of any category,
  that rows of category `j` hold, or 0 when the sum is 0. Ties go to the lower row ID.

With `x_j = (ln max(p_j, 1e-12), n_j, s_j)`, `q_j` is the softmax of `w . x_j` over the
shortlist. The label is the category with the highest `w . x_j`. A tie keeps the base order.
The confidence is `min(1, sum of p_j over the shortlist) * q_label`, so `w = (1, 0, 0)` gives
the base probabilities. A category outside the shortlist is never chosen.

The weights use the inner split of section 1.8. The base and the lookup train on the inner
prefix, the lookup is tuned on inner tune, and the evidence is the inner prefix. The fit rows
are the model-routed rows of the reserved month. A row whose label is outside its shortlist
is left out of the weight fit and counted. The weights minimise
`-sum(ln q_truth) + |w - (1, 0, 0)|^2 / 2`, from `w = (1, 0, 0)`, with no random number.
The fit needs at least one row where the base's first category is right and one where another
category of the shortlist is right. Otherwise, and when the inner split is missing, the entry
keeps the base labels, raw confidence and ordinary combined threshold.

The outer lookup and base are refitted on full outer train, which is also the evidence for
outer tune and test. Lookup answers keep confidence 1.0 and their labels. When the weights
were fitted, one combined threshold is chosen on all outer tune rows with the existing task
limit and rule, from the reranked labels and confidences. Outer tune and test labels never
enter the evidence or the weights.

The local prediction file adds the route, threshold, fit status, original label, original
confidence, whether the original and the reranked label are right, and the top-three and
top-five hits. The local `replay/rerank.json` gives counts only, per entry, month and seed of
the test rows: ranked (model-routed) rows, lookup rows, right before, right after, wrong to
right, right to wrong, changed labels, top-three and top-five hits, and the fit status and
fit row counts. The opted-in result is replay evidence only.

### 1.10 Monthly replay diagnostics

The owner runs `python -m tools.replay_diagnostics` on a completed, paired monthly replay.
The tool verifies its run configuration, task spec hash, dataset IDs and content hash, selected
seed and entry pair, and the exact test membership and counts of both arms. It rebuilds the
saved window plan from selected train and dev rows. Each test row uses only its own window's
earlier train rows for evidence. The visible project reader checks the public project
configuration and its binding without opening the protected database. The tool has no
holdout or protected scorer access and
does no fitting. Reference means the visible stored label. Original means base top one
on the model route and the saved answer on the lookup route.

Optional context uses only identifiable task inputs: day, amount_minor, direction,
account_type and currency. The payee key uses the configured payee field. Text uses the
replay's configured text fields. A supplied cached encoder may run frozen inference locally,
without network access, to find the top 20 earlier neighbours by cosine. Vote ties use the
lower anonymous category index.

Pool diagnostics across windows before publication. Suppress cohorts smaller than five and
complementary counts where totals reveal small groups. Withhold route-specific results if
the counts of rows or prediction outcomes in the route partition disclose a small group
alongside pooled filing. Publish category confusion, merchant probes and potential-fix
intersections for the model route when available and under explicitly pooled fields
otherwise. The pooled fallback uses all eligible rows, without any routing totals or
model-only rerank masks. Publish filing for the pooled population.
If any paired rerank correctness cell is small, withhold
reranked prediction margins across the report, including groups, rates, filing and overlap
signals. Keep original-arm analysis and aggregate fit availability. A rate needs a
publishable numerator and denominator. Across both arms and target families, consider
recorded filings and cuts in one disclosure check on actual in-memory row sets. Each new
point must leave publishable groups of correct and incorrect filings alongside previously
released points. Prefer recorded original filing, then original target and curve results,
then reranked results. The published aggregate carries
anonymous category indices, counts and fixed descriptors. It carries no row IDs, labels,
text, context values, masks or paths. Record caller-supplied isolation tier and scorer
hash provenance. This is descriptive replay evidence.

- Label diagnostics compare description and payee history by frequency (0, 1, 2–4, 5–9, 10+)
  and category support. Historical training-volume bins are 0, 1–99, 100–499, 500–999, 1000+.
  Drift compares the last two observed historical months when each has at least two rows
  and a unique mode. Ambiguity and drift are signals for review.
- Neighbour diagnostics summarize top-1, 5, 10 and 20 support and agreement, and optional
  context availability and associations. The neighbour map joins test IDs to earlier
  train IDs of the same window.
- Merchant diagnostics compare exact, normalized and fixed fuzzy matching. Count support,
  collisions, ambiguous matches and replacements in the published cohort.
- Count anonymous category confusions and how much error the leading disclosed pairs explain.
  Count potential-fix intersections using in-memory masks only. State the reference arm.
  A replacement count or intersection must also leave a publishable complement within
  the disclosed correct and incorrect cohorts.
- Report rerank fit fallback by window count, pooled fit-example exposures by outcome,
  corrections among all and shortlist-reachable original errors,
  and regressions among originally correct rows. Report recorded filing and tie-preserving
  descriptive coverage curves with Wilson intervals. Mark missing tune scores. If eight
  months are available, report exploratory cutoffs for fixed coverage targets from the
  first five months and achieved coverage and accuracy on the last three. Coverage targets
  are 60%, 70%, 80%, 90%, 95%, 99% and 99.6%. Accuracy targets are 98.5%, 99%, 99.5%
  and 99.6%, taking maximum observed coverage at each target. All such results
  describe this replay, and the intervals ignore dependence. No cutoffs are selected
  from the final three months or used operationally.

### 1.11 Replay category evidence and historical pooling

Two independent replay-only options extend the local lookup-first logreg embedding head
of section 1.8. Neither option combines with the options in sections 1.8 or 1.9.
Each option and any explicit definitions enter the settings hash when present. The recipes
and their constants are versioned. Entries without the options retain their config and hash.

- `category_intelligence: frozen_cosine_v1` uses the same frozen local Qwen encoder as the
  head. Each configured category has a prototype formed by its name and optional definition
  (`category_definitions`, a map keyed by configured category name). Definitions are supplied
  with the recipe and must come from knowledge available before the replay. The encoder reads
  them as text data. For each category the score is the cosine to the prototype, averaged
  with the maximum cosine to an earlier labelled example of that category if one exists.
  Only training-prefix examples are eligible. Include every configured class, even when it
  has no example. The head's top-five probabilities (zero for other classes) and the softmax
  of the semantic scores at temperature 0.10 are mixed with equal weights. Keep the top five
  of the mix, with ties in configured order.
- `rerank_history: rolling_logit_v1` uses the conditional logit and lexical evidence of
  section 1.9. Use at most the latest four eligible fit months within outer train. For
  each fit month, train the lookup and head only on rows before the preceding calendar
  month, tune the lookup on that preceding month, and build the evidence on that
  training prefix. A fit month is eligible when it and its tune month have rows and the
  prefix has at least two labels. Pool each model-routed fit row once. Fit the weights
  once per outer window, then apply them with full outer train evidence. With both
  options, the semantic shortlist feeds the reranker in every inner and outer prediction.
  Without usable weights, keep the answer and confidence of the input shortlist.

Lookup routing, labels and confidence stay as in the reference. Choose one threshold on
all outer tune rows with the existing threshold rule. Fit neither the semantic evidence
nor the reranker on outer tune or test rows. Neither replay option is gate evidence.

For a replay with these options, the local `replay/experiment.json` compares each opted-in
entry to the selected reference at the same seed, when both have all planned rows
and matching base settings. Pool across test windows. Publish counts for unseen reference
categories (configured categories absent from outer train), corrections and regressions
overall and among unseen rows, and anonymous `(truth, wrong prediction)` confusions removed
or introduced. Count distinct unseen test categories only when each has sufficient support. Apply a
minimum of five to positive cells and complements. Withhold breakdowns that would expose
small groups. Apply the check within each month for the matched seed. If a monthly paired
correctness cell is small, withhold all experiment transitions and their confusion breakdowns
because the ordinary report gives the exact monthly correctness margins.
Only legacy entries contribute to `replay/confidence.json` and `replay/rerank.json`.
Use zero-based category indices in task configuration order. Record the sealed
task's isolation tier and scorer hash as provenance. Do not serialize row IDs, category names,
definitions or text into the aggregate.

The experiment compares reference, category evidence only, pooling only and both together
on the same eight windows and seed 1337, with Qwen, `embedding_head`, `head: logreg`,
`c_milli: 100000` and `lookup_first: true` in all arms.

### 1.12 Dataset readiness

`data readiness` says whether the visible rows of a `classify` task can support a monthly replay. It has no MCP tool and is
not on the `subledger-guard` allowlist, so an agent session on an isolated install cannot run it. It reads the train and dev
rows that `select_rows` returns for every dataset of the task, trains nothing and writes nothing. It never opens the holdout
and never says how many rows it holds. It takes no option that changes a threshold, the tuning length or the row selection,
because two reports that differ in one can give a withheld count back.

| Part | Content |
|---|---|
| totals | visible, train and dev rows, and rows dropped for a label conflict |
| fields | for each input field, the rows with and without a value |
| provenance | `real`, `synthetic`, `mixed` or `unknown`, from the dataset manifests |
| months | every calendar month from the first to the last visible one, gaps included |
| record | the isolation tier and the scorer code hash |

The project does not record whether a source file holds every transaction of a month, or whether an earlier decision read a
month. Both are always `unknown`. A task without a `time` split has `unknown` chronology and no months.

A month is judged with the window rule of section 1.2 with fixed settings: a tune part of 2 months, at least 50 rows in the
test month and at least 100 in the tune and in the train part. The tune and train parts, their labels included, are judged on
published months only, so a withheld month never counts toward a threshold. A month can so be reported unusable when
`replay run` would use it. A month that fails stays in the list with its reason and is left out of `decision_months`. Each
month also has its days with a row, the last month that its train part reaches, the months
with rows in that part, and the rows of its train and tune parts.

The category audit of a month counts the configured categories by their rows in the train part of that month, in the bins
0, 1-4, 5-9 and 10+. The bins 1 and 2-4 of section 1.10 are one bin here, because each is a cell under five. A category
with no row is **missing** and one with 1 to 4 rows is **rare**. The month lists both and counts its own rows in them.
Categories are zero-based indices in configured order. Their names are added unless the task is `local_only`.

When the train part of a month holds a withheld month, the month has no audit: its bins, both lists and both row counts
are withheld. They would give the withheld count back beside the published months. They are not counted again from the
published months alone, because a category of a withheld month would then look missing. So one small early month
withholds the audit of every month that trains on it.

A positive row count under five is withheld. A count whose complement is under five is withheld too. When any month count is
withheld, the smallest month count of five or more is withheld as well. The visible, train and dev totals, both counts of
every field and the count of conflict-dropped rows are then all withheld. The train and dev totals are also withheld when a
month has from one to four train rows or dev rows. A sum over earlier months adds only published counts, so it is a lower
bound.

These rules hold within one report. A later import or correction changes the rows, and `data carve`, `data import` and
`data profile` give exact dataset totals. These rules do not cover what a comparison with those gives.

### 1.13 Deferred predictions of the category evidence replay

The tool of section 1.10 also reads a saved replay of section 1.11. `--original` names the
replay's reference entry and `--reranked` an entry that sets both
`category_intelligence: frozen_cosine_v1` and `rerank_history: rolling_logit_v1`. The two
entries must match in everything else. Any other recipe and `--encoder` are refused. The tool
reads neither `rerank.json`, which leaves these entries out, nor `experiment.json`, which an
older run may hold with counts that section 1.11 now suppresses.

This mode fixes the publication minimum at 5, because two outputs with different minimums can be
subtracted. It refuses a run that holds more than one seed or more than one entry with both
options, and a run with an entry of section 1.8 or 1.9, whose sidecar counts it does not account for.

A supported run has no `rerank.json` or `confidence.json` in its replay folder. Code from commit
d51daea on writes neither for a run that this mode accepts. Code at ae96a88 or 9532beb could put
entries with category options into `rerank.json`, and the check does not count those figures. This
mode therefore refuses a replay folder that holds either name, without reading it, and also when it
cannot tell whether the file is there. Section 1.10 reads `rerank.json` as before.

The membership, report count and label checks of section 1.10 apply, to every entry of the report,
each over the months that it predicted. Every row of the combined
entry has a route. A window has one threshold and one fit status, and each saved filing must
follow from its confidence and threshold. Unlike section 1.10, a combined answer may differ from
the reference answer without usable weights. A right answer may be outside the saved top five,
which belongs to the head alone and not to the combined shortlist. Combined shortlist membership
is therefore null.

The score margin is the difference of the saved decimal values, so 0.79 against 0.8 is -0.01.

The report pools the rows that the combined entry deferred. It counts right and wrong answers by:

| Table | Values |
|---|---|
| score margin, confidence minus window threshold | from -0.01, -0.05, -0.10, -0.20 or -0.50 up to the next bound, below -0.50, no threshold |
| label agreement | reference and combined labels agree or disagree |
| train rows of the predicted category | 0, 1, 2-4, 5-9, 10+ |
| merchant familiarity | payee key seen in train, unseen, no key |
| text familiarity | exact text, case and spacing folded, seen in train, unseen, empty |

Train means the outer train part of the row's own window. Tune and test rows are never evidence.
It also gives the recorded filing of both entries and their descriptive coverage at the fixed
confidence cutoffs 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95 and 0.99. It gives no cutoff
targets, because no cutoff may be chosen on test rows. Both recorded points are released first,
then the combined coverage, then the reference coverage. Each coverage point also keeps the check of
section 1.10: the filed and correct groups of all released points, and their complements, hold 0 or
at least 5 rows, whatever is already public.

A count is published when it is 0 or at least 5. A value of a table with a smaller right or wrong
count is null, and more values are withheld until the withheld rest is publishable. A table that
cannot publish right and wrong counts gives row counts, or null.

Each release is also checked against all the others at once. A reader is taken to know which
combinations of the released and public groups are empty. Each published count is then a sum over
the other combinations. A release is withheld when some set of one to four rows becomes a linear
combination of published counts that was not one before. The check counts earlier releases of the
same report.

Every reader has the monthly counts by repeat payee that `report.json` states for every entry. The
other readers each also have the counts that one version of section 1.11 writes to
`experiment.json`, with its own suppression: the current version and the three before it, because an
older run may hold their counts. A count that a version withholds is not taken as public for its
reader. The check covers the reader with no `experiment.json` and each of these. All counts are
computed from the aligned predictions, and the saved file is not read. It withholds a release when
its check is too large to finish, and the report says that this happened.

The label agreement table gives no right and wrong counts when a monthly paired correctness cell is
small, as section 1.11 withholds transitions. The check covers linear reconstruction. It does not
cover bounds from a cell being at least one, another replay run, or a comparison with a later
import. All results are exploratory replay evidence, and a month read here counts as reused.

### 1.14 Replay challenger agreement

A replay entry may set `agreement: top1_v1` with a `companion`. A companion has the member
keys of a blend (`rung`, `backend`, `params`) and no weight: the two models are never joined.
Both keys are part of the settings hash when set, and `run batch` refuses them. Both models
must be local models, not baselines. An agreement entry uses no `blend` and no option of
sections 1.8, 1.9 or 1.11. The file must also hold the reference entry without these keys,
with the same seed and the same settings apart from `name`, `agreement` and `companion`.

```yaml
runs:
- name: reference
  rung: embedding_head
  lookup_first: true
- name: agree
  rung: embedding_head
  lookup_first: true
  agreement: top1_v1
  companion:
    rung: tfidf_logreg
    params: {char_ngram_min: 3, char_ngram_max: 5, money_field: amount, date_field: date, c_milli: 4000}
```

For each window the lookup, the entry's model and the companion train on outer train only,
with the entry's seed. The reference threshold is the ordinary combined threshold of all
outer tune rows, with the companion ignored.

- The label and confidence of every row are those of the ordinary entry.
- A lookup answer is filed exactly when the reference threshold files confidence 1.0.
  Without `lookup_first` there are no lookup answers.
- A model row whose companion top label differs from the model's top label is not filed.
- The agreement threshold is `select_threshold` of the task limit on the eligible outer tune
  rows: the model rows on which both labels agree, and the lookup rows when lookup answers are
  filed. A model row that agrees is filed when this threshold files its confidence.

No tune or test label enters training, and no test row enters a threshold. The threshold
can be lower than the reference threshold, so more agreeing rows can be filed. The filed
errors of a window are not bounded by the tune rule, which holds for every entry.

The prediction file adds `route`, `companion_label` (model rows) and `threshold`, the cut
that applied to the row. A row is filed when its route is `lookup` or its label is the
companion label, and its confidence meets `threshold`.

`replay/agreement.json` holds the isolation tier and scorer code hash and, for each
agreement entry name, these fields, without any count:

- `reference_match`: every configured seed of the entry has every test month of the replay,
  and every test row has the reference's label and, within `1e-6`, its
  confidence, and every lookup answer is filed as in the reference. A local accelerator may
  break this. Then the arms differ by more than the gate.
- `selection` and `confirmation`: the lookup-route cap on the choose months and on the
  confirm months. It asks whether any filing of model rows that keeps the filed lookup answers
  could meet the task limit. With `E` wrong and `L` filed lookup rows and `C` model rows whose
  label is right, the value is `feasible` when `E <= limit * (L + C)` and `infeasible`
  otherwise. The route is the recorded one. A confidence of 1.0 does not mean a lookup answer.

Each configured seed of the entry is judged alone, and seeds that differ give `unavailable`.
So does a configured seed that lacks a month of the split, also one with no finished window at
all. The other seeds never stand in for it.
The value is also `unavailable` without `lookup_first`; when a month is missing; when any of `E`,
`L - E`, `C` or the other model rows is from 1 to 4; when the choice rule has too few months
or an incomplete reference; and, for `confirmation`, unless the rule chose this entry. The
status is not a promise that the entry can win.

`replay run --keep-heads` (off by default) copies the fitted heads of each window it computes
to `replay/heads/e<entry>-<month>/<step>/` in the run folder. It accepts only entries whose
models are a logreg `embedding_head` or `tfidf_logreg`, so each head is a linear head and there
is at most one folder for an entry and month. It never overwrites a folder: a second copy of a
window takes the next suffix `.2`, `.3`. The flag is not a setting and is not in the run config,
and a window finished before a resume gets no head. A head stays in the project, holds tune row
IDs and predicted labels, and nothing serves it. The lookup table and the encoder weights are
not kept.

A head that cannot be copied or renamed does not fail its window. It changes no prediction,
count or report. `replay run` then returns the warning `head_not_kept` with the entry number
and month and no error text. A resume does not try again, because the window is finished.

### 1.15 Frozen encoder benchmark

A monthly Classify replay may compare its lookup-first 0.6B reference with two local CUDA
entries. Each sets `lookup_first: true`, `backend: local-cuda` and
`params: {encoder_dtype: float16}`. The precision control names `rung: embedding_head`
or `rung: qwen3-embedding-0.6b`. The larger candidate names `rung: qwen3-embedding-4b`.
Both use the same logreg head and accept the existing encoder batch size and length settings.
These entries use the ordinary lookup-first route and threshold rule. A blend, companion,
or another replay option is refused except for the dedicated reranker below. The standard reference omits
`encoder_dtype` and retains the existing 0.6B float32 behavior.

Planning checks the chosen registry entry at `fp16` with the existing hardware headroom
and task limits. The worker still checks free CUDA memory and verifies cached weights. The
reported memory is an estimate. The benchmark selector belongs to monthly replay and
does not add a rung to the Classify ladder or change the pipeline block config.
The chosen model ID, revision and dtype enter the benchmark settings hash and the stored
config checked by resume. The worker refuses a revision that differs from the plan.
`improve diagnose` checks the reported benchmark identity against the stored config as
SPEC-018 section 1.6 requires. Existing entries retain their settings hash and config.

#### Dedicated 4B reranker

A lookup-first Classify entry on the explicit `qwen3-embedding-4b` benchmark may
set `category_rerank: qwen3_4b_fp16_v1`. This is a replay-only option and may
not be combined with another replay option or a blend. Its first pilot uses
seed 1337 and encoder params `encoder_dtype: float16`, `batch_size: 2`,
`max_length: 256` and `c_milli: 100000`. The same option supports other valid
benchmark head settings. The selected verified `qwen3-reranker-4b` at FP16
must fit the task limits and hardware separately from the encoder. Both pinned
model identities and precisions enter the settings hash and resume config.
Keep-heads retains only the fitted linear head.

Use the ordinary lookup route and preserve its labels, confidences and filing
from the ordinary candidate`s tune threshold. For model-routed tune and test
rows, cache the ordered head shortlist, probabilities and CPU vectors. Only
earlier outer train rows may be used as examples. For each of the head`s up to
five labels, use the row text as Query and the category plus up to three
nearest same-category train examples by cosine similarity as Document.
Resolve equal similarities by train order. Use the fixed PairPrompt with
untrusted text in the Query and Document data positions only. PairPrompt cuts
the Query and Document separately to 256 tokens each. Long examples may be
truncated or omitted when the Document reaches that limit.

Release the encoder and its unused CUDA allocations before loading the
verified cached reranker, under the local CUDA device lock and free-memory
checks. Run the reranker at FP16, one pair at a time, using logits at the last
position for yes (9693) and no (2152), as verified against the pinned tokenizer.
Release both models on every exit. The candidate score is log of the head
probability plus log of the reranker`s two-token yes probability. Ties keep
head order. Confidence is the head shortlist probability mass, capped at one,
times the winner`s softmax probability over the shortlist.

Use the existing threshold selector on the chronological outer tune rows that
are model-routed or would be filed by the ordinary lookup path. Only the model
rows use the resulting threshold. Keep the existing replay choice and win
rules. Model data and per-row diagnostics stay local.

### 1.16 Retained shortlist diagnostic

`python -m tools.replay_shortlist --project PROJECT --run RUN --entry ENTRY --seed SEED`
reads one ordinary lookup-first frozen encoder benchmark entry with saved encoder ID,
revision and dtype. The caller supplies a trusted local replay with retained heads.
The tool checks the saved task, dataset, entry, window settings and head lineage.
The replay must have five selection windows followed by one or more confirmation
windows. The five selection windows must agree with the monthly plan rebuilt through the
saved selection cutoff. Visible dataset identity checks cover train and dev.
The tool loads row content only through the cutoff and opens only the five
selection windows' prediction files and retained heads.
It refuses absent or ambiguous heads, mismatched evidence and stale predictions.
It verifies the head manifest and uses the existing local ranked predictor, including
its pinned encoder and saved dtype. Ranked prediction uses the local CUDA device
lock and releases the encoder and unused CUDA allocations before the next window.
No model is fitted or downloaded.

For each window the tool rebuilds the payee lookup from the replay train part and
recreates its threshold from the replay tune part using the ordinary lookup rule.
It verifies the saved top label and confidence on every test row using absolute
tolerance `1e-6`. Only model-routed rows contribute to shortlist accuracy.
The diagnostic performs no scoring on confirmation or holdout rows.

The JSON report pools the five selection windows and names its isolation tier and
scorer code hash. Each value has a source of `caller_declared`, or `unavailable`
when the value is `unknown`. The tool does not attest to either value. It reports all
rows, model-routed rows, model-routed top-one, top-three and top-five correct counts,
and the number of wrong top-one answers recoverable within the top three and five.
It withholds the whole count block if any of the disjoint model rank buckets or
lookup correct and incorrect buckets contains one to four rows. The output and
refusals contain no row content or labels. The output is exploratory evidence.

### 1.17 Local aggregate experiment report

Run the following command from the repository:

```sh
uv run python -m tools.replay_export --project PROJECT --run RUN_ID --output-dir NAME [--schema-version 1|2]
```

`NAME` is a new directory directly inside the visible project. The tool writes
`report.json` and `report.md` there. Both are local-only. An existing destination
is refused. The tool reads the saved run record, config and aggregate report.
It verifies the Classify task and the saved choice against the matching visible
task spec. It uses the recorded task version and accepts a current task spec
only if its hash matches the recorded hash. Linked replay and task files are
refused. The tool opens no protected store, prediction, dataset or model file.

A complete replay has every planned month for every configured entry and seed,
with no failed entries. The tool checks the report's identity, settings, counts,
candidate pooling and choice against the saved inputs. A completed replay can
have fewer usable months than requested and no winner. Missing, unsupported
or inconsistent inputs are refused before writing either report.

The JSON report has these fields:

| Field | Meaning |
|---|---|
| `schema_version` | Integer `1` or `2`, chosen as below. |
| `evidence` | `visible_classification_replay`. |
| `privacy_class` | `local_only`. |
| `source_sha256`, `config_sha256` | SHA-256 of the saved aggregate report and run config bytes respectively. |
| `provenance` | `isolation_tier` and `scorer_code_hash`. Both are `unknown` in the supported source layout. |
| `min_group` | The disclosure minimum of 5. |
| `candidates` | One record per named group, ordered by first appearance, including the reference. |
| `selection` | The saved choice `reason` and one-based `chosen_index` and `winner_index` or null. |
| `caveats` | Fixed statements about evidence, pooling and disclosure. |

Each candidate has a one-based `index`, `role` (`reference` or `candidate`),
`candidate_fingerprint`, `model_fingerprint`, `metrics` and `gate`. The
candidate fingerprint is the saved and verified settings SHA-256, independent
of candidate name and seed. Use source SHA-256 and index to distinguish two
entries with the same fingerprint in one report. The model fingerprint hashes
the saved encoder and optional reranker pins. It is `unknown` when the saved
settings do not pin every model, and it identifies a configuration rather
than a trained artifact. The gate is the replay selection status
(`reference`, `qualified`, `not_qualified` or `not_evaluated`).

The schema version follows the run and `--schema-version`:

| Run | No option | `--schema-version 1` | `--schema-version 2` |
|---|---|---|---|
| An entry sets `rerank_confidence` | 2 | refused | 2 |
| Every other run | 1 | 1 | 2 |

Version 1 has the fields above and exactly the six candidate fields, as before version 2
existed. An older pipeline with a step fitted or added during the replay keeps this output, so
its `model_fingerprint` does not tell such a candidate from the plain pinned models. Use
version 2 to tell them apart. A `rerank_confidence` run has no version 1 output.

In version 2 a candidate is replay-only when its entry sets `fallback_confidence`,
`rerank_confidence`, `category_rerank: top5_neighbour_logit_v1`, `category_intelligence` or
`rerank_history`. Each of these fits or adds a step during the replay that is not kept with any
model weights. Such a candidate has a seventh field, `replay_only`, with the value `true`, and
its `model_fingerprint` is `unknown`: the pinned models do not give its results. Its
`candidate_fingerprint` still identifies the configuration. The Markdown marks it too. It is
not a model to import or serve. Every other candidate has the six fields of version 1,
including a dedicated reranker entry of section 1.15 without `rerank_confidence`. A reader of
version 1 must refuse version 2.

Metrics pool all test months and seeds. The same visible row can count once per seed.
`evaluated` counts decisions, `filed` counts accepted decisions, `errors`
counts wrong filed decisions and `correct` counts correct top-1 labels across
all evaluated decisions, including deferred decisions. `filing_rate` is
`filed / evaluated`, `filed_error_rate` is `errors / filed`, and `accuracy` is
`correct / evaluated`. Filed accuracy is `1 - filed_error_rate` when defined.
A rate with a zero denominator is null.

The tool withholds the entire metric bundle when the evaluated count is below
five or any of the four filed/deferred by correct/incorrect cells has one to
four decisions. It applies the same withholding when pooling across seeds would
hide a cell that small in a whole-seed total. All seven fields are null when
withheld. The tool also withholds all metric bundles if two evaluated totals
would disclose a positive difference below five. It publishes no other window,
seed, split, label or transition counts. The Markdown uses the same disclosed
values and fixed wording. These reports are development evidence only.
Repeated testing on the visible rows can bias selection.

### 1.18 In-memory Classify prediction evidence

An opt-in Classify prediction can produce an immutable `PredictionEvidence` from
signals available when the answer is made. The first producer is the model route of
`qwen3_4b_fp16_v1`. It uses the existing head, reranker and outer train vectors in
the same prediction pass. It leaves the prediction, lookup routing, threshold
selection, gate, settings hashes, saved files and resume contract as before.

The fields are numeric or boolean. Each field is null when its signal is unavailable.
A null evidence record means the route has no evidence, as for lookup. Zero and false
are measured values. Evidence contains no predicted label, target label, correctness
flag, identifier or row text.

| Field | Signal |
|---|---|
| `head_top_probability` | Original head top probability |
| `head_top_gap` | Original head top probability minus runner-up, null for a single candidate |
| `chosen_head_probability` | Original head probability of the final winner |
| `chosen_log_yes` | Reranker's two-token log yes probability of the final winner |
| `head_agrees` | Whether the head and reranker chose the same top label |
| `final_confidence` | Final confidence from section 1.15 |
| `final_margin` | Final confidence minus runner-up confidence on the same shortlist mass scale, null for a single candidate |
| `nearest_train_similarity` | Cosine similarity to the nearest earlier outer train row |
| `neighbour_agreement` | Fraction of up to three closest earlier outer train rows labelled as the final winner, ties in train order |
| `train_support` | Number of earlier outer train rows labelled as the final winner |

An owner-operated Python caller may pass `evidence=ReplayEvidenceCapture(entry_index)`
to `run_replay` for one dedicated entry by its one-based position in the candidate file.
The caller gets the completed capture in `capture.result`. It contains only selection
windows, in chronological order, with separate tune and test tuples, including null slots
for lookup. Tune tuples are in row-ID order and test tuples in test input order. It refuses
resume, incomplete replays, missing evidence, agent mode and remote backends. It
refuses any entry using experiment, agreement, fitted confidence or legacy rerank
options whose sidecar aggregates are outside the disclosure check. The dedicated
reranker remains supported. An ordinary call does not collect evidence. Evidence is
never written to disk or returned through the CLI or MCP replay operation.

These limits concern what leaves the replay. Section 1.19 makes the replay read the same
signals itself, in memory, to fit a confidence. That internal use gives no caller a record
and is not a capture. The owner capture refuses a file with an entry of section 1.19, as a
fitted confidence.

`python -m tools.replay_prediction_evidence --project PROJECT --task TASK --dataset DATASET
--file FILE --entry-index N` runs a fresh monthly replay with this capture and prints one
local JSON object. On an incomplete replay the tool may print the newly created
local run ID to stderr for the owner to find the ordinary replay report.
Use `--help` for the ordinary window settings. The object identifies
the isolation tier and scorer code hash and holds exploratory selection diagnostics only.
It gives pooled deferred right and wrong counts for the entry across both routes.
It withholds both counts when a pooled filed or deferred outcome cell is from one to
four or when the joint disclosure check refuses the release.

For model-routed deferred rows, the diagnostic measures whether higher values distinguish
right from wrong on the same rows as final confidence. It reports coarse AUC bands using
only within-month pairs, pooled by pair count, and half credit for a tie. It compares
each signal in the table against final confidence using prespecified bins. Probabilities,
gaps, agreements and margins use quarters of the unit interval. Cosine similarity first
maps from minus one through one to the unit interval. Log yes is converted to a probability
for binning. Train support uses 0, 1 to 4, 5 to 9 and 10 or more. A band is the lower
tenth of the binned AUC, with 1.0 reserved for an AUC of one. A comparison is withheld
if a signal is missing on any deferred model row, there are no right/wrong pairs, or
any underlying nonempty month, bin and outcome cell is smaller than five.

Use the joint disclosure check of section 1.13 with the per-window filing and correctness
counts by repeat payee of every entry as known groups. Check the deferred counts and the
underlying within-month histograms of each comparison together with earlier releases.
Withhold a release when the check refuses it and set `disclosure_limited` when any
joint check exceeds its search limit. The `discrimination_status` is `unavailable`
when all AUC comparisons are withheld and `available` otherwise. A withheld
comparison gives only null. Fixed bins can group distinct scores together, and
sparse months can withhold every comparison even when pooled counts are available.
The disclosure check validates row groups. It does not validate disclosures from
unbinned pair counts. The result contains no per-window figures, labels, row values
or identifiers. The check covers linear reconstruction within one replay release.
Confirmation and tune rows do not contribute to the diagnostic. The diagnostic fits
no model, chooses no feature and sets no threshold.

### 1.19 Evidence confidence for the dedicated reranker

A dedicated reranker entry of section 1.15 may set `rerank_confidence: evidence_logistic_v1`.
It is a replay-only option and needs `category_rerank: qwen3_4b_fp16_v1`. It is part of the
settings hash when set, and `run batch` refuses it. An entry that omits it keeps its config,
hash and results. The option replaces the confidence of model-routed rows by a fitted
probability that the final top label is right. Lookup answers, lookup filing and every label
stay as in section 1.15.

For a scored month whose first tune month is `f`, the history months are the four calendar
months `f-4` to `f-1`. With 2 tune months and scored month `m` they are `m-6` to `m-3`. A
history month is planned by the window rule of section 1.2 with a test minimum of 1 row. The
train and tune minimums, the tuning length and the two-label rule are unchanged. A month that
is empty or not eligible is left out. No earlier month takes its place.

A history month is answered out of sample, as a window of its own. The lookup and the head
train on the rows before its tune months, which serve as their dev rows. Its model-routed rows
are reranked with the signals of section 1.18 and examples from its own train rows. Its tune
rows are not reranked. A history month that is also a scored window of this replay takes that
window's test predictions, which are the same computation. Each needed month is answered once
for each entry and process. The results stay in memory and are computed again after a resume.
No row of the scored month or of its tune months enters the fit. When fewer than two history
months are eligible, none is answered.

The fit is a CPU logistic regression with an intercept, an L2 penalty with `C=1`, the lbfgs
solver and seed 1337. Its target is whether the unchanged final label equals the visible label.
It has seven unscaled features, in this order: the natural logarithm of
`chosen_head_probability` (a probability of 0 is missing, with no floor), `chosen_log_yes`,
`head_top_gap`, `final_margin`, `head_agrees` as 0 or 1, `nearest_train_similarity` and
`neighbour_agreement`.

The fit needs at least two history months with a model-routed row, at least 50 model-routed
rows in them, both outcomes and every feature present and finite on every such row. Only the
history months and the scored window's tune rows decide between a fit and a fallback. A window
is fitted when the history supports a fit and every model-routed tune row has every feature.
Otherwise it falls back: its confidences, threshold and filing are exactly those of section
1.15, and its test rows need no feature.

When a window is fitted, the selector of section 1.15 runs on the same eligible outer tune rows
with the fitted values and the same task limit. The fit, the decision and the threshold are
frozen before the fit is applied to any test row. A fitted window with a model-routed test row
that lacks a feature is incomplete and fails with `E_CHECK_FAILED`. No value is imputed and the
threshold does not change. Lookup rows have no signals and need none. Test rows never enter the
fit, the decision or the threshold.

The scorer stamps each prediction and each set of signals with the input position it scored,
the model-routed tune rows first and then the model-routed test rows. A dedicated reranker
window takes the one at a position only for the row at that position. It fails with
`E_CHECK_FAILED` when either list is short, long or out of order, also when the rows that changed
places have equal values. No value of a row identifies it. Positions stay in memory and are
neither written nor reported. A history row whose signals do not match its route fails the same
way.

`replay/rerank_confidence.json` holds the isolation tier, the scorer code hash and, for each
finished window of each such entry, the entry name, seed, month and `status`: `fitted` or
`fallback`. It holds no reason, count, score or row value. A window is finished when its
checkpoint has been written, or read back on a resume, so a failed window is not listed. A
status file is written beside each window checkpoint, before it, and keeps the word across a
resume. A checkpoint without it is refused. No signal, feature, weight or new prediction column
is written. The existing `confidence` column holds the fitted value.

With `--keep-heads`, only the linear head of each scored window is kept. History heads and the
fitted regression are not kept, so a kept head does not reproduce the fitted confidence. The
opted-in result is replay evidence only.

## 2 Requirements

- **REQ-016-01** `[M3 · S-M3-14]` `replay.run` in mode `months` MUST build the windows of section 1.2, and no train or tune row MUST be dated in or after its test month.
- **REQ-016-02** `[M3 · S-M3-14]` `replay.run` in mode `payees` MUST put each payee in the fold of section 1.3, and no train or tune row of a fold MUST have a payee of that fold.
- **REQ-016-03** `[M3 · S-M3-14]` A replay MUST list a skipped window with its reason and counts, and MUST be refused with `E_VALIDATION` before any training when fewer than two windows are usable or when mode `months` is used on a task without a `time` split.
- **REQ-016-04** `[M3 · S-M3-14]` A replay MUST read train and dev rows only, `subledger.replay` MUST NOT import `subledger.scoring`, `subledger.data.holdout` or `subledger.storage.protected`, and a replay MUST leave the holdout quota unchanged.
- **REQ-016-05** `[M3 · S-M3-14]` A replay MUST own one run record with `purpose` `"replay"`, and `eval.run`, `eval.compare`, `promote` and `predict.run` MUST refuse it with `E_VALIDATION` before any quota charge.
- **REQ-016-06** `[M3 · S-M3-14]` The report MUST hold the integer counts of section 1.4 for each window, seed and rung, for all rows, repeat payees and new payees, and the counts MUST equal those recomputed from `predictions.parquet`.
- **REQ-016-07** `[M3 · S-M3-14]` The same pipeline, data, settings and seed on one machine MUST give the same `predictions.parquet` content when the pipeline's blocks are exact or run on `local-cpu`.
- **REQ-016-08** `[M3 · S-M3-14]` On synthetic data where the labels of some payees change from one month on, mode `months` MUST show a higher error among filed rows after the change than before it.
- **REQ-016-09** `[M3 · S-M3-14]` The report MUST state `n_other_pipelines`, counted for the task over every `dataset_hash`, and a repeat of the same pipeline MUST NOT raise it.
- **REQ-016-10** `[M3 · S-M3-14]` `replay.compare` MUST apply the rule of section 1.5 and MUST refuse two replays that differ in task, `dataset_hash`, mode, settings or seeds.
- **REQ-016-11** `[M3 · S-M3-14]` The replay operations MUST be available through the CLI and MCP, MUST apply the task's privacy class to every backend before training, and their output MUST hold counts and IDs only.
- **REQ-016-20** `[M3 · S-M3-18]` `data.review_labels` MUST rank suspects as in section 1.6, MUST accept only a `payees` replay with one seed, and on synthetic data with 3% planted wrong labels its suspects MUST hold a higher share of planted errors than its random rows.
- **REQ-016-21** `[M3 · S-M3-18]` The review file MUST NOT show which rows are suspects or what the model predicted, and a text cell that starts with `=`, `+`, `-`, `@`, a tab or a carriage return MUST be written with a leading apostrophe.
- **REQ-016-22** `[M3 · S-M3-18]` `data.review_apply` MUST change a label only through `data.correct`, MUST refuse the whole file before any change when a `decision` is not empty, `ok` or a label of the task, and MUST give the same result when it is run twice.
- **REQ-016-23** `[M3 · S-M3-18]` `data.review_apply` MUST return the decided and wrong counts for suspects and for random rows, and the output of both review operations MUST hold counts, IDs and the file path only.
- **REQ-016-24** `[M3 · S-M3-18]` A label review MUST NOT read or name a holdout row, and MUST NOT delete a row.
- **REQ-016-25** `[M3 · S-M3-22]` The monthly replay MUST validate the replay-only option and distinguish its settings while preserving ordinary replay hashes, configs and resume.
- **REQ-016-26** `[M3 · S-M3-22]` The correctness fit MUST use only the model-routed predictions of the reserved outer train month from the strictly earlier inner fit and tune of section 1.8.
- **REQ-016-27** `[M3 · S-M3-22]` The candidate MUST preserve ordinary outer lookup routing and predicted labels while using the combined threshold and test-time confidence rule of section 1.8.
- **REQ-016-28** `[M3 · S-M3-22]` A paired replay MUST report both arms on the same seeds and windows, persist the local diagnostics of section 1.8, and reproduce them on resume.
- **REQ-016-29** `[M3 · S-M3-23]` The monthly replay MUST validate `category_rerank`, refuse it outside replay and with `fallback_confidence`, and keep the settings hash and config of entries that do not set it.
- **REQ-016-30** `[M3 · S-M3-23]` The rerank weights MUST be fitted only on model-routed rows of the reserved outer train month with evidence from the inner train prefix, and without a usable fit the candidate MUST keep the base answers.
- **REQ-016-31** `[M3 · S-M3-23]` The candidate MUST keep lookup answers, choose only a category of the base's top five, take evidence from outer train only, and choose its combined threshold on outer tune rows only.
- **REQ-016-32** `[M3 · S-M3-23]` A paired replay MUST persist the aggregate counts of section 1.9 without row content and reproduce them on resume.

- **REQ-016-33** `[M3 · S-M3-24]` The local tool MUST validate paired replay lineage and exact visible window membership before returning aggregate diagnostics.
- **REQ-016-34** `[M3 · S-M3-24]` Label and sufficiency diagnostics MUST pool the historical support, ambiguity, drift and volume measures of section 1.10 before suppression.
- **REQ-016-35** `[M3 · S-M3-24]` Neighbour and context diagnostics MUST use only earlier window train rows, with optional frozen local inference and pooled, suppressed counts.
- **REQ-016-36** `[M3 · S-M3-24]` The report MUST count historical merchant match support, collisions, ambiguity and replacements as in section 1.10.
- **REQ-016-37** `[M3 · S-M3-24]` The report MUST aggregate anonymous category confusions and potential-fix intersections without serializing row identifiers.
- **REQ-016-38** `[M3 · S-M3-24]` The report MUST show recorded filing, reranker fit fallback and tie-preserving descriptive coverage with uncertainty and tuning availability.
- **REQ-016-39** `[M3 · S-M3-25]` Replay MUST accept the two independent versioned options and their combination, reject incompatible entries, and preserve ordinary and legacy option settings hashes.
- **REQ-016-40** `[M3 · S-M3-25]` Category evidence MUST use only configured prototypes and training-prefix examples, and score configured categories without examples.
- **REQ-016-41** `[M3 · S-M3-25]` Historical reranking MUST pool each model-routed fit row once from eligible earlier-only splits and use the existing threshold rule on all outer tune rows in the eight-window comparison.
- **REQ-016-42** `[M3 · S-M3-25]` The aggregate comparison MUST use aligned rows and report suppressed anonymous confusion changes and unseen-category counts.
- **REQ-016-43** `[M3 · S-M3-26]` `data readiness` MUST report the visible train and dev totals, field completeness and provenance of section 1.12 from train and dev rows only, MUST mark unrecorded facts `unknown`, and MUST name the isolation tier and scorer code hash.
- **REQ-016-44** `[M3 · S-M3-26]` The readiness report MUST list every calendar month of the visible range with its coverage and, by the fixed window rule of section 1.12, whether it can be a test month, and MUST keep each month that cannot with its reason.
- **REQ-016-45** `[M3 · S-M3-26]` For each month whose train part holds no withheld month, the readiness report MUST count the configured categories by their earlier rows and MUST list the missing and rare ones, using no row of that month or later for those counts; for every other month it MUST withhold the audit.
- **REQ-016-46** `[M3 · S-M3-26]` The readiness report MUST withhold small row counts and every total or statistic that gives one back as section 1.12 says, MUST take no option that changes a threshold, the tuning length or the row selection, MUST leave out category names for a `local_only` task, and MUST hold no row ID, row text or field value.
- **REQ-016-47** `[M3 · S-M3-27]` For a category evidence replay the diagnostics MUST accept only the reference entry paired with the entry that sets both options, MUST refuse the runs, sidecar files and the other minimum that section 1.13 names, MUST verify alignment and saved filing as in section 1.13, and MUST report combined shortlist membership as null.
- **REQ-016-48** `[M3 · S-M3-27]` The report MUST count the right and wrong deferred rows of the combined entry by the five tables of section 1.13, using only the train part of each row's window as evidence, and MUST give descriptive coverage without cutoff targets.
- **REQ-016-49** `[M3 · S-M3-27]` The deferred report MUST withhold a count of one to four, its complement and any release that gives one back together with all public and earlier releases, of every entry, as section 1.13 says, and MUST hold no row ID, label, category name or text.
- **REQ-016-50** `[M3 · S-M3-28]` The monthly replay MUST accept `agreement: top1_v1` with a companion only as section 1.14 says, MUST refuse it elsewhere before training, and MUST keep the settings hash, config and resume of entries that do not set it.
- **REQ-016-51** `[M3 · S-M3-28]` An agreement entry MUST keep the ordinary labels, confidences and lookup filing, MUST NOT file a model row whose companion top label differs, and MUST choose its model threshold with the existing rule on eligible outer tune rows only, as section 1.14 says.
- **REQ-016-52** `[M3 · S-M3-28]` An agreement replay MUST report the lookup-route cap of section 1.14 for the selection and confirmation months from recorded routes, without counts, over every configured seed, and MUST say `unavailable` in every case that section 1.14 names.
- **REQ-016-53** `[M3 · S-M3-28]` `replay run` MUST keep fitted window heads only with `--keep-heads`, inside the run folder, without overwriting, the flag MUST change no config, prediction or count, also when a head cannot be kept, and a head that is not kept MUST be reported as a warning.
- **REQ-016-60** `[M3 · S-M3-30]` Monthly replay MUST select and check the explicit frozen encoder benchmark entries of section 1.15 before training.
- **REQ-016-61** `[M3 · S-M3-30]` Benchmark settings and resume MUST bind the encoder ID, revision and dtype while legacy entries keep their config and settings hash.
- **REQ-016-62** `[M3 · S-M3-31]` The shortlist diagnostic MUST validate the saved replay, reconstructed lookup and retained head against the five selection windows as in section 1.16.
- **REQ-016-63** `[M3 · S-M3-31]` The shortlist diagnostic MUST report only the pooled exploratory counts and apply the suppression rule in section 1.16.
- **REQ-016-64** `[M3 · S-M3-32]` Replay MUST check opt-in dedicated reranker selection and bind both model identities for resume as in section 1.15.
- **REQ-016-65** `[M3 · S-M3-32]` Dedicated reranker replay MUST preserve ordinary lookup decisions and use only the candidates, earlier evidence and tune rows of section 1.15.
- **REQ-016-66** `[M3 · S-M3-32]` Dedicated reranker scoring MUST verify the pinned answer tokens, load at FP16 batch one and release each CUDA model before loading the next as in section 1.15.
- **REQ-016-67** `[M3 · S-M3-33]` The local replay export MUST write deterministic JSON and Markdown with aggregate metrics, fingerprints and the selection outcome as in section 1.17.
- **REQ-016-68** `[M3 · S-M3-33]` The export MUST withhold small cells and their complements and disclose only the fields of section 1.17.
- **REQ-016-69** `[M3 · S-M3-33]` The export MUST refuse incomplete or invalid visible replay inputs and existing destinations as in section 1.17.
- **REQ-016-70** `[M3 · S-M3-34]` The dedicated predictor MUST capture the optional Classify signals of section 1.18 during prediction without changing its answers.
- **REQ-016-71** `[M3 · S-M3-34]` Replay MUST expose evidence only through the complete, fresh, local selection capture of section 1.18.
- **REQ-016-72** `[M3 · S-M3-34]` The local diagnostic MUST release only selection aggregates that pass the disclosure rules of section 1.18.
- **REQ-016-73** `[M3 · S-M3-35]` The monthly replay MUST accept `rerank_confidence: evidence_logistic_v1` only on a dedicated reranker entry as section 1.19 says, MUST refuse it in `run batch` and in owner evidence capture, and MUST keep the settings hash and config of entries that do not set it.
- **REQ-016-74** `[M3 · S-M3-35]` The evidence confidence MUST be fitted only on out-of-sample model-routed predictions of the history months of section 1.19, MUST keep lookup decisions and labels, MUST decide between fit and fallback and choose the threshold from history and outer tune rows only, MUST refuse an incomplete fitted window and miscounted or misplaced predictions or signals with `E_CHECK_FAILED`, and without a usable fit MUST give exactly the results of section 1.15.
- **REQ-016-75** `[M3 · S-M3-35]` Replay MUST answer each needed history month once in a process, MUST report only `fitted` or `fallback`, and only for a window whose checkpoint was written or read back, MUST give the same results after a resume and MUST write no signal or new prediction column.
- **REQ-016-76** `[M3 · S-M3-36]` Replay MUST read the isolation tier once after the binding check and MUST name that tier in its local summaries and captured evidence as section 1.4 says.
- **REQ-016-77** `[M3 · S-M3-36]` The export MUST write schema version 1 with its six candidate fields by default, MUST write version 2 on request, and by default for a run with `rerank_confidence`, which it MUST refuse as version 1, and MUST mark replay-only candidates in version 2 only, as section 1.17 says.

## 3 Acceptance

- **AC-016-01** `[REQ-016-01]` `tests/replay/test_windows.py::test_req_016_01_months_never_train_on_the_future`
- **AC-016-02** `[REQ-016-02]` `tests/replay/test_windows.py::test_req_016_02_payees_stay_in_one_fold`
- **AC-016-03** `[REQ-016-03]` `tests/replay/test_windows.py::test_req_016_03_small_windows_are_skipped_or_refused`
- **AC-016-04** `[REQ-016-04]` `tests/replay/test_boundary.py::test_req_016_04_no_holdout_access`
- **AC-016-05** `[REQ-016-05]` `tests/replay/test_boundary.py::test_req_016_05_replay_cannot_be_scored_or_served`
- **AC-016-06** `[REQ-016-06]` `tests/replay/test_report.py::test_req_016_06_counts_match_predictions`
- **AC-016-07** `[REQ-016-07]` `tests/replay/test_run.py::test_req_016_07_repeat_is_identical`
- **AC-016-08** `[REQ-016-08]` `tests/replay/test_run.py::test_req_016_08_planted_change_is_visible`
- **AC-016-09** `[REQ-016-09]` `tests/replay/test_report.py::test_req_016_09_counts_other_pipelines`
- **AC-016-10** `[REQ-016-10]` `tests/replay/test_compare.py::test_req_016_10_compare_rule_and_refusals`
- **AC-016-11** `[REQ-016-11]` `tests/replay/test_surfaces.py::test_req_016_11_cli_mcp_and_privacy`
- **AC-016-20** `[REQ-016-20]` `tests/data/test_label_review.py::test_req_016_20_suspects_beat_random`
- **AC-016-21** `[REQ-016-21]` `tests/data/test_label_review.py::test_req_016_21_file_is_blind_and_safe`
- **AC-016-22** `[REQ-016-22]` `tests/data/test_label_review.py::test_req_016_22_apply_uses_correct`
- **AC-016-23** `[REQ-016-23]` `tests/data/test_label_review.py::test_req_016_23_outcome_counts`
- **AC-016-24** `[REQ-016-24]` `tests/data/test_label_review.py::test_req_016_24_visible_rows_only`
- **AC-016-25** `[REQ-016-25]` `tests/replay/test_confidence.py::test_req_016_25_option_and_legacy_resume`
- **AC-016-26** `[REQ-016-26]` `tests/replay/test_confidence.py::test_req_016_26_inner_fit_and_raw_fallback`
- **AC-016-27** `[REQ-016-27]` `tests/replay/test_confidence.py::test_req_016_27_routing_labels_and_threshold`
- **AC-016-28** `[REQ-016-28]` `tests/replay/test_confidence.py::test_req_016_28_paired_replay_and_resume`
- **AC-016-29** `[REQ-016-29]` `tests/replay/test_rerank.py::test_req_016_29_option_identity_and_refusals`
- **AC-016-30** `[REQ-016-30]` `tests/replay/test_rerank.py::test_req_016_30_earlier_fit_and_fallback`
- **AC-016-31** `[REQ-016-31]` `tests/replay/test_rerank.py::test_req_016_31_changed_ranking_routes_and_threshold`
- **AC-016-32** `[REQ-016-32]` `tests/replay/test_rerank.py::test_req_016_32_aggregate_counts_and_resume`

- **AC-016-33** `[REQ-016-33]` `tests/replay/test_diagnostics.py::test_req_016_33_replay_alignment_and_redaction`
- **AC-016-34** `[REQ-016-34]` `tests/replay/test_diagnostic_labels.py::test_req_016_34_historical_labels_and_training_support`
- **AC-016-35** `[REQ-016-35]` `tests/replay/test_diagnostic_neighbours.py::test_req_016_35_uses_only_historical_neighbours`, `tests/replay/test_diagnostic_embeddings.py::test_req_016_35_frozen_embeddings_use_local_window_inputs`
- **AC-016-36** `[REQ-016-36]` `tests/replay/test_diagnostics.py::test_req_016_36_merchant_support_and_replacements`
- **AC-016-37** `[REQ-016-37]` `tests/replay/test_diagnostics.py::test_req_016_37_anonymous_confusions_and_overlaps`
- **AC-016-38** `[REQ-016-38]` `tests/replay/test_diagnostics.py::test_req_016_38_filing_ties_and_uncertainty`

- **AC-016-39** `[REQ-016-39]` `tests/replay/test_experiment.py::test_req_016_39_replay_recipe_identity`
- **AC-016-40** `[REQ-016-40]` `tests/replay/test_experiment.py::test_req_016_40_semantic_evidence_uses_config_and_prefix`
- **AC-016-41** `[REQ-016-41]` `tests/replay/test_experiment.py::test_req_016_41_four_arms_eight_windows`
- **AC-016-42** `[REQ-016-42]` `tests/replay/test_experiment.py::test_req_016_42_pooled_confusions_and_unseen`
- **AC-016-43** `[REQ-016-43]` `tests/replay/test_readiness.py::test_req_016_43_visible_totals_and_unknown_provenance`
- **AC-016-44** `[REQ-016-44]` `tests/replay/test_readiness.py::test_req_016_44_every_month_is_listed`
- **AC-016-45** `[REQ-016-45]` `tests/replay/test_readiness.py::test_req_016_45_categories_by_earlier_history`
- **AC-016-46** `[REQ-016-46]` `tests/replay/test_readiness.py::test_req_016_46_small_cells_and_names_are_withheld`
- **AC-016-47** `[REQ-016-47]` `tests/replay/test_diagnostic_deferred.py::test_req_016_47_combined_recipe_and_alignment`
- **AC-016-48** `[REQ-016-48]` `tests/replay/test_diagnostic_deferred.py::test_req_016_48_deferred_tables`
- **AC-016-49** `[REQ-016-49]` `tests/replay/test_diagnostic_deferred.py::test_req_016_49_small_cells_across_releases`
- **AC-016-50** `[REQ-016-50]` `tests/replay/test_agreement.py::test_req_016_50_option_identity_and_refusals`
- **AC-016-51** `[REQ-016-51]` `tests/replay/test_agreement.py::test_req_016_51_gate_threshold_and_resume`
- **AC-016-52** `[REQ-016-52]` `tests/replay/test_agreement.py::test_req_016_52_lookup_cap_status`
- **AC-016-53** `[REQ-016-53]` `tests/replay/test_agreement.py::test_req_016_53_kept_heads`
- **AC-016-60** `[REQ-016-60]` `tests/replay/test_embedding_benchmark.py::test_req_016_60_selects_only_explicit_local_benchmark`
- **AC-016-61** `[REQ-016-61]` `tests/replay/test_embedding_benchmark.py::test_req_016_61_binds_encoder_identity_on_resume`
- **AC-016-62** `[REQ-016-62]` `tests/replay/test_shortlist.py::test_req_016_62_validates_selection_and_retained_predictions`
- **AC-016-63** `[REQ-016-63]` `tests/replay/test_shortlist.py::test_req_016_63_pools_and_suppresses_counts`
- **AC-016-64** `[REQ-016-64]` `tests/replay/test_dedicated_rerank.py::test_req_016_64_binds_opt_in_model_identity`
- **AC-016-65** `[REQ-016-65]` `tests/replay/test_dedicated_rerank.py::test_req_016_65_preserves_lookup_and_respects_window`
- **AC-016-66** `[REQ-016-66]` `tests/replay/test_dedicated_rerank.py::test_req_016_66_separates_cuda_models_and_checks_answer_tokens`
- **AC-016-67** `[REQ-016-67]` `tests/replay/test_export.py::test_req_016_67_exports_deterministic_reports`
- **AC-016-68** `[REQ-016-68]` `tests/replay/test_export.py::test_req_016_68_withholds_reconstructible_cells`
- **AC-016-69** `[REQ-016-69]` `tests/replay/test_export.py::test_req_016_69_refuses_invalid_input_and_existing_output`
- **AC-016-70** `[REQ-016-70]` `tests/replay/test_prediction_evidence.py::test_req_016_70_captures_prediction_signals`
- **AC-016-71** `[REQ-016-71]` `tests/replay/test_prediction_evidence.py::test_req_016_71_captures_complete_selection_in_memory`
- **AC-016-72** `[REQ-016-72]` `tests/replay/test_prediction_evidence.py::test_req_016_72_limits_aggregate_disclosure`
- **AC-016-73** `[REQ-016-73]` `tests/replay/test_rerank_confidence.py::test_req_016_73_option_identity_and_refusals`
- **AC-016-74** `[REQ-016-74]` `tests/replay/test_rerank_confidence.py::test_req_016_74_earlier_fit_and_exact_fallback`, `tests/replay/test_rerank_confidence.py::test_req_016_74_test_rows_never_change_the_decision`, `tests/replay/test_rerank_confidence.py::test_req_016_74_miscounted_predictions_are_refused`, `tests/replay/test_rerank_confidence.py::test_req_016_74_tied_rows_cannot_change_places`
- **AC-016-75** `[REQ-016-75]` `tests/replay/test_rerank_confidence.py::test_req_016_75_history_once_status_and_resume`, `tests/replay/test_rerank_confidence.py::test_req_016_75_failed_checkpoint_is_not_reported`
- **AC-016-76** `[REQ-016-76]` `tests/replay/test_isolation_tier.py::test_req_016_76_names_the_bound_tier`
- **AC-016-77** `[REQ-016-77]` `tests/replay/test_export.py::test_req_016_77_marks_replay_only_candidates`

## 4 Failure modes

- [RISK-02](../risks.md#risk-02) Holdout leakage. A replay cannot reach the holdout (REQ-016-04).
- [RISK-17](../risks.md#risk-17) Many tries on the same visible rows. The report counts them (REQ-016-09).
- [RISK-12](../risks.md#risk-12) Labelling takes too long. A review has a fixed size, and its counts show if it was worth it.
- A training step fails. The replay stops, keeps `config.json` and an error code, and has no report.

## 5 Out of scope

- Replays of Match pipelines. A case is not one row in one month.
- Fitting a model on the predictions of another model outside the replay-only exception in section 1.8
  and the evidence confidence of section 1.19. The latter fits one correctness score on the signals of
  section 1.18 and changes no label.
- Automatic label changes and automatic row removal.
- Background replays. They can use the driver of S-M3-03 later.

## 6 Open questions

- **Q-016-1** Are 5 windows, 2 tune months and 100 rows good defaults for the owner's data? Owner: coordinator. Due: after the first real replay.
- **Q-016-2** Sections 1.2 and 1.7 are stale against the code. The code has no `--mode`, `--seeds` or `--min-rows`, and it
  defaults to `--windows 8`, `--tune-months 2`, `--min-test 50` and `--confirm-months 3` (5 months choose, 3 confirm). S-M3-28
  changes no default. A run gives the four flags. Owner: coordinator. Due: M3.
