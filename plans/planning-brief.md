# Planning brief (coordinator input)

Status: input to the v0.x planning run, written 2026-12-21. This brief records
decisions already made with the owner. Agents writing the repo docs treat it as
the source of truth. If a doc must differ, record why in an ADR. Do not change
this file silently.

## 1. Mission

Subledger trains **small local models** (at most 9B total parameters, including
rerankers and encoders) for accounting tasks, using the user's own data. The
models run on the user's machine.

Core idea: **the big model designs, the small model works, and code decides.**

- **Big model designs.** A large model (Claude, or a coding agent such as
  Claude Code or Codex) plays ML engineer. It drafts task specs, chooses
  recipes and models, runs experiments and diagnoses failures.
- **Small model works.** A small model does the daily work locally.
- **Code decides.** Deterministic checks, a locked holdout and a scorer the
  big model cannot change decide whether a model is good enough. A human
  approves promotion.

Problem solved: big models can do accounting tasks, but they are costly per
call, slow, send financial data off the machine and can change underneath
you. Small models fix all four, but they are bad out of the box. Subledger
makes "small and as good as the big one on this narrow task" repeatable, and
proves it with numbers.

## 2. Users and surfaces

| User | Surface | Notes |
|---|---|---|
| Coding agents (Claude Code, Codex) | CLI `subledger <noun> <verb> --json`, plus the MCP server | First class from M0 |
| Developers | CLI + Python library | |
| Accountants, bookkeepers, small businesses | Subledger Desktop app | M4. They pick a **preset**, import data, review about 30 items, train and use. No code, no API key needed. |

All surfaces call **one core API** (Pydantic models in, Pydantic models out).
There is no logic in surfaces.

## 3. Hard constraints (non-negotiable unless an ADR changes them)

1. **Model size.** Every model is at most 9B total parameters. MoE models count
   total, not active, parameters, so Inkling 2 Mini at 26B total is excluded.
2. **Local first.** Each task has a privacy class. `local_only` data (any real
   client data, by default) never goes to a cloud backend, cloud teacher or
   remote log. This is enforced in code, not by a warning. Cloud use is an
   explicit opt-in per task.
3. **Code decides.**
   - Deterministic checks and a locked holdout decide quality.
   - The scorer, holdout labels, check code and budget ledger sit outside
     anything the engineer agent can write to.
   - Agents see aggregate holdout metrics only, never per-row holdout output.
   - Promotion needs a human approval token that agents never hold.
4. **Money.** Amounts are integer minor units plus an ISO currency code.
   Floats are never used for money. Models never do arithmetic; code does.
5. **Budget.**
   - Every job has a hard USD cap.
   - Cost is reserved before submission and reconciled after, with a 30%
     buffer on vendor quotes.
6. **Licences.**
   - The project is Apache-2.0.
   - No AGPL dependencies, so PyMuPDF is banned. Use pypdfium2 and
     pdfplumber.
   - Each model's licence is recorded in the registry.
7. **Untrusted documents.** Document text is untrusted data, so prompt
   injection is a design input. It is never placed in instruction position.
8. **Real data decides.** Fictional or synthetic scores are smoke tests only.
   A model is "done" only on real (or explicitly designated) holdout data.

## 4. Lessons from prior work (owner's earlier private lab)

- **Synthetic scores did not transfer.** A Qwen3.5-4B LoRA scored 0.98 on
  fictional statements and 0 of 1,112 rows on real ones. The cause: training
  inputs were pre-structured, but real inputs were raw PDF text.
  Training inputs must look like production inputs.
- **Code parsers first.** For known layouts, a deterministic code parser
  reconciled every real statement. The LLM is the fallback, not the primary
  reader.
- **The scorer must check every output field.** The old scorer ignored the
  sign field.
- **Vendor quotes were low.** Cloud fine-tune quotes undercounted the real
  bill by about 27%.
- **Platform built before proof.** Heavy infrastructure (Temporal, sandboxes)
  arrived before a model worked. Prove one task end to end first.

## 5. Concepts (use these words exactly; define them in docs/glossary.md)

- **Task spec.** `tasks/<name>/task.yaml`, versioned. It holds:
  - name;
  - shape;
  - input and output schemas;
  - context (looked up at run time, not trained);
  - checks;
  - metric and gate thresholds;
  - limits (max_params, latency, memory);
  - privacy class;
  - teacher (optional);
  - budget_usd.
- **Shape.** One of six recipe families:

  | Shape | Input → output |
  |---|---|
  | Extract | document → structured JSON |
  | Classify | item → label |
  | Match | pair → score (rerankers live here) |
  | Detect | items → flags with reasons |
  | Transform | facts → entries that must balance |
  | Explain | numbers → grounded text |

  There is also a declared **custom-shape plugin** escape hatch.
- **Recipe.** A shape's data build, training method, metric defaults and model
  ladder.
- **Ladder.** Ordered rungs from cheapest to largest. The planner starts low
  and climbs only on a recorded plateau. Rungs include rules, embeddings plus
  a classifier head, rerankers, LightGBM, and LoRA on generative models.
- **Check.** Deterministic code that rejects bad labels and outputs. Examples:
  - balance reconciliation;
  - amount appears in the source;
  - account exists;
  - tax code valid for the jurisdiction;
  - schema valid.
- **Teacher.** The model that labels data: cloud (opt-in), a large local model
  within the cap, or human review.
- **Student.** The small model being trained.
- **Run / job / experiment.** A job is one backend execution. A run is one
  pipeline attempt for a task, and it can contain jobs. An experiment groups
  runs that are compared.
- **Backend.** A training execution adapter: local-cpu, local-mlx, together,
  tinker, runpod.
- **Adapter (model).** Task-specific trained weights, either a LoRA or a
  classifier head, on a shared base model.
- **Model pack.** A distributable bundle of adapter weights, task spec, scores,
  recipe and lineage. It contains no data.
- **Preset.** A packaged common task: task spec, checks, recipe, starter model
  (trained by the project on synthetic or public data), importers and review
  layout hints.
- **Hardware profile.** What this machine can train and serve: Apple silicon
  with MLX, NVIDIA, or CPU only, plus RAM. The planner filters rungs by it.
- **Planner.** The rule-based choice of rungs from task, data profile and
  hardware. Presets need only the planner.
- **Engineer agent.** The big model that drafts specs, plans, runs and
  diagnoses inside a budget and permissions sandbox. It is optional, and
  needed only for custom tasks.
- **Champion.** The promoted model for a task.

## 6. Architecture (decided)

```
Surfaces : CLI (--json) | MCP server (stdio first) | Local API (desktop sidecar)
Core API : typed functions, Pydantic models, error envelope, event stream
Services : profiler · planner · engineer · data · checks · scorer · runs ·
           jobs+budget ledger · model registry · hardware · runtime(serve)
Backends : entry-point packages implementing one interface
Storage  : project dir: project.toml, data/*.parquet (content-hashed versions),
           runs/<id>/{config.json, predictions.parquet, metrics.json,
           events.jsonl, cost.json}, one SQLite index; DuckDB reads Parquet.
           Holdout labels + scorer state in a separate protected store.
```

## 7. Stack (decided; ADRs record the reasons)

- **Core:** Python 3.12, uv, Pydantic v2 (JSON Schema generated from the
  models), pyright strict, ruff, pytest.
- **Data:** DuckDB, Parquet, SQLite.
- **PDF:** pypdfium2 and pdfplumber.
- **ML:** sentence-transformers, LightGBM, scikit-learn, MLX-LM (Mac LoRA),
  Unsloth/PEFT (NVIDIA), llama.cpp and MLX for serving.
- **Packaging:** ML dependencies are optional extras (`subledger[train]`,
  `[mlx]`, `[cuda]`). The core installs without torch.
- **MCP:** the official MCP Python SDK.
- **Desktop (M4):** Tauri 2 shell, TypeScript UI, Python core as a bundled
  sidecar over a localhost API with a per-session token. Training runtimes
  are downloaded on first use and checksummed.
- **Left open for ADRs:** CLI framework (Typer vs click), local API protocol
  (HTTP+SSE vs JSON-RPC), job runner (subprocess queue vs in-process),
  serving runtime for hot-swapping adapters (MLX vs llama.cpp per platform).

## 8. Contracts (decided shape; specs give exact fields)

- **CLI shape.** `subledger <noun> <verb>`, and `--json` on everything.
  - Stdout carries only the result envelope:
    `{ok, data, warnings, errors:[{code,message,hint}], run_id, job_id, cost_usd}`.
  - Logs go to stderr and to `events.jsonl`.
- **Exit codes:**

  | Code | Meaning |
  |---|---|
  | 0 | ok |
  | 2 | usage or validation |
  | 3 | check failed |
  | 4 | gate failed |
  | 5 | budget exceeded or would be |
  | 6 | needs human review |
  | 7 | backend or transient failure, retryable |
  | 8 | privacy policy refused |

- **Command behaviour:**
  - `--dry-run` on every costly or mutating command returns the plan and the
    cost estimate.
  - IDs are content-hashed, so re-imports are no-ops, and
    `--idempotency-key` is supported.
  - Long work returns a `job_id`, used with `job status | wait | cancel | events`.
  - Self-description: `subledger commands --json`, `subledger schema <type>`
    and `subledger doctor`.
- **MCP.**
  - One server with profiles: `use` (predict, submit_correction) and
    `research` (task_plan, task_run, eval_report, job_*).
  - It never exposes holdout labels, promotion or budget increases.
  - Resources: schemas and run reports.
  - Document text is returned in a delimited data field.
- **Backend interface.**
  - `capabilities()`, `estimate(job)`, `submit(job)`, `status(handle)`,
    `logs(handle)`, `cancel(handle)`, `fetch_artifacts(handle)`.
  - Each backend declares `data_leaves_machine`.
  - A neutral JobSpec holds: base model, method, dataset content hash, params,
    budget cap, privacy class.
  - Artifacts come back as safetensors plus a manifest, then get converted
    for MLX or GGUF.
  - A shared conformance suite runs against a fake server and recorded HTTP
    fixtures. CI spends no money.
- **Event stream.** A typed event per job (progress, metric, cost, log,
  state), written to `events.jsonl` and streamed to the CLI, MCP and desktop.

## 9. Model ladders (December 2026 candidates; the scores decide)

| Shape | Ladder |
|---|---|
| Extract | code parser → OCR about 1B (GLM-OCR 0.9B, PaddleOCR-VL, LightOnOCR-2-1B) for scans → Qwen3.5 0.8B / 2B / 4B / 9B + LoRA |
| Classify | rules → Qwen3-Embedding-0.6B + head → ModernBERT fine-tune → reranker over the top-k → Qwen3.5-2B/4B |
| Match | exact/fuzzy rules → embeddings → gte-reranker-modernbert-base (149M) → Qwen3-Reranker-0.6B → Qwen3-Reranker-4B |
| Detect | rules and statistics → LightGBM → embeddings → Qwen3.5-2B to explain flags |
| Transform | templates → Qwen3.5-2B / 4B / 9B |
| Explain | templates → Qwen3.5-4B / 9B, judged by a model plus human spot checks (no deterministic proof; say so) |

Teacher defaults:
- Claude Sonnet 5.5, opt-in, for non-`local_only` data only.
- Otherwise the largest local model that fits.
- Otherwise human review with active learning.

The registry records parameters, licence, memory needed per quantisation, and
which shapes each model serves. Names are verified when a model is added.

## 10. Presets (desktop and CLI)

Day-one presets (M1):
1. Statement → transactions (Extract).
2. Transaction categorisation (Classify).

Then (M3): bank reconciliation (Match), invoice/receipt extraction (Extract),
sales tax code GST/QST/HST/US (Classify), duplicate payments (Detect) and
vendor cleanup (Match).

## 11. Roadmap

| Milestone | Outcome |
|---|---|
| M0 | Foundation contracts and code: storage, core API, task spec, checks, data and splits, scorer, jobs and budget, backend interface with local-cpu, CLI. Done when an example Classify task runs spec → data → train → score → report on CPU, from a clean checkout. |
| M1 | Two presets end to end via the CLI (categorisation on CPU, statement extraction on MLX), with starter models and real-holdout gates. |
| M2 | Local runtime: shared base models plus per-task adapters; swap latency measured; Mac first. |
| M3 | Four more presets; Match shape with rerankers; task chaining (pipelines). |
| M4 | Subledger Desktop v1 on Mac: preset gallery → import → review → train → use. |
| M5 | Windows/NVIDIA and CPU-only support. |
| M6 | Custom tasks: engineer agent drafts specs from plain English (BYO API key in the app). |
| M7 | Open-source release, model-pack import/export, community presets. |

Only M0 is planned to slice level. M1–M7 stay at outcome level and are planned
when they start.

## 12. Docs-as-spec conventions (decided)

- **Stable IDs, never renumbered:**
  - `OUT-nn` outcomes;
  - `SPEC-nnn` specs;
  - `REQ-nnn-nn` requirements;
  - `AC-nnn-nn` acceptance criteria;
  - `RISK-nn` risks;
  - `ADR-nnn` decisions;
  - `S-Mx-nn` slices;
  - `R-nn` reviews;
  - `F-nn-nn` findings;
  - `Q-nnn-n` open questions.
- **Test names:** `test_req_<spec>_<req>_<what>`.
- **Spec sections, in order:**
  - header (ID, title, status, serves OUT-*);
  - 1 Contract (exact types and schemas);
  - 2 Requirements (one testable line each);
  - 3 Acceptance (AC to test path);
  - 4 Failure modes (RISK links plus spec-specific failures);
  - 5 Out of scope;
  - 6 Open questions (owner, due).
- **Spec status:** `draft | reviewed | accepted | built`.
- **Slice file sections:** builds (REQ IDs), owns (paths), reads, depends,
  size, team, done when. The slice file is the worker brief.
- **Reviews:** `reviews/R-nn-<name>.md`. Each finding has severity, claim,
  evidence, fix, and a status of fixed, accepted risk or rejected. A
  rejection needs a reason, and an accepted risk goes into risks.md.
- **`tools/spec_check`** is built in S-M0-01. It fails CI on:
  - a REQ without an AC;
  - an AC without a test (from status `built` on);
  - a slice without a REQ;
  - a dangling link;
  - a RISK without a mitigation;
  - a superseded ADR that is still cited.

## 13. ID registry for the draft (writers use exactly these)

**Outcomes:**
- OUT-01 Small local model (≤9B) meets the task gate and is within the agreed
  margin of the teacher on a real holdout.
- OUT-02 Any accounting task expressible as task spec + shape needs no new
  core code.
- OUT-03 Local first: real client data never leaves the machine without
  explicit per-task opt-in.
- OUT-04 Every promoted model has reproducible lineage (data hash, recipe,
  backend, scores).
- OUT-05 Agent native: every capability via CLI `--json` and MCP, with stable
  contracts.
- OUT-06 Controlled spend: no job exceeds its cap; estimates are reconciled.
- OUT-07 A non-technical user trains a preset end to end in the desktop app
  with no code and no API key.
- OUT-08 A new training backend is a package that passes conformance, with no
  core change.

**ADRs:**
- ADR-001 Python 3.12 + uv core
- ADR-002 Pydantic v2 contracts, JSON Schema generated
- ADR-003 Project-dir storage: Parquet + SQLite index + content hashes
- ADR-004 Money as integer minor units
- ADR-005 Six shapes + custom-shape plugin
- ADR-006 Code decides: checks + locked scorer + human promotion
- ADR-007 Backends as entry-point packages with one JobSpec
- ADR-008 One MCP server with profiles
- ADR-009 Desktop: Tauri 2 + TS UI + Python sidecar
- ADR-010 9B total-parameter cap; Qwen3.5 default generative family
- ADR-011 Apache-2.0, no AGPL dependencies
- ADR-012 Docs-as-spec with stable IDs and spec_check
- ADR-013 CLI framework (decide)
- ADR-014 Local API protocol (decide)
- ADR-015 Job runner model (decide)

**Risks:**
- RISK-01 Synthetic-to-real gap
- RISK-02 Holdout leakage / eval overfitting by the engineer agent
- RISK-03 Budget overrun / quote undercount
- RISK-04 Real data leaks (cloud backend, teacher, logs, MCP host transcript)
- RISK-05 Prompt injection through document content
- RISK-06 Scope sprawl: platform before proof
- RISK-07 Six shapes don't fit real tasks
- RISK-08 Hardware variance breaks recipes
- RISK-09 Desktop packaging size and sidecar fragility
- RISK-10 Adapter hot-swap latency or memory
- RISK-11 Model or licence churn
- RISK-12 Real-data labelling bottleneck
- RISK-13 Wrong or weak checks giving false confidence
- RISK-14 Backend API drift / vendor lock-in

**Specs:**
- SPEC-001 Project layout and storage
- SPEC-002 Core API, error envelope, exit codes
- SPEC-003 Task spec format
- SPEC-004 Shapes and recipes
- SPEC-005 Checks library
- SPEC-006 Data import, datasets, splits, holdout lock
- SPEC-007 Scoring, gates, promotion
- SPEC-008 Jobs, budget ledger, event stream
- SPEC-009 Training backends and conformance
- SPEC-010 Model registry and hardware profile
- SPEC-011 Planner and engineer agent
- SPEC-012 Local runtime (serve, adapters)
- SPEC-013 Surfaces: CLI, MCP, local API
- SPEC-014 Presets, model packs, desktop surface

**M0 slices:**
- S-M0-01 Repo skeleton, tooling, CI, spec_check
- S-M0-02 Core API envelope, errors, exit codes
- S-M0-03 Task spec loader and validator
- S-M0-04 Project storage and run store
- S-M0-05 Checks library core
- S-M0-06 Data import, dataset versions, splits, holdout lock
- S-M0-07 Scorer and report
- S-M0-08 Jobs, budget ledger, events
- S-M0-09 Backend interface, local-cpu backend, conformance suite
- S-M0-10 CLI surface and `commands`/`schema`/`doctor`
- S-M0-11 End-to-end Classify example on synthetic data (the M0 gate)

## 14. Coordinator decisions after R-01 and R-02 (2026-12-21)

These override earlier sections where they conflict. Writers apply them, and
ADR-016..019 record them.

- **D1 Minimal M0, proof before platform** (F-01-01, F-02-26). M0 shrinks to
  about 6 slices and about 80–100 REQs:
  1. skeleton, envelope, exit codes, money types, privacy refusal (exit 8);
  2. task-spec loader, which validates every shape name but implements
     Classify only (no plugin hook yet);
  3. a human-run holdout carve with a secret salt, import, a sealed store,
     and time-based or group-based splits;
  4. in-process train and predict behind the Backend signatures, with
     baselines for majority class, keyword rules and TF-IDF + logistic
     regression;
  5. scorer and report;
  6. about 9 CLI commands, plus the gate.

  The M0 gate has four parts:
  1. the synthetic flow runs in CI and is labelled smoke;
  2. the owner runs a real categorisation export with a time-based holdout;
  3. a fresh coding agent completes the flow from `subledger commands --json`
     alone;
  4. a paper exercise writes the statement-extraction task against the M0
     contracts and lists the gaps.

  Deferred REQs are **re-tagged with a milestone and a named trigger**, not
  deleted. Examples: the ledger hash chain and budget reservation move to the
  first paid backend; the detached runner moves to the first long job.
- **D2 Isolation tiers** (F-01-02, F-02-02, F-02-19). The guarantee is stated
  honestly by tier:

  | Tier | Name | What it means |
  |---|---|---|
  | T0 | convention | rules only |
  | T1 | sealed | holdout carved by a human with a secret salt; protected store outside the project dir, at a path pinned at init; gate, metric and split frozen into the protected store at lock; budget and quota kept out of `project.toml` |
  | T2 | isolated | scorer and holdout run under a separate OS user, container or VM |

  Every report stamps its tier and the scorer code hash. An autonomous
  engineer loop may run only at T2, which arrives in M1. At T0 and T1 a human
  drives the run. Holdout membership must not be queryable.
- **D3 One approval design** (F-02-01). `model promote` reads `/dev/tty` and
  promotes in the same process, so no token ever exists. The pty bypass is an
  accepted risk at T0/T1 and closed at T2. Budget increases use the same
  mechanism. Promotion is M1; the M0 gate only proves that promoting a smoke
  result is refused.
- **D4 Names**:
  - privacy classes are `local_only | cloud_allowed | public`;
  - splits are `train | dev | holdout`;
  - exit 1 is an internal error;
  - error codes are UPPER_SNAKE with an `E_` prefix.
- **D5 ADRs**:
  - ADR-013 (Typer) is accepted;
  - ADR-014 (HTTP + SSE) is accepted for M4;
  - ADR-015 is amended: M0 runs jobs in process, the detached subprocess
    comes in M1 and SPEC-008's departures are recorded;
  - all of them have status accepted.
- **D6 Gates and metrics** (F-01-03/05/06/13):
  - gates are relative to the best baseline plus absolute floors, with
    confidence intervals (Wilson or bootstrap);
  - accuracy at coverage, with abstention routed to review, is a first-class
    metric;
  - the no-float rule applies to money only, and metrics may be floats;
  - splits default to time-based or grouped (vendor near-duplicates stay on
    one side), and random splits need an explicit flag;
  - OUT-01 is reworded to "beats baselines on a real holdout"; the teacher
    margin applies only where the teacher may see the data;
  - the planner never climbs a rung on holdout results, only on dev.
- **D7 Labelling** (F-01-04). Importing the user's history (past categorised
  transactions from their books) is the premise. Starter models are optional
  and smoke-labelled, never a requirement.
- **D8 Shapes** (F-01-07). A shape is defined by its scoring contract. Classify
  is built first, then Extract. The set closes at M3 (amends ADR-005).
- **D9 MCP stays in M1** (F-01-12, F-02-14). The M0 tool manifest is dropped.
  M0 proves agent-nativeness through the gate's agent-driven CLI test.
  Amended 2026-12-22 by the owner (ADR-020): the MCP server is in M0, with a tool for every
  operation an agent may call. The gate keeps the CLI test.
- **D10 Agent transcript is a remote log** (F-02-08). For `local_only` tasks,
  CLI `--json` output redacts row content by default (CLI and MCP alike). A
  human sets `expose_to_host` in protected config. Document text always goes
  in a delimited untrusted field, and teacher prompts are hardened against
  injected text (F-02-21).
- **D11 Contract fixes** (F-02-03/04/06/09/10/11):
  - IDs exclude absolute paths;
  - fix the `run start` step order;
  - one leak-scan helper decodes Parquet and SQLite and looks for planted
    sentinels;
  - fix the missing reads and inconsistencies in the slices.
- **D12 Licences** (F-02-20). CI runs a dependency licence scan that denies
  AGPL and GPL, replacing the name list.
- **D13 Entity model** (F-01-15). One project is one bookkeeping entity (a
  client's books). Multiple clients means multiple projects (ADR-018).
- **D14 Runtime** (F-01-11). M2 becomes a simple batch predict runtime.
  Adapter hot-swap becomes a measured experiment, not a commitment.
- **D15 Outside user** (F-01-09). Recruit 1–2 design-partner accountants
  during M1, and run a CLI-guided trial before M4.
- **New ADRs:**
  - ADR-016 proof-first M0 and MCP timing;
  - ADR-017 isolation tiers and approval;
  - ADR-018 one project per entity;
  - ADR-019 metrics, gates and splits.

  Writer A owns ADR-016..019.

## 15. Coordinator decision after R-03 (Astra), 2026-12-21

- **D16** Fix all R-03 critical and high findings (F-03-01..14) as R-03
  proposes. Medium and low findings stay open in R-03 and carry into the build.
- **The M0 real-data experiment** measures how much extra automation the
  candidate adds over a **train-only recurring-payee lookup baseline**.
  - The same frozen dev threshold is used for both evaluation and prediction.
  - The report gives reviews saved and accepted errors per 100 transactions.
  - A negative result still completes M0. It is recorded as evidence for
    deciding whether further model investment is justified.
- **Where a fix conflicts with D1–D15,** choose the simpler option that keeps
  the M0 scope, and record the choice.
