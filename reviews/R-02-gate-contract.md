# R-02 Gate review: docs as build contract

- Review: R-02
- Scope: `plans/planning-brief.md` against every doc at commit `fb7a75d`. Detailed reading: SPEC-001 (sections 1.5 to 1.7, REQs), SPEC-002 (all), SPEC-003 (all), SPEC-004 (sections 1.1 to 1.6, REQs), SPEC-006 (sections 1.1 to 1.8, REQs), SPEC-007 (approval, quota, report), SPEC-008 (all), SPEC-009 (section 1.1), SPEC-013 (REQs, sections 1.4 and 1.5), ADR-013/014/015, `docs/architecture/security-privacy.md`, `docs/architecture/surfaces.md`, `plans/M0-foundation/PLAN.md`, slices S-M0-03, S-M0-06, S-M0-08 and S-M0-11.
- Reviewer: independent gate reviewer (class T4), Claude Opus 5.5, fresh context. Not an author of the reviewed docs.
- Author(s) of the work: Writer A (Sonnet: README, AGENTS, vision, outcomes, architecture, ADRs, risks, glossary, roadmap). Writer B (Sonnet: `docs/spec/`, `plans/M0-foundation/`).
- Date: 2026-12-21
- Verdict: approve with required fixes (in the terms of this review: **ready with fixes**)
- Serves: OUT-03, OUT-05, OUT-06, SPEC-002, SPEC-003, SPEC-006, SPEC-007, SPEC-008, SPEC-013, S-M0-03, S-M0-06, S-M0-08, S-M0-11

## Summary

Writer B's specs are unusually precise. Test vectors I recomputed are correct (`content_id`, `bucket(1337,"row1") == 47`, `reserve_amount`, `macro_f1 = 7937`), and most REQs are one testable line with a named test. The contract is not ready to hand to builders yet. Writer A and Writer B describe two different approval mechanisms. Neither one meets brief §3.3 ("a human approval token that agents never hold"). Several brief §3.3 controls (gate, budget caps, eval quota, protected-store location) can be changed by editing a file or an env var the agent controls. Two M0 gate REQs cannot pass as written (REQ-004-19, and the `run start` step order in SPEC-013 section 1.5). The holdout-absence tests cannot detect a leak into compressed Parquet. Fix the four critical and high clusters below, reconcile Writer A's docs with the specs, and accept ADR-013 and ADR-015. Builders can then start.

Severity mapping: the brief asked for critical/high/medium/low, and `docs/templates/review.md` uses blocker/major/minor/nit. Here critical = blocker, high = major, medium = minor, low = nit.

## What was checked

- Contradictions between the brief and the docs, and between Writer A and Writer B (F-02-01, 05, 07, 12 to 16).
- Buildability of S-M0-03, S-M0-08 and S-M0-06, read as a builder with only the slice file and the specs it cites (F-02-04, 09, 10, 11).
- Testability: REQs that are vague, duplicated or unprovable, and ACs that do not prove their REQ (F-02-03, 06, 15, 22, 23, 25).
- Brief §3 hard constraints mapped to M0 REQs (table below).
- Security and privacy: holdout isolation, prompt injection, what the MCP host or CLI host sees, the approval token (F-02-01, 02, 08, 18, 19, 21).
- M0 scope against the S-M0-11 gate (F-02-26).
- **Not checked:** SPEC-005, SPEC-010, SPEC-011, SPEC-012 and SPEC-014 in detail. Slices S-M0-01, 02, 04, 05, 07, 09, 10 and 12 beyond their PLAN rows. `docs/risks.md` mitigations. Vision and outcomes prose. The pre-mortem and high-level design, which Fable covers. I ran no code except a script to recompute the test vectors.

### Hard constraints (brief §3) against REQs with a real test

| # | Constraint | M0 enforcement | Gap |
|---|---|---|---|
| 1 | ≤9B total params, MoE counts total | REQ-003-11, REQ-010-03 (26B-total MoE test), `Capabilities.max_params` | None for M0. Whether `limits.max_params` is checked against the base model at `run start` is not stated. Low |
| 2 | `local_only` never to a cloud backend, teacher or remote log; enforced in code | REQ-002-22/23/24, REQ-003-13, REQ-008-03, REQ-004-16 | The CLI host transcript has no rule (F-02-08). `requires_network` is ignored (F-02-18). The remote log sink is M1 only (REQ-008-30) |
| 3a | Checks and a locked holdout decide quality | REQ-006-13..17, REQ-007-01..05 | The gate thresholds stay editable after the lock (F-02-02) |
| 3b | Scorer, holdout labels, check code and ledger out of agent write reach | REQ-001-19/20/28 (file modes only) | Not enforced in M0. `SUBLEDGER_PROTECTED_HOME` and `project_id` let an agent point at a fresh store (F-02-02) |
| 3c | Agents see aggregate holdout metrics only | REQ-007-05, REQ-006-20, REQ-013-21 | Membership oracle through `holdout_duplicate` (F-02-19). The scans are vacuous on Parquet (F-02-06) |
| 3d | Promotion needs a human token that agents never hold | REQ-007-19..23, REQ-013-20 | Bearer token on a flag. A pty bypasses the check. Contradicts Writer A (F-02-01) |
| 4 | Integer minor units, no float money, models do no arithmetic | REQ-002-17..21, REQ-003-08..10, REQ-006-04, REQ-008-04/08 | REQ-002-21 lint is name-based only. "Models never do arithmetic" has no REQ (fine for Classify in M0; needed before Transform) |
| 5 | Hard USD cap per job; reserve before, reconcile after, 30% buffer | REQ-008-04/05/06/09/10/11/12 | The cap is enforced by polling, so it can overshoot. The cap values can be edited by the agent (F-02-02, F-02-17, F-02-24) |
| 6 | Apache-2.0, no AGPL, licence in registry | REQ-001-14, REQ-001-03, REQ-010-02 | The ban is a name list, not a licence scan (F-02-20) |
| 7 | Document text untrusted, never in instruction position | none in M0. REQ-013-30 (MCP, M1), REQ-011-13 (M6) | No REQ covers teacher prompts (M1) or the CLI output used by coding agents (F-02-08, F-02-21) |
| 8 | Real data decides; synthetic is smoke only | REQ-004-15, REQ-007-14/16, REQ-006-08 | None for M0. `designated` evidence is deferred to M1 (REQ-007-27), which is fine |

## Findings

### F-02-01 Approval design contradicts itself across writers and does not meet brief §3.3

- Severity: critical
- Claim: Writer A specifies a signed approval record made through `/dev/tty`, never from stdin or a flag, returning exit 6 `approval_required`. Writer B specifies a bearer token printed to the terminal, then passed to `model promote --token` on a non-interactive `--json` command, with a stdin/stdout `isatty` check and exit 4. Neither design keeps the token out of an agent's hands.
- Evidence: `docs/architecture/security-privacy.md` section 4.4 (lines ~155-171). `docs/architecture/surfaces.md` section 3 "Human-only actions" (exit 6, `approval_required`). Against these, SPEC-007 sections 1.5 and 1.6, REQ-007-19, REQ-007-20, REQ-007-22, SPEC-002 section 1.3 (`E_APPROVAL_DENIED` and `E_APPROVAL_INVALID` both map to exit 4), and REQ-013-20. The S-M0-11 notes have the test pass the token to `model promote` on the CLI. Three weaknesses follow. (a) A human who runs `approval issue` has to carry the token to whoever runs `model promote`, which is usually the agent's session. (b) `script -q /dev/null subledger approval issue` gives an agent a pty, which satisfies `isatty` (SPEC-007 failure modes admit this). (c) `SUBLEDGER_AGENT` is opt-in. Writer A also says budget increases need the same human channel, but SPEC-008 and SPEC-013 have no budget approval at all.
- Fix: Writer B, with an ADR from the coordinator. Make promotion one human-only step: `subledger model promote --task T --run R` opens `/dev/tty` itself (not stdin), shows the gate summary and the spec hash, reads `promote <run_id>`, and promotes in the same process. No token ever leaves the process. Keep the hashed approval row as the audit record. Pick one exit code (Writer A's 6 with `E_APPROVAL_REQUIRED`, or Writer B's 4) and update `surfaces.md`, the glossary and SPEC-002 to match. Record the pty bypass as a named accepted risk in `docs/risks.md` (RISK-02), closed by M4 GUI approval and the M6 separate OS user. Alternatively, defer approval and promotion to M1 (see F-02-26) so this does not block M0.
- Status: open

### F-02-02 Brief §3.3 controls are writable by the agent through project files and env vars

- Severity: high
- Claim: In M0, a coding agent with shell access (the first-class user from M0) can lower the gate, raise budgets, raise the eval quota or swap in an empty protected store without any human step.
- Evidence: SPEC-001 section 1.6: `[budget] total_usd`, `[scoring] holdout_eval_quota`, `min_cell_size` and `approval_ttl_minutes` all live in agent-writable `project.toml`. SPEC-001 section 1.5: `<protected_home>` comes from `$SUBLEDGER_PROTECTED_HOME`, and the store is keyed by `project_id`, which is also in `project.toml`. Changing either gives a fresh ledger (spend resets), a fresh quota and no holdout, which the agent can then re-import and lock itself. SPEC-003 failure modes: "`task.yaml` is agent-writable by design", so `gate.thresholds` can be lowered after the holdout is locked and rescored under the new spec hash. Writer A's threat T6 (`security-privacy.md`) says gates and budget "live in zone B". SPEC-007 section 1.1 item 5 says the quota "cannot be reset by an agent", which this contradicts.
- Fix: Writer B. (1) At `data.lock-holdout`, copy `gate`, `metric` and `split` into the protected holdout state. Make `eval.run` score against the locked gate, and have it refuse with `E_GATE_FAILED` "gate changed since lock" when `task.yaml` differs. Changing the gate means re-locking a new holdout version. (2) Move `holdout_eval_quota`, `min_cell_size`, `approval_ttl_minutes` and `budget.total_usd` into the protected store, set at `project init` and changed only through the human channel. Keep `project.toml` values as initial defaults only. (3) Write the resolved protected path and `project_id` into the protected store, and refuse with `E_VALIDATION` when `project.toml` names a different `project_id` for an existing store, or when `SUBLEDGER_PROTECTED_HOME` changes for an initialised project. Allow the override only at `project init` (tests can keep using it). Add one REQ and one test for each of the three.
- Status: open

### F-02-03 REQ-004-19 (M0 gate) cannot pass as specified

- Severity: high
- Claim: "Two empty directories with the same seeds MUST give the same `report_id`" fails, because `report_id` covers `run_id` and `Lineage.job_id`, and both vary between directories.
- Evidence: SPEC-007 section 1.3: `report_id = content_id("rep", body without generated_at)`, and the body holds `run_id` and `lineage.job_id`. SPEC-001 section 1.7: `run_id` uses `random_id("n")` unless an idempotency key is given. SPEC-008 section 1.2: `job_id = content_id("job", {"spec": JobSpec, ...})`. SPEC-009 section 1.1: JobSpec holds absolute `train_path`, `val_path` and `output_dir`, which differ between two temp directories. PLAN gate item 7 repeats the claim.
- Fix: Writer B. Either drop `report_id` from REQ-004-19 and compare `dataset_hash`, `metrics_bp`, `holdout_hash` and `artifact_manifest_sha256`, or define `report_id` over a path-free and ID-free body. Also say whether the e2e test must pass `--idempotency-key`.
- Status: open

### F-02-04 `run start` step order is circular: JobSpec and materialize need a `run_id` that does not exist yet

- Severity: high
- Claim: A builder cannot implement SPEC-013 section 1.5 as written.
- Evidence: SPEC-013 section 1.5. Step 8 `materialize` writes to `runs/<run_id>/inputs/` (SPEC-006 section 1.7). Step 9 builds a `JobSpec`, which has a `run_id` field (SPEC-009 section 1.1). The `run_id` is only created at step 10 `RunStore.create`, and SPEC-001 computes it from `config`, which contains `dataset_hash`, an output of step 8. REQ-013-14 requires this exact order.
- Fix: Writer B. Reorder: compute `dataset_hash` with a pure function (no writes), build `config`, compute `run_id`, `RunStore.create`, `materialize(out_dir=runs/<run_id>/inputs)`, build `JobSpec`, then `submit_job`. Give `materialize` a pure `plan_dataset_hash` companion. Re-check that REQ-004-16 ("no file under `runs/`" after a privacy refusal) still holds. Privacy must stay before `RunStore.create`.
- Status: open

### F-02-05 ADR-013 and ADR-015 are `proposed`, but specs and slices treat them as decided

- Severity: high
- Claim: S-M0-01 (pyproject, Typer dependency), S-M0-08 (runner model) and S-M0-10 (CLI) build on undecided ADRs. SPEC-008 departs from ADR-015 in three places.
- Evidence: `docs/adr/README.md` index: 013, 014 and 015 are `proposed`. SPEC-008 header "follows the recommended decision in ADR-015". PLAN "CLI framework is Typer, per ADR-013". The departures: (1) `python -m subledger.jobs.worker` instead of a hidden `subledger worker`; (2) an orphaned job is settled at its reservation, where ADR-015 item 5 keeps it held until a human clears it; (3) cancel is a marker file only, where ADR-015 item 4 also sends SIGTERM, then SIGKILL after a grace period. Q-008-3 lists only (1) and (2). ADR-015 item 6 sets a default of one local training job, and SPEC-008 section 5 leaves it open (Q-008-2). PLAN "Build and review protocol" item 1 requires `accepted` before a slice starts.
- Fix: Coordinator and owner. Accept ADR-013 (Typer) and ADR-015 with an amendment that records all three SPEC-008 departures and answers Q-008-2, before Wave 1. ADR-014 is M4-only and can stay proposed. Make `spec_check` flag a spec that cites a `proposed` ADR as decided once the spec is `accepted`.
- Status: open

### F-02-06 Holdout-absence tests are vacuous for compressed Parquet and SQLite

- Severity: high
- Claim: REQ-006-13 and REQ-004-17 scan the project directory for holdout text. Parquet written with pyarrow defaults is snappy-compressed and dictionary-encoded, so a raw byte scan would miss a real leak.
- Evidence: REQ-004-17 ("no file ... MUST contain the canonical input JSON"), the S-M0-11 notes ("scan the project directory for each row's canonical input JSON"), REQ-006-13, and the S-M0-06 notes ("Write Parquet with `pyarrow`"). The project directory holds `rows.parquet`, `runs/*/inputs/*.parquet`, `predictions.parquet` and `project.sqlite`.
- Fix: Writer B. Define one shared helper `subledger.testing.leakscan`, owned by S-M0-04. It decodes every Parquet file with pyarrow, dumps every SQLite file with `iterdump`, decompresses nothing else, and raw-scans all other files. It searches for planted sentinel substrings in each text field, not the canonical JSON. Point REQ-006-13, REQ-004-17, REQ-007-05, REQ-008-23 and REQ-013-21 at it. Add a self-test in which the helper must find a sentinel deliberately written into a snappy Parquet file.
- Status: open

### F-02-07 Privacy-class enum differs between writers

- Severity: high
- Claim: Writer A defines three classes (`local_only`, `cloud_allowed`, `public`), and the threat model and MCP exposure rules depend on `public`. Writer B defines two (`local_only`, `cloud_ok`).
- Evidence: `security-privacy.md` section 2 table, and T8 ("a pack for sharing is built from `public` ... data"). Section 6 line ~262 (`cloud_allowed` or `public`). `docs/01-outcomes.md` line 107. Against these, SPEC-002 section 1.7 `PrivacyClass`, SPEC-001 section 1.6 `default_class`, and REQ-002-24. `security-privacy.md` says "SPEC-003 defines the exact enum", but the enum is in SPEC-002.
- Fix: Writer A and Writer B, decided by the coordinator. Keep `local_only` and `cloud_ok` (the code contract). Say that synthetic or public data is expressed by dataset `provenance` (SPEC-006), not by a privacy class. Rewrite `security-privacy.md` sections 2, 3 (T8) and 6 and the outcomes text to match, and point to SPEC-002 section 1.7.
- Status: open

### F-02-08 No rule covers what the CLI host (a cloud coding agent) sees

- Severity: high
- Claim: The CLI is the agent surface from M0 to M1, and its output goes into a vendor transcript exactly as MCP output does. Yet only MCP gets redaction (M1) and the delimited untrusted field. In M1 the categorisation preset runs on real `local_only` data through this CLI.
- Evidence: REQ-013-30 and REQ-013-31 are MCP-only and `[M1]`. `DestinationKind.MCP_OUTPUT` exists (SPEC-002 section 1.7), but there is no CLI equivalent. `predict run` echoes inputs (REQ-013-19), and `data profile` returns label counts. Brief §3.2 says "never goes to ... remote log", and §3.7 covers untrusted text. RISK-04 names the "MCP host transcript" only.
- Fix: Writer B. Add a REQ that applies the same exposure policy to CLI `--json` output: for `local_only` tasks, row text appears only in the caller's own input and inside the delimited data field. Writer A: extend RISK-04 and T3 to the CLI host. M0 can mark it `[M1]`, but it must exist before M1 imports real data.
- Status: open

### F-02-09 S-M0-08 cannot be built from its Reads list

- Severity: medium
- Claim: The slice uses types and APIs from specs it does not cite, and one AC needs training data that no dependency can produce.
- Evidence: S-M0-08 Reads lists SPEC-008, SPEC-009 section 1.1, SPEC-001 section 1.7b and ADR-015. The code needs SPEC-002 (`enforce_privacy`, `Destination`, `OpResult`, `content_id`, `atomic_write_*`), SPEC-003 (`TaskSpec.budget_micro_usd`, `spec_hash`), SPEC-001 section 1.7 (`Project.lock`, `ProjectConfig.budget_total_micro_usd`, the `ProtectedStore` connection) and SPEC-009 section 1.2 (`load_backend` for the worker). REQ-008-26 runs `local-cpu` through `SubprocessRunner`, which needs real `train.parquet` and `val.parquet` files (columns from SPEC-006 section 1.7). S-M0-06 is not a dependency and builds in the same wave. Q-008-2 and Q-008-3 are due "before S-M0-08 starts" and are unanswered. Other gaps: `ledger.show` returns `spent_usd` and `held_usd` with no stated format. `EventDraft` is used but never defined. `refresh` says "no backend call", yet also calls `backend.cancel`. SPEC-008 says one module named `runner.py`, while the worker module is `subledger.jobs.worker`, which is not in the section 1 file list.
- Fix: Writer B. Add the missing Reads, with sections. Add a builder note to write a fixture Parquet pair with the SPEC-006 section 1.7 columns in `tests/jobs/fixtures`. Define `EventDraft`, `LedgerSummary` (6-place strings) and the module list. Change "no backend call" to "no backend call except a best-effort `cancel` for an orphan".
- Status: open

### F-02-10 SPEC-008 contradicts itself on cap-hit errors and orphan detection

- Severity: medium
- Claim: A builder has to pick between conflicting rules in two places.
- Evidence: (a) REQ-008-12: a `budget_cap_hit` job is "reported to callers as `E_BUDGET_EXCEEDED`". REQ-008-19: `wait_job` maps `failed` to `E_JOB_FAILED`. (b) The section 1.6 `refresh` rules need a dead pid *and* a stale heartbeat. The section 4 failure mode says "a live pid with a stale heartbeat" is lost. REQ-008-22 follows the first.
- Fix: Writer B. (a) `wait_job` returns `E_BUDGET_EXCEEDED` when `reason == "budget_cap_hit"` and `E_JOB_FAILED` otherwise, and REQ-008-19 says so. (b) Choose one rule. Recommended: lost if the heartbeat is stale, whatever the pid, because pid reuse makes "alive" unreliable. Update REQ-008-22.
- Status: open

### F-02-11 S-M0-03 has two ambiguous REQs that block a builder

- Severity: medium
- Claim: REQ-003-13 and REQ-003-08 each allow two readings, and one reading makes valid specs fail.
- Evidence: REQ-003-13: "fail ... when `teacher.kind` is `cloud` and the privacy class is `local_only`, or the teacher name is not in `privacy.allow`." If the second clause applies to every teacher kind, then every `local` or `human` teacher on a `local_only` task fails, because REQ-002-24 forces `allow` to be empty for `local_only`. REQ-003-08 and SPEC-003 section 1.3: "a property whose name matches `amount|price|cost|fee|balance|total`" does not say whether the match is a substring search or a full match. A substring rule also hits the injected `$defs/money` property `amount_minor` (type integer) if `$defs` is scanned, and hits `subtotal_count` and similar. REQ-003-19 (`token` substring) rejects ordinary keys such as `max_new_tokens` in `shape_config` or check `params`.
- Fix: Writer B. REQ-003-13: "when `teacher.kind` is `cloud` and (class is `local_only` or `teacher.name` not in `privacy.allow`)". REQ-003-08: give an exact regex (for example `re.search(r"(^|_)(amount|price|cost|fee|balance|total)(_|$)", name)`), and say that the injected `$defs` are exempt. REQ-003-19: match whole key segments (`(^|_)(api_key|secret|token|password|credential)s?($|_)`) and list `max_new_tokens` as a must-pass case in the AC.
- Status: open

### F-02-12 Splits are named `dev` in Writer A's docs and the glossary, `val` in the specs

- Severity: medium
- Claim: The glossary defines "Dev split", while every schema, column and file name uses `val`.
- Evidence: `docs/glossary.md` line 107. `docs/adr/ADR-006-code-decides.md` line 50. `security-privacy.md` section 4.3 and line 270. `docs/risks.md` lines 50, 71 and 83. `training-backends.md` line 99. Against these, SPEC-003 `SplitSpec.val`, SPEC-006 `split ("train"|"val")`, and `val_predictions.parquet` in SPEC-009.
- Fix: Writer A. Use `val` everywhere (the code contract), and add a glossary line "validation (val) split, also called dev". ADR-006 is accepted, so make the change as an erratum note, not a rewrite.
- Status: open

### F-02-13 Error-code spelling and exit codes differ between writers

- Severity: medium
- Claim: Writer A uses lowercase codes (`privacy_refused`, `budget_exceeded`, `approval_required`, `timeout`) and an exit table without code 1. Writer B uses `E_*` codes and adds `INTERNAL = 1`. The brief's exit table has no 1, and the brief requires an ADR for any departure.
- Evidence: `surfaces.md` section 2 exit-code table. `security-privacy.md` section 2 rule 2. `docs/01-outcomes.md`. Against these, SPEC-002 section 1.3 and Q-002-1. No ADR records exit 1.
- Fix: Coordinator. Decide Q-002-1. Recommended: keep exit 1 for uncaught exceptions, which is the Python default anyway, and record it in a short ADR-016 or an amendment to ADR-002. Writer A: replace the lowercase codes with SPEC-002 codes or link to the SPEC-002 table, and add row 1.
- Status: open

### F-02-14 MCP server moved from M0 to M1 without an ADR

- Severity: medium
- Claim: The brief's table says "First class from M0" for "CLI ... plus the MCP server". Both writers deliver only a data manifest in M0 and leave the owner's sign-off open.
- Evidence: Brief §2 table. `plans/roadmap.md` lines 96 and 298 (open question to the owner). `README.md` line 75. PLAN scope. REQ-013-25..28 (manifest only). No ADR.
- Fix: Owner and coordinator. Confirm the deferral in an ADR, or as an amendment to ADR-008 that is accepted. Until then, keep PLAN's "Open items" list showing it as a blocker.
- Status: open

### F-02-15 PLAN promises "no float in any metric value", but `MetricEvent.value` is a float

- Severity: medium
- Claim: The M0 outcome and gate item 6 say no money or metric field is a float. SPEC-008 defines `MetricEvent.value: float`, and REQ-004-18 does not say whether `events.jsonl` is in scope (it only names "JSON file under `runs/`").
- Evidence: PLAN "Outcome" and gate item 6. SPEC-008 section 1.5 `MetricEvent`. REQ-004-18. REQ-007-18 (covers `metrics.json` and `report.json` only).
- Fix: Writer B. Either make `MetricEvent.value` an integer in milli-units (consistent with SPEC-009 hyperparameters), or reword the PLAN and REQ-004-18 to "no float in any money field or any scored metric (`metrics.json`, `report.json`). Training-loss events may be float." Name `.jsonl` explicitly in the scope of REQ-004-18.
- Status: open

### F-02-16 `cost_usd` format and units differ in Writer A's docs

- Severity: low
- Claim: The `surfaces.md` example shows `"cost_usd": "0"`. SPEC-002 requires exactly 6 places (`"0.000000"`), and PLAN gate item 6 checks for that string. `training-backends.md` says `estimate` returns "integer minor units of USD", but the specs use micro-USD.
- Evidence: `docs/architecture/surfaces.md` line 69. `docs/architecture/training-backends.md` line 59 (and line 121 "integer micro-USD, say"). `docs/adr/ADR-004` line 45 ("micro-USD is the proposal"). Against these, SPEC-002 section 1.2 and REQ-002-20.
- Fix: Writer A. Change the example to `"0.000000"`, say micro-USD in `training-backends.md`, and change ADR-004's "proposal" to a pointer to SPEC-002.
- Status: open

### F-02-17 The job cap is enforced by polling, not guaranteed as "hard"

- Severity: medium
- Claim: Brief §5 says "every job has a hard USD cap". REQ-008-12 cancels only after a poll sees `cost >= cap`, so spend can pass the cap by one poll interval or more, and the remaining risk is not named.
- Evidence: SPEC-008 section 1.6 `run_worker` step 3. REQ-008-12. Q-008-1 defers vendor-side limits to M1. In M0 every cost is 0, so there is no M0 impact.
- Fix: Writer B. Add a REQ marked `[M1]`: a paid backend MUST declare `supports_vendor_cap` and pass the job cap to the vendor, or `submit_job` refuses it. Record the poll overshoot in RISK-03 as accepted for M0.
- Status: open

### F-02-18 `enforce_privacy` trusts a plugin's self-declared flag and ignores `requires_network`

- Severity: medium
- Claim: A third-party backend that declares `data_leaves_machine = False` and `requires_network = True` passes the privacy gate for `local_only`.
- Evidence: SPEC-009 section 1.1 `Capabilities` (both fields). SPEC-002 section 1.7 decision table (uses only `data_leaves_machine`). ADR-007 makes backends third-party entry-point packages.
- Fix: Writer B. Treat `requires_network = True` as `data_leaves_machine = None` (refuse) for `local_only` unless the backend is on a core allowlist. Add a row to the REQ-002-22 table and to the SPEC-009 conformance suite. Socket-blocked tests for `local-cpu` already exist in Writer A's plan (`security-privacy.md` line 306). Make that a REQ too.
- Status: open

### F-02-19 The holdout-duplicate quarantine is a membership oracle

- Severity: medium
- Claim: An agent can import a crafted row and read `quarantine_by_reason.holdout_duplicate` to learn whether an input (or group key) is in the holdout. That reveals per-row holdout membership.
- Evidence: SPEC-006 section 1.3 step 7. REQ-006-15. `ImportResult.quarantine_by_reason`. Brief §3.3 (aggregate only).
- Fix: Writer B. Fold `holdout_duplicate` into a generic `excluded` count that also contains other exclusions, or report it only to the human channel. At minimum, record it under RISK-02 as accepted for M0, since M0 data is synthetic.
- Status: open

### F-02-20 The AGPL ban is a three-name list, not a licence check

- Severity: medium
- Claim: Brief §3.6 bans all AGPL dependencies. REQ-001-03 blocks only `pymupdf`, `fitz` and `mupdf`.
- Evidence: SPEC-001 REQ-001-03.
- Fix: Writer B. Add a REQ in S-M0-01: a test reads licence metadata for every package in `uv.lock` (installed environment, `importlib.metadata`) and fails on any AGPL or unknown licence that is not on a reviewed allowlist. Keep the name list as well.
- Status: open

### F-02-21 Constraint 7 (untrusted documents) has no REQ for the teacher path

- Severity: medium
- Claim: The first LLM that reads document text is the teacher (M1 labelling). Only MCP (M1) and the engineer agent (M6) have delimited-field REQs.
- Evidence: REQ-013-30, REQ-011-13. SPEC-011 REQ-011-07 covers only teacher privacy. Brief §3.7.
- Fix: Writer B. Add an `[M1]` REQ to SPEC-011 or SPEC-005: teacher prompts put document text only in a delimited data field with a fresh nonce, and teacher output is accepted only after the `label` checks. Add a planted-injection fixture test.
- Status: open

### F-02-22 Some ACs prove less than their REQ, and some REQs are duplicated

- Severity: low
- Claim: Several tests are tautological or weaker than the rule they claim to prove.
- Evidence: REQ-002-27 and REQ-003-25: the builder generates the snapshot from its own code, so on first build they prove nothing about the spec. They should be checked against the fields listed in the spec. REQ-001-28: "scanning for `protected_home` and `holdout/` strings" does not stop a module that calls `platformdirs` directly. REQ-004-08: the descriptor flag is tested, but the section 1.3 "report MUST say 'judged, not proven'" is not. REQ-004-20 runs `spec_check` "after the flow", which has nothing to do with the flow. Duplicates: REQ-002-23 is a row of REQ-002-22. REQ-003-12 restates REQ-002-24. REQ-002-25 overlaps REQ-002-20.
- Fix: Writer B. The snapshot tests also assert the field list against a literal list typed from the spec. REQ-001-28 also bans imports of `platformdirs` outside `storage/`. Drop REQ-002-23 and REQ-003-12 or merge them, and keep the IDs as "withdrawn". Move the `spec_check` part of REQ-004-20 to the CI job.
- Status: open

### F-02-23 PLAN gate item 9 uses a severity scale the template does not have

- Severity: low
- Claim: The gate says "no open finding with severity above `low`". `docs/templates/review.md` uses blocker/major/minor/nit.
- Evidence: `plans/M0-foundation/PLAN.md` "The M0 gate" item 9. `docs/templates/review.md` "Severity scale".
- Fix: Writer B. Use "no open finding of severity minor or above" (or align the template with critical/high/medium/low). Pick one scale project-wide.
- Status: open

### F-02-24 Budget-cap REQs omit the case where the reservation rounds to 0

- Severity: low
- Claim: "`R = 0` always passes" means a free job is admitted even when the task or project is already overspent after an overrun. This is fine for local jobs, but it is stated as a universal rule.
- Evidence: SPEC-008 section 1.3.
- Fix: Writer B. Limit it to `R = 0 and quote.confidence == "exact"`. Otherwise refuse when `task_remaining < 0`.
- Status: open

### F-02-25 PLAN DAG edge list disagrees with the slice table

- Severity: low
- Claim: The "Edges" line omits 03>06, 03>07, 03>08, 02>05..09 and 04>07, which the table and slice files require.
- Evidence: `plans/M0-foundation/PLAN.md` "Edges:" against the "Depends" column. S-M0-08 Depends lists S-M0-03.
- Fix: Writer B. Generate the edge list from the slice files (`spec_check` can do this) or delete it.
- Status: open

### F-02-26 M0 builds REQs that the S-M0-11 gate does not need

- Severity: medium
- Claim: About 25 M0 REQs prove nothing the gate checks. They enlarge the three slices already flagged as oversized (S-M0-03, 08, 10), and they go against RISK-06 and brief §4 ("prove one task end to end first").
- Evidence: Candidates to move to M1 (none is cited by REQ-004-12..21 or PLAN gate items 1 to 8):
  - S-M0-03: REQ-004-09 (shape plugins), REQ-003-05 (custom plugin), REQ-004-03, REQ-004-07 and REQ-004-08 for the five non-Classify shapes (keep the Classify rows), REQ-003-18 (context paths; the example has `context: []`), REQ-003-23 (history and versioning).
  - S-M0-08: REQ-008-07 (ledger hash chain), REQ-008-06 (8-process reserve race; all M0 costs are 0), REQ-008-10 (overrun), REQ-008-12 (cap hit), REQ-008-26 (detached `SubprocessRunner`, if the gate may use `InlineRunner`; ADR-015 decides).
  - S-M0-06: REQ-006-11 (`group_by`; the example uses `[]`), REQ-006-22 (concurrent imports).
  - S-M0-10: REQ-013-25..28 (MCP manifest, an M1 surface).
  - S-M0-07: REQ-007-19..23 (approval and promotion). Gate item 3 needs only `promote` to refuse smoke evidence *before* the token check. Moving these lets F-02-01 be settled in M1.
- Fix: Coordinator. Move them to `[M1]` with a one-line rationale each. Keep REQ-008-04, 05 and 09 (the reservation rule, constraint 5) and REQ-010-03 (constraint 1) in M0, because they enforce hard constraints even at zero cost. Re-size S-M0-03 and S-M0-08 afterwards.
- Status: open

## Severity scale

| Severity | Meaning |
|---|---|
| blocker (critical) | Breaks a hard constraint, an outcome or a contract. Do not merge. |
| major (high) | A requirement is unmet or a test is missing or wrong. Fix before merge. |
| minor (medium) | Real but small. Fix soon. May merge with a recorded plan. |
| nit (low) | Style or wording. Optional. |

## Verdict

**Ready with fixes.** The specs are close to buildable, and the vectors and contracts are concrete. Before Wave 1 starts:

1. Close F-02-01 (one approval design, no transported token) or defer approval to M1 under F-02-26.
2. Close F-02-02 (lock the gate at holdout lock, protect caps and quota, pin the protected store).
3. Close F-02-03, F-02-04 and F-02-06 (gate REQs that cannot pass or cannot fail).
4. Close F-02-05 (accept ADR-013 and ADR-015 with SPEC-008's departures).
5. Close F-02-07 and F-02-08, and reconcile Writer A's docs (F-02-12, F-02-13, F-02-16).

The medium findings may be fixed in the same pass or recorded with an owner and due date.

## Sign-off

- Reviewer confirms all findings are closed (no `open`): no
- Date closed:
