# SPEC-015 Pipelines and blocks

- ID: SPEC-015
- Status: draft
- Serves: [OUT-01](../01-outcomes.md#out-01), [OUT-02](../01-outcomes.md#out-02), [OUT-03](../01-outcomes.md#out-03)
- Milestone: M3
- Built by: S-M3-01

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
| V8 | The pipeline does not end in exactly one `chain@1` for the shape, or its comparators are missing |
| V12 | The file has a key that belongs to the task: `gate`, `metric`, `privacy`, `limits`, `split` or `checks` |

A refusal is `E_PIPELINE_INVALID` (exit 4). It returns one error item for each fault. Each message starts with the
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

## 2 Requirements

- **REQ-015-01** `[M3 · S-M3-01]` `pipeline.run` MUST execute the file of section 1.1 on `local-cpu`, and `eval.run` MUST score the result with no change to the scorer.
- **REQ-015-02** `[M3 · S-M3-01]` For the same data, seed and settings, the chain MUST give the same labels, confidences and threshold as `run.start` with `tfidf_logreg`.
- **REQ-015-03** `[M3 · S-M3-01]` A pipeline that breaks a rule of section 1.3 MUST be refused with `E_PIPELINE_INVALID` before a run is created, with one error item for each fault.
- **REQ-015-04** `[M3 · S-M3-01]` A block MUST receive no label through an `apply` port, only train rows through a `fit` port and only dev rows through a `tune` port.
- **REQ-015-05** `[M3 · S-M3-01]` `verify_manifest` MUST check every member of an artifact, and a changed, missing or unlisted member MUST make evaluation (before the quota is charged), promotion and champion prediction refuse.
- **REQ-015-06** `[M3 · S-M3-01]` `chain.freeze` MUST refuse a block or a predictor that does not ship with Subledger.
- **REQ-015-07** `[M3 · S-M3-01]` `subledger.pipelines` MUST NOT import `subledger.scoring`, `subledger.data.holdout` or `subledger.storage.protected`, and MUST NOT call `protected()`.
- **REQ-015-08** `[M3 · S-M3-01]` `pipeline.check` and `pipeline.run` MUST be available through the CLI and MCP, and the output of a `local_only` task MUST hold counts and IDs only.

## 3 Acceptance

- **AC-015-01** `[REQ-015-01]` `tests/pipelines/test_run.py::test_req_015_01_composed_run_is_scored`
- **AC-015-02** `[REQ-015-02]` `tests/pipelines/test_run.py::test_req_015_02_equals_run_start`
- **AC-015-03** `[REQ-015-03]` `tests/pipelines/test_checker.py::test_req_015_03_each_rule_refuses` (parametrised by rule) and `::test_req_015_03_all_faults_are_returned`
- **AC-015-04** `[REQ-015-04]` `tests/pipelines/test_executor.py::test_req_015_04_ports_receive_their_role`
- **AC-015-05** `[REQ-015-05]` `tests/pipelines/test_tamper.py::test_req_015_05_member_change_stops_evaluation` and `::test_req_015_05_member_change_stops_promotion_and_use`
- **AC-015-06** `[REQ-015-06]` `tests/pipelines/test_chain.py::test_req_015_06_foreign_predictor_is_refused`
- **AC-015-07** `[REQ-015-07]` `tests/pipelines/test_boundary.py::test_req_015_07_no_protected_access`
- **AC-015-08** `[REQ-015-08]` `tests/pipelines/test_surfaces.py::test_req_015_08_cli_and_mcp`

## 4 Failure modes

- A step fails. The run holds `failed.json` with the error code and cannot be evaluated. Run the file again for a new run.
- [RISK-02](../risks.md#risk-02) Holdout leakage. No block, port or type names the holdout (REQ-015-07).

## 5 Out of scope

Background runs, reuse of finished steps, discovery commands and plugin blocks. Later slices of
`plans/match-and-pipelines/PLAN.md` build them.

## 6 Open questions

None.
