# R-01 Fable design diagnosis and pre-mortem

- Review: R-01
- Scope: the design at commit `fb7a75d`. Read in full: `plans/planning-brief.md`, `plans/roadmap.md`, `plans/M0-foundation/PLAN.md`, `docs/risks.md`, `docs/architecture/security-privacy.md`, ADR-004, 005, 006, 008, 010, 015, SPEC-004, 007, 008, 011, 012, 014. Read in part: `docs/01-outcomes.md`, SPEC-001, 003, 006.
- Reviewer: design diagnosis and pre-mortem role, Fable 5.2 (fresh context, did not write any reviewed doc)
- Author(s) of the work: project owner (brief) and the planning run (docs, specs, plan)
- Date: 2026-12-21
- Verdict: approve with required fixes
- Serves: OUT-01, OUT-02, OUT-05, OUT-06, SPEC-003, SPEC-004, SPEC-006, SPEC-007, SPEC-008, SPEC-011, SPEC-012, SPEC-014, S-M0-01 to S-M0-12

## Summary

The core idea (big model designs, small model works, code decides) is sound, and the docs are unusually candid about residual risk. Two things must change before any slice starts. First, M0 as planned builds 265 requirements of platform and ends with a synthetic smoke test, which repeats the "platform before proof" failure the brief names. Second, the holdout guarantee does not hold against the agent that will really be used from M0 to M5 (a coding agent with a shell, as the same OS user), and the split design lets that agent work out the holdout rows without touching the protected store. Beyond those, the evaluation design can pass gates that do not predict production, and the labelling numbers behind the presets do not add up. A smaller M0 that ends in one real number is proposed below.

## What was checked

- The design choices, their stated reasons and their fit with the brief's own lessons (section 4).
- Whether each promised guarantee is delivered by a named mechanism in a spec, and at which milestone.
- M0 scope against the M0 gate: which requirements the gate needs.
- Not checked: prose quality, ID and link consistency, SPEC-002, 005, 009, 010 and 013 in detail, the slice files, ADR-001 to 003, 007, 009, 011 to 014. No code exists, so nothing was run.
- Severity uses the scale requested for this review. Mapping to the template: critical = blocker, high = major, medium = minor, low = nit.

## Pre-mortem: December 2027, Subledger failed

Most likely causes, most likely first.

1. **The platform was finished and the proof never came.** M0 took months to deliver 12 slices and a smoke test. M1 then found the contracts did not fit Extract, and the first real number arrived too late to steer anything (F-01-01, F-01-07).
2. **Gates passed and production disagreed.** Random row-level splits, vendor near-duplicates across train and holdout, no confidence intervals and thresholds on point values gave passing reports. Next quarter's transactions scored far lower. It was the synthetic-to-real gap again in a new form (F-01-03).
3. **Nobody had the labels.** "Review about 30 items" met a gate that needs hundreds of holdout rows. Starter models trained on synthetic data did not transfer, as the brief already knew (F-01-04).
4. **The classical rungs won.** Rules, a code parser and TF-IDF met the gate on most presets. The LoRA, adapter and hot-swap machinery (M2) served a narrow band of tasks, and the headline claim "as good as the big one" was never measured because the big model may not see `local_only` data (F-01-05, F-01-11).
5. **The scores were not trusted.** A coding agent with a shell ran every experiment. One leaked holdout, or one honest question ("how do you know it didn't look?"), had no good answer (F-01-02).
6. **Two products, one builder.** An agent-native research harness and a no-code desktop app for accountants, on three platforms, with three cloud backends, seven presets, MCP, model packs and an engineer agent. No accountant touched it before M4 (F-01-09).
7. **Accuracy was the wrong target.** Bookkeepers needed "auto-code 80% with almost no errors, send me the rest". The gate measured mean accuracy over all rows (F-01-06).
8. **The spec froze guesses.** Byte-level requirements written before any real data made each correction a spec change, a test rename and a review round (F-01-16).

## Contested choices

| Choice | Verdict | Finding |
|---|---|---|
| a. Six shapes plus plugin | Change: keep the idea, build two shapes, close the set at M3 | F-01-07 |
| b. Holdout and scorer isolation, same OS user | Change: not honest as headlined; restate, fix the split, stamp the tier | F-01-02 |
| c. M0 scope | Change: too big; see the minimal M0 | F-01-01 |
| d. MCP deferred to M1 | Keep the deferral; change what M0 does instead | F-01-12 |
| e. Presets, starter models, labelling | Change: history import first, drop starter models as a requirement | F-01-04 |
| f. Adapter hot-swap on shared bases | Change: demote to a measured option | F-01-11 |
| g. Detached runner, hash-chained ledger, micro-USD | Runner and ledger: defer. Integer micro-USD: keep | F-01-08, F-01-13 |

## Proposed minimal M0: "one real number"

Five slices, roughly 70 to 80 requirements. It keeps every hard constraint that M0 can really exercise.

1. **Skeleton and contracts.** Envelope, exit codes, Money and micro-USD types, one `enforce_privacy` function with the exit 8 test, `spec_check` limited to REQ, AC and test links.
2. **Task spec loader.** Classify fields only. `Shape` has one value. No plugin hook, no version history.
3. **Data.** A human-run `holdout carve` step (F-01-02), import to Parquet, a sealed store directory. Time-based or group-based split.
4. **Train and predict in process.** `local-cpu` as plain functions with the Backend method signatures, so the interface survives. Rungs: majority class, keyword rules, TF-IDF plus logistic regression.
5. **Scorer, report and CLI.** Every field scored, counts plus basis points, a confidence interval, a baselines table, accuracy at coverage, `evidence` and isolation tier. About nine commands, all `--json`, plus `commands` and `schema`.

The gate:

- CI: the synthetic flow from a clean checkout, labelled smoke; the privacy refusal test.
- Owner-run, not in CI: a real categorisation export from the owner's books, time-based holdout, a report showing each rung against the baselines.
- A fresh coding agent completes the synthetic flow from `subledger commands --json` alone.
- A paper exercise: the statement-to-transactions `task.yaml` and its metric definitions written against the M0 contracts, with every gap listed.

Deferred, each with a trigger: detached worker (first job over about a minute, expected with MLX LoRA in M1); ledger and reservations (first paid backend); entry points, conformance suite and fake backend (second backend); registry and hardware profile (first downloaded model); approval tokens and promotion (first real gate pass); shape plugin (first task that does not fit); MCP (M1).

## Findings

### F-01-01 M0 proves the platform, not the core loop

- Severity: critical
- Claim: M0 builds 265 requirements in 12 slices and its gate is a synthetic smoke test with zero cost and nothing promotable, so most of what it builds is never exercised by a real case.
- Evidence: `PLAN.md` slice table (265 M0 REQs); gate items 2, 3 and 6 (`evidence` smoke, promotion refused, every cost `"0.000000"`); "M0 proves the pipeline. It does not prove a model." The brief's lesson, section 4: "Platform built before proof." RISK-06 lists as a warning sign "M0 slices that do not trace to the S-M0-11 gate"; S-M0-08 (29 REQs), S-M0-09 (23) and S-M0-12 (13) exist to serve backends and spend that M0 does not have. The M0 generator emits six merchant words per label, so the model result carries no information.
- Fix: the owner replaces the M0 plan with the minimal M0 above, moves the first real-data number from M1 into the M0 gate, and defers the listed subsystems with their triggers. Record the change to brief section 11 in an ADR.
- Status: open

### F-01-02 The holdout guarantee is not honest for the agent that will really be used

- Severity: critical
- Claim: From M0 to M5 the agent is a coding agent with a shell as the same OS user, against which the design has no working layer, and the split design lets it identify holdout rows without reading the protected store.
- Evidence: Brief 3.3 and README state "a scorer the big model cannot change" without qualification. `security-privacy.md` 4.5 and SPEC-001 section 4 admit a same-user process can read the files, and place the sandbox at M6 (REQ-011-12) and encryption at "M6 and M4" (SPEC-001 section 5). In M0 the holdout is plain `holdout/<task>/rows.jsonl`, mode 0600, at a predictable `platformdirs` path. SPEC-006 1.4: `bucket(seed, group_key)` with the seed in `task.yaml`; the imported source file stays on disk and `manifest.json` records its name. Anyone holding the source file can recompute the holdout set and its labels. SPEC-007 1.6: `SUBLEDGER_AGENT` is "a convention, not a barrier". The quota is per task and holdout hash, so a new project resets it. The scoring code sits in an environment the same user can edit, and `scorer_version` is `Literal["1"]`.
- Fix: the owner and the SPEC-006 and SPEC-007 authors make four changes. (1) State the guarantee by tier in the brief, README and `doctor`: `convention` (stops honest agents and accidents), `sealed` (labels encrypted, a human unlocks each evaluation), `isolated` (agent runs where the store is not mounted). (2) Carve the holdout in a human-run step before any agent sees the file, with a salt kept in the protected store, and move or seal the source file. (3) Write the isolation tier, and a hash of the scoring and check code, into every `Report` and lineage. A `real` gate pass at `convention` tier with an agent in the loop says so on its first line. (4) Bring `isolated` forward from M6 to M1 for the owner's own use, since Boat sandboxes already exist.
- Status: open

### F-01-03 The evaluation design can pass gates that do not predict production

- Severity: high
- Claim: Splits are random per row, time-based splits are out of scope, near-duplicates may straddle train and holdout, and reports carry no confidence interval, so a passing gate overstates real performance.
- Evidence: SPEC-006 section 5 lists "Stratified splits and time-based splits" as out of scope; section 4 accepts that "the same vendor with different amounts" can sit in train and holdout. SPEC-007 section 5 puts confidence intervals out of scope, while OUT-01 says the report states one. `min_holdout_rows` has no floor (`>= 1`), and `min_cell_size = 10` and `holdout_eval_quota = 20` are placeholders (Q-007-2). The M1 holdouts both come from one owner's books.
- Fix: the SPEC-006 author adds a time-based split (holdout is the latest period) as the default for transaction data, with group-by-vendor as an option reported side by side. The SPEC-007 author adds an interval per gated metric and gates on its lower bound. A preset counts as proven only on at least three unrelated sets of books.
- Status: open

### F-01-04 The labelling numbers do not close, and starter models repeat a known failure

- Severity: high
- Claim: "Review about 30 items" cannot feed a gate, and a starter model trained on synthetic or public data is the approach the brief already saw score 0 of 1,112.
- Evidence: Brief section 2 ("review about 30 items"), section 5 (preset includes a "starter model (trained by the project on synthetic or public data)"), section 4 (synthetic scores did not transfer). With a 15% holdout and `min_cell_size = 10`, 30 labels give about 5 holdout rows; a 40-category chart needs at least 400 holdout rows, so about 2,700 labelled rows. A categorisation label set is each client's own chart of accounts, so a classifier head trained elsewhere does not apply. SPEC-014 section 4 concedes 30 is "not a promise". Active learning and the labelling UI are M4 (SPEC-006 section 5).
- Fix: the owner redefines a preset as importer plus task spec plus checks plus ladder, with past categorised history as the main label source (RISK-12 mitigation 3 becomes the premise). The 30-item review becomes label verification for the holdout. Replace "starter model" with a zero-label baseline (rules plus a pretrained embedding with nearest neighbours) and drop REQ-014-03 as a requirement for a preset.
- Status: open

### F-01-05 The headline comparison with the big model cannot be measured by default

- Severity: high
- Claim: OUT-01 requires the student to score within a margin of the teacher on the real holdout, but real data is `local_only` by default, so a cloud teacher may never see that holdout.
- Evidence: `01-outcomes.md` OUT-01 ("The scorer runs the candidate and the teacher on the same locked holdout"); brief 3.2 and `security-privacy.md` section 2 (cloud teacher refused for `local_only`); REQ-007-28 and roadmap M1 exit 8. No report field shows a trivial or lower-rung baseline either.
- Fix: the owner restates OUT-01 as "meets the gate and beats the stated baselines", with the teacher comparison as an optional line available only on opted-in data. The SPEC-007 author adds a baselines table to every report (majority class, rules, each lower rung).
- Status: open

### F-01-06 The gate has no notion of abstention or coverage

- Severity: high
- Claim: The product routes doubtful rows to review, but the scorer measures only accuracy over all rows, so the gate does not measure the thing a user will rely on.
- Evidence: OUT-01 counter-metric names abstention rate; `security-privacy.md` 5.1 item 6 and REQ-012-08 route to review. SPEC-007 1.2 and SPEC-004 1.3 define no confidence, coverage or selective-accuracy metric, and the Classify output schema allows exactly one field (`label_field`).
- Fix: the SPEC-004 and SPEC-007 authors add a confidence output and gate on accuracy at a stated coverage, with the threshold chosen on the validation split.
- Status: open

### F-01-07 Six shapes are frozen before a second shape is built, and the core is built around Classify

- Severity: high
- Claim: M0 hard-codes seven enum values and five untested ladders, while storage, split and scoring assume one row in and one label out, which Extract, Match and Detect do not satisfy.
- Evidence: REQ-004-01 and REQ-004-03 test that the code equals a table of unbuilt ladders. SPEC-006 step 5 (`row_id` from one input and one label), section 1.4 (split per row) and SPEC-007 1.2 (exact match per row). Extract yields many records per document and needs alignment; bank reconciliation is one-to-many assignment, not "pair to score" (ADR-005 table); Detect scores sets. The owner's hardest prior failure was Extract. SPEC-004 1.5 lets a plugin register metric functions inside the scorer, which conflicts with ADR-006.
- Fix: the owner amends ADR-005. Keep "shape" as the concept and define it by its scoring contract: the unit of evaluation (record, document of records, candidate set), the alignment rule and the per-field comparator. Build Classify in M0 and Extract in M1; the other four stay as roadmap names until a preset needs them, and the set is closed at the M3 review. Drop the plugin hook from M0, and when it arrives keep plugin metric code out of the scorer process's trusted path.
- Status: open

### F-01-08 The detached runner and the hash-chained ledger are over-built for M0, and the chain is weaker than claimed

- Severity: high
- Claim: M0 trains a linear model in seconds at zero cost, yet builds a detached worker with heartbeats and orphan recovery, a three-level reservation ledger with a hash chain, entry-point backends and a conformance suite.
- Evidence: SPEC-008 (29 M0 REQs, including REQ-008-06 with 8 competing processes and REQ-008-22 orphan settlement); `PLAN.md` gate item 6 (all costs zero); ADR-015 already defines `InlineRunner`. The chain has no secret or external anchor (SPEC-008 1.4: `entry_hash` over public fields), so a same-user writer can drop the trigger and recompute every hash; "tamper evidence" (SPEC-008 section 4) holds only against casual edits.
- Fix: the owner defers S-M0-08's runner, the ledger, entry points and the conformance suite to their triggers (see the minimal M0). Keep in M0: integer micro-USD, `reserve_amount` and the privacy check. When the ledger is built, drop the chain or anchor it (a keyed MAC with the key outside the agent's reach).
- Status: open

### F-01-09 The roadmap holds two products and no outside user before M4

- Severity: high
- Claim: The plan serves coding agents and non-technical accountants with different surfaces, and no accountant sees any output until the M4 usability session.
- Evidence: Brief section 2 (three user rows) and section 11 (M4 desktop, M5 Windows and NVIDIA, M6 engineer agent, M7 packs); roadmap M4 exit 3 is the first contact with a non-developer. RISK-09 rates desktop packaging high and high.
- Fix: the owner picks the agent and developer harness as the only product until M3 exits, adds one outside bookkeeper's books (handled by the owner through the CLI) to the M1 exit, and makes M4 conditional on a result from that.
- Status: open

### F-01-10 The planner climbs the ladder on holdout reports

- Severity: medium
- Claim: Rung selection reads holdout results, which is model selection on the holdout and spends the evaluation quota.
- Evidence: SPEC-011 1.1: `RunSummary` is "one finished run, from reports (SPEC-007)" with `evidence` and `primary_bp`; REQ-011-03 climbs on those. `security-privacy.md` 4.3 says diagnosis uses dev.
- Fix: the SPEC-011 author makes the planner read validation metrics only. The holdout is scored once per final candidate.
- Status: open

### F-01-11 Adapter hot-swap rests on a premise the ladders contradict

- Severity: medium
- Claim: A full milestone (M2) is spent on swapping adapters over one shared base, but the ladders use different bases per shape and most likely champions are not generative.
- Evidence: Brief section 9: embeddings, rerankers, LightGBM, OCR models and Qwen3.5 are separate bases; REQ-012-01 assumes one. The work is batch (month-end), so load time matters little. Roadmap M2 exit 3 adds MLX and GGUF conversion parity, a second source of quality drift (RISK-10 warning signs).
- Fix: the owner folds a minimal `predict` runtime (one model per process, loaded on demand, trained and served in the same framework) into M1, and builds hot-swap only if a measured workflow needs it. Use the freed milestone for more real books.
- Status: open

### F-01-12 Deferring MCP is right, but M0 does not test the agent-native claim

- Severity: medium
- Claim: The MCP server correctly waits, yet M0 ships an MCP tool manifest with no consumer and has no test in which an agent drives the CLI.
- Evidence: `PLAN.md` scope ("the MCP tool manifest (data only)"); roadmap M1 exit 7 is the first scripted agent session; brief section 2 says agents are "first class from M0". Coding agents use a shell, so the CLI covers them. The `use` profile needs a runtime that arrives in M2.
- Fix: the owner confirms the deferral, removes the manifest from M0, adds an agent-session test to the M0 gate, and builds `research` in M1 and `use` with the runtime. Reword brief section 2 and OUT-05 to match.
- Status: open

### F-01-13 The no-float rule is stretched from money to metrics

- Severity: medium
- Claim: Banning floats for metrics adds requirements, buys nothing and is the stated reason confidence intervals are missing.
- Evidence: Brief 3.4 bans floats for money only. SPEC-007 1.2, REQ-007-06, REQ-007-16 and REQ-007-18 extend it to metrics; Q-007-4: an interval "needs a method that uses integer arithmetic". `MetricEvent.value` is already a float (SPEC-008 1.5).
- Fix: the SPEC-007 author stores exact counts (numerator and denominator) as the record, derives basis points for gates, and allows floats for intervals. Integer micro-USD stays as is.
- Status: open

### F-01-14 M0 builds an approval ceremony that nothing can use

- Severity: medium
- Claim: Token issue, terminal confirmation and promotion are built in M0, where no run is promotable and the confirmation check is a convention.
- Evidence: REQ-007-19 to REQ-007-24; REQ-004-15 can only test refusal; SPEC-007 section 4 ("An agent with control of a pseudo-terminal could type it").
- Fix: the owner moves approval and promotion to the milestone with the first real gate pass, and designs the human channel then as a separate process the agent cannot drive.
- Status: open

### F-01-15 The design has no model of clients or entities

- Severity: medium
- Claim: A practice has many clients, each with its own chart of accounts and vendors, and nothing says whether a task, a holdout or a champion is per client or shared.
- Evidence: Brief section 5 and SPEC-001 define project, task and dataset with no client or entity key; `ContextSpec` has `chart_of_accounts` per task only (SPEC-003 1.2).
- Fix: the owner decides the unit (one project per set of books is the simplest) and records it in SPEC-001 before M1, with the split grouped by it where data is pooled.
- Status: open

### F-01-16 Requirements fix implementation detail before real data exists

- Severity: medium
- Claim: Many requirements pin file names, call order and test vectors of internals, so each lesson from real data costs a spec change, a test rename and a review.
- Evidence: REQ-008-02 (step order checked with spies), REQ-004-03 (ladder table equality), REQ-004-11 (import list), REQ-007-21 (check order). All specs are `draft` and none was written against real data.
- Fix: the coordinator keeps requirements for observable contracts (envelope, exit codes, refusals, report fields) and moves internal ordering to design notes until a spec is `built`.
- Status: open

## Severity scale

| Severity | Template equivalent | Meaning |
|---|---|---|
| critical | blocker | Breaks a hard constraint, an outcome or a contract. Do not start the build. |
| high | major | A design choice that will likely cause rework or a failed outcome. Fix before the affected slice. |
| medium | minor | Real but smaller. Fix with a recorded plan. |
| low | nit | Optional. |

## Sign-off

- Reviewer confirms all findings are closed (no `open`): no
- Date closed:
