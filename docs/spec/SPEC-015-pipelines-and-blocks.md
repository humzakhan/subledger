# SPEC-015 Pipelines and blocks

- ID: SPEC-015
- Status: draft
- Serves: [OUT-01](../01-outcomes.md#out-01), [OUT-02](../01-outcomes.md#out-02), [OUT-03](../01-outcomes.md#out-03)
- Milestone: M3
- Built by: S-M3-01, S-M3-02, S-M3-03, S-M3-04, S-M3-07, S-M3-10, S-M3-11

An outside coding agent writes a pipeline file, checks it and runs it. The result is one frozen chain
that the locked scorer treats like any other artifact.

Decisions behind this spec: [ADR-026](../adr/ADR-026-composable-pipelines.md),
[ADR-028](../adr/ADR-028-chain-artifact.md).

## 1 Contract

Code: `src/subledger/pipelines/`. It must not import `subledger.scoring`, and it must not open the
protected store. `subledger.api.pipelines` opens the data, submits the jobs and passes both in.

### 1.1 Pipeline file

```yaml
pipeline_version: 1
name: categorise-basic
task: classify-expense
seed: 1337
steps:
  rows:      {uses: rows.select@1, config: {datasets: [ds_0123456789abcdef]}}
  baselines: {uses: train.classify_baselines@1, in: {train: rows.rows, dev: rows.rows}}
  model:     {uses: train.tfidf_logreg@1, in: {train: rows.rows, dev: rows.rows}}
  labels:    {uses: apply.classifier@1, in: {rows: rows.rows, model: model.model}}
  threshold: {uses: fit.threshold@1, in: {output: labels.predictions, dev: rows.rows}}
  candidate: {uses: chain.freeze@1, in: {output: labels.predictions, threshold: threshold.threshold, baselines: baselines.models}}
```

A step name matches `^[a-z][a-z0-9_]{0,31}$`. An input is `<step>.<output port>`. Unknown keys are refused.
YAML is read with the task loader's reader, so a repeated key is an error.

### 1.2 Block

```python
class Port(BaseModel):
    accepts: list[str]
    use: Literal["fit", "tune", "apply"]   # train rows, dev rows, or both without labels
    required: bool = True

class BlockDescriptor(BaseModel):
    name: str; version: int; summary: str
    shapes: list[Shape]
    inputs: dict[str, Port]
    outputs: dict[str, str]                # port name to type
    config_model: type[BaseModel]          # extra="forbid"
    phase: Literal["source", "fit", "apply", "freeze"]
    runs_as: Literal["inline", "job"]
    determinism: Literal["exact", "seeded"]
    whole_batch: bool
    source: Literal["builtin", "plugin"]
```

An `apply` block is one pure function from config, loaded models and a table to a table. The executor calls it
on the train and dev rows. The chain predictor calls the same function on new rows.

Types in this version: `rows@1`, `predictions@1`, `model@1`, `models@1`, `threshold@1`, `chain@1`.
The core removes labels from what an `apply` port receives.

### 1.3 Rules

| Rule | Refused when |
|---|---|
| V1 | A block, version, step or port does not exist, or a config value is invalid |
| V2 | A port does not accept the type it receives, or a required port is empty |
| V3 | The graph has a cycle, or an output of a step other than the final `chain@1` is never used |
| V4 | The block does not support the shape of the task |
| V5 | A `fit` port would receive anything but train rows, or a `tune` port anything but dev rows |
| V8 | The pipeline does not end in exactly one `chain@1` for the shape, its comparators are missing, or its threshold was not fitted on the same output it freezes |
| V12 | The file has a key that belongs to the task: `gate`, `metric`, `privacy`, `limits`, `split` or `checks` |

A refusal is `E_PIPELINE_INVALID` (exit 4), except that a file whose only faults are V9 gives `E_PRIVACY_REFUSED` (exit 8). It returns one error item for each fault. Each message starts with the
rule and a JSON pointer, for example `V2 /steps/model/in/train:`. No message repeats a config value or row text.
S-M3-02 adds V6, V7, V9, V10 and V11. Until then every step runs on `local-cpu` and no quote is above zero.

### 1.4 Files of a run

```
runs/<run_id>/config.json                 the keys of SPEC-013 section 1.4, serving_rung "chain", and pipeline_hash
runs/<run_id>/pipeline.lock.json          canonical pipeline, its hash, block versions, input and output hashes, job ids
runs/<run_id>/inputs/{train,dev}.parquet
runs/<run_id>/steps/<step>/               outputs that are not model artifacts
runs/<run_id>/artifacts/<comparator>/     one artifact with its own decision.json for each comparator
runs/<run_id>/artifacts/<step>/           the model of a training step
runs/<run_id>/artifacts/chain/            manifest.json, chain.json, decision.json, members/<step>/
runs/<run_id>/dev_metrics.json            the comparators, then chain
```

`ArtifactManifest` gains `members: list[{name, manifest_sha256}]` (default empty) and
`output_kind: Literal["label", "links"]` (default `label`). An older manifest still loads.

### 1.5 Operations

| Operation | CLI | MCP (profile `research`) | Mutating |
|---|---|---|---|
| `pipeline.check` | `pipeline check --file PATH` | `pipeline_check` | no |
| `pipeline.run` | `pipeline run --file PATH` | `pipeline_run` | yes |

`pipeline check` returns the steps in run order, with block and version. `pipeline run` checks again, runs in the
foreground and returns `RunStartResult`. `eval run` then scores the run as it scores any other.

### 1.6 Discovery, plan and reuse (S-M3-02)

| Operation | CLI | MCP | Returns |
|---|---|---|---|
| `block.list` | `block list [--shape S] [--accepts T] [--gives T]` | `block_list` | One line per block: name, version, summary, inputs, outputs |
| `block.show` | `block show NAME@N` | `block_show` | The descriptor, the config JSON Schema and one valid example step. A name with no `@N` gives the newest version |
| `pipeline.check` | as section 1.5 | as section 1.5 | Also `plan_hash`, and for each step whether it is reused |
| `pipeline.run` | adds `--plan-hash HASH` (optional) | as section 1.5 | `E_PLAN_STALE` when the hash given is not the hash of the plan now |
| `pipeline.show` | `pipeline show --run RUN` | `pipeline_show` | The state, reuse and output hashes of each step |

`ErrorItem` gains the optional fields `path`, `expected`, `actual`, `choices` and `next_tool`. For `E_PIPELINE_INVALID`,
`path` is the JSON pointer, `expected` and `actual` are type or rule names, and `choices` lists blocks, ports or steps that fit.

| Rule | Refused when |
|---|---|
| V6 | A `fit` port receives output that depends on a model fitted on any of the same rows, or on rows it cannot name. A model counts as fitted on the rows its `fit` and `tune` ports received, and on no others |
| V7 | A served step needs a `fit` or `tune` input, or a Classify chain serves a `whole_batch` block |
| V9 | The backend of a step may not receive the task's privacy class |
| V10 | A model is unverified, above the size limits, or does not fit this machine at the precision the step uses. It applies to every registry model a step names, in any config field |
| V11 | The quotes add up to more than zero |

**Step key.** The hash of: block, version, block code hash, backend name and version, canonical config, input hashes, seed,
base-model revision, library versions, Python version and accelerator. The code hashes and versions are those the process
loaded. When the files on disk no longer match them, no step is reused and no step key is stored.
A finished step with the same key is copied into the new run after its file hashes are checked. When a hash differs, the copy
is removed and the step runs. `pipeline.check` writes no file that holds rows. Privacy and evidence are worked out again from the current task and data, never copied.

### 1.7 Match and reranker blocks (S-M3-07)

For a Match task, `rows@1` holds cases. New types:

| Type | One row holds |
|---|---|
| `pairs@1` | case row ID, two record IDs in sorted order, a feature map of integers, and the text of each record |
| `scores@1` | case row ID, two record IDs and a score from 0 to 1 |
| `links@1` | case row ID and the predictor output of SPEC-007 section 1.2a |

The core adds the match flag to pairs, from the case's own links, for `fit` and `tune` ports only.

| Block | From, to | What it does |
|---|---|---|
| `pairs.exact_amount@1` | `rows@1` → `pairs@1` | Pairs in one case with the same currency, equal absolute minor units, opposite signs and at most `window_days` between dates. It keeps `max_per_record` nearest, by date gap and then record ID |
| `score.date_gap@1` | `pairs@1` → `scores@1` | `1 - gap / (window_days + 1)` |
| `train.pair_logreg@1` | `pairs@1` → `model@1` | Logistic regression on the pair features, stored as JSON |
| `train.pair_reranker@1` | `pairs@1` → `model@1` | The `pair_reranker` method of SPEC-009 section 1.6 |
| `score.pairs@1` | `pairs@1`, `model@1` → `scores@1` | The score of either trained pair model |
| `assign.one_to_one@1` | `scores@1` → `links@1` | One-to-one links with a margin |
| `train.match_baselines@1` | `rows@1` → `models@1` | `no_link` and `exact_rule` |
| `fit.threshold@1` | `links@1`, dev `rows@1` → `threshold@1` | Uses `select_link_threshold` |

A record with no amount, currency or date gets no pair, so it stays unlinked. It never stops a run or an evaluation.

Pair features are integers: the date gap in days, the sign of the gap, the number of rival pairs of each record, the rank of
this pair among them, and shared words of the text fields in thousandths. The text of a record is one line of `name: value` parts in a fixed field order,
with every line break and run of spaces in a value turned into one space, so a value cannot imitate the reranker's prompt lines.

**Assignment.** It works in rounds on the pairs that are left. A pair is chosen when it has the highest score of both its
records. Its margin is its score less the highest rival score of either record, or its score when there is no rival. With a
margin of at least `min_margin_bp` (basis points, minimum 1) its confidence is its score. With less, the pair and its
near rivals are proposed at confidence 0, so a person looks. The records of a chosen pair leave the next round. A record held
by a near tie is not linked in a later round. When `max_per_record` drops a pair as near as one it keeps, the kept pair goes to a person. The result does not
depend on the order of the input.

Defaults: `window_days` 5, `max_per_record` 10, `min_margin_bp` 500.

**Methods for blocks only.** `local-cpu` also trains `pair_logreg`, `no_link` and `exact_rule`. Only pipeline blocks use them, so
`capabilities()` does not list them (REQ-009-07) and `run.start` refuses them.

**`exact_rule`.** Pairs from `pairs.exact_amount@1` with `window_days` 5. A pair that is the only pair of both its records
is proposed at confidence 1. Every other pair is proposed at confidence 0.

`predict run` on a Match task returns, for each case, the accepted links, the links for review and `needs_review`.

### 1.8 Background runs and GPU Classify blocks (S-M3-03)

| Operation | CLI | MCP | What it does |
|---|---|---|---|
| `pipeline.run` | adds `--background` | adds `background` | Checks the file, creates the run, starts one driver process and returns the run ID at once |
| `pipeline.show` | as section 1.6 | as section 1.6 | Also `queued`, `running`, `done`, `failed`, `cancelled` or `lost` for the run and each step. A step that the run never reached is `not_run` |
| `pipeline.cancel` | `pipeline cancel --run RUN` | `pipeline_cancel` | Cancels the current job and starts no later step |

Without `--background` the run stays in the foreground. The driver runs the same executor. The step files are the only
source of a step's state. A training job names the run, and the driver has no job record of its own. A driver that stops reporting is `lost`, by the
rule and the time limit that SPEC-008 uses for a lost worker. A run that is not `done` cannot be evaluated,
promoted or used by `predict`. When a driver is killed, its training job goes on until it ends or until a call reads the state of the
run, which then cancels it. A project has at most 4 active background runs. A pipeline file or text nests at most 32 levels, and an
answer names at most 50 faults.
Running the file again makes a new run that reuses the finished steps. A background run copies steps only from the runs that its
shown plan named, so a run that finishes in between changes nothing. The isolation guard lets the agent user start and cancel one.

`pipeline_check` and `pipeline_run` take the pipeline as `file` or as `text`, exactly one of them, so an agent with no file tool can use
them. The text has the size limit and the reader of a file. Both give the same `plan_hash`. The CLI takes `--file` only.

`train.embedding_head@1` and `train.lora@1` take the ports of `train.tfidf_logreg@1` and give `model@1`. Their config
names the backend, the base model and the method's own parameters. V9 and V10 apply to them.

### 1.9 Plugin blocks (S-M3-04)

An installed package adds blocks through the entry-point group `subledger.blocks`. The entry name is `name@version` and the
value is a `Block`. Nothing in the core changes.

- **Names.** A block name is `<prefix>.<rest>`. The prefix may not be one that a built-in block uses. A type that a plugin
  declares has the same prefix and lists its columns. A plugin may use built-in types.
- **Faults.** A plugin that does not load, takes a built-in name or prefix, or shares its name and version with another plugin is
  not registered. `block.list` returns a warning with its entry name. Other blocks still work.
- **Source.** The core sets `source: plugin`. A block cannot set it. The lock file lists every plugin step with its package name,
  version and code hash. The run result has the warning `plugin_blocks`.
- **Code hash.** It covers every file of the installed package, not only the module of the block. When the files cannot be listed,
  the step has no key and is never reused.
  The same holds when the block's function lives outside the package, or one entry of the package fails to load. A chain with such a step has no hash to
  compare, so it still loads after the package changes. It stays `chain-unvetted`, so it is never scored on a real holdout. `predict` still
  serves it, with no warning about the change. Other
  packages that the plugin uses are not covered: after a change to one of them, raise the plugin's own version.
- **Limits.** A plugin block runs `inline`. Its descriptor has `data_leaves_machine` (default `false`), and V9 applies to it.
  A predictor that a plugin adds has no such field, so V9 cannot check whether it sends data away. A synthetic `eval run` does not
  repeat the V9 check. `predict` does.
- **Broken packages.** A file of entry points that cannot be read leaves out that package only. But a library that Subledger uses
  may read the same file when it is imported and stop the program first. Remove such a package.
- **Serving.** A chain that serves a plugin step has the predictor `chain-unvetted`. That predictor is not on the built-in list, so
  the check of SPEC-007 section 1.2b refuses it on a real holdout before the charge. The predictor `chain` refuses to load a
  chain that holds a plugin step. A plugin that only trains may give a model with a built-in predictor.
  A chain is also `chain-unvetted` when any step before its threshold or its comparators is a plugin step, because such a step
  could make the comparators weak.
- **Predictors.** A predictor of a plugin runs behind the same guard as its blocks: a fault gives a fixed message with no row text.
- **Conformance.** `check_block(block, example)` runs the suite. It checks the descriptor, that the config refuses unknown keys,
  the example step, equal output for equal input, output that fits its declared type, and that no label reached an `apply` port.

A plugin is code that the owner installed, and it runs with the rights of the user. These rules find mistakes. They do not
contain hostile code, which needs tier T2 (ADR-017).

### 1.10 Chains over two tasks (S-M3-10)

| Block | From, to | What it does |
|---|---|---|
| `model.from_task@1` | config `task`, `run` → `model@1` | Copies the served artifact of a finished Classify run in this project, with its members |
| `apply.label_records@1` | `rows@1`, `model@1` → `labelled_rows@1` | Gives each record of a case a label and a confidence |
| `rows.keep_labels@1` | `labelled_rows@1` → `rows@1` | Keeps the records with a label in `labels` and a confidence of at least `min_confidence_bp` (default 0) |

A dropped record stays unlinked, and a true link to it counts as missed. No case is dropped. The file's own `task` is the one that is scored.

**Rule V13.** It refuses `model.from_task` unless all of these are true. The message is the same for every date fault and has no date or count.

1. The run succeeded, belongs to a Classify task of this project, is not a replay run (`purpose: "replay"` in its config, SPEC-016), and was made from that task's frozen spec.
2. Each field that the model reads is a record field of the scored task with the same name and the same JSON Schema `type`, `$ref` and `format`.
3. Both tasks have a locked holdout and use a time split.
4. Every train and dev record of the scored task has a date before the first holdout date of the upstream task.
   Otherwise the run could write predictions about sealed rows of that task.

SPEC-007 section 1.2b checks the other direction, upstream rows against this holdout. `pipeline.check` does not name that fault,
because a free check with a chosen date could then find the first holdout date. So a run can train and still be refused at
`eval.run`, before the charge. In practice both tasks use one cut-off date that falls between cases.

**Training after an upstream model.** V6 counts the rows of the upstream run as rows it cannot name, so a `fit` port may not
receive output that depends on `model.from_task@1`. A pair model trains on pairs made from the unfiltered cases, and
scores pairs made from the filtered ones. Both `pairs` steps have the same config.

**Privacy.** The run takes the strictest class of both tasks, in the order `local_only`, `cloud_allowed`, `public`. Two
`cloud_allowed` tasks keep the destinations that both allow, and with none in common the class is `local_only`. The class and its allow
list are stored as `privacy_class` and `privacy_allow` in the run config and in `chain.json`. In a run that uses
another task's run, a stored `cloud_allowed` with no list counts as `local_only`, and so does a missing chain or a chain with no class. An ordinary run stores no list, has one
task only, and takes the list from that task. Job submission, `eval.run`, `predict`, CLI output and MCP output
use the stored class or the task's own class, whichever is stricter. Synthetic rows in either task make
the evidence of the pipeline run synthetic. The evidence of a report comes from the scored holdout rows only, as for every other
run (REQ-007-14). Promotion still needs an upstream champion, and a champion needs real evidence of its own.

**Binding.** The copied member has `upstream: {task, run_id}` and the exact `manifest_sha256` of that run's artifact. A later
change of the other task's champion does not change this chain. The labels of a member with `upstream` belong to its own task and only
filter records, so they need not be labels of the chain. Every other member keeps that check. `pipeline.check` warns `upstream_not_champion`, because promotion will refuse it (REQ-007-54).

### 1.11 Agent session (S-M3-11)

A coding agent that has only the MCP tools of profile `research`, a goal and synthetic data builds, checks, runs and scores
a pipeline. One scripted test repeats the path with no model. One recorded live session shows that an
agent finds the path from the tool answers alone. One session is an example, not a measured success rate.

## 2 Requirements

- **REQ-015-01** `[M3 · S-M3-01]` `pipeline.run` MUST execute the file of section 1.1 on `local-cpu`, and `eval.run` MUST score the result with no change to the scorer.
- **REQ-015-02** `[M3 · S-M3-01]` For the same data, seed and settings, the chain MUST give the same labels, confidences and threshold as `run.start` with `tfidf_logreg`.
- **REQ-015-03** `[M3 · S-M3-01]` A pipeline that breaks a rule of section 1.3 MUST be refused with the code that section names before a run is created, with one error item for each fault.
- **REQ-015-04** `[M3 · S-M3-01]` A block MUST receive no label through an `apply` port, only train rows through a `fit` port and only dev rows through a `tune` port.
- **REQ-015-05** `[M3 · S-M3-01]` `verify_manifest` MUST check every member of an artifact, and a changed, missing or unlisted member MUST make evaluation (before the quota is charged), promotion and champion prediction refuse.
- **REQ-015-06** `[M3 · S-M3-01]` `chain.freeze` MUST refuse a block or a predictor that does not ship with Subledger,
  and a joined model (`lookup_first` or `blend`), which names folders that a chain does not copy. S-M3-04 replaces this with REQ-015-42.
- **REQ-015-07** `[M3 · S-M3-01]` `subledger.pipelines` MUST NOT import `subledger.scoring`, `subledger.data.holdout` or `subledger.storage.protected`, and MUST NOT call `protected()`.
- **REQ-015-08** `[M3 · S-M3-01]` `pipeline.check` and `pipeline.run` MUST be available through the CLI and MCP, and the output of a `local_only` task MUST hold counts and IDs only.

- **REQ-015-09** `[M3 · S-M3-02]` `block.list` and `block.show` MUST return enough to write the file of section 1.1 without another document, and the example step of every built-in block MUST pass its own config check.
- **REQ-015-10** `[M3 · S-M3-02]` Every `E_PIPELINE_INVALID` item MUST have `path`, `expected`, `actual` and a hint, and MUST hold no row text.
- **REQ-015-11** `[M3 · S-M3-02]` The checker MUST apply V6, V7, V9, V10 and V11.
- **REQ-015-12** `[M3 · S-M3-02]` A finished step MUST be reused only when every field of its step key is equal and its files still match their hashes, and a change to any one field MUST run that step and every step that depends on it. A stored step that fails its hash check MUST run again, and MUST NOT stop this run or a later one.
- **REQ-015-13** `[M3 · S-M3-02]` Reused output MUST carry the privacy class and evidence of the current task and data.
- **REQ-015-14** `[M3 · S-M3-02]` `pipeline.run` MUST return `E_PLAN_STALE` and create no run when the plan hash given is not current.
- **REQ-015-15** `[M3 · S-M3-02]` A block registered by a test MUST run between two built-in steps with no change to the core.
- **REQ-015-20** `[M3 · S-M3-07]` `assign.one_to_one@1` and `exact_rule` MUST give the same links for any order of cases, records and pairs, and MUST abstain on every tie.
- **REQ-015-21** `[M3 · S-M3-07]` The Match blocks MUST compose into a chain that `eval.run` scores on synthetic data, once with `score.date_gap@1` and once with `train.pair_logreg@1`.
- **REQ-015-22** `[M3 · S-M3-07]` A pair MUST compare money as integer minor units in one currency, and MUST join two records of one case. A record with a missing amount, currency or date MUST stay unlinked and MUST NOT stop the run or its evaluation.
- **REQ-015-23** `[M3 · S-M3-07]` `predict run` on a Match task MUST return links with `needs_review`, and only a reference for a `local_only` task.
- **REQ-015-24** `[M3 · S-M3-07]` `train.pair_reranker@1` MUST replace `train.pair_logreg@1` by a change to one step, and its training pairs MUST come from train cases only.
- **REQ-015-30** `[M3 · S-M3-03]` `pipeline.run` with `background` MUST return the run ID before the first step ends, and MUST give the same chain as a foreground run.
- **REQ-015-31** `[M3 · S-M3-03]` `pipeline.cancel` MUST stop the current job and start no later step, and a driver that is killed MUST be shown as `lost`.
- **REQ-015-32** `[M3 · S-M3-03]` After a cancel, running the same file again MUST make a new run that reuses the finished steps and that `eval.run` accepts.
- **REQ-015-33** `[M3 · S-M3-03]` `train.embedding_head@1` and `train.lora@1` MUST each replace `train.tfidf_logreg@1` by a change to one step.
- **REQ-015-34** `[M3 · S-M3-03]` `pipeline.check` and `pipeline.run` MUST take a pipeline as text through MCP, MUST give the plan hash of the equal file, and MUST refuse both or neither with `E_VALIDATION`.
- **REQ-015-40** `[M3 · S-M3-04]` An installed package MUST add a block that `block.list` shows and `pipeline.run` runs, with no change to the core.
- **REQ-015-41** `[M3 · S-M3-04]` A plugin MUST NOT replace a built-in block, use a built-in prefix or set its own source, and a faulty plugin MUST NOT stop any other block.
- **REQ-015-42** `[M3 · S-M3-04]` A chain that serves a plugin step, or holds a model with a predictor that does not ship with Subledger, MUST be refused on a real holdout before the quota charge, and MUST be scored on a synthetic one.
- **REQ-015-43** `[M3 · S-M3-04]` A change to any file of a plugin package MUST change the key of its steps.
- **REQ-015-44** `[M3 · S-M3-04]` The conformance suite MUST pass every built-in `apply` block and MUST fail a block that breaks any one of its checks.
- **REQ-015-50** `[M3 · S-M3-10]` A Match pipeline MUST run, score and predict with the model of a Classify run as its first step.
- **REQ-015-51** `[M3 · S-M3-10]` `model.from_task@1` MUST be refused by V13 before a run is created, with one message for every date fault.
- **REQ-015-52** `[M3 · S-M3-10]` The combined privacy class MUST follow section 1.10, and each surface named there MUST apply it.
- **REQ-015-55** `[M3 · S-M3-10]` MCP `predict` on a Match task MUST return its items, with every value that comes from a row delimited as SPEC-013 says for a label.
- **REQ-015-53** `[M3 · S-M3-10]` A `fit` port that depends on `model.from_task@1` MUST be refused, and a pair model trained on the unfiltered cases MUST serve the filtered ones.
- **REQ-015-54** `[M3 · S-M3-10]` The copied member MUST carry `upstream` and the exact manifest hash, and a change to it or to its own members MUST stop evaluation.
- **REQ-015-60** `[M3 · S-M3-11]` The MCP tools alone MUST be enough to build and score one Classify and one Match pipeline, and to repair a faulty file from its error.
- **REQ-015-61** `[M3 · S-M3-11]` No MCP tool MUST let the agent read the holdout, loosen privacy, change a gate or promote.

## 3 Acceptance

- **AC-015-01** `[REQ-015-01]` `tests/pipelines/test_run.py::test_req_015_01_composed_run_is_scored`
- **AC-015-02** `[REQ-015-02]` `tests/pipelines/test_run.py::test_req_015_02_equals_run_start`
- **AC-015-03** `[REQ-015-03]` `tests/pipelines/test_checker.py::test_req_015_03_each_rule_refuses` (parametrised by rule) and `::test_req_015_03_all_faults_are_returned`
- **AC-015-04** `[REQ-015-04]` `tests/pipelines/test_executor.py::test_req_015_04_ports_receive_their_role`
- **AC-015-05** `[REQ-015-05]` `tests/pipelines/test_tamper.py::test_req_015_05_member_change_stops_evaluation` and `::test_req_015_05_member_change_stops_promotion_and_use`
- **AC-015-06** `[REQ-015-06]` `tests/pipelines/test_chain.py::test_req_015_06_foreign_predictor_is_refused` and `::test_req_015_06_every_shipped_predictor_is_built_in` and `::test_req_015_06_a_joined_model_is_refused`
- **AC-015-07** `[REQ-015-07]` `tests/pipelines/test_boundary.py::test_req_015_07_no_protected_access`
- **AC-015-08** `[REQ-015-08]` `tests/pipelines/test_surfaces.py::test_req_015_08_cli_and_mcp`

- **AC-015-09** `[REQ-015-09]` `tests/pipelines/test_discovery.py::test_req_015_09_blocks_describe_themselves`
- **AC-015-10** `[REQ-015-10]` `tests/pipelines/test_checker.py::test_req_015_10_errors_say_how_to_repair`
- **AC-015-11** `[REQ-015-11]` `tests/pipelines/test_checker.py::test_req_015_11_planning_rules_refuse` (parametrised by rule)
- **AC-015-12** `[REQ-015-12]` `tests/pipelines/test_reuse.py::test_req_015_12_each_key_field_matters`
- **AC-015-13** `[REQ-015-13]` `tests/pipelines/test_reuse.py::test_req_015_13_reuse_takes_current_class`
- **AC-015-14** `[REQ-015-14]` `tests/pipelines/test_discovery.py::test_req_015_14_stale_plan_is_refused`
- **AC-015-15** `[REQ-015-15]` `tests/pipelines/test_discovery.py::test_req_015_15_new_block_needs_no_core_change`
- **AC-015-20** `[REQ-015-20]` `tests/pipelines/test_match_blocks.py::test_req_015_20_order_free_and_abstains`
- **AC-015-21** `[REQ-015-21]` `tests/pipelines/test_match_run.py::test_req_015_21_match_chain_is_scored`
- **AC-015-22** `[REQ-015-22]` `tests/pipelines/test_match_blocks.py::test_req_015_22_pairs_compare_money_exactly` and `tests/pipelines/test_match_run.py::test_req_015_22_blank_fields_stay_unlinked`
- **AC-015-23** `[REQ-015-23]` `tests/pipelines/test_match_run.py::test_req_015_23_predict_returns_links`
- **AC-015-24** `[REQ-015-24]` `tests/pipelines/test_rerank_block.py::test_req_015_24_one_step_swap_and_train_cases_only` and `tests/pipelines/test_match_blocks.py::test_req_015_24_record_text_is_one_line`
- **AC-015-30** `[REQ-015-30]` `tests/pipelines/test_driver.py::test_req_015_30_background_equals_foreground`
- **AC-015-31** `[REQ-015-31]` `tests/pipelines/test_driver.py::test_req_015_31_cancel_and_lost_driver`
- **AC-015-32** `[REQ-015-32]` `tests/pipelines/test_driver.py::test_req_015_32_rerun_after_cancel_is_scored`
- **AC-015-33** `[REQ-015-33]` `tests/pipelines/test_classify_blocks.py::test_req_015_33_one_step_swap`
- **AC-015-34** `[REQ-015-34]` `tests/surfaces/test_pipeline_text.py::test_req_015_34_text_equals_file`
- **AC-015-40** `[REQ-015-40]` `tests/pipelines/test_plugins.py::test_req_015_40_installed_package_adds_a_block`
- **AC-015-41** `[REQ-015-41]` `tests/pipelines/test_plugins.py::test_req_015_41_plugin_cannot_replace_or_break` (parametrised by fault)
- **AC-015-42** `[REQ-015-42]` `tests/scoring/test_plugin_predictor.py::test_req_015_42_plugin_is_refused_on_real_rows_uncharged`
- **AC-015-43** `[REQ-015-43]` `tests/pipelines/test_plugins.py::test_req_015_43_any_package_file_changes_the_key`
- **AC-015-44** `[REQ-015-44]` `tests/pipelines/test_conformance.py::test_req_015_44_suite_passes_and_fails` (parametrised by check)
- **AC-015-50** `[REQ-015-50]` `tests/pipelines/test_tasks.py::test_req_015_50_two_task_chain_is_scored` and `::test_req_015_50_label_and_keep_blocks`
- **AC-015-51** `[REQ-015-51]` `tests/pipelines/test_tasks.py::test_req_015_51_v13_refuses` (parametrised by fault)
- **AC-015-52** `[REQ-015-52]` `tests/core/test_privacy.py::test_req_015_52_classes_combine` and `tests/surfaces/test_combined_privacy.py::test_req_015_52_each_surface_applies_it` (parametrised by surface)
- **AC-015-53** `[REQ-015-53]` `tests/pipelines/test_tasks.py::test_req_015_53_training_uses_unfiltered_cases`
- **AC-015-54** `[REQ-015-54]` `tests/pipelines/test_tasks.py::test_req_015_54_member_is_bound`
- **AC-015-55** `[REQ-015-55]` `tests/surfaces/test_mcp_server.py::test_req_015_55_match_predict_delimits_row_text`
- **AC-015-60** `[REQ-015-60]` `tests/e2e/test_agent_path.py::test_req_015_60_mcp_tools_are_enough`
- **AC-015-61** `[REQ-015-61]` `tests/e2e/test_agent_path.py::test_req_015_61_agent_is_refused` (parametrised by attempt)

## 4 Failure modes

- A step fails. The run holds `failed.json` with the error code and cannot be evaluated. Run the file again for a new run.
- [RISK-02](../risks.md#risk-02) Holdout leakage. No block, port or type names the holdout (REQ-015-07).

## 5 Out of scope

Cloud and paid steps, loops, schedules, automatic recipe search, plugin blocks on a real holdout, plugin steps that run as a job, and an
upstream task of any shape but Classify.

## 6 Open questions

None.
