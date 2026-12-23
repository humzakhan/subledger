# Architecture overview

Status: planning. This is the architecture view. Exact contracts are in the
SPECs (`docs/spec/`), and the reasons for each choice are in the ADRs
([docs/adr/](../adr/README.md)). If this file and a SPEC disagree on a contract
detail, the SPEC wins and this file is wrong.

Revised 2026-12-21 for decisions D1 to D15 (`plans/planning-brief.md` section 14). The
architecture below is the target. **M0 builds a minimal slice of it**
([ADR-016](../adr/ADR-016-proof-first-m0.md)): the envelope, money types, privacy
refusal, task-spec loader (Classify only), sealed holdout, in-process train and predict
behind the Backend signatures, the scorer and about 9 CLI commands. Everything else here
is built when its named trigger fires (see [../../plans/roadmap.md](../../plans/roadmap.md)).

Related: [data-flow.md](data-flow.md), [surfaces.md](surfaces.md),
[training-backends.md](training-backends.md),
[security-privacy.md](security-privacy.md).

## 1. Layers

Dependencies point down only. A layer never imports from a layer above it.

```
+--------------------------------------------------------------------------+
| SURFACES    CLI (--json)  |  MCP server (stdio first)  |  Local API       |
|             Typer/click      official MCP Python SDK      (desktop sidecar)|
|             no logic here: parse -> core call -> envelope                  |
+---------------------------------+----------------------------------------+
                                  | typed calls (Pydantic in, Pydantic out)
+---------------------------------v----------------------------------------+
| CORE API    typed functions - error envelope - exit codes - event stream  |
|             privacy gate, budget gate and approval gate live HERE         |
+---------------------------------+----------------------------------------+
                                  |
+---------------------------------v----------------------------------------+
| SERVICES    profiler  planner  engineer  data  checks  scorer  runs       |
|             jobs + budget ledger  model registry  hardware  runtime(serve)|
+----------+----------------------+---------------------------+-------------+
           |                      |                           |
+----------v---------+  +---------v----------+  +-------------v-------------+
| BACKENDS           |  | STORAGE            |  | MODELS ON DISK / SERVING  |
| entry-point pkgs   |  | project dir        |  | base models + adapters    |
| one interface      |  | Parquet + SQLite   |  | llama.cpp / MLX           |
| local-cpu          |  | content hashes     |  +---------------------------+
| local-mlx          |  +---------+----------+
| together tinker    |            |
| runpod             |  +---------v----------+
+--------------------+  | PROTECTED STORE    |   holdout labels, scorer state,
                        | (separate, locked) |   check code, budget ledger
                        +--------------------+
```

Rules that follow from the layering:

1. **No logic in a surface.** A surface turns arguments into a Pydantic request,
   calls one core function and renders the result. The same call from the CLI,
   MCP and local API gives the same answer.
2. **Gates sit in the core API.** The privacy gate, the budget gate and the
   approval gate are in the core API layer. A service cannot skip them, and a
   surface cannot bypass them.
3. **Backends are plug-ins.** A backend talks to a vendor or to local hardware.
   It cannot read the project directory. The core stages the data a job needs
   and passes a JobSpec.
4. **The protected store is not part of the project directory.** Only the scorer
   service and the budget ledger write to it. See
   [security-privacy.md](security-privacy.md).

## 2. Components and responsibilities

| Component | Responsibility | Does not do | Primary SPEC |
|---|---|---|---|
| Surfaces | Parse input, call the core, print the envelope, stream events | Hold business logic, decide privacy or budget | SPEC-013 |
| Core API | Typed functions, error envelope, exit codes, event stream, gates | Talk to vendors directly | SPEC-002 |
| Task spec loader | Parse and validate `tasks/<name>/task.yaml`, version it | Run anything | SPEC-003 |
| Shapes and recipes | Define each shape by its scoring contract, with its data build, training method, metric defaults and ladder. Classify first (M0), Extract next (M1), the set closes at M3 | Choose a rung for a given machine (that is the planner) | SPEC-004 |
| Profiler | Describe a dataset: types, nulls, distributions, formats, layout fingerprints | Expose raw rows beyond the privacy class allows | SPEC-006 |
| Planner | Rule-based choice of rungs from task, data profile and hardware; cost estimate | Call a large model (presets need only the planner) | SPEC-011 |
| Engineer agent | Draft specs, plan, run and diagnose inside a budget and permissions sandbox; optional | Read holdout labels, change the scorer, promote, raise a budget | SPEC-011 |
| Data service | Import, content-hashed dataset versions, splits (train, dev, holdout), holdout lock, labelling queue | Train | SPEC-006 |
| Checks library | Deterministic code that rejects bad labels and bad outputs (balance, amount in source, account exists, tax code valid, schema valid) | Score models | SPEC-005 |
| Scorer | Compute metrics and gates on the locked holdout, produce reports, apply every check to every output field | Take instructions from the engineer agent | SPEC-007 |
| Run store | `runs/<id>/` files and the SQLite index; lineage | Run jobs | SPEC-001 |
| Jobs and budget ledger | Job state machine, cost reservation and reconciliation, event stream | Execute training (that is a backend) | SPEC-008 |
| Backend adapters | Execute a JobSpec locally or at a vendor, return artifacts | Decide privacy, budget or quality | SPEC-009 |
| Model registry | Base models (params, licence, memory per quantisation, shapes served), adapters, champions, lineage | Download without a checksum | SPEC-010 |
| Hardware profile | Detect what this machine can train and serve | Make a plan | SPEC-010 |
| Runtime (serve) | Serve a base model with per-task adapters, swap adapters, apply checks to outputs | Train | SPEC-012 |
| Presets and packs | Package a task spec, checks, recipe, importers and layout hints, and optionally a `smoke`-labelled starter model; import and export model packs | Contain user data | SPEC-014 |
| Desktop | Preset gallery, import, review, train, use | Own logic; it calls the local API | SPEC-014 |

## 3. Trust zones

The design splits the system by who can write what. This is the picture to keep
in mind when reading any other doc.

```
 ZONE A: agent-writable                 ZONE B: protected (code decides)
 ----------------------                 --------------------------------
 tasks/<name>/task.yaml (drafts)        holdout labels
 plans, recipes (as proposals)          scorer code + scorer state
 data/ (train, dev splits)              check code for the evaluation
 runs/<id>/ config, events              budget ledger
 predictions on dev split               approval audit rows (never read by agents)
                                        per-row holdout predictions
        |                                        ^
        | agent asks: "score this model"         | only the scorer process
        v                                        | reads and writes here
   core API  ---------------------------------> scorer service
        ^                                        |
        | aggregate metrics only  <--------------+
```

An engineer agent works in zone A. It can ask the core to score a candidate. It
gets back aggregate metrics. It never gets zone B contents. A human promotes a
model by typing a confirmation at `/dev/tty` in `model promote`, in the same process, so
no approval token exists. How much of this separation holds depends on the isolation
tier (T0 convention, T1 sealed, T2 isolated, [ADR-017](../adr/ADR-017-isolation-tiers.md)).
At T0 and T1 a shell-capable agent as the same OS user can still read and edit zone B
files. T2 closes that. See [security-privacy.md](security-privacy.md) for the enforcement
design and what each tier cannot guarantee.

## 4. Storage

```
<project>/
  project.toml                    project settings, default privacy class
  tasks/<name>/task.yaml          task specs (versioned, content-hashed)
  data/<dataset>/<hash>.parquet   immutable dataset versions
  runs/<run-id>/
    config.json                   resolved plan and JobSpec hashes
    predictions.parquet           dev-split predictions only
    metrics.json                  aggregate metrics
    events.jsonl                  typed events (progress, metric, cost, log, state)
    cost.json                     estimate, reservation, actual
  .subledger/index.sqlite         one SQLite index (single writer, WAL)

<user data dir>/subledger/protected/<project-id>/
  holdout/                        labels and inputs, locked
  scorer/                         scorer state
  ledger/                         budget ledger
  approvals/                      approval audit rows (no tokens)
```

- Dataset versions are immutable Parquet files named by content hash. Re-importing
  the same data is a no-op.
- DuckDB reads the Parquet files in place for profiling and splitting.
- SQLite is an index and a state store, not the source of truth for data
  contents.
- The protected store path is outside the project directory so that copying or
  syncing the project does not copy the holdout, and so a tool restricted to the
  project directory cannot reach it. The exact location rule is in SPEC-001.

Why these choices: [ADR-003](../adr/ADR-003-project-dir-storage.md).

## 5. Processes

Subledger is not a daemon in M0. In M0 jobs run in process. The detached worker arrives
in M1 (ADR-015, amended). Processes are:

| Process | Started by | Lives |
|---|---|---|
| `subledger` CLI | user or agent | one command |
| Job worker (M1) | the core, via subprocess ([ADR-015](../adr/ADR-015-job-runner-model.md)) | one job; survives the CLI that started it |
| MCP server | MCP host, over stdio | with the host session |
| Sidecar (local API) | desktop app, from M4 | with the app |
| Scorer | the core. A separate process at T1 and above, under a separate OS user, container or VM at T2 | one scoring call |

The scorer runs in its own process so that the holdout labels are never loaded
into the process that serves an agent request. This is the isolation boundary
described in [security-privacy.md](security-privacy.md).

## 6. Technology

| Area | Choice | Decision |
|---|---|---|
| Language, env | Python 3.12, uv, pyright strict, ruff, pytest | [ADR-001](../adr/ADR-001-python-3-12-uv-core.md) |
| Contracts | Pydantic v2, generated JSON Schema | [ADR-002](../adr/ADR-002-pydantic-v2-contracts.md) |
| Data | DuckDB, Parquet, SQLite | [ADR-003](../adr/ADR-003-project-dir-storage.md) |
| Money | Integer minor units plus ISO currency | [ADR-004](../adr/ADR-004-money-as-integer-minor-units.md) |
| Shapes | Defined by scoring contract; a custom-shape plugin later | [ADR-005](../adr/ADR-005-six-shapes-custom-plugin.md) |
| Quality control | Checks, locked scorer, human promotion | [ADR-006](../adr/ADR-006-code-decides.md) |
| Backends | Entry-point packages, one JobSpec | [ADR-007](../adr/ADR-007-backends-entry-points-jobspec.md) |
| MCP | One server, profiles | [ADR-008](../adr/ADR-008-mcp-server-profiles.md) |
| Desktop | Tauri 2, TypeScript UI, Python sidecar | [ADR-009](../adr/ADR-009-desktop-tauri-sidecar.md) |
| Models | At most 9B total parameters, Qwen3.5 default generative family | [ADR-010](../adr/ADR-010-9b-parameter-cap-qwen35.md) |
| Licence | Apache-2.0, no AGPL | [ADR-011](../adr/ADR-011-apache-2-no-agpl.md) |
| Docs | Docs-as-spec, stable IDs, `spec_check` | [ADR-012](../adr/ADR-012-docs-as-spec-with-stable-ids.md) |
| Scope and timing | Proof-first minimal M0, with the MCP server | [ADR-016](../adr/ADR-016-proof-first-m0.md), [ADR-020](../adr/ADR-020-mcp-server-in-m0.md) |
| Isolation | Tiers T0, T1, T2 and one human-only approval | [ADR-017](../adr/ADR-017-isolation-tiers.md) |
| Entities | One project per bookkeeping entity | [ADR-018](../adr/ADR-018-one-project-per-entity.md) |
| Metrics | Baseline-relative gates with intervals, accuracy at coverage, time-based splits | [ADR-019](../adr/ADR-019-metrics-gates-splits.md) |
| CLI framework | Typer (accepted) | [ADR-013](../adr/ADR-013-cli-framework.md) |
| Local API | HTTP plus SSE (accepted, applies from M4) | [ADR-014](../adr/ADR-014-local-api-protocol.md) |
| Job runner | In process in M0, subprocess per job from M1 (accepted, amended) | [ADR-015](../adr/ADR-015-job-runner-model.md) |

ML libraries are optional extras (`subledger[train]`, `[mlx]`, `[cuda]`). The
core installs and runs its tests without torch.

PDF reading uses pypdfium2 and pdfplumber. PyMuPDF is banned because it is AGPL.

## 7. Model ladders

A ladder is an ordered list of rungs from cheapest to largest. The planner
starts at the lowest rung that the hardware profile allows and climbs only when that rung is
saturated (its dev-split score stopped improving under the recipe's rule). It stops on a plateau (no dev gain over several rungs) and never climbs on holdout results. The
names below are December 2026 candidates. Scores decide, and names are verified
when a model is added to the registry. Only Classify is built in M0 and Extract in M1.
The other ladders are candidates for shapes that are not yet built, not commitments.

| Shape | Input to output | Ladder (candidates) |
|---|---|---|
| Extract | document to structured JSON | code parser, then OCR of about 1B (GLM-OCR 0.9B, PaddleOCR-VL, LightOnOCR-2-1B) for scans, then Qwen3.5 0.8B / 2B / 4B / 9B with LoRA |
| Classify | item to label | rules, Qwen3-Embedding-0.6B with a head, ModernBERT fine-tune, reranker over the top-k, Qwen3.5 2B / 4B |
| Match | pair to score | exact and fuzzy rules, embeddings, gte-reranker-modernbert-base (149M), Qwen3-Reranker-0.6B, Qwen3-Reranker-4B |
| Detect | items to flags with reasons | rules and statistics, LightGBM, embeddings, Qwen3.5-2B to explain flags |
| Transform | facts to entries that must balance | templates, Qwen3.5 2B / 4B / 9B |
| Explain | numbers to grounded text | templates, Qwen3.5 4B / 9B, judged by a model plus human spot checks |

Notes:

- **Code parsers come first for known layouts.** In earlier work, a deterministic
  parser reconciled every real statement. The LLM is the fallback.
- **Explain has no deterministic proof of quality.** The checks can verify that
  every number in the text matches the input facts. They cannot verify that the
  text is good. The gate for Explain says so.
- **Training inputs must look like production inputs.** A recipe's data build
  produces the same kind of input the model will see in use, for example raw PDF
  text, not hand-structured rows. See [RISK-01](../risks.md).
- **Teachers.** Defaults: Claude Sonnet 5.5, opt-in, for non-`local_only` data
  only. Otherwise the largest local model that fits. Otherwise human review with
  active learning.

## 8. How a request moves through the layers

Example: an agent asks for a prediction from a champion categorisation model.

```
agent --MCP tool predict--> MCP server --> core.predict(request)
                                              |
                       privacy gate: task class vs surface host policy
                                              |
                       runtime(serve): base model + task adapter
                                              |
                       model output --> checks (schema, account exists, ...)
                                              |
                      pass: result + confidence    fail: needs_review (exit 6)
                                              |
agent <--result envelope (document text in a delimited data field)--
```

The same call from the CLI is `subledger model predict ... --json`. The names
here are illustrative. SPEC-013 holds the exact contract.
