# Research note: repo gap map

Read on 2026-12-28 at commit `8ffbb50` (branch `docs/match-pipelines-plan`). Paths are under
`src/subledger/` unless they start with `docs/`, `plans/` or `presets/`. Everything here was
read in the code or the documents. Nothing was run. Inferences are marked **(inference)**.

## Short answer

- The frame is generic: operations, CLI and MCP generation, jobs, the backend protocol, the
  run store, the protected store and the privacy check do not care what is trained.
- The middle is Classify only: data materialisation, backend workers, predictor output,
  metrics and the scorer all assume one row in and one label out.
- There is no composition. `start_run` is a fixed function of 13 steps, and one run has one
  serving artifact.

## Seams

| Seam | File and line | Reusable as is | Bound to Classify |
| --- | --- | --- | --- |
| Shape list | `shapes/enums.py` | `Shape.MATCH`, `RungKind.RERANKER`, `RungKind.GRADIENT_BOOSTING` exist | |
| Shape lookup | `shapes/registry.py` `get_descriptor` | Signature takes `plugin` | Returns `CLASSIFY_DESCRIPTOR` only. Other shapes raise `E_SHAPE_NOT_IMPLEMENTED`. `plugin` is unused, so REQ-004-09 plugin loading is not built |
| Recipe | `shapes/descriptors.py` `RecipeDescriptor` | Ladder and metadata | Mostly prose. It describes a recipe and does not execute one |
| Shape config | `shapes/classify.py:27`, `89-101` | | One label field, two or more labels, `payee_field` required |
| Task loader | `taskspec/loader.py:253-263`, `342` | Spec hash, versioning | `scored_fields` must equal `[label_field]` |
| Holdout carve | `data/holdout.py:113`, `135-155`, `179` | Group split key, agent refusal | Usable check counts `payee_key` units and labels |
| Dataset import | `data/dataset.py:37`, `61-71`, `152-163`, `337-339` | `group_key` from `split.group_by` is stored in `rows.parquet` | One source file, one row per example |
| Materialise | `data/materialize.py:98`, `107`, `116-120` | Selection, hashing, dedup | Writes only `row_id`, `input_json`, `label_json`. **`group_key` is dropped here**, so no trainer can form groups. Conflict removal works by input hash |
| Profile, corrections | `data/profile.py:64-66`, `94`; `data/corrections.py:59`, `82`, `209` | | One label field |
| Backend protocol | `backends/base.py:81-101`, `150-163` | `JobSpec`, `BackendProtocol`, `Capabilities` name no label | |
| Artifact manifest | `backends/base.py:133-146` | File hashes, versions, seeds | `label_field` (140) and `labels` (141) are required |
| Predictor | `backends/base.py:166-171` | Batch call over mappings | Each output is `label` and `confidence` |
| Backend discovery | `backends/registry.py:19-20`, `37-70`; `pyproject.toml` entry points | Lazy entry-point loading with a typed error. This is the pattern to copy for blocks | |
| Backend rows | `backends/rows.py:24-35`, `backends/predictions.py:46`, `64` | | `LabelledRow(row_id, inputs, label: str)` |
| Threshold | `backends/threshold.py` | Works on (confidence, correct) pairs, so it serves abstention | |
| CPU methods | `backends/local_cpu/baselines.py:17`, `74-80`, `127-146`; `params.py:20-22`; `predictor.py:58-86`; `worker.py:75-90` | | Payee and label |
| GPU methods | `backends/torch_common/method.py` | `Method` record (kind, files, libraries, quant, train, load) is an extension point | `Classifier.classify` returns `(label, confidence)` |
| LoRA trainer | `backends/torch_common/lora.py:149` | Trains on the log-likelihood of the last scored tokens. A yes/no pair prompt fits that loss **(inference, not tried)** | Prediction scores each label text |
| Conformance | `backends/conformance.py:84`, `137-139`; `testing/fake_backend.py:202` | The suite structure | Label fields in fixtures |
| Dev metrics | `scoring/metrics.py:267-290` | `wilson` (62), unit bootstrap (158-181) | `accuracy`, `macro_f1`, `accuracy_at_coverage` |
| Scorer | `scoring/evaluator.py:78-85`, `118-126`, `129-146`, `168-263` | Binding, spec-hash and charge order in `eval_run` (299-372) | Label truth, `payee_key` units, three fixed comparators, one serving rung |
| Report | `scoring/models.py:98-108`, `143-187` | Hashing, evidence class | `sampling_unit: Literal["payee_key"]`, `Increment.versus: Literal["payee_lookup"]`, one manifest hash in `Lineage` |
| Gate | `scoring/gate.py:63` | `replay_gate` compares named metrics with floors and baselines | Metric names |
| Quota and receipt | `scoring/quota.py:16`, `scoring/receipt.py:43`, `63` | One charge per (task, run, spec, holdout, scorer) | A receipt binds **one** artifact manifest and one threshold |
| Promotion | `scoring/promote.py:33`, `71` | Refuses an agent, a smoke report and a failed gate | One champion per task, one artifact |
| Planner | `planner/plan.py:34`, `73-117`, `172` | Pure function, typed refusal reasons | `_BUILT = ("M0", "M1")` blocks M3 rungs |
| Checks | `checks/builtin/label_in_set.py:28-38`, `checks/runner.py:88-93` | Runner and registry | The set check reads one label field |
| Presets | `presets/manifest.py`, `presets/listing.py:47`, `112-120` | `PresetManifest.shape` is a `Shape` | Listing assumes Classify |
| Training entry | `api/run.py:206-318`, `339-375`, `377-399` | Shape refusal, frozen privacy class, backend privacy check, jobs in order | Fixed step order. `config.json` has one `serving_rung` |
| Prediction entry | `api/predict.py:125` | Champion verification, checks, `local_only` result reference | One task, one model, one scored field |
| Jobs | `jobs/service.py:97-169`, `jobs/runner.py`, `jobs/models.py:33` | Detached worker, heartbeat, cancel, events | One job is one backend `JobSpec`. Non-zero quotes are refused. No parent job |
| Runs | `storage/runs.py:44-86` | Write-once `config.json`, idempotency key, content ID | No link between runs |
| Privacy | `core/privacy.py:32-86` | `enforce_privacy` fails closed | No function combines the policies of two tasks |
| Operations | `core/operation.py:34`, `api/features/common.py:67-87`, `api/catalog.py:33` | A new `Feature` adds operations, CLI commands and MCP tools with one line in `FEATURES` | `supports_dry_run` and `supports_idempotency` are false for all |
| MCP | `surfaces/mcp_manifest.py:20-36`, `surfaces/mcp_calls.py:98` | Tool list is generated. Excluded operations and forbidden words are enforced | Calls are synchronous (Q-013-6) |

## Every place that assumes one row in, one label out

1. `shapes/classify.py:89-101` and `taskspec/loader.py:342`: exactly one scored field.
2. `data/materialize.py:116-120`: a training file has an input and a label, with no group.
3. `data/holdout.py:135-155` and `data/profile.py:64-66`: counts are per label and payee.
4. `backends/rows.py:24-35`: a training row has one string label.
5. `backends/base.py:140-141` and `166-171`: the manifest and predictor name a label.
6. `backends/torch_common/method.py`: `classify` returns one label for each input.
7. `scoring/metrics.py:41-59`, `110-150`: one truth and one prediction for each row.
8. `scoring/evaluator.py:149-165`, `174-177`: one truth label; the unit is the payee.
9. `scoring/models.py:177`: the sampling unit is a one-value literal.
10. `api/predict.py:125`: exactly one scored field.
11. `checks/builtin/label_in_set.py:28-38`: one label is checked against a set.

## Can Match be written as Classify rows today?

A pair with the label `match` or `no_match` would pass the loader and could train. The result
would not be honest, for four reasons:

- The scorer counts payees, while the independent unit for matching is the connected group of
  candidate records.
- Accuracy over pairs rewards predicting `no_match`, which is most pairs.
- `materialize` drops the group, so training cannot form one query with its candidates.
- One-to-one conflicts between pairs are invisible to a row-level metric.

So Match needs its own scoring contract. It can reuse the trainer, the job system and the
artifact format.

## What the documents already say

- `docs/spec/SPEC-004-shapes-and-recipes.md` has a Match ladder: rules, embedding head on
  `qwen3-embedding-0.6b`, `gte-reranker-modernbert-base`, `qwen3-reranker-0.6b`,
  `qwen3-reranker-4b`. All are tagged M3. Match metrics are `recall_at_1` and `mrr`.
- `docs/adr/ADR-005-six-shapes-custom-plugin.md` (amended): a shape is a scoring contract. Match
  is built when a preset needs it. The set closes at the M3 review.
- `plans/roadmap.md:219-262`, M3 exit criteria 2 and 3: Match rungs are scored on one
  holdout, and a pipeline chains at least two tasks with the most restrictive class applied.
- `docs/spec/SPEC-008-jobs-budget-ledger-event-stream.md:336`: multi-job pipelines are out of
  scope until M3.
- `docs/adr/ADR-021-consolidated-m1.md` decision 5: custom recipes are limited to Classify
  until other shapes are built.
- `docs/adr/ADR-010-9b-parameter-cap-qwen35.md:30`: the 9B cap applies to each model in a
  pipeline.

## Findings to report, not fix

| Finding | Where |
| --- | --- |
| The status line says "planning only", while M0 and consolidated M1 are merged | `AGENTS.md` |
| Match metrics in SPEC-004 are ranking metrics only. They do not measure a proposed link that is wrong, or a query with no true match | SPEC-004 |
| Match with `mrr` as default primary does not fit the lab lesson that a wrong link is the costly error | SPEC-004, [lab lessons](research-lab-lessons.md) |
