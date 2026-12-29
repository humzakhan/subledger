# Research: composable typed pipelines for Subledger

Research input, not a decision. All URLs checked **2026-12-28**.
**[V]** = I read the page or source (often only the relevant sections).
**[I]** = my inference or design judgement. **[U]** = not verified.

## 0. Answer first

1. **Build** a small core (stdlib `graphlib`, Pydantic, entry points, SQLite, Parquet). Borrow ideas, adopt no orchestrator.
2. **Contract:** nominal artifact type + major version + schema check; separate core-computed labels (privacy, splits, labels, fitted-on) that steps cannot lower.
3. **Holdout is never a wireable node.** The scorer runs a frozen pipeline; the graph cannot name holdout data.
4. **Agent surface:** declarative spec file, then validate → plan (hash) → run. Five new tools, reuse the job tools.

## 1. How existing systems do it

### 1.1 Comparison

| System | Typed steps / artifacts | DAG shape | Checked before run | Cache key | Resume / lineage | Plugins / dynamic flow |
|---|---|---|---|---|---|---|
| DVC | Files; no types | Static, from `deps`/`outs`; `foreach`, `matrix` | Graph from files | Hashes of deps, params, outs in `dvc.lock`; run cache | Re-run changed stages; lock is the lineage | No step plugins [I]; no conditionals [I] |
| Kedro | Python funcs; names bound to a data catalog | Static; namespaces for reuse | Cycles, unique outputs | None built in [I] | `--from-nodes`; no run lineage in core [I] | `pluggy` + entry points |
| Dagster | Assets; `DagsterType`; IO managers | Static; dynamic outputs exist [U] | Graph; value type checks run **at runtime** | data version = hash(code version, input data versions) | Skip unchanged; asset catalog | Python definitions |
| ZenML | Steps; annotations; materializers | Static or dynamic pipelines | Annotations checked at runtime | MD5 of project, store, step, params, inputs, materializers, env, code | Cache reuse; tracked artifact versions | Integrations/flavors [U] |
| Metaflow | `self.x` attributes persisted; no types | Branch, foreach, conditional, recursion | Graph lint [I] | None; resume instead | `resume` from failed step; Client API over past artifacts | Custom decorators |
| Flyte | Typed task interfaces | Python-native | Types | inputs + **interface hash** + cache version | Cache; service-side records | Plugins [U] |
| Kubeflow (KFP) | Typed artifacts mapped to MLMD schema titles | `dsl.If`, `ParallelFor` | Compiles to IR YAML, with artifact type checks | "same inputs and parameters" | MLMD | Components |
| Prefect | Plain Python | Fully dynamic | None [I] | Default: inputs + code + flow run ID; persistence off by default | Retries, states | Collections [U] |
| Snakemake | File patterns + wildcards | Inferred; `checkpoint` for dynamic | `--dry-run`, `--lint` | rerun triggers: code, input, mtime, params, software-env | Re-run missing/stale | Plugin catalog |
| Hamilton | Function name = node; parameter names = edges; annotations | Static from modules | Graph assembled from names/types | node name + code version + input data versions | Cache metadata rebuilds the dataflow | Modules, adapters |
| scikit-learn | `fit`/`transform`/`predict` duck typing | Linear Pipeline; ColumnTransformer branches | Mostly at fit time | `memory=` caches fitted transformers, not the last step | None | None; no dynamic flow |
| Haystack 2.x | Typed input/output sockets | Directed multigraph, **loops and branches** | **Types checked at `connect()`** | None [I] | Breakpoints [U] | YAML; import allowlist |
| spaCy | Components over one `Doc`; `requires`/`assigns` | Linear | Config validated; `analyze_pipes` only warns | None for pipes [I] | None | Function registry + entry points |

Sources [V]:
- DVC: https://doc.dvc.org/user-guide/project-structure/dvcyaml-files , https://doc.dvc.org/command-reference/repro
- Kedro: https://docs.kedro.org/en/stable/build/namespaces/ , https://docs.kedro.org/en/stable/catalog-data/introduction/ , https://docs.kedro.org/en/stable/extend/plugins/ , https://github.com/kedro-org/kedro/blob/main/kedro/pipeline/pipeline.py
- Dagster: https://docs.dagster.io/api/dagster/types , https://docs.dagster.io/guides/build/assets/asset-versioning-and-caching , https://docs.dagster.io/guides/build/io-managers (default IO manager writes pickle)
- ZenML: https://github.com/zenml-io/zenml/blob/main/src/zenml/orchestrators/cache_utils.py , https://docs.zenml.io/concepts/steps_and_pipelines/dynamic_pipelines
- Metaflow: https://docs.metaflow.org/metaflow/basics , https://docs.metaflow.org/metaflow/debugging
- Flyte: https://www.union.ai/docs/v2/flyte/user-guide/task-configuration/caching/
- KFP: https://www.kubeflow.org/docs/components/pipelines/concepts/ir-yaml/ , https://www.kubeflow.org/docs/components/pipelines/user-guides/data-handling/artifacts/ , https://www.kubeflow.org/docs/components/pipelines/user-guides/core-functions/control-flow/
- Prefect: https://docs.prefect.io/v3/concepts/caching
- Snakemake: https://snakemake.readthedocs.io/en/stable/executing/cli.html , https://snakemake.readthedocs.io/en/stable/snakefiles/rules.html
- Hamilton: https://hamilton.apache.org/concepts/node/ , https://hamilton.apache.org/concepts/caching/
- scikit-learn: https://scikit-learn.org/stable/modules/compose.html , https://scikit-learn.org/stable/metadata_routing.html
- Haystack: https://docs.haystack.deepset.ai/docs/pipelines , https://github.com/deepset-ai/haystack/blob/main/haystack/core/pipeline/base.py , https://docs.haystack.deepset.ai/docs/serialization
- spaCy: https://spacy.io/usage/processing-pipelines , https://spacy.io/api/language , https://spacy.io/usage/saving-loading

DSPy and Hugging Face pipelines were not reviewed: they add little for typed, gated DAGs [I].

### 1.2 Copy / avoid

| System | Copy | Avoid |
|---|---|---|
| DVC | Human-readable spec plus machine-written lock with every hash | Untyped file edges |
| Kedro | Wire by dataset name; namespaces to reuse a sub-graph | Types that exist only inside the function |
| Dagster | `code_version` + data version | Its fallback: no `code_version` means "always different". Pickle default |
| ZenML | An explicit cache *policy* listing what enters the key | Key pieces tied to server/store IDs; MD5 |
| Metaflow | `resume` as a first-class verb | It reuses successful steps **even if their code changed** (documented). Do not |
| Flyte | Interface hash in the key | Cluster assumptions |
| KFP | Compile the spec to a canonical IR, hash and run that | Protobuf/Kubernetes weight |
| Prefect | Named cache policies | Run ID in the default key; dynamic graphs that cannot be checked ahead |
| Snakemake | Dry run that lists what will run and why | Edges inferred from path patterns |
| Hamilton | Data-version-based keys | Source-only code version: helper and library changes are missed (documented warning) |
| scikit-learn | fit/transform split; fail when metadata routing is unstated (`UnsetMetadataPassedError`); `set_output` as an explicit container choice | Duck typing that fails mid-run; pickled estimators |
| Haystack | Sockets, connect-time type check, YAML round trip, deserialization allowlist | Loops (default cap 100 runs per component); implicit type conversion; `unsafe=True` escape |
| spaCy | Declared `requires`/`assigns`, checked over the whole graph | Making them warnings. Ours must be errors |

## 2. Licence, footprint, server, telemetry, Windows, version

Versions and **direct** required dependency counts come from `https://pypi.org/pypi/<name>/json` [V]. Transitive trees were not measured [U]. Licences are from each repo's LICENSE file [V].

| Package (version) | Licence | Direct deps | Server? | Telemetry default | Windows |
|---|---|---|---|---|---|
| dvc 3.68.0 | Apache-2.0 | 42 | No | **On** (`core.analytics`, `DVC_NO_ANALYTICS`) | Yes, documented |
| kedro 1.9.0 | Apache-2.0 | 16, incl. `kedro-telemetry` | No | **On** (`DO_NOT_TRACK`, `KEDRO_DISABLE_TELEMETRY`) | [U] |
| dagster 1.13.35 | Apache-2.0 | 31 (grpc, SQLAlchemy) | UI/daemon optional [I] | **On** (disable in `dagster.yaml`) | Likely; depends on `pywin32` [I] |
| zenml 0.100.0 | Apache-2.0 | 20 (+ server extras) | No for `zenml[local]` | **On** (`analytics_opt_in = True`) | Installer docs name macOS/Linux/WSL; native [U] |
| metaflow 2.19.41 | Apache-2.0 | 2 (`requests`, `boto3`) | No in local mode | None found [U] | **Docs say macOS and Linux only** |
| flyte 2.17.2 / flytekit 1.16.32 | Apache-2.0 | 22 / 38 | Backend for production; local run exists | **On**: CLI error reporting to Sentry (`DO_NOT_TRACK`) | [U] |
| kfp 2.18.3 | Apache-2.0 | 21 | Kubernetes backend (Argo) | None found [U] | [U] |
| prefect 3.9.9 | Apache-2.0 | 57 | SQLite-backed server/API | **On** (`DO_NOT_TRACK`) | Yes, documented |
| snakemake 9.27.2 | MIT | 31 | No | None found [U] | [U] |
| apache-hamilton 1.90.0 | Apache-2.0 | 4 (numpy, pandas) | No | **Removed** | [U] |
| scikit-learn 1.10.0 (py>=3.12) | BSD-3 | 5 | No | None found [U] | Yes |
| haystack-ai 3.6.0 | Apache-2.0 | 21, incl. `openai`, `posthog` | No | **On** (`HAYSTACK_TELEMETRY_ENABLED=False`) | OS independent |
| spacy 3.8.21 | MIT | 21 | No | None found [U] | Yes |
| openlineage-python 1.56.0 | Apache-2.0 | 6 | Events go to a backend or a sink | [U] | OS independent |
| ml-metadata 1.22.0 | Apache-2.0 | 5 (grpcio, protobuf) | No (library) | [U] | **Deprecated** |
| rocrate 0.17.0 | Apache-2.0 | 5 | No | [U] | OS independent |

Telemetry and platform sources [V]: https://doc.dvc.org/user-guide/analytics · https://docs.kedro.org/en/stable/about/telemetry/ · https://docs.dagster.io/about/telemetry and `dagster_shared/telemetry/__init__.py` in https://github.com/dagster-io/dagster · https://github.com/zenml-io/zenml/blob/main/src/zenml/config/global_config.py · https://docs.zenml.io/getting-started/installation · https://github.com/flyteorg/flyte-sdk/blob/main/src/flyte/_sentry.py · https://docs.prefect.io/v3/concepts/telemetry · https://docs.prefect.io/v3/get-started/install · https://docs.haystack.deepset.ai/docs/telemetry · https://github.com/apache/hamilton/blob/main/hamilton/telemetry.py · https://github.com/Netflix/metaflow-docs/blob/master/docs/getting-started/install.md · https://docs.metaflow.org/getting-started/infrastructure · https://github.com/google/ml-metadata/blob/master/README.md

None of the listed packages is itself AGPL. Transitive licences were **not** audited [U].

## 3. Build or adopt

**For adopting** (Kedro or Hamilton are the realistic candidates; both are libraries):
- Graph, catalog, partial runs and caching (Hamilton) already work and are tested.
- Contributors may know them. Visualisers exist (Kedro-Viz).
- Home-grown caching and resume are easy to get subtly wrong.

**Against adopting:**
- The hard requirements (labels that propagate, sealed holdout, destination gate, budget reservation, plan hash, all-errors validation for an agent) are in none of them. We would write them as hooks around someone else's execution, where a hook can be skipped [I].
- Neither checks artifact types before run in the form we need [I].
- Telemetry on by default (Kedro, DVC, Dagster, ZenML, Haystack, Prefect) conflicts with local-first.
- Dependency weight hits the small core. A second run store and lineage model competes with `runs/` and SQLite.

**Recommendation: build.** The generic part is small [I]: spec loader, step registry, validator, topological executor, cache lookup. Keep it that small: **static DAG, no loops, no runtime graph generation, no scheduler, no remote workers** in v1.

| Need | Use | Note |
|---|---|---|
| Ordering, cycles | `graphlib.TopologicalSorter` | `prepare()` raises `CycleError`; `get_ready()`/`done()` allow parallelism later. Kedro uses it too. https://docs.python.org/3/library/graphlib.html [V] |
| Discovery | Entry points, group `subledger.steps` | Group names should start with a PyPI name we own. https://packaging.python.org/en/latest/specifications/entry-points/ , https://docs.python.org/3/library/importlib.metadata.html [V]. `.load()` imports code, so allowlist before loading [I] |
| Spec file | YAML parsed to Pydantic; canonical JSON for hashing | Haystack/DVC shape: `nodes: {id: {step, version, params, inputs: {socket: "node.socket"}}}` |
| Lock | Machine-written run manifest | DVC `dvc.lock` idea |
| Lineage store | Own SQLite tables: artifact, execution, edge | Same three ideas as MLMD (Artifact, Execution, Event) [I] |
| Lineage export | Later, optional | See below |

Lineage formats:
- **OpenLineage**: Job, Run, Dataset plus facets; run events (START, COMPLETE). Built for emitting to a backend. https://openlineage.io/docs/spec/object-model [V]. Borrow the field names.
- **RO-Crate Process Run Crate**: JSON-LD/schema.org; `CreateAction` with `instrument`, `object`, `result`. https://www.researchobject.org/workflow-run-crate/profiles/process_run_crate/ [V]. Best fit for a portable, file-based "how was this model made" export [I].
- **ML Metadata**: do not adopt (Windows deprecated, grpc/protobuf).

## 4. Contract design

### 4.1 Types: nominal first, structural second

- Structural-only typing accepts a wrong but same-shaped table (dev predictions vs train predictions, candidate pairs vs labelled pairs) [I].
- So: **nominal name + integer major version** (`candidate_pairs@1`), registered in core, each with a declared Arrow/Pydantic schema. Core validates the schema when a step writes output; a wrong output fails the node.
- Connection rule: same name, same major. No implicit conversion; converters are explicit nodes.
- A plugin may add types under its own namespace. It may not redefine core types.

### 4.2 Labels beyond type (computed by core, never by the step)

| Label | Values | Combine rule |
|---|---|---|
| `privacy` | `local_only` < `cloud_allowed` < `public` (left is strictest) | Strictest wins. For `cloud_allowed`, **intersect** the `allow` lists (a plain "max" would widen them) |
| `splits` | set of {train, dev, holdout} that influenced the data | Union |
| `contains_labels` | bool | OR. Cleared only by a core step that drops the columns |
| `fitted_on` | row-set / group-set digests of training data (for models and their predictions) | Union, carried transitively |
| `provenance` | imported, human-corrected, teacher, synthetic, rule; plus `oof` / `in_sample` for predictions | Set union; `in_sample` sticks |
| `integrity` | untrusted text present | OR. Drives the existing delimiting rule for MCP output |

This is coarse information-flow control at artifact level. It over-taints, which is the safe direction, and can be checked on the graph before running [I]. Related work: FIDES tracks confidentiality and integrity labels and enforces policy deterministically (https://arxiv.org/abs/2505.23643 , abstract [V]); CaMeL attaches capabilities to values and checks policy at tool calls (https://arxiv.org/abs/2503.18813 , abstract [V]). Both target prompt injection, not ML leakage; applying the idea here is my inference.

### 4.3 Leakage rules the validator should enforce

Evidence: Kapoor & Narayanan found leakage in 17 fields affecting 329 papers and give an 8-type taxonomy (https://arxiv.org/abs/2207.07048 [V]). Yang et al. show it can be found statically and is pervasive in notebooks (https://arxiv.org/abs/2209.03345 , abstract [V]). scikit-learn: never call `fit` on test data; use pipelines so fit and transform hit the right subsets (https://scikit-learn.org/stable/common_pitfalls.html [V]).

1. **Holdout by absence.** No source node yields holdout rows or labels, and no type can hold them in the agent graph. Scoring is a core operation: take a frozen, hashed pipeline, run it in the protected process, return aggregates only. This is stronger than a taint check, which is the second layer.
2. **Score mode runs apply only.** No `fit` on holdout inputs. Separate cache namespace that the agent cannot read; per-row outputs stay protected. No network; only allowlisted steps, since step code sees holdout inputs there.
3. **Fit/transform separation.** A step manifest declares `fit(train inputs) -> State` and `apply(State, inputs) -> outputs`. `fit` sockets reject anything whose `splits` includes holdout; dev only on sockets marked for tuning. Thresholds and calibrators fitted on dev are `fitted_on` dev.
4. **Out-of-fold for trained-on-trained.** If B fits on the output of trained A, the rows A predicts must not be in A's `fitted_on`. The core offers a `crossfit` wrapper (K folds, group-aware) that emits `oof` predictions; for inference A is refit on all train. scikit-learn's stacking does this with `cross_val_predict`, and warns that `cv="prefit"` risks overfitting (https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.StackingClassifier.html [V]).
   - In our chain this applies to reranker → assignment thresholds, and to the leftover classifier: which rows are "left over" depends on upstream models, so select its training leftovers from OOF predictions.
5. **Group splits before pair generation.** Pairs sharing a vendor, invoice or statement must not cross splits (Kapoor's non-independence class) [I].
6. **Rule steps** have empty `fitted_on`, unless their parameters were tuned on data; then the tuning step records it.
7. **Batch-dependent apply** (assignment, in-batch blocking statistics) is declared. Legitimate at inference, but the whole batch enters the cache key and metrics depend on batch composition.
8. **Repeated scoring is leakage by search.** Composition makes many candidates cheap. Count each scored pipeline hash against the eval quota.

### 4.4 Capability refusal and gates

- Manifest declares needs: `network`, `destinations`, `gpu`, `writes`, `costly`. The core calls `enforce_privacy` with the **propagated** label for every node at plan time and again at run time. Unknown means refuse (matches SPEC-002 1.7).
- Cost: plan sums per-node caps; run reserves through the existing ledger. A pipeline gets one cap; nodes cannot raise it.
- Promotion: **no pipeline step type can promote**. Keep it out of the registry and out of MCP, as SPEC-013 1.9 does now.

### 4.5 Determinism and cache correctness

- Declare `determinism: exact | seeded | none`. `none` is never reused across runs, except when resuming the same run. `seeded` GPU work is "repeatable", not bit-exact [I].
- Cache key (SHA-256): step id, manifest version, **distribution version + installed-file digest**, canonical params, input content hashes, input labels, seed, base-model digests, environment (lock hash, backend; hardware class for `seeded`).
- Output labels are recomputed from the **current** inputs on every cache hit, joined with stored labels. Otherwise identical bytes imported as `local_only` could reuse a `public` entry.
- A cache hit must not skip a gate.
- Editable installs: hash the source files, or disable caching.
- Never pickle. Parquet, JSON, safetensors only. Loading pickle/joblib can execute code (https://scikit-learn.org/stable/model_persistence.html [V]).

### 4.6 Plugin trust

A step plugin is arbitrary code with the user's rights.
- Ship a **static manifest file** in each package, readable without import [I].
- Project allowlist of distribution + version + digest, written by a person and held in the protected store; an agent cannot extend it.
- Run plugin steps in a subprocess with staged inputs only, and no project or protected paths (same rule as backends today).
- Be honest: a subprocess under the same OS user is **not** a sandbox. It cannot stop file reads or network use. That matches the T0/T1 limits in ADR-017; only T2 isolation closes it.
- Also record the plugin's digest in lineage.

## 5. Agent-facing tools

### 5.1 MCP facts (current protocol 2026-07-28)

- https://modelcontextprotocol.io/specification/versioning [V].
- Tools have `inputSchema`, optional `outputSchema`, `structuredContent` (also send JSON as text for compatibility), `annotations` (clients must treat as untrusted), `resource_link`, deterministic list order. Input errors that a model can fix belong in **tool execution errors** (`isError: true`), not protocol errors. https://modelcontextprotocol.io/specification/latest/server/tools [V]
- The protocol is now stateless: no handshake or session; cross-call state uses server-made handles passed as arguments. **Tasks moved to an extension** (`io.modelcontextprotocol/tasks`), polled with `tasks/get`; Roots, Sampling and Logging are deprecated. https://modelcontextprotocol.io/specification/latest/changelog [V]
- Tasks need client support, so keep `job_status`/`job_wait` as the baseline. https://modelcontextprotocol.io/extensions/tasks/overview [V]
- Resources support templates and subscriptions; lists use opaque cursors. https://modelcontextprotocol.io/specification/latest/server/resources , https://modelcontextprotocol.io/specification/latest/server/utilities/pagination [V]
- Python SDK v2 supports 2026-07-28 (https://github.com/modelcontextprotocol/python-sdk [V]); its Tasks-extension support was not checked [U].

### 5.2 Guidance and evidence

- Anthropic: prefer a few workflow-level tools over API wrappers; consolidate; namespace; paginate/truncate with steering text (Claude Code caps tool output at 25,000 tokens); make errors specific and actionable. https://www.anthropic.com/engineering/writing-tools-for-agents [V]
- Loading all definitions up front costs context; on-demand discovery and code execution reduce it. https://www.anthropic.com/engineering/code-execution-with-mcp , https://www.anthropic.com/engineering/advanced-tool-use [V]
- Error text: agents tend to **do what the error says**. Naming a callable tool in the fix step beat naming a shell command (https://arxiv.org/abs/2609.35381 , preprint abstract [V]).
- Structured repair suggestions beat prose by about 37-40 points on two Anthropic models, not significantly on another; small pilot, N=30 per cell (https://arxiv.org/abs/2606.05037 , abstract [V]).
- A small single-model pilot found schemas and diagnostics cut interface misuse but not semantic mistakes; success stayed zero in all conditions (https://arxiv.org/abs/2603.13404 , abstract [V]).
- I found **no** study of "all errors at once" versus one at a time [U]. It is a design judgement: fewer round trips.

### 5.3 Flow

| Stage | Design |
|---|---|
| Discover | `list` (one line per step: id, consumes, produces, determinism, cost class; filter by consumes/produces) → `describe` one (params schema, labels, example node) |
| Compose | **Declarative spec file**, not graph-edit calls. Diffable, hashable, one round trip, no server state (fits stateless MCP and the CLI). Incremental edits leave half-valid server state [I] |
| Validate | Collect every error; suppress knock-on errors; cap and say how many were cut |
| Plan | Per node: cache hit or run and why, labels, destinations, est. cost, fit/apply mode. Returns `plan_hash` |
| Run | `run(plan_hash)`. Core recomputes; any change to spec, data, plugin digest, allowlist or labels → `E_PLAN_STALE`. **A plan hash is integrity, not approval** |
| Status | Existing job tools; per-node state |
| Resume | Plan with `resume_of=<run>`: reuse succeeded nodes only if their key is unchanged (nondeterministic ones reuse that run's artifacts) |
| Explain | Run or artifact → inputs, steps, versions, labels, metrics refs; paginated or a resource |

Error item (extends SPEC-002 `ErrorItem`, which has only `code`, `message`, `hint` with `extra="forbid"`, so this needs a spec change or ADR):

```json
{"code": "E_PIPELINE_TYPE", "path": "/nodes/rerank/inputs/pairs",
 "message": "Input type does not match.", "expected": "candidate_pairs@1", "actual": "records@1",
 "compatible": ["block.exact@1", "block.ngram@1"],
 "hint": "Connect the output of a blocker node, then call pipeline_validate again.",
 "suggested_patch": [{"op": "replace", "path": "/nodes/rerank/inputs/pairs", "value": "block.pairs"}]}
```

`path` is a JSON Pointer (RFC 6901); `suggested_patch` is JSON Patch (RFC 6902); offer it only when there is exactly one sound fix. Never suggest a patch that lowers a label or changes privacy, budget or allowlist. Never echo row values. SPEC-013 does not use SDK validation text, so our validator produces all of this.

### 5.4 Minimal tool list

| Tool (profile `research`) | CLI | Read-only |
|---|---|---|
| `step_list` | `step list` | yes |
| `step_describe` | `step show` | yes |
| `pipeline_validate` | `pipeline validate` | yes |
| `pipeline_plan` | `pipeline plan` | yes |
| `pipeline_run` (needs `plan_hash`) | `pipeline run` | no |
| `lineage_explain` | `lineage show` | yes |
| reuse `job_status`, `job_wait`, `job_events`, `job_cancel` | existing | mostly |

Six new tools, not one per step. If context gets tight, fold `step_list`/`step_describe` into one. In the `use` profile, extend `predict` to run a promoted inference pipeline; add no new use tool. Scoring stays `eval_run`, taking a pipeline run.

## 6. Recommendations for the plan

1. Build the core; no orchestrator dependency. Write an ADR recording section 3.
2. v1 is a static DAG: no loops, no runtime graph growth. Conditional flow only as fixed routing ("matched" / "leftover" outputs).
3. Nominal versioned types with schema checks on write; explicit converter steps.
4. Core-computed labels with the join rules in 4.2; test the `allow`-list intersection and the cache-hit relabel case.
5. No holdout source node; scorer runs frozen pipelines in apply-only mode with its own cache and no network.
6. Ship `crossfit` with the first trained-on-trained chain; refuse in-sample predictions into `fit`.
7. Step manifest (static): sockets, fit/apply, determinism, needs, params schema, batch dependence.
8. Cache key as in 4.5; `none` determinism not reused; no pickle.
9. v1 plugins: **built-in steps only**, or allowlisted and digest-pinned. Third-party steps come after the trust rules exist.
10. Spec file → validate → plan → run(plan_hash); all errors at once with pointer, expected/actual, compatible steps.
11. Lineage in SQLite now; RO-Crate export later. Borrow OpenLineage names.
12. Make the first slice one real chain (blocker → reranker → assignment → checks → leftover classifier) with negative tests: each rule in 4.3 has a pipeline that must be refused. Note `plans/roadmap.md` puts chaining in M3 and SPEC-008 section 5 excludes it until then.

## 7. Unverified or contested

- **Contested:** label propagation at artifact level over-taints (one dev-tuned threshold marks everything downstream). Accept for v1; declassification only by core steps.
- **Contested:** OOF cross-fitting multiplies training cost by about K. An alternative is a separate disjoint "stack" split, cheaper but spends data.
- **Contested:** declarative file versus graph-edit calls rests on judgement, not on a study.
- **Limit:** labels and types cannot stop a malicious plugin or a same-user shell agent below isolation tier T2. They stop honest mistakes and agent shortcuts made through Subledger's own surfaces.
- **Limit:** an agent can still learn from repeated aggregate holdout scores; only the quota bounds this.
- Not verified: transitive dependencies and licences; Windows support for Kedro, KFP, Flyte, Snakemake, Hamilton; "none found" telemetry entries (absence not proven); Dagster/Prefect/KFP server-free local use in detail.
- Not verified: MCP Python SDK support for the Tasks extension; host support for Tasks, `outputSchema` and resources.
- Not read in full: Kapoor & Narayanan and Yang et al. beyond abstracts; all arXiv error-message papers (abstracts only, preprints).
- Versions are what PyPI showed on 2026-12-28. Repo source links point to default branches, not pinned commits.
