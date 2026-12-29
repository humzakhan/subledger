# Risks

A risk is something that could stop an outcome ([01-outcomes.md](01-outcomes.md)) from
being met. Each risk has an ID that never changes, a likelihood, an impact, an
early-warning signal, a mitigation, an owning SPEC and a status.

Rules:

- `spec_check` fails a RISK without a mitigation.
- A review finding closed as **accepted risk** adds an entry here (or extends one) with
  the finding ID (`F-nn-nn`) and the reason it was accepted.
- Likelihood is `low`, `medium` or `high`. Impact is `low`, `medium`, `high` or
  `critical`. These are judgements made at planning time and are revisited at each
  milestone exit. They are not measurements.
- Status is `open` (planned mitigation, not yet built), `mitigating` (mitigation in
  progress), `accepted` (known residual risk, with a reason) or `closed` (no longer
  applies).
- "Owning SPEC" is the spec responsible for the mitigation. Other specs may also
  carry requirements for it.

## Summary

| ID | Risk | Likelihood | Impact | Owning SPEC | Status |
|---|---|---|---|---|---|
| RISK-01 | Synthetic-to-real gap | high | critical | SPEC-004 | open |
| RISK-02 | Holdout leakage and eval overfitting by the engineer agent | medium | critical | SPEC-007 | open (AR-1, AR-2 accepted) |
| RISK-03 | Budget overrun and quote undercount | medium | high | SPEC-008 | open |
| RISK-04 | Real data leaks | medium | critical | SPEC-009 | open |
| RISK-05 | Prompt injection through document content | high | high | SPEC-013 | open |
| RISK-06 | Scope sprawl: platform before proof | high | high | none (process) | open |
| RISK-07 | Six shapes do not fit real tasks | medium | high | SPEC-004 | open |
| RISK-08 | Hardware variance breaks recipes | high | medium | SPEC-010 | open |
| RISK-09 | Desktop packaging size and sidecar fragility | high | high | SPEC-014 | open |
| RISK-10 | Adapter hot-swap latency or memory | medium | medium | SPEC-012 | open |
| RISK-11 | Model or licence churn | high | medium | SPEC-010 | open |
| RISK-12 | Real-data labelling bottleneck | high | high | SPEC-006 | open |
| RISK-13 | Wrong or weak checks giving false confidence | medium | high | SPEC-005 | open |
| RISK-14 | Backend API drift and vendor lock-in | high | medium | SPEC-009 | open |
| RISK-15 | Metric gates do not predict production | high | high | SPEC-007 | open |
| RISK-16 | A changed step and its stored hash are reused together | low | medium | SPEC-015 | accepted |
| RISK-17 | Too many tries on the same visible rows | high | medium | SPEC-016 | open |
| RISK-18 | Repeated date checks reveal when an upstream holdout starts | low | low | SPEC-015 | accepted |
| RISK-19 | A changed plugin package goes unnoticed when one of its blocks is broken | low | low | SPEC-015 | accepted |

---

<a id="risk-01"></a>

## RISK-01 Synthetic-to-real gap

A model that scores well on synthetic or fictional data fails on real data.

- **Evidence so far:** a Qwen3.5-4B LoRA scored 0.98 on fictional statements and 0 of
  1,112 rows on real ones. Training inputs were pre-structured. Real inputs were raw
  PDF text.
- **Likelihood:** high. **Impact:** critical (the main claim of the project fails).
- **Early-warning signal:** a candidate's dev-split score is far above its score on
  the first real sample. The training input format differs from what the production
  parser produces. A gate is passed only on synthetic data.
- **Mitigation:**
  1. Recipes build training inputs through the same code path that produces
     production inputs (for example the same PDF-to-text step).
  2. A model is "done" only on a real or explicitly designated holdout. Synthetic
     scores are labelled `smoke` in every report.
  3. A "production input parity" test compares the distribution of training inputs
     and production inputs for each preset.
  4. Code parsers come first for known layouts. The LLM is the fallback.
  5. The M0 gate includes a real number: the owner's categorisation export with a
     time-based holdout. Starter models are optional, `smoke`-labelled and never a
     requirement (D7).
  6. M1's exit requires a real-data score.
  7. **The thesis may fail (D16).** The M0 real-data measure is incremental automation
     over a train-only recurring-payee lookup, in reviews saved and accepted errors per
     100 transactions. If the learned candidate adds nothing over the lookup, that is a
     valid result and M0 still completes. The recorded decision is one of: ship payee
     rules as the first preset rung, investigate missing context, test a higher rung in
     a bounded experiment, or revise the thesis. M1 does not start until it is
     recorded.
- **Owning SPEC:** SPEC-004. Also SPEC-006, SPEC-007.
- **Status:** open.

<a id="risk-02"></a>

## RISK-02 Holdout leakage and eval overfitting by the engineer agent

The engineer agent (or a human) learns the holdout, directly or by repeated scoring,
so scores no longer measure generalisation.

- **Likelihood:** medium. **Impact:** critical.
- **Early-warning signal:** holdout score rises while dev score is flat. Many scorer
  calls on one lineage. A holdout canary row appears in training data, a prompt or a
  prediction. A read of the protected store from a process other than the scorer. A
  gap between holdout and later real-world correction rates.
- **Mitigation:** by isolation tier (ADR-017, security-privacy.md section 4).
  1. No core function returns holdout rows, and surfaces are generated from core
     functions (ADR-006, ADR-008). Holdout membership is not queryable.
  2. **T1 sealed (M0):** a human carves the holdout with a secret salt and seals the
     source file. The protected store is outside the project directory, at a path
     bound to the project root outside project configuration (fails closed if missing or
     mismatched). Privacy class is bound at carve. The gate, metric and split are frozen into the store at
     lock. Budget, quota and minimum cell size live in the store, not in
     `project.toml`.
  3. **T2 isolated (M1):** the scorer and holdout run under a separate OS user,
     container or VM, and the engineer agent runs where the store is not mounted.
     An autonomous engineer loop is allowed only at T2. At T0 and T1 a human
     drives the run.
  4. Every report stamps its tier and the scorer code hash.
  5. Aggregate metrics only, with a minimum cell size and rounding, and a cap on
     holdout evaluations per candidate lineage. The planner never climbs on
     holdout results.
  6. Holdout canary rows. Near-duplicates are kept on one side of the split.
     Diagnosis uses the dev split.
  7. Promotion needs the single human-only `model promote` command (no token
     exists).
- **Accepted residual risks:**
  1. **AR-1 pty approval bypass at T0 and T1.** An agent with a shell can
     allocate a pseudo-terminal and type the promotion confirmation. Accepted
     for M0 and the owner's own use, because no run is promotable until M1 and a
     human drives the runs at T0 and T1. **Closed at T2** (M1), and by the desktop
     confirmation dialog (M4).
  2. **AR-2 same-user isolation before T2.** At T0 and T1 a shell-capable agent as
     the same OS user can read the protected-store files and edit scorer code.
     Accepted until T2 arrives in M1. The tier stamp and the scorer code hash make
     it visible. `doctor` says so.
- **Owning SPEC:** SPEC-007. Also SPEC-001, SPEC-006, SPEC-013.
- **Status:** open. AR-1 and AR-2 are accepted (reasons above). Both are closed by T2.

<a id="risk-03"></a>

## RISK-03 Budget overrun and quote undercount

A job costs more than its cap, or a vendor's quote is lower than the real bill.

- **Evidence so far:** cloud fine-tune quotes undercounted the real bill by about 27%.
- **Likelihood:** medium. **Impact:** high (real money, trust).
- **Early-warning signal:** estimate error (actual divided by quote) above the buffer
  for a backend. A job reaching its cap. A ledger replay that does not balance.
  Vendor billing lag. Reconciliation showing actual above reservation.
- **Mitigation:**
  1. Hard USD cap on every job.
  2. Reserve before submission, with a 30% buffer on vendor quotes. Refuse if it
     does not fit the cap or the remaining task budget (exit code 5).
  3. An in-flight watcher cancels a job at its cap. A paid backend must also pass
     the cap to the vendor (a vendor-side limit) or be refused, because polling
     can overshoot by one interval.
  4. Reconciliation after every job, including failed and cancelled ones. The
     ledger lives in the protected store.
  5. Fault-injection tests in conformance (low quote, bill after cancel, status lag).
  6. Per-backend estimate-error history is reported by `subledger doctor`.
  7. After any overrun, no more cloud jobs for that task until a human reviews.
  8. **Timing:** M0 keeps integer micro-USD, the reservation arithmetic and the
     privacy check. The ledger, hash chain, in-flight watcher and conformance fault
     injection are built at the first paid backend (trigger, ADR-016).
- **Accepted for M0, with a note on poll overshoot (SPEC-008 Q-008-1):** a cap enforced
  by polling can overshoot by up to one poll interval plus the vendor's billing lag. M0
  has no paid backend, so every cost is zero. Before the first paid backend, the spec
  must choose one of: pass the job cap to the vendor as a vendor-side limit, set the
  poll interval so that the worst-case overshoot fits inside the 30% buffer, or refuse
  the backend. Until it does, the overshoot is a known, accepted gap and not a guarantee
  that no job exceeds its cap.
- **Owning SPEC:** SPEC-008. Also SPEC-009.
- **Status:** open.

<a id="risk-04"></a>

## RISK-04 Real data leaks

Client data reaches a cloud backend, a cloud teacher, a remote log or the MCP host's
transcript.

- **Likelihood:** medium. **Impact:** critical (client trust, legal exposure).
- **Early-warning signal:** a canary string in any log, event, error or MCP result.
  An outbound connection from a `local_only` task. A privacy class changed by
  something other than a human action. A user pasting data into a host assistant.
- **Mitigation:**
  1. Privacy class on every task, default `local_only`, enforced in code before any
     byte leaves (exit code 8). A backend that needs the network is refused for
     `local_only` whatever it declares.
  2. Backends receive staged data only. The cloud opt-in is per task and part of the
     plan a human approves.
  3. No telemetry or remote logging. Logs carry IDs and hashes only. A shared
     leak-scan helper decodes Parquet and SQLite and finds planted sentinels.
  4. **The agent transcript is a remote log (D10).** For `local_only` tasks, CLI
     `--json` output and MCP results are references and redacted summaries by
     default. Row text appears only in a delimited untrusted field. A human sets
     `expose_to_host` in protected config (security-privacy.md section 6).
  5. Socket-blocked tests for local backends and for the core suites.
  6. Class propagates to derived data and models. Exporting a pack from `local_only`
     data needs a human decision.
  7. Teacher prompts are hardened against injected text (M1).
- **Owning SPEC:** SPEC-009. Also SPEC-003, SPEC-008, SPEC-013.
- **Status:** open.

<a id="risk-05"></a>

## RISK-05 Prompt injection through document content

Text inside a document steers a model or an agent: changes a label, extracts a
secret or triggers an action.

- **Likelihood:** high (documents come from third parties). **Impact:** high.
- **Early-warning signal:** a red-team fixture document changes an output. A model
  output outside its schema. A check rejects a value that exists only in an
  instruction-like part of the text. A tool call that no user asked for.
- **Mitigation:**
  1. Document text is data and never in instruction position. Recipe templates
     define a data slot.
  2. MCP returns document text in a delimited, untrusted field. Tool descriptions
     are static.
  3. The student model has no tools. Its output is constrained to the schema and
     validated.
  4. Deterministic checks reject impossible outputs. Review routing handles
     doubtful ones. Subledger never posts entries.
  5. Engineer-agent default exposure is schema-level (no raw text) for `local_only`.
  6. A red-team fixture set of injected documents is part of the recipe tests.
  7. Teacher prompts put document text only in a delimited data field with a fresh
     nonce, and teacher output is accepted only after the label checks (M1).
- **Residual risk:** a plausible wrong label that passes the checks. The holdout
  error rate and human review bound it.
- **Owning SPEC:** SPEC-013. Also SPEC-004, SPEC-011.
- **Status:** open.

<a id="risk-06"></a>

## RISK-06 Scope sprawl: platform before proof

Infrastructure grows before any model works end to end.

- **Evidence so far:** heavy infrastructure (Temporal, sandboxes) arrived before a
  model worked in the owner's earlier lab.
- **Likelihood:** high. **Impact:** high (time, focus).
- **Early-warning signal:** M0 slices that do not trace to the S-M0-11 gate. New
  services, daemons or services proposed before M1. Slices larger than their size
  estimate. Specs for M2 or later being deepened before M1 exits.
- **Mitigation:**
  1. M0 is minimal (ADR-016): about 6 slices and about 80 to 100 requirements. Only M0
     is planned to slice level. M1 to M7 stay at outcome level until they start.
  2. The M0 gate has four parts, and one is a real number from the owner's data.
     Everything else is secondary.
  3. Deferred requirements are re-tagged with a milestone and a named trigger, not
     deleted. A fired trigger that is ignored is a review finding.
  4. No daemon, orchestrator or sandbox platform in M0 (ADR-015).
  5. `spec_check` stays limited to six rules (ADR-012).
  6. Every new component must name the outcome it serves.
- **Owning SPEC:** none. This is a process risk, owned by `plans/roadmap.md` and the
  M0 gate (S-M0-11).
- **Status:** open.

<a id="risk-07"></a>

## RISK-07 Six shapes do not fit real tasks

Real accounting tasks need something the six shapes cannot express.

- **Likelihood:** medium. **Impact:** high (OUT-02 fails).
- **Early-warning signal:** share of drafted or preset tasks that need a custom-shape
  plugin. A preset whose input or output does not fit its shape's contract. Core
  changes needed to add a preset.
- **Mitigation:**
  1. A shape is defined by its scoring contract, not its name (ADR-005, amended).
     Classify is built in M0 and Extract in M1. The other names stay on the roadmap
     until a preset needs them.
  2. A declared custom-shape plugin as the escape hatch, flagged `unvetted`. It
     arrives with the first task that does not fit.
  3. A paper exercise in the M0 gate writes the statement-extraction task against the
     M0 contracts and lists the gaps.
  4. A review of the shape set at M3 exit closes the set.
- **Owning SPEC:** SPEC-004. Also SPEC-003.
- **Status:** open.

<a id="risk-08"></a>

## RISK-08 Hardware variance breaks recipes

A recipe that works on one machine fails or is too slow on another.

- **Likelihood:** high. **Impact:** medium.
- **Early-warning signal:** `doctor` reports a mismatch between predicted and actual
  memory or time. Out-of-memory failures. A preset trains on a Mac and not on CPU.
  Different results on the same seed across machines.
- **Mitigation:**
  1. A hardware profile is detected, and the planner filters rungs by it.
  2. The registry holds measured memory per quantisation, not guesses.
  3. Recipes declare minimum hardware. Backends declare capabilities.
  4. CPU-only and MLX paths are tested in M1, NVIDIA in M5.
  5. Reproducibility tolerance, not bit equality, is the OUT-04 standard.
- **Owning SPEC:** SPEC-010. Also SPEC-004, SPEC-009.
- **Status:** open.

<a id="risk-09"></a>

## RISK-09 Desktop packaging size and sidecar fragility

The desktop app is too big, slow to start or breaks on update.

- **Likelihood:** high. **Impact:** high (OUT-07 fails).
- **Early-warning signal:** installer size or first-launch time above the budget set in
  SPEC-014. Sidecar fails to start on a clean machine. Runtime download fails or
  checksum mismatch. Notarisation rejected.
- **Mitigation:**
  1. A packaging spike at the start of M4 planning, before any UI work, with size and
     first-launch budgets recorded in SPEC-014.
  2. Training runtimes are downloaded on first use and checksummed, so the installer
     stays small.
  3. The sidecar is a single bundled runtime, exits with the shell and is
     health-checked.
  4. A clean-machine test in CI where possible, and a manual checklist otherwise.
  5. One or two design-partner accountants are recruited during M1, and a CLI-guided
     trial runs before M4, so the first outside contact is not the desktop app (D15).
  6. A superseding ADR is the fallback if Tauri plus sidecar proves unworkable
     (ADR-009).
- **Owning SPEC:** SPEC-014. Also SPEC-013.
- **Status:** open.

<a id="risk-10"></a>

## RISK-10 Adapter hot-swap latency or memory

Swapping per-task adapters on a shared base model is too slow or uses too much
memory.

- **Likelihood:** medium. **Impact:** medium.
- **Early-warning signal:** swap latency or resident memory above the task's `limits`.
  Quality changes after conversion. Different behaviour between MLX and llama.cpp.
- **Mitigation:**
  1. M2 is a simple batch predict runtime (one model per process, loaded on demand).
     Adapter hot-swap is a measured experiment, not a commitment (D14). It is built
     only if a measured workflow needs it.
  2. If tried, a parity check compares converted adapters to the original on fixed
     inputs.
  3. If hot-swap is too slow, keep one resident model per task, and record it in an
     ADR (the serving runtime per platform is left open for an ADR).
  4. Latency and memory are task limits that gates enforce.
- **Owning SPEC:** SPEC-012.
- **Status:** open.

<a id="risk-11"></a>

## RISK-11 Model or licence churn

Models are renamed, withdrawn, re-licensed or superseded, and the default family
changes.

- **Likelihood:** high. **Impact:** medium.
- **Early-warning signal:** a registry entry whose source revision or licence changed. A
  checksum mismatch on download. A newer model beating the champion on a ladder rung
  by a clear margin.
- **Mitigation:**
  1. The registry records parameters (total), licence, memory per quantisation and
     shapes served. Names are verified when added.
  2. Downloads are pinned to a revision and a checksum.
  3. Presets and packs use only base models whose licence allows redistribution of
     adapters (ADR-011).
  4. Ladders list more than one family per shape, so a swap is a data change.
  5. Lineage records the exact base model revision.
- **Owning SPEC:** SPEC-010. Also SPEC-014.
- **Status:** open.

<a id="risk-12"></a>

## RISK-12 Real-data labelling bottleneck

There is not enough real, correct labelled data, or labelling takes too much user time.

- **Likelihood:** high. **Impact:** high.
- **Early-warning signal:** reviewers need many more than 30 items to reach the gate.
  Teacher labels disagree with human labels at a high rate. Holdout size too small
  for the gate's confidence interval. Users abandon review.
- **Mitigation:**
  1. **Importing the user's history** (past categorised transactions from their books)
     is the premise for presets (D7), not a fallback. Review is verification of the
     holdout labels.
  2. Active learning picks the rows where a human label helps most. Checks reject
     impossible labels first.
  3. Teachers (cloud on opt-in, large local, or human) label the bulk of any unlabelled
     data.
  4. The holdout is built from real ground truth. Teacher-only labels need human
     verification to enter it.
  5. Reports state holdout size and confidence intervals, so a thin holdout cannot
     pass as strong evidence (ADR-019).
  6. Starter models are optional and `smoke`-labelled. A user is not asked for labels
     that a zero-label baseline could replace.
- **Owning SPEC:** SPEC-006. Also SPEC-011, SPEC-014.
- **Status:** open.

<a id="risk-13"></a>

## RISK-13 Wrong or weak checks giving false confidence

A check passes bad outputs or rejects good ones, so a model looks better or worse than
it is.

- **Evidence so far:** an earlier scorer ignored the sign field.
- **Likelihood:** medium. **Impact:** high.
- **Early-warning signal:** a field in the output schema with no check or metric
  covering it. A check that never fails on the known-bad fixture. Real-world
  corrections concentrated in a field the checks pass. A gap between the holdout score
  and the correction rate in use.
- **Mitigation:**
  1. The scorer applies metrics to every output field. A test fails if any schema
     field lacks coverage.
  2. Every check ships with known-good and known-bad fixtures, and a mutation test
     (a deliberately corrupted output must be caught).
  3. Money is integer minor units, and signs are scored (ADR-004).
  4. Changes to checks, gates or the scorer need a review by someone other than the
     author.
  5. Explain has no deterministic proof of quality, and its gate says so. It uses a
     model judge plus human spot checks.
  6. Correction rate in use is compared to the holdout score (drift step).
- **Owning SPEC:** SPEC-005. Also SPEC-007.
- **Status:** open.

<a id="risk-14"></a>

## RISK-14 Backend API drift and vendor lock-in

A vendor changes or removes its API or pricing, or Subledger becomes tied to one
vendor.

- **Likelihood:** high. **Impact:** medium.
- **Early-warning signal:** recorded-fixture tests fail after a refresh. A vendor
  deprecation notice. Core code that mentions a vendor. Estimate error shifting after a
  vendor price change.
- **Mitigation:**
  1. Backends are separate packages behind one interface and a neutral JobSpec
     (ADR-007).
  2. A shared conformance suite and recorded fixtures catch drift offline.
  3. Artifacts normalise to safetensors plus a manifest, so models are portable
     between backends.
  4. At least two backend families (local and cloud) are kept working.
  5. A maintainer refreshes fixtures on a schedule with a small capped spend.
  6. The core never imports a vendor SDK.
- **Owning SPEC:** SPEC-009.
- **Status:** open.

<a id="risk-15"></a>

## RISK-15 Metric gates do not predict production

A model passes its gate and still performs worse in use, because the gate is
optimistic or too weak to show the difference.

- **Causes:** random row-level splits, vendor near-duplicates across train and
  holdout, no confidence intervals, thresholds on point values, a holdout drawn from
  one set of books, a thin holdout, and gating on mean accuracy when users rely on
  accuracy at a coverage.
- **Likelihood:** high. **Impact:** high (a passing report that misleads).
- **Early-warning signal:** the correction rate in use is well above what the holdout
  predicted. A large gap between a time-based and a random split on the same data. A
  wide confidence interval on a passing metric. A preset that passes on one entity
  and fails on a second.
- **Mitigation:**
  1. Time-based or grouped splits by default, so near-duplicates stay on one side. A
     random split needs an explicit flag and is labelled in the report (ADR-019).
  2. Gates use the lower bound of a confidence interval (Wilson or bootstrap) and are
     relative to the best baseline plus absolute floors.
  3. Accuracy at coverage, with abstention routed to review, is a first-class metric.
  4. The planner climbs only on dev results. The holdout is scored once per final
     candidate.
  5. A preset counts as proven only on more than one unrelated set of books, or its
     report says it is a single-entity result.
  6. The runtime tracks the correction rate and review-routing rate (drift step), and
     compares them with the holdout score.
  7. **The thesis may fail.** The candidate is never its own baseline, and a recurring-payee
     lookup is a required comparator (ADR-019 amendment). A report that shows no
     advantage over the lookup is a valid negative result, and it triggers the decision
     recorded in `plans/roadmap.md` (M0), not a quiet change of gate.
- **Owning SPEC:** SPEC-007. Also SPEC-006, SPEC-004.
- **Status:** open.

---

<a id="risk-16"></a>

## RISK-16 A changed step and its stored hash are reused together

- **Description:** a finished pipeline step is reused after its files are checked against
  the hashes in its own `step.json`. A person or program with write access to the run
  folder can change a file and its stored hash together. The next run then reuses the
  changed file.
- **Likelihood:** low. **Impact:** medium (a dev result that its recorded inputs did not
  produce).
- **Early-warning signal:** a run with a reused step has a different output hash from a
  run that computed the same step key.
- **Mitigation:**
  1. The scorer hashes the final artifact and all its members, and scores what that
     artifact predicts. The changed file is judged as it is, on the sealed holdout.
  2. Promotion compares those hashes with the evaluation, so a later change is refused.
  3. The run records which steps were reused and from which run.
- **Accepted because** the hash guards against damage and mistakes, not against someone
  who can already write to the project. Review R-22 of S-M3-02 raised it.
- **Owning SPEC:** SPEC-015.
- **Status:** accepted.

<a id="risk-17"></a>

## RISK-17 Too many tries on the same visible rows

Many candidates are compared on the same train and dev rows. The best one wins partly by luck.

- **Likelihood:** high (an agent can try many pipelines cheaply). **Impact:** medium (the holdout still judges the final candidate).
- **Early-warning signal:** the replay result keeps rising while the holdout result does not. A high `n_other_pipelines`. A
  winner by a small margin in only some months.
- **Mitigation:**
  1. Every replay states how many other pipelines were tried on the same data (REQ-016-09).
  2. The rule for "better" is written before the first real replay.
  3. The holdout is scored once, for the final candidate.
  4. `eval.compare` can answer `cannot_tell` (REQ-007-61).
- **Owning SPEC:** SPEC-016. Also SPEC-007.
- **Status:** open.

<a id="risk-18"></a>

## RISK-18 Repeated date checks reveal when an upstream holdout starts

- **Description:** a chain over two tasks is refused when a train or dev record of the
  scored task is dated on or after the first holdout date of the upstream task (rule V13).
  `pipeline.check` gives this answer for free. Someone who makes many scored tasks with
  chosen dates could repeat the check and find that first holdout date.
- **Likelihood:** low. **Impact:** low (one date; no row, label or score is shown).
- **Early-warning signal:** many Match tasks with nearly the same data and different last
  dates, all checked against one upstream run.
- **Mitigation:**
  1. The message is the same for every date fault and has no date or count.
  2. Each probe needs a scored task with its own data and locked holdout.
- **Accepted because** the rule must refuse before a run starts. Without it, the run could
  write predictions about sealed rows of the upstream task, which is worse than one date.
  The review of S-M3-10 raised it.
- **Owning SPEC:** SPEC-015.
- **Status:** accepted.

<a id="risk-19"></a>

## RISK-19 A changed plugin package goes unnoticed when one of its blocks is broken

- **Description:** a chain keeps the code hash of each plugin package and does not load after
  that package changes. A package with a block that does not load, or with files that cannot
  be listed, has no hash. A chain with its other blocks therefore still loads after a change,
  and `predict` gives answers with no warning.
- **Likelihood:** low. **Impact:** low (predictions on new input can differ from those that
  were tested).
- **Early-warning signal:** the warning `plugin_skipped`, or an empty code hash for a plugin
  step in the lock file.
- **Mitigation:**
  1. Such a step is never reused.
  2. The chain has the predictor `chain-unvetted`, so it is never scored on a real holdout
     and cannot become a champion on real evidence.
  3. The privacy class is checked again on every `predict`.
- **Accepted because** parts of a broken package can stay in memory, so any hash would be a
  guess. The owner installs each plugin. Review R-28 of S-M3-04 raised it.
- **Owning SPEC:** SPEC-015.
- **Status:** accepted.
