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
| RISK-02 | Holdout leakage and eval overfitting by the engineer agent | medium | critical | SPEC-007 | open |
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

---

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
     scores are labelled `smoke test` in every report.
  3. A "production input parity" test compares the distribution of training inputs
     and production inputs for each preset.
  4. Code parsers come first for known layouts. The LLM is the fallback.
  5. M1's exit requires a real-data score.
- **Owning SPEC:** SPEC-004. Also SPEC-006, SPEC-007.
- **Status:** open.

## RISK-02 Holdout leakage and eval overfitting by the engineer agent

The engineer agent (or a human) learns the holdout, directly or by repeated scoring,
so scores no longer measure generalisation.

- **Likelihood:** medium. **Impact:** critical.
- **Early-warning signal:** holdout score rises while dev score is flat. Many scorer
  calls on one lineage. A holdout canary row appears in training data, a prompt or a
  prediction. A read of the protected store from a process other than the scorer. A
  gap between holdout and later real-world correction rates.
- **Mitigation:**
  1. No core function returns holdout rows. Surfaces are generated from core
     functions (ADR-006, ADR-008).
  2. The scorer is a separate process. The protected store is outside the project
     directory, and the labels are encrypted at rest with a keychain key.
  3. Aggregate metrics only, with a minimum cell size and rounding. A cap on holdout
     evaluations per candidate lineage.
  4. A hash-chained access log and holdout canary rows.
  5. Near-duplicates are kept in one split. A diagnosis uses the dev split.
  6. Promotion needs a human approval token.
  7. The engineer agent runs in an isolated environment when it has a shell.
  See [architecture/security-privacy.md](architecture/security-privacy.md), section 4.
- **Residual risk:** a shell-capable agent as the same OS user is only stopped by
  isolation. It is stated in `doctor` output and docs.
- **Owning SPEC:** SPEC-007. Also SPEC-001, SPEC-006, SPEC-013.
- **Status:** open.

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
  3. An in-flight watcher cancels a job at its cap.
  4. Reconciliation after every job, including failed and cancelled ones. The
     ledger lives in the protected store.
  5. Fault-injection tests in conformance (low quote, bill after cancel, status lag).
  6. Per-backend estimate-error history is reported by `subledger doctor`.
  7. After any overrun, no more cloud jobs for that task until a human reviews.
- **Owning SPEC:** SPEC-008. Also SPEC-009.
- **Status:** open.

## RISK-04 Real data leaks

Client data reaches a cloud backend, a cloud teacher, a remote log or the MCP host's
transcript.

- **Likelihood:** medium. **Impact:** critical (client trust, legal exposure).
- **Early-warning signal:** a canary string in any log, event, error or MCP result.
  An outbound connection from a `local_only` task. A privacy class changed by
  something other than a human action. A user pasting data into a host assistant.
- **Mitigation:**
  1. Privacy class on every task, default `local_only`, enforced in code before any
     byte leaves (exit code 8).
  2. Backends receive staged data only. The cloud opt-in is per task and part of the
     plan a human approves.
  3. No telemetry or remote logging. Logs carry IDs and hashes only. Canary tests.
  4. MCP results for `local_only` tasks are references and redacted summaries by
     default (security-privacy.md, section 6).
  5. Socket-blocked tests for local backends and for the core suites.
  6. Class propagates to derived data and models. Exporting a pack from `local_only`
     data needs a human decision.
- **Owning SPEC:** SPEC-009. Also SPEC-003, SPEC-008, SPEC-013.
- **Status:** open.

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
- **Residual risk:** a plausible wrong label that passes the checks. The holdout
  error rate and human review bound it.
- **Owning SPEC:** SPEC-013. Also SPEC-004, SPEC-011.
- **Status:** open.

## RISK-06 Scope sprawl: platform before proof

Infrastructure grows before any model works end to end.

- **Evidence so far:** heavy infrastructure (Temporal, sandboxes) arrived before a
  model worked in the owner's earlier lab.
- **Likelihood:** high. **Impact:** high (time, focus).
- **Early-warning signal:** M0 slices that do not trace to the S-M0-11 gate. New
  services, daemons or services proposed before M1. Slices larger than their size
  estimate. Specs for M2 or later being deepened before M1 exits.
- **Mitigation:**
  1. Only M0 is planned to slice level. M1 to M7 stay at outcome level until they
     start.
  2. The M0 gate is an example Classify task from spec to report on CPU from a
     clean checkout (S-M0-11). Everything else is secondary.
  3. No daemon, orchestrator or sandbox platform in M0 (ADR-015).
  4. `spec_check` stays limited to six rules (ADR-012).
  5. Every new component must name the outcome it serves.
- **Owning SPEC:** none. This is a process risk, owned by `plans/roadmap.md` and the
  M0 gate (S-M0-11).
- **Status:** open.

## RISK-07 Six shapes do not fit real tasks

Real accounting tasks need something the six shapes cannot express.

- **Likelihood:** medium. **Impact:** high (OUT-02 fails).
- **Early-warning signal:** share of drafted or preset tasks that need a custom-shape
  plugin. A preset whose input or output does not fit its shape's contract. Core
  changes needed to add a preset.
- **Mitigation:**
  1. A declared custom-shape plugin as the escape hatch, flagged `unvetted`
     (ADR-005).
  2. Shape fit is tested on all M1 and M3 presets, and on tasks drafted in M6.
  3. A review of the shape set at M3 exit, before more presets are added.
  4. Transform and Explain are specified early even without a preset, so gaps show
     early.
- **Owning SPEC:** SPEC-004. Also SPEC-003.
- **Status:** open.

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
  5. A superseding ADR is the fallback if Tauri plus sidecar proves unworkable
     (ADR-009).
- **Owning SPEC:** SPEC-014. Also SPEC-013.
- **Status:** open.

## RISK-10 Adapter hot-swap latency or memory

Swapping per-task adapters on a shared base model is too slow or uses too much
memory.

- **Likelihood:** medium. **Impact:** medium.
- **Early-warning signal:** swap latency or resident memory above the task's `limits`.
  Quality changes after conversion. Different behaviour between MLX and llama.cpp.
- **Mitigation:**
  1. M2 measures swap latency and memory on reference machines before building on it.
  2. A parity check compares converted adapters to the original on fixed inputs.
  3. If hot-swap is too slow, fall back to one resident model per task, or merge
     adapters, and record it in an ADR (the serving runtime per platform is left
     open for an ADR).
  4. Latency and memory are task limits that gates enforce.
- **Owning SPEC:** SPEC-012.
- **Status:** open.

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

## RISK-12 Real-data labelling bottleneck

There is not enough real, correct labelled data, or labelling takes too much user time.

- **Likelihood:** high. **Impact:** high.
- **Early-warning signal:** reviewers need many more than 30 items to reach the gate.
  Teacher labels disagree with human labels at a high rate. Holdout size too small
  for the gate's confidence interval. Users abandon review.
- **Mitigation:**
  1. Active learning picks the rows where a human label helps most.
  2. Teachers (cloud on opt-in, large local, or human) label the bulk. Checks reject
     impossible labels first.
  3. Existing ground truth (past categorisations, reconciled statements) is
     imported as labels.
  4. The holdout is built from real ground truth. Teacher-only labels need human
     verification to enter it.
  5. Reports state holdout size and confidence intervals, so a thin holdout cannot
     pass as strong evidence.
  6. Preset starter models cut the labels a user needs.
- **Owning SPEC:** SPEC-006. Also SPEC-011, SPEC-014.
- **Status:** open.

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
