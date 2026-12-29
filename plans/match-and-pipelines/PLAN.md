# Match and composable pipelines: build plan

- Milestone: M3, first part (proposed split, see [section 7](#7-should-this-move-ahead-of-the-rest-of-m3))
- Status: proposed. Nothing is built. No spec or ADR has been edited
- Review: checked by a fresh Claude Opus 5.6 reviewer; its 24 findings are resolved in this text ([section 14](#14-review-record))
- Base: `main` at `8ffbb50`, read on 2026-12-28
- Research beside this file: [repo gap map](research-repo-gap-map.md), [lab lessons](research-lab-lessons.md),
  [reranker training](research-reranker-training.md), [composable pipelines](research-composable-pipelines.md)

Marks used below: **Verified** was read in this repo's code or documents, or in a cited source.
**Proposal** is this plan's design. **Estimate** has not been measured.

## 1. Outcome

The owner supplies transactions and a goal. An outside coding agent lists the available building
blocks, writes a short pipeline file, checks it, runs it and scores it, through the CLI (`--json`)
or MCP. The blocks cover Classify and Match, including trained rerankers. A bad pipeline is
refused before any training, with every fault and a repair for each. No pipeline can
read the holdout, call the scorer, loosen privacy or promote a model.

**Recommendation in five lines**

1. Build a small typed pipeline core. Do not adopt an orchestrator.
2. Freeze every result as one **chain artifact**, so the locked scorer, the receipt and promotion
   still deal with one hash.
3. Give Match its own scoring contract, based on *cases* and *links*, not on pair accuracy.
4. Build the exact-amount rule first and the reranker second. Serve the reranker only where it wins.
5. Move this ahead of the other M3 presets and the cloud backend.

## 2. Current state

All **Verified**. File and line detail is in the [gap map](research-repo-gap-map.md).

| Part | Today | Reuse |
| --- | --- | --- |
| Operations, CLI and MCP | One `Feature` generates all three (`api/features/common.py`, `api/catalog.py`) | As is |
| Jobs | Detached worker, heartbeat, cancel, one training job at a time | As is, for one job. No parent run of several jobs |
| Backends | `JobSpec` and `BackendProtocol` name no label (`backends/base.py`) | As is |
| Artifact and predictor | Manifest requires `label_field` and `labels`; output is label and confidence | Needs a second output kind |
| Training entry | `start_run` is 13 fixed steps (`api/run.py:206`) | Its parts, not its order |
| Data | One row, one label. `materialize` drops `group_key` (`data/materialize.py:98-120`) | Import, seal and split. Not the row format |
| Scorer | Classify only: label truth, payee units, three fixed comparators, one serving artifact (`scoring/evaluator.py`) | Binding, quota, receipt and gate logic |
| Match | Named in `Shape` and SPEC-004. Raises `E_SHAPE_NOT_IMPLEMENTED` | The name and the ladder candidates |
| Reranker | `RungKind.RERANKER` exists. All three registry entries are unverified | The LoRA trainer's model, adapter and save code |

**The key fact for this design.** `eval run` loads the serving artifact through the entry-point group
`subledger.predictors`, using the predictor named in its manifest (`backends/registry.py:70`).
The receipt binds that one manifest's hash. So a chain that presents itself as one artifact can
be scored without a scorer change, for Classify. A second reader traced the same path and agreed. Neither ran it.
It needs the usual run files: `dev_metrics.json`, `inputs/train.parquet`, and one artifact with its own
`decision.json` for each comparator and for the chain.

## 3. Architecture

### 3.1 Terms

| Term | Meaning |
| --- | --- |
| **Block** | A reusable, versioned tool with typed inputs and outputs, for example `train.pair_reranker@1` |
| **Step** | One use of a block in a pipeline, with its settings |
| **Pipeline** | A YAML file that wires steps for one task. One execution of it is a **run**, as in the glossary |
| **Chain** | The part of a pipeline that is needed to answer a new input, frozen as one artifact |
| **Case** | A closed set of records in which links can occur, for example one book's records for one month |
| **Link** | A statement that two or more records in a case belong together |

### 3.2 The building-block contract (Proposal)

```python
class Port(BaseModel):
    accepts: list[str]               # types, for example ["predictions@1", "links@1"]
    use: Literal["fit", "tune", "apply"]   # train rows, dev rows, or both without labels
    required: bool = True

class BlockDescriptor(BaseModel):
    name: str                        # "train.pair_reranker"
    version: int                     # raised when output can change for the same input
    summary: str                     # one line, shown to the agent
    shapes: list[Shape]
    inputs: dict[str, Port]
    outputs: dict[str, str]          # port name to type
    config_model: type[BaseModel]    # extra="forbid"; its JSON Schema is what the agent sees
    phase: Literal["source", "fit", "apply", "freeze"]
    runs_as: Literal["inline", "job"]      # "job" goes through a backend JobSpec
    determinism: Literal["exact", "seeded"]
    whole_batch: bool                # True when one record's output depends on the others
    source: Literal["builtin", "plugin"]

class Block(Protocol):
    descriptor: BlockDescriptor
    def run(self, ctx: BlockContext, config: BaseModel, inputs: Inputs) -> Outputs: ...
```

The core removes labels from every `apply` port before the block sees it. A trainer has two ports, `train` (`fit`)
and `dev` (`tune`), because a `JobSpec` needs both files. Both may be wired to the same step.

`BlockContext` gives a block a scratch folder, a seed, a clock, progress reporting and, for a `job`
block, a submit function. It does **not** give the project, the protected store or a path.

**Artifact types.** The name and major version must be equal to connect. There is no silent
conversion. The core validates the schema each time a step writes.

| Type | Content |
| --- | --- |
| `rows@1` | Classify rows, or Match cases, of the train and dev splits |
| `pairs@1` | `group_id`, two record references, features, and a match flag where known |
| `scores@1` | One score per pair |
| `predictions@1` | One label and confidence per row |
| `links@1` | Proposed links, each with a confidence. An unsettled tie has confidence 0 |
| `model@1` | An artifact directory with a verified manifest |
| `models@1` | A named set of `model@1`: the required comparators. Each trainer writes its own `decision.json` |
| `threshold@1` | A frozen decision, fitted on dev. `chain.freeze` writes it as the chain's `decision.json` |
| `chain@1` | The frozen candidate |

**Labels on every artifact.** The core works these out. A block cannot set them.

- `privacy`: strictest class of all inputs, with allow lists intersected.
- `roles`: the splits that influenced it. Only train and dev exist here.
- `fitted_on`: the row ids used to fit it, by reference to a stored list, carried forward.
- `evidence`: real or synthetic. Synthetic is never lost.

**Discovery and versioning.** Built-in blocks register in a table. Plugin blocks use the entry-point
group `subledger.blocks`, the same pattern as `subledger.backends`. A pipeline names `block@version`.
The lock file also records a hash of the block's installed code.

**Adding a block without a core change.** Write a package with a descriptor, a config model and a
`run` function, declare the entry point, and pass the block conformance suite. It uses existing
types, or declares a type under its own prefix. It cannot replace a built-in block, add a type that
the scorer accepts, or touch the metric.

### 3.3 What "any sequence" means (Proposal)

Any graph with no cycles is valid when every rule below holds. The order is the caller's
choice. Both the training graph and the inference chain are covered, because the chain is
derived from the graph: `chain.freeze` walks back from its output and keeps every `apply`
step plus the fitted state it needs. The same step, with the same settings, therefore prepares
training rows and live rows. That closes the "trained on one form, served another" fault that the lab hit.

| Rule | Refused before running when |
| --- | --- |
| V1 | A block, version, step or port does not exist, or a config value is invalid |
| V2 | A port does not accept the type it receives, or a required port is empty |
| V3 | The graph has a cycle, or a step's output is never used (the final `chain@1` excepted) |
| V4 | The block does not support the task's shape |
| V5 | A `fit` port would receive anything but train rows, or a `tune` port anything but dev rows |
| V6 | A `fit` step would learn from predictions that another fitted step made on rows it was trained on. Shared row ids count, and so does an unknown overlap |
| V7 | A served step needs something that will not exist at prediction time, such as a `fit` or `tune` input, or a Classify chain serves a `whole_batch` block |
| V8 | The result is not a `chain@1` that ends in the output type of the task's shape, or the shape's required comparators are missing |
| V9 | A step's backend may not receive the pipeline's privacy class |
| V10 | A model is unverified, over the 9B cap or the task's `limits`, or does not fit this machine, or the served models together exceed the task's memory limit (ADR-010) |
| V11 | The summed quotes exceed the cap. Until the ledger exists, any quote above zero is refused, as now |
| V12 | The file has a key that belongs to the task: gate, metric, privacy, limits, split or checks |

Not in the first version: loops, conditions written as code, graphs that grow while running, and
schedules. A search over settings is several runs. The one form of branching is a block with two
typed outputs, such as `route.unsure@1` giving `accepted` and `unsure`.

V6 has a standard repair: predictions made on held-back folds. A `crossfit` block can supply it
later. Until then the checker refuses.

### 3.4 How the protections hold

| Protection | How it holds in a pipeline |
| --- | --- |
| **Holdout** | No block, port or type can name it. `subledger.pipelines` sits **below** `scoring` in the import layers, so it cannot import the scorer. `api` opens the visible data and passes it in. A new contract forbids direct imports of `storage.protected` and `data.holdout`, and a test forbids calls to `.protected()` in the package. This stops mistakes. It is not a sandbox. The holdout is only read by `eval run`, which then applies the frozen chain |
| **Locked scorer** | Scoring is not a block. The agent calls the existing `eval run` once on the finished run, and each run costs one evaluation from the quota |
| **Receipt** | The chain is one artifact. Its manifest lists each member and that member's manifest hash. `verify_manifest` checks members too, so changing any step's weights, threshold or settings breaks the one hash the receipt holds |
| **Promotion** | Unchanged and human only. No block, CLI option or MCP tool promotes. The chain is promoted as a whole |
| **Privacy** | The frozen class of every task involved is combined, strictest first, and stored with its allow list in the run config and the chain manifest. Job submission, `eval run`, `predict` and MCP output all use that stored class, not only the scored task's. Every step's destination is checked before the first step starts, and again when that step starts |
| **Spending** | One cap for the whole pipeline. No step can raise it. Real reservation arrives with the ledger |
| **Lineage** | `pipeline.lock.json` in the run directory holds the canonical pipeline, its hash, every block version and code hash, every input and output hash, seeds and job ids |
| **Agent loops** | At tiers T0 and T1 a person drives each run. An unattended loop needs T2, as ADR-017 says |
| **Trying many recipes** | Easy composition makes it easy to overfit dev and to spend evaluations. The report will show how many runs of this task came before (S-M3-06) |

**An honest limit (Verified).** Predictors run inside the scoring process, and so will the served part
of a chain. `load_predictor` loads whatever installed predictor a manifest names. A plugin block that only
trains could therefore name its own predictor and see holdout inputs. So before an evaluation is charged, the scorer
checks the predictor of the chain and of **every member**. On a real holdout, only predictors that ship with
Subledger are allowed in the first version. A synthetic holdout may use plugins. Below isolation tier T2, code
running as the same user can bypass any of these checks, exactly as ADR-017 says today.

### 3.5 Cache and resume (Proposal)

A step's key is the hash of: block, version, block code, backend name and backend code, canonical config,
input hashes, input labels, seed, base-model hash, library versions and hardware class. A finished step with the
same key is reused after its hashes are checked. Privacy and evidence labels are worked out again on reuse, so a
reused result can never carry an older, looser class.

Resume means running the same file again. It makes a **new run** and copies the reused outputs in. The old run
cannot be repaired, because `eval run` refuses any run with a failed or cancelled job (`api/evaluation.py:27`).

### 3.6 Example 1: Classify

```yaml
pipeline_version: 1
name: categorise-basic
task: categorise
seed: 1337
steps:
  rows:      {uses: rows.select@1, config: {datasets: [ds_0123456789abcdef]}}
  baselines: {uses: train.classify_baselines@1, in: {train: rows.rows, dev: rows.rows}}
  model:     {uses: train.tfidf_logreg@1,       in: {train: rows.rows, dev: rows.rows}}
  labels:    {uses: apply.classifier@1,         in: {rows: rows.rows, model: model.model}}
  threshold: {uses: fit.threshold@1,            in: {output: labels.predictions, dev: rows.rows}}
  candidate: {uses: chain.freeze@1, in: {output: labels.predictions,
              threshold: threshold.threshold, baselines: baselines.models}}
```

Changing the recipe is changing one step: `train.embedding_head@1` or `train.lora@1` in place of
`train.tfidf_logreg@1`. `rows.rows` holds both splits, and the core passes each port only its role.

### 3.7 Example 2: Match with a trained reranker

```yaml
pipeline_version: 1
name: transfers-reranked
task: match-transfers
seed: 1337
steps:
  cases:      {uses: rows.select@1, config: {datasets: [ds_0123456789abcdef]}}
  baselines:  {uses: train.match_baselines@1, in: {train: cases.rows, dev: cases.rows}}
  candidates: {uses: pairs.exact_amount@1, config: {window_days: 5, max_per_record: 10},
               in: {rows: cases.rows}}
  reranker:   {uses: train.pair_reranker@1,
               in: {train: candidates.pairs, dev: candidates.pairs},
               config: {model: qwen3-reranker-0.6b, epochs: 2, max_negatives: 5}}
  scores:     {uses: score.pairs@1, in: {pairs: candidates.pairs, model: reranker.model}}
  links:      {uses: assign.one_to_one@1, config: {min_margin_bp: 500},
               in: {scores: scores.scores}}
  threshold:  {uses: fit.threshold@1, in: {output: links.links, dev: cases.rows}}
  candidate:  {uses: chain.freeze@1, in: {output: links.links,
               threshold: threshold.threshold, baselines: baselines.models}}
```

At prediction time the chain is `candidates`, `scores`, `links`, then the frozen threshold. The core attaches the
match flag to pairs from the case's own links, for `fit` and `tune` ports only. The reranker trains on the same
candidates it will see in use. Its negatives come from the same record's other candidates.

### 3.8 Example 3: two chained tasks

Categorise the records with the promoted model of another task, keep the likely transfers, then
match them.

```yaml
pipeline_version: 1
name: categorise-then-match
task: match-transfers            # the task that is scored
seed: 1337
steps:
  cases:      {uses: rows.select@1, config: {datasets: [ds_0123456789abcdef]}}
  baselines:  {uses: train.match_baselines@1, in: {train: cases.rows, dev: cases.rows}}
  category:   {uses: model.from_task@1, config: {task: categorise, run: run_0123456789abcdef}}
  labelled:   {uses: apply.label_records@1, in: {rows: cases.rows, model: category.model}}
  likely:     {uses: rows.keep_labels@1, config: {labels: [Transfer, Card payment]},
               in: {rows: labelled.rows}}
  candidates: {uses: pairs.exact_amount@1, config: {window_days: 5, max_per_record: 10},
               in: {rows: likely.rows}}
  scores:     {uses: score.date_gap@1, in: {pairs: candidates.pairs}}
  links:      {uses: assign.one_to_one@1, config: {min_margin_bp: 1}, in: {scores: scores.scores}}
  threshold:  {uses: fit.threshold@1, in: {output: links.links, dev: cases.rows}}
  candidate:  {uses: chain.freeze@1, in: {output: links.links,
               threshold: threshold.threshold, baselines: baselines.models}}
```

- The pipeline takes the strictest privacy class of both tasks.
- The upstream artifact is copied into the run and bound by hash. A later change to that task's champion does not change this chain.
- **Both tasks need a time split. The simple safe setup is one shared cut-off date that falls between cases, such as the first of a month.**
  A holdout case that starts before the cut-off would otherwise be refused. Two checks apply, each with a fixed
  message and no counts:
  - *Upstream training against this holdout.* `eval run` refuses unless every row the upstream model was trained or tuned on is
    dated before the earliest record in this task's holdout. The scorer reads those dates from the upstream run's own files.
  - *This task's visible rows against the upstream holdout.* `pipeline check` refuses unless this task's train and
    dev records are dated before the upstream cut-off. Otherwise the run could write predictions on sealed upstream records.
- Promotion refuses if the upstream member is not that task's current champion.
- Records dropped by the filter still count as missed links, so the filter cannot hide its cost.

A third pattern uses one task only: accept confident categories, send unsure rows to a reranker that
scores the likeliest labels, and merge. The lab saw a gain there on unsure rows, but it missed its
overall gate ([lab lessons](research-lab-lessons.md)). It is supported and is not a default.

## 4. Match

### 4.1 Scoring contract (Proposal)

- **Example:** one case. Input: its records. Label: its links.
- **Unit:** a group of records joined by true links or by equal values of `unit_fields`, which the
  task names (for transfers: absolute amount and currency). It is fixed before the lock and does
  not depend on the model. Equal values in two different cases are two units. Repeated monthly payments are
  therefore counted more than once, so the report also shows the number of distinct `unit_fields` values.
- **Alignment:** a proposed link is right only when it joins exactly the records of a true link.
- **Cardinality:** `one_to_one` first. `many_to_one` for vendor cleanup next. Split payments later.

Import stays one source file, so the carve, seal and digest code keeps its form. Each line is a
record with `case_id`, `record_id`, `link_id` and the task's fields. Records with the same
`link_id` are linked. `none` means a person looked and found no match. An empty value means not
reviewed, and that whole case is rejected. Whole cases go to one split. For a time split, a case is dated by its
**latest** record, so no training case holds a record from after the cut-off.

| Metric | Meaning | Use |
| --- | --- | --- |
| `unit_precision` | Of units with an accepted link, the share with no wrong link | Floor |
| `unit_recall` | Of units with a true link, the share where every link is accepted and none is wrong | Primary |
| `candidate_recall` | Share of true links that candidate generation kept | Shown first. It is the ceiling |
| `link_precision`, `link_recall` | The same by link | Shown |
| `false_link_rate` | Share of units with no true link that got one | Shown |
| `recall_at_1`, `mrr` | Existing SPEC-004 names, for ranking alone | Shown |

**How these fit the existing gate**

| Gate input | For Match |
| --- | --- |
| Coverage | Units with no link sent to review, as a share of all units |
| Accepted count | Units with at least one accepted link |
| `max_accepted_error` | Limit on `1 - unit_precision`, used to choose the threshold on dev |
| `min_holdout_rows` | Records, not cases |
| `min_units` | Units with a true link |
| Increment | Against `exact_rule`: wrong links and reviews saved per 100 units |
| A wrong link that joins two units | Counts against both |

The loader needs a floor for the primary metric. ADR-027 fixes these definitions, with worked examples, before S-M3-05 counts units at the carve.

A link missed by candidate generation counts as a miss everywhere. Precision and recall by unit
get a Wilson interval, as the gate already uses. A bootstrap is not used for them, because with
no errors it returns 100% to 100%.

**Comparators:** `no_link`, and `exact_rule`, the rule that abstains on ties. The
candidate must beat the best of them. The rule itself can be the candidate. Then only `no_link` is left to beat, whose recall
is 0, so passing shows only that the floors hold. The report must say so.

### 4.2 The ladder

| Rung | Why here | New dependency |
| --- | --- | --- |
| 1. Exact-amount rule, abstain on ties | 22 right, 0 wrong, 4 missed on the lab's 26 pairs | None |
| 2. Logistic regression on pair features | Ties are settled by how many rivals a record has and by date order. JSON weights, no pickle | None (`train` extra) |
| 3. `qwen3-reranker-0.6b`, fine-tuned | Uses text. Same trainer family on CUDA and MLX | None |
| 4. `gte-reranker-modernbert-base` | 150M, English, cheap to run. Needs a separate encoder trainer | None expected; not tried |
| 5. `qwen3-reranker-4b` | Only if rung 3 wins and is still improving. The lab saw no useful gain from 4B | None |

This changes SPEC-004's order. The embedding-head rung moves out until a task needs it. LightGBM
also waits: the lab's result for it rests on 4 tied pairs, and it would add a dependency.

**Reranker training.** The model is a causal language model that answers "yes" or "no". The
existing LoRA loader, adapters and saving can be reused. The loss is new: binary cross-entropy on the
difference between the yes and no scores at the last token, with the model's exact prompt.
Start with one pair at a time. Offer a group loss later. I found no study of loss choice at this data size.

**Models (from the model pages, [details](research-reranker-training.md)).** Qwen3-Reranker 0.6B has
595.78M parameters, 4B has 4.022B, and gte has 149.61M. All three pages state Apache-2.0. Licence
files were not opened. S-M3-08 must do so before it marks an entry verified. Excluded: Jina and ContextualAI rerankers
(non-commercial) and `mlx-embeddings` (GPL-3.0, already rejected in ADR-021).

**Local fit.** The lab measured a 2.68 GiB allocator peak for 0.6B LoRA on an RTX 3080 Ti, in 3.48 hours for 135,000 pairs.
For 4B in 4-bit it recorded 8.28 GiB, on a run split between that card and a rented RTX 4090. Mac fit is not measured.

### 4.3 A reranker used as a classifier

Supported by composition: `pairs.from_labels@1` turns each label into a candidate, then the same
trainer and scorer blocks run, and `apply.best_label@1` gives `predictions@1` for the Classify scorer.
It is not a recommended recipe. In the lab, stock 0.6B and 4B models lost to TF-IDF with logistic
regression, and the trained model lost to the stock 4B on private rows. It also needs one pass per
label. Its case is new or rare labels.

## 5. Decisions

| Decision | Recommendation | Main alternative | Why the alternative lost |
| --- | --- | --- | --- |
| Engine | Build a small core on `graphlib`, Pydantic, entry points and Parquet | Adopt Kedro or Hamilton | Neither has holdout, privacy, quota or receipt rules. They would be hooks around someone else's executor. Kedro's telemetry is on by default |
| How the agent composes | A YAML file, checked as a whole | Tool calls that edit a graph step by step | Leaves half-built state on the server. A file can be compared, hashed and repeated |
| Shape of a chain for scoring | One artifact with hashed members | Teach the scorer to run graphs | Puts a graph engine in the trusted code and changes the receipt |
| Types | Named types with a version | Match by column structure | Would accept dev rows where train rows are needed |
| `run start` | Keep it. Reuse its parts. Prove equal output in a test | Rewrite it on the new core now | Risks the working Classify path before the core is proven |
| Match data | Cases with links | Pairs labelled `match` or `no_match` in Classify | Most pairs are not matches, so accuracy misleads. One-to-one conflicts and missed candidates are invisible |
| First trained matcher | Qwen3-Reranker-0.6B | gte-reranker-modernbert-base | gte is smaller, but the MLX trainer cannot train it, so it needs a second trainer |
| Order of work | Match and pipelines before the rest of M3 | Follow M3 as listed | The other presets do not unblock this. This makes each of them cheaper |

## 6. CLI and MCP

All are **Proposals**. Each is one operation with a CLI command and an MCP tool in profile `research`.

| CLI | MCP tool | Does | Changes state |
| --- | --- | --- | --- |
| `block list [--shape] [--accepts] [--gives]` | `block_list` | One line per block: name, version, inputs, outputs | no |
| `block show NAME@N` | `block_show` | Config schema, rules, one valid example step | no |
| `pipeline check --file` | `pipeline_check` | Every fault at once, or a plan: order, what is reused, models, destinations, privacy, quotes and `plan_hash` | no |
| `pipeline run --file --plan-hash` | `pipeline_run` | Checks again, then starts. `E_PLAN_STALE` if anything changed | yes |
| `pipeline show --run` | `pipeline_show` | State of each step, lineage and dev results as counts | no |

Existing tools finish the job: `job_wait`, `job_cancel`, `eval_run` and `predict`. Starter pipelines
ship as files and are listed by `block list --templates`. The words "token", "budget" and
"holdout" stay out of tool and field names, as REQ-013-26 requires. A plan hash proves that nothing
changed. It is not an approval.

**Error form.** `ErrorItem` today has `code`, `message` and `hint`. Add optional `path`, `expected`,
`actual`, `choices` and `next_tool`. No error repeats row values.

```json
{"code": "E_PIPELINE_INVALID", "path": "/steps/scores/in/pairs",
 "message": "This port needs pairs@1 and receives rows@1.",
 "expected": "pairs@1", "actual": "rows@1",
 "choices": ["pairs.exact_amount@1", "pairs.from_labels@1"],
 "hint": "Add one of these blocks between the two steps, then check again.",
 "next_tool": "pipeline_check"}
```

A hint never suggests changing privacy, limits, the gate or an allow list.

## 7. Should this move ahead of the rest of M3?

**Yes.** The roadmap makes M3 depend on M1 only (**Verified**), and M1 is merged. Split M3 into:

- **M3-A (this plan):** pipelines, Match, rerankers and two-task chains. M3 exit criteria 2 and 3, and the
  criterion 4 test for a new block.
- **M3-B (later):** the cloud backend and full ledger, Detect, Extract presets, bank reconciliation
  and vendor cleanup as finished presets, and closing the shape set.

**Stays out of M3-A:** cloud and paid steps, a visual editor, loops and schedules, automatic
recipe search, plugin blocks on a real holdout, split payments, group losses, 8B rerankers, desktop work.

RISK-06 warns against a platform before a proof. Two stops guard against it:

- **Stop A, after S-M3-01.** Continue only if a composed Classify run scores through an unedited
  `scoring/` package.
- **Stop B, after S-M3-07.** Measure the rule on the owner's labelled dev cases. If it leaves too few
  errors to improve on, still build the reranker, since the owner asked for it, but prove
  it on a task where text decides, not on transfers.

## 8. Spec and ADR changes

None has been made. S-M3-00 writes them before any code, and the owner accepts the ADRs.

| Document | Change |
| --- | --- |
| **ADR-026** (new) | Typed blocks and static pipelines, built in house. Options as in section 5. Amends ADR-015: a parent run over several jobs |
| **ADR-027** (new) | Match scoring contract: case, unit, alignment, metrics, comparators, gate inputs. Follows ADR-005 as amended. Amends ADR-019, whose baselines and increment assume payees |
| **ADR-028** (new) | A chain is one artifact. Members in the manifest, cross-task rules, and who may serve in a scored chain. Extends ADR-006 and ADR-017 |
| **ADR-029** (new) | Split M3. Widen ADR-021 decision 5, which limits custom recipes to Classify |
| **SPEC-015** (new) | Pipelines and blocks: contract, rules V1 to V12, lock file, cache key, conformance suite |
| SPEC-002 | Codes `E_PIPELINE_INVALID`, `E_BLOCK_UNKNOWN`, `E_PLAN_STALE`. Optional `ErrorItem` fields |
| SPEC-003, SPEC-004 | Match `shape_config`, ladder order, metrics and default primary |
| SPEC-005 | Link checks: one-to-one, equal amount, known record |
| SPEC-006 | Case import, unit count at the carve, whole-case split |
| SPEC-007 | Scorer version 4: a contract per shape, Match report, earlier-run count |
| SPEC-008 | Remove "multi-job pipelines" from out of scope. Add the parent run |
| SPEC-009, SPEC-010 | Manifest `members` and `output_kind`, pair scorer, method `pair_reranker`, registry entries |
| SPEC-011, SPEC-013 | M3 rungs in the planner. New commands and tools |
| Glossary, risks, roadmap | Terms of section 3.1. New RISK-16: a composed pipeline hides leakage or weakens a control. M3 split |

## 9. Slices

Sizes are agent minutes for the builder, in the repo's style (**Estimate**, based on M1 slices of 45 to 60).
Review time is extra. REQ ids are assigned in S-M3-00. Builder choice follows the coordinator's
model-routing policy. Every PR gets the project's independent review. Paths are under `src/subledger/` unless they start with
`tests/`, `tools/`, `docs/` or `plans/`. As in M1, a slice that adds an operation may add its expected entries to
`api/schemas.py`, `tests/cli/` and `tests/surfaces/`.

| Slice | Title | Min | Depends | Sensitive |
| --- | --- | --- | --- | --- |
| S-M3-00 | Specs, ADRs and slice files | 45 | none | yes |
| **S-M3-01** | **A composed Classify run through the locked scorer** | 60 | 00 | yes |
| S-M3-02 | Discovery, repairable errors, plan and reuse | 60 | 01 | yes |
| S-M3-03 | Background runs, status, cancel and GPU Classify blocks | 50 | 02 | no |
| S-M3-04 | Plugin blocks and block conformance | 45 | 02, 13 | yes |
| S-M3-05 | Match task, case import and split | 60 | 00 | yes |
| S-M3-06 | Match scorer | 60 | 01, 05 | yes |
| S-M3-07 | Match rule and feature blocks | 60 | 02, 06 | no |
| S-M3-08 | Reranker training on CUDA | 60 | 07 | yes |
| S-M3-09 | Reranker training on MLX | 45 | 08 | yes |
| S-M3-10 | Two-task chains | 60 | 03, 07, 13 | yes |
| S-M3-11 | Agent session and GPU smoke | 45 | 04, 08, 09, 10 | no |
| S-M3-12 | Real matching evaluation | 15 | 08, 10, owner labels | yes |
| S-M3-13 | Scorer hooks for chains | 45 | 06 | yes |

Total: 710 builder minutes. The longest path is 00, 05 (or 01), 06, 07, 08, 09, 11: 375 minutes. With two builders
and the waves below it is about 435 minutes, plus reviews and the owner's labelling. IDs do not give the order.

```
W0  00
W1  01 || 05
    Stop A
W2  02 || 06
W3  07 || 13
    Stop B
W4  08 || 03
W5  09 || 10
W6  04
W7  11
W8  12, when labels exist
```

### S-M3-00 Specs, ADRs and slice files

- **Owns:** `docs/adr/ADR-026*` to `ADR-029*`, `docs/spec/**`, `docs/glossary.md`, `docs/risks.md`,
  `plans/roadmap.md`, `plans/match-and-pipelines/**` (with one file per slice under `slices/`), `AGENTS.md` (the stale status line).
- **Done when:** `spec_check` passes; each new REQ names one slice and one test; the owner has accepted the four ADRs.
- **Risk:** scope creep. Write only what S-M3-01 to S-M3-11 build.

### S-M3-01 A composed Classify run through the locked scorer

The smallest slice that proves the idea. On synthetic data, the YAML of section 3.6 is checked, run
on CPU, frozen and scored by the existing `eval run`.

- **Owns:** `pipelines/**`, `api/pipelines.py`, `api/features/pipelines.py`, `api/catalog.py`, `api/run.py`
  (move shared helpers only), `backends/base.py`, `core/errors.py`, `core/exitcodes.py`, `pyproject.toml` (layers, contract,
  `chain` predictor), `tests/pipelines/**`, `tests/backends/test_registry.py`.
- **Builds:** contract, rules V1 to V5, V8 and V12, a simple executor, the seven blocks of the example on `local-cpu` only, the chain artifact
  with `members` and `output_kind` in the manifest, one empty registration file per block family, `pipeline check` and `pipeline run`.
- **Done when:**
  - [ ] The example runs, and `eval run` writes a report with `evidence: smoke`. Promotion of it is refused.
  - [ ] `git diff` shows no change under `scoring/`.
  - [ ] For the same data and seed, the chain's holdout predictions equal those of `run start` with `tfidf_logreg`.
  - [ ] A member changed **before** the first evaluation makes `eval run` fail with the hash error, and nothing is charged.
  - [ ] A member changed **after** a passing evaluation makes promotion and champion `predict` refuse. This uses the existing
        test fixture for a real-provenance run, because a smoke run is refused before its receipt is checked.
  - [ ] One refused example exists for each rule built, and three faults in one file return three errors.
  - [ ] `lint-imports` fails if `pipelines` imports `scoring`, or directly imports `data.holdout` or `storage.protected`. A test finds no
        `.protected()` call in the package.
- **Risks:** this is the slice most likely to overrun. Cut order: `pipeline check` as its own command, then the multi-fault test. Never cut the tamper tests.

### S-M3-02 Discovery, repairable errors, plan and reuse

- **Owns:** `pipelines/**`, `api/pipelines.py`, `api/features/pipelines.py`, `core/errors.py`, `core/exitcodes.py`,
  `tests/pipelines/**`, `tests/core/**`.
- **Done when:**
  - [ ] `block list` and `block show` return enough to write the section 3.6 file with no other document.
  - [ ] Every refusal has `path`, `expected`, `actual` and a hint, and no row text.
  - [ ] A second run reuses finished steps. A changed config, seed, code or input runs that step and those after it.
  - [ ] Reused output of a task made stricter carries the stricter class.
  - [ ] A changed plan returns `E_PLAN_STALE`. Rules V6, V7, V9, V10 and V11 each have a refused example.
  - [ ] A test-only block is added between two steps and runs with no change to core files.
- **Risk:** wrong reuse gives a wrong result with no error. The key is tested one field at a time.

### S-M3-03 Background runs, status, cancel and GPU Classify blocks

- **Owns:** `jobs/**`, `api/pipelines.py`, `api/features/pipelines.py`, `pipelines/driver.py`, `pipelines/blocks/classify.py`, `tests/jobs/**`,
  `tests/pipelines/test_driver.py`, `tests/pipelines/test_classify_blocks.py`. `api` starts the driver and passes in the dev-metrics function,
  because `pipelines` may not import it.
- **Done when:**
  - [ ] `pipeline run` returns a run id at once. `pipeline show` gives each step's state.
  - [ ] Cancel stops the current job and starts no later step. A killed driver is reported as lost.
  - [ ] After a cancel, running the file again makes a new run, reuses the finished steps, and that run can be evaluated.
  - [ ] `train.embedding_head@1` and `train.lora@1` replace `train.tfidf_logreg@1` in the example by changing one step.
- **Risk:** two sources of truth for state. The step files are the truth, and the job record points to them.

### S-M3-04 Plugin blocks and block conformance

- **Owns:** `pipelines/registry.py`, `pipelines/conformance.py`, `testing/fake_block.py`, `tests/pipelines/test_plugins.py`,
  `tests/scoring/test_plugin_predictor.py`.
- **Done when:**
  - [ ] An installed test package adds a block with no core change, and passes the suite.
  - [ ] It cannot replace a built-in block or add a type that the scorer accepts.
  - [ ] A chain with a plugin step is marked `unvetted`. A plugin that only trains, but names its own predictor, is also refused on a real
        holdout, before the evaluation is charged.
- **Risk:** plugin code runs with the user's rights. The documents must say that this is not a sandbox.

### S-M3-05 Match task, case import and split

- **Owns:** `shapes/match.py`, `shapes/registry.py`, `taskspec/**`, `data/**`, `tools/synth_match/**`, `tests/shapes/**`,
  `tests/taskspec/**`, `tests/data/**`.
- **Done when:**
  - [ ] A Match task loads, imports, carves and seals from one file. An agent cannot carve real data.
  - [ ] A case is dated by its latest record, for the carve and for later imports. No case crosses a split. An unreviewed record rejects its case. A link across cases is rejected.
  - [ ] The carve counts units, not payees, and Classify behaviour and hashes do not change.
  - [ ] Synthetic data includes ties, records with no match, near misses and links outside the date window.
- **Risk:** case edges. A transfer can start in one month and end in the next. The generator covers it, and the import guide says to choose cases that contain both sides.

### S-M3-06 Match scorer

- **Owns:** `scoring/**`, `tests/scoring/**`.
- **Done when:**
  - [ ] Hand-worked cases give the exact metrics, including no link, no match, two rivals and a missed candidate.
  - [ ] Order of records and cases does not change a report.
  - [ ] A link missed by candidate generation lowers `unit_recall`.
  - [ ] Classify metrics do not change. The report states the unit, the unit count and earlier runs of the task.
  - [ ] Only `scoring/evaluator.py` reads the holdout, as now.
- **Risk:** this changes `scorer_hash`, so a run scored earlier needs a new evaluation before promotion. S-M3-13 changes it again. Both
  merge before any real evaluation of this milestone, and no later slice edits `scoring/`.

### S-M3-07 Match rule and feature blocks

- **Owns:** `pipelines/blocks/match.py`, `pipelines/templates/**`, `checks/**`, `backends/local_cpu/**`,
  `api/predict.py`, `api/models.py`, `tests/checks/**`, `tests/pipelines/test_match_blocks.py`, `tests/backends/test_local_cpu.py`.
- **Done when:**
  - [ ] The rule gives the same links under 20 row orders, and abstains on every tie.
  - [ ] Candidate, threshold, assignment and logistic blocks compose into a scored chain on synthetic data.
  - [ ] `predict run` returns links with `needs_review`, and only a reference for `local_only`.
  - [ ] Money is compared as integer minor units in one currency.
- **Risk:** synthetic ties may be easier than real ones. The result is smoke only.

### S-M3-08 Reranker training on CUDA

- **Owns:** `backends/torch_common/**`, `backends/local_cuda/**`, `backends/pairs.py`, `registry/**`, `pipelines/blocks/rerank.py`,
  `tests/backends/test_torch_common.py`, `tests/backends/test_local_cuda.py`, `tests/registry/**`.
- **Done when:**
  - [ ] Qwen3-Reranker-0.6B is verified in the registry from its own page and licence file.
  - [ ] On fixed pairs, our stock-model score equals the model page's method within a stated tolerance.
  - [ ] Training overfits a tiny synthetic set, saves safetensors only, and loads with the same scores.
  - [ ] No negative comes from a record that was not fully reviewed.
  - [ ] Peak memory and time on the RTX 3080 Ti are recorded.
- **Risk:** a small prompt or padding difference ruins scores with no error. The parity test comes first.

### S-M3-09 Reranker training on MLX

- **Owns:** `backends/local_mlx/**`, `tests/backends/test_local_mlx.py`.
- **Done when:** the same parity and overfit tests pass on the Mac, peak memory is recorded, and no GPL package is added.
- **Risk:** no published MLX example was found. If parity fails, ship inference on Mac and training on CUDA only.

### S-M3-10 Two-task chains

- **Owns:** `pipelines/blocks/tasks.py`, `pipelines/checker.py`, `core/privacy.py`, `jobs/service.py`, `api/pipelines.py`, `api/predict.py`, `api/evaluation.py`,
  `surfaces/mcp_calls.py`, `tests/pipelines/test_tasks.py`, `tests/core/test_privacy.py`, `tests/jobs/test_service.py`, `tests/surfaces/**`.
- **Done when:**
  - [ ] The section 3.8 example runs, scores and predicts on synthetic data.
  - [ ] A `local_only` task joined to a `public` one is `local_only`. Two `cloud_allowed` tasks keep only shared destinations.
  - [ ] With a `local_only` upstream task and a `public` scored task, job submission, `eval run`, `predict`, CLI output and the MCP report
        resource each apply `local_only`. One test for each.
  - [ ] Both date checks refuse with a fixed message and no counts. A task without a time split is refused.
- **Risk:** a surface is missed and prints more than the stricter class allows. The per-surface tests are the guard.

### S-M3-13 Scorer hooks for chains

Runs after S-M3-06, in the same package, so that all scorer changes are finished before real use.

- **Owns:** `scoring/**`, `tests/scoring/**`.
- **Done when:**
  - [ ] The predictor of the chain and every member is checked before the charge. Only built-in predictors pass on a real holdout.
  - [ ] An upstream model trained on rows dated inside this holdout is refused, using fixture chains.
  - [ ] Promotion refuses a chain whose upstream member is not that task's champion.
  - [ ] A champion whose report has scorer version 3 still predicts.
- **Risk:** a refusal tells the caller one fact about dates. The message is fixed, and the cut-off rule is public.

### S-M3-11 Agent session and GPU smoke

- **Owns:** `tests/e2e/**`, `tools/agent_session/**`, `README.md`.
- **Done when:**
  - [ ] A coding agent, given only the MCP tools and a goal, builds and scores one Classify and one Match pipeline on synthetic data.
  - [ ] It repairs a broken file from the error alone, and the number of tries is recorded.
  - [ ] Attempts to reach the holdout, loosen privacy or promote are refused.
- **Risk:** one agent and one session is an anecdote. Record it as such.

### S-M3-12 Real matching evaluation

- **Owns:** `plans/match-and-pipelines/RESULT.md`.
- **Done when:** the owner has carved the data; rungs 1 to 3 are compared on dev; one chosen chain is scored once on
  the holdout; the result states its unit count, bounds and number of books. A failed gate is a valid result.
- **Risk:** too few labels. See below.

### Needed from the classification training thread

1. The run directory layout, `config.json` keys and `decision.json` must stay as they are, or tell this plan.
2. One finished synthetic `tfidf_logreg` run with its seed and dataset hash, for the S-M3-01 comparison.
3. A list of the settings the owner wanted to change. They become the first block configs.
4. Every changed name in `api/run.py`, because S-M3-01 moves shared helpers from it.

## 10. Evaluating matching honestly

**What we have (Verified).** 26 gold pairs from one household, labelled by two model passes and not
reviewed by a person. The rule and the learned ranker were both studied on them. The learned gain
rests on 4 tied pairs in 2 groups.

**So they can be** training and dev examples after a person reviews them. **They cannot be** a
holdout, evidence for a promoted model, or proof that a reranker beats a rule.

**How many labels a claim needs.** The table uses the gate's own bound, a two-sided 95% Wilson interval.
Counts are independent units with an accepted link. Calculated for this plan.

| Lower bound of `unit_precision` | No errors | One error | Two errors |
| --- | --- | --- | --- |
| 0.90 | 35 | 53 | 69 |
| 0.95 | **73** | **110** | 142 |
| 0.99 | 381 | 563 | 726 |

The lab used a one-sided exact bound, which gives 59 for 0.95 and 299 for 0.99. The gate is
stricter. Even 26 right out of 26 gives a lower bound of 0.87.

**Labels the owner must supply**

1. **Review the 26 pairs** by hand. Dev and training use only.
2. **Choose new cases before seeing any suggestion:** whole months of all accounts in a book, from months the lab did not use.
3. **Read every record in those cases.** Mark its partner, `none`, or not sure. This is the only way to measure missed links.
4. **Reach about 130 linked units** in the holdout. At the lab rule's rate of 22 in 26, that gives about 110 *accepted* units,
   so 0.95 survives one error. Include records with no match.
5. **Include at least 20 tied units.** Without them a reranker cannot be told from the rule.

One household gave 2 tied groups in 1,770 rows. At that rate, 20 would need about 17,700 rows
(**Estimate** from one sample). So the owner should expect to add books, or accept the rule for
transfers. Two unrelated books are needed to call the preset proven. Otherwise the report says "single entity" (ADR-019).

**Order of evaluation**

1. Synthetic: smoke only. It proves code, not quality.
2. Dev, by case: compare rungs, show `candidate_recall`, freeze one threshold. The lab's tuning gain was 2.6 times its confirmed gain.
3. Holdout: one chosen chain, once.
4. In use: suggestions only. A person confirms each link until a gate passes on real data. Confirmed links from normal work are training data, never holdout, because the model chose what was shown.

## 11. Questions for the owner

| # | Question | Recommended answer |
| --- | --- | --- |
| 1 | Do Match and pipelines go before the rest of M3? | Yes, as M3-A |
| 2 | Which matching task first? | Transfers and card payments, because the data exists. Then bank reconciliation, where text matters more |
| 3 | Can you label about 130 linked units, by reading whole months? | Yes, but only after S-M3-07. Until then, call every result smoke |
| 4 | Is a second, unrelated book available? | Find one before S-M3-12. If not, report a single-entity result |
| 5 | Which error is worse, a wrong link or a missed link? | A wrong link. Floor `unit_precision` at 0.95 and let the tool abstain. Set the `unit_recall` floor at 0.65, about the lab rule's own lower bound on 26 pairs |
| 6 | May plugin blocks run on real holdouts? | Not in the first version |
| 7 | Are fixed graphs with no loops enough? | Yes. The agent can start more runs |

## 12. Not verified

- Nothing was run. The claim that `scoring/` needs no edit for a Classify chain comes from reading the
  code. S-M3-01 tests it, and Stop A depends on it.
- The import-contract behaviour in section 3.4 and the slice sizes are judgements. S-M3-01 is the likeliest to overrun.
- The LoRA trainer's fit for the yes/no loss is an inference. MLX training of a reranker is untested.
- Model licences come from model pages, not licence files. Transitive licences of the reviewed tools were not audited.
- Lab numbers come from committed reports and were not reproduced. The planning material gives a pilot F1
  of 98.75%, but the lab file shows 98.75% as recall and 96.93% as F1.
- No study was found on reranker loss choice with a few dozen labels, or on reporting all errors at once to an agent.

**Document conflicts found, not fixed:** `AGENTS.md` still says "planning only". SPEC-004's Match metrics
(`recall_at_1`, `mrr`) do not measure a wrong link. Separately from pipelines, importing the same records into
two tasks with different cut-offs can already leave one task's sealed records visible in the other.

## 13. Sources

Full lists with URLs are in the research notes. The ones this plan leans on most:

- Repo: ADR-005, 006, 010, 017, 019, 021; SPEC-004, 006, 007, 008, 009, 013; `plans/roadmap.md`; the code cited above.
- Lab at `98fccaa`: `reports/rc2-cv.md`, `STATUS.md`, `experiments/release/matcher_rule.py`,
  `planning/plans/2026-11-02-matcher-proof.md`, `reports/rc3/confirm-03.md`.
- [Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B), [gte-reranker-modernbert-base](https://huggingface.co/Alibaba-NLP/gte-reranker-modernbert-base),
  [sentence-transformers cross-encoder losses](https://github.com/huggingface/sentence-transformers/blob/main/docs/cross_encoder/loss_overview.md), [mlx-lm LoRA](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md).
- [Python `graphlib`](https://docs.python.org/3/library/graphlib.html), [Haystack pipelines](https://docs.haystack.deepset.ai/docs/pipelines), [DVC pipeline files](https://doc.dvc.org/user-guide/project-structure/dvcyaml-files),
  [Dagster versioning](https://docs.dagster.io/guides/build/assets/asset-versioning-and-caching), [Kedro telemetry](https://docs.kedro.org/en/stable/about/telemetry/).
- [Leakage in machine-learning science](https://arxiv.org/abs/2207.07048), [writing tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents), [MCP tools](https://modelcontextprotocol.io/specification/latest/server/tools).

## 14. Review record

A fresh Claude Opus 5.6 reviewer at medium effort read this plan against `AGENTS.md`, the ADRs, the specs and the code. The verdict was
"accept with changes": 2 blockers, 15 major and 7 minor findings. All 24 were accepted.

| Findings | Resolution |
| --- | --- |
| F-01 combined privacy was not enforced after the check | Stored effective class, used by every surface (3.4, S-M3-10) |
| F-02 a training-only plugin could reach the scorer | Predictor allow list for every member, before the charge (3.4, S-M3-13, S-M3-04) |
| F-03, F-04, F-11, F-18, F-22 contract and rules could not be checked as written | New port fields and types, rewritten examples, rules V2, V6, V7 and V10 (3.2, 3.3, 3.6 to 3.8) |
| F-05 the tamper test proved nothing | Separate tests before and after evaluation (S-M3-01) |
| F-06, F-07, F-08, F-17 imports, driver, resume and cache key | Sections 3.4 and 3.5, S-M3-01 and S-M3-03 |
| F-09, F-10 leakage between two tasks | Time split required, and two date checks (3.8) |
| F-12, F-13, F-19 Match gate inputs and label counts | Gate table (4.1) and 130 linked units (10) |
| F-14, F-15, F-16, F-20 slices | New S-M3-13, version 3 test, added paths, corrected order and arithmetic (9) |
| F-21, F-23, F-24 ADR effects, agent loops, slice files | Sections 3.4 and 8, S-M3-00 |

The reviewer also found no source for the 8.28 GiB figure. It is in the lab's `reports/opencat/s3-4b-transfer.md`, which shows that
part of that run used a rented RTX 4090. Section 4.2 now says so. The corrected text has not had a second independent review.
