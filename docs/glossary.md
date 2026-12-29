# Glossary

Use these terms exactly. Do not invent synonyms. A term is defined once, here. The
first block holds the concepts from the planning brief. The second block holds terms
the docs use that are not in the brief's concept list.

## Core concepts

**Adapter (model).** Task-specific trained weights on a shared base model. Either a
LoRA or a classifier head. Not to be confused with a *backend adapter*, which is
code that runs a training job.

**Backend.** A training execution adapter. Planned: `local-cpu`, `local-mlx`,
`together`, `tinker`, `runpod`. A backend is an installable package that implements
one interface (`capabilities`, `estimate`, `submit`, `status`, `logs`, `cancel`,
`fetch_artifacts`) and declares `data_leaves_machine`. See
[architecture/training-backends.md](architecture/training-backends.md).

**Block.** A reusable, versioned tool with typed inputs and outputs, for example
`train.pair_reranker@1`. An installed package can add blocks. See SPEC-015.

**Case.** A closed set of records in which links can occur, for example the records of
one book for one month. A split never cuts a case.

**Chain.** The part of a pipeline that is needed to answer a new input, frozen as one
artifact. It holds its models as members, each with a hash.

**Champion.** The promoted model for a task. Promotion needs a passing gate on real
evidence and a human confirmation (see Promotion).

**Check.** Deterministic code that rejects bad labels and bad outputs. Examples:
balance reconciliation, amount appears in the source, account exists, tax code valid
for the jurisdiction, schema valid.

**Engineer agent.** The big model that drafts specs, plans, runs and diagnoses inside
a budget and permissions sandbox. It is optional, and needed only for custom tasks.
It cannot read the holdout, change the scorer, promote or raise a budget.

**Experiment.** A group of runs that are compared.

**Hardware profile.** What this machine can train and serve: Apple silicon with MLX,
NVIDIA, or CPU only, plus RAM. The planner filters rungs by it.

**Job.** One backend execution. A run can contain jobs.

**Ladder.** Ordered rungs from cheapest to largest. The planner starts low and climbs
only when the current rung is saturated (its recent runs stopped gaining on the dev split);
it stops on a plateau (no dev-metric gain over several rungs). Rungs include rules, embeddings plus a classifier head,
rerankers, LightGBM and LoRA on generative models.

**Link.** A statement that two or more records of a case belong together. The output of
the Match shape.

**Model pack.** A distributable bundle of adapter weights, task spec, scores, recipe
and lineage. It contains no data.

**Pipeline.** A YAML file that wires blocks for one task. One execution of it is a run.

**Planner.** The rule-based choice of rungs from task, data profile and hardware.
Presets need only the planner.

**Preset.** A packaged common task: task spec, checks, recipe, importers and review
layout hints. The user's own history is the main label source. A starter model
(trained by the project on synthetic or public data) is optional, labelled `smoke` and
never a requirement.

**Recipe.** A shape's data build, training method, metric defaults and model ladder.

**Run.** One pipeline attempt for a task. It can contain jobs.

**Shape.** A recipe family, defined by its scoring contract: the unit of evaluation, the
alignment rule and the per-field comparator. The named shapes are Extract (document to
structured JSON), Classify (item to label), Match (pair or candidate set to score;
rerankers live here), Detect (items to flags with reasons), Transform (facts to entries
that must balance) and Explain (numbers to grounded text). Classify is built first (M0),
then Extract (M1). The others stay roadmap names until a preset needs them, and the set
closes at M3. A declared **custom-shape plugin** is the escape hatch (not in M0).

**Step.** One use of a block in a pipeline, with its settings.

**Student.** The small model being trained.

**Task spec.** `tasks/<name>/task.yaml`, versioned. It holds: name, shape, input and
output schemas, context (looked up at run time, not trained), checks, metric and gate
thresholds, limits (`max_params`, latency, memory), privacy class, teacher (optional)
and `budget_usd`.

**Teacher.** The model that labels data: cloud (opt-in), a large local model within
the cap, or human review.

## Other terms used in the docs

**AC (acceptance criterion).** `AC-nnn-nn`. A condition that shows a requirement is
met. Each maps to a test path in the SPEC's Acceptance section.

**Accuracy at coverage.** Accuracy on the rows the model chooses to answer, at a stated coverage (the share of rows answered). The abstained rows go to review. A first-class gate metric. The coverage point is chosen on the dev split.

**Active learning.** Choosing which rows a human should label next, so each label
helps most. Used to keep review to about 30 items to start.

**Approval (record).** The audit row kept when a human confirms a promotion, a plan or a
budget increase. **No approval token exists.** Confirmation is typed at the human channel
and acted on in the same process (see Human channel), so there is nothing for an agent to
hold, carry or pass in a flag.

**Base model.** The shared pretrained model an adapter sits on, such as a Qwen3.5
size. Recorded in the registry with its total parameters, licence and memory needs.

**Baseline.** A simple model that a candidate must beat: majority class, keyword rules, TF-IDF with logistic regression, and each lower rung. Gates are relative to the best baseline plus absolute floors.

**Budget ledger.** The record of reservations, actual costs and releases for every
job. It lives in the protected store. Agents cannot write to it.

**Cap (job cap).** The hard USD limit on one job. The core cancels a job that
reaches it.

**Code parser.** A deterministic parser for a known document layout. It comes first
in the Extract ladder. The LLM is the fallback.

**Conformance suite.** The shared test suite every backend must pass. It runs against
a fake server and recorded HTTP fixtures, so CI spends no money.

**Content hash.** A cryptographic hash of canonical content, used as an ID for dataset
versions, task specs and JobSpecs. Re-importing the same content is a no-op.

**Core API.** The typed functions (Pydantic in, Pydantic out) that every surface
calls. It holds the error envelope, the event stream and the gates.

**Data profile.** The profiler's description of a dataset: types, null rates,
distributions, formats and layout fingerprints.

**Dataset version.** An immutable Parquet file named by content hash.

**Dev split.** One of the three splits `train | dev | holdout`. Used for tuning and
diagnosis. The planner climbs rungs on dev results only. The engineer agent may read
it (within the privacy class). Holdout rows are never used for this.

**Drift.** A change in inputs or outcomes in use (new layouts, higher check-failure or
correction rate) that suggests retraining.

**Envelope (result envelope).** The standard result:
`{ok, data, warnings, errors:[{code,message,hint}], run_id, job_id, cost_usd}`. On the
CLI it is the only thing on stdout. `cost_usd` is a decimal string with exactly six
places built from integer micro-USD, for example `"0.012300"`. Error codes are
UPPER_SNAKE with an `E_` prefix. Exit code 1 is an internal error.

**Event stream.** Typed events per job (progress, metric, cost, log, state), written to
`events.jsonl` and streamed to the CLI, MCP and desktop.

**Evidence (`smoke` or `real`).** The report field that says whether a score came from synthetic data (`smoke`) or from a real or explicitly designated holdout (`real`). Only `real` can support promotion.

**Finding (`F-nn-nn`).** One item in a review, with severity, claim, evidence, fix and
status (fixed, accepted risk or rejected).

**Gate.** The thresholds in the task spec that a candidate must meet on the holdout.
A gate result is produced by the scorer.

**Holdout.** The locked split of real (or explicitly designated) data used only for
scoring. Labels and per-row output are in the protected store. Agents see aggregate
metrics only.

**Human channel.** The way a human confirms promotion and budget increases:
`model promote` opens `/dev/tty` itself (not stdin), shows the gate summary, tier and spec
hash, and acts in the same process. From M4 the desktop confirmation dialog is also a
human channel. At tiers T0 and T1 an agent with a shell could open a pseudo-terminal, which
is an accepted risk. T2 closes it.

**Idempotency key.** A caller-supplied key (`--idempotency-key`) that makes a retried
command safe.

**Isolation tier.** The strength of the holdout and scorer protection, stamped on every report. **T0 convention:** rules only. **T1 sealed:** a human carves the holdout with a secret salt, the protected store is outside the project directory and bound to the project root, and gate, metric and split are frozen at lock. **T2 isolated:** the scorer and holdout run under a separate OS user, container or VM. An autonomous engineer loop runs only at T2 (from M1).

**JobSpec.** The neutral description of one training execution: base model, method,
dataset content hash, params, budget cap, privacy class.

**Lineage.** The recorded chain behind a model: task spec version, data hashes,
recipe, backend, JobSpec hash, code version, scores and approval.

**LoRA.** Low-rank adaptation. A small set of trained weights added to a base model.

**MCP (Model Context Protocol).** The protocol an assistant uses to call tools.
Subledger has one MCP server with profiles.

**Minor unit.** The smallest unit of a currency (cents for USD). Money is stored as
an integer count of minor units plus an ISO 4217 code.

**Needs human review.** Exit code 6. An output or action that the code will not
accept or perform without a person.

**Privacy class.** A task's data-handling label: `local_only | cloud_allowed | public`.
`local_only` is the default for real client data. Cloud use is an explicit opt-in per
task. See
[architecture/security-privacy.md](architecture/security-privacy.md).

**Profile (MCP).** The tool set an MCP server is started with: `use` (`predict`;
`submit_correction` from M1) or `research` (every other tool, for example `task_run` and
`eval_run`; `task_plan`, `eval_report` and `job_*` from M1).
Not to be confused with a *data profile* or a *hardware profile*.

**Project.** One bookkeeping entity: one client's books. Its data, holdout, budget, tasks and champions belong to it alone. Several clients mean several projects.

**Promotion.** Making a candidate the champion. Needs a passing gate result on `real`
(or designated) evidence and a human confirmation through the human channel. A smoke
result is refused. Built in M1.

**Protected store.** The separate, locked store for holdout labels, scorer state,
the frozen gate, metric and split, check code under evaluation, the budget ledger, quota
and approval rows. Outside the project directory, bound to the project root by an owner-controlled binding kept outside project configuration.

**Reconciliation.** Comparing a job's actual cost with its reservation and recording
the difference and the estimate error.

**Registry (model registry).** Records each base model's total parameters, licence,
memory per quantisation, shapes served, and the adapters and champions built on
them.

**Replay.** Training a pipeline on past months and scoring it on the next one, several times, on train and dev rows only.
It guides a choice. It is not gate evidence, and it cannot be evaluated or promoted. See SPEC-016.

**Requirement (`REQ-nnn-nn`).** One testable line in a SPEC.

**Reservation.** Money held in the ledger before a job is submitted: the vendor
quote plus a 30% buffer.

**Review (`R-nn`).** A file under `reviews/` that records findings about a slice or a
doc set.

**Rung.** One step on a ladder.

**Scorer.** The code that computes metrics and gate results on the holdout. It runs
as a separate process and applies checks to every output field.

**Sidecar.** The Python core running as a bundled local process behind the desktop
app, serving a localhost API with a per-session token.

**Slice (`S-Mx-nn`).** A unit of work for one worker. The slice file is the worker
brief.

**Smoke test.** A run scored only on synthetic or fictional data. It shows the
machinery works. It is never evidence that a model is good.

**SPEC (`SPEC-nnn`).** A specification with a contract, requirements, acceptance
criteria, failure modes, out-of-scope items and open questions.

**`spec_check`.** The tool (`tools/spec_check`, built in S-M0-01) that fails CI on
broken docs-as-spec rules.

**Surface.** A way to call the core: the CLI, the MCP server, the local API (used by
the desktop app) and the Python library. A surface has no logic.

**Suspect (label review).** A row whose label may be wrong, because a model that never saw its payee confidently predicts another label.

**Time-based split.** A split in which the holdout is the latest period of the data. The default for transaction data. A grouped split keeps near-duplicates and vendor groups on one side. A random split needs an explicit flag.

**Train split.** The split used to train the student.

**Trigger.** The named event that moves a deferred requirement into a milestone, for example "the first paid backend". Deferred requirements keep their IDs and are re-tagged, not deleted.

**Untrusted document.** Any document text. It is data, never instructions
(prompt injection is a design input).

**Window (replay).** One test month of a replay, with the train and tune rows before it.
