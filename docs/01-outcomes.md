# Outcomes

An outcome is a result a user or agent can observe. Each outcome has an ID that
never changes. Specs say which outcomes they serve (`serves OUT-*`).

Each outcome below has:

- **Definition.** What must be true, in terms a test or an audit can check.
- **How measured.** The instrument. Numeric targets are set in the owning SPEC
  or in a task spec's gate, not here. This file does not invent benchmark
  numbers.
- **Proven at.** The milestone whose exit criteria include the evidence. See
  [../plans/roadmap.md](../plans/roadmap.md).
- **Counter-metric.** What must not get worse while we chase the outcome. A
  gain on the outcome that costs the counter-metric does not count.

| ID | Outcome (short) | Proven at | Main specs |
|---|---|---|---|
| OUT-01 | A small local model beats the baselines on a real holdout and meets its gate | M1 | SPEC-004, SPEC-007 |
| OUT-02 | A new task needs no new core code | M3 | SPEC-003, SPEC-004 |
| OUT-03 | Local first: client data never leaves without opt-in | M0 | SPEC-003, SPEC-009, SPEC-013 |
| OUT-04 | Every promoted model has reproducible lineage | M0 | SPEC-001, SPEC-007, SPEC-010 |
| OUT-05 | Agent native: every capability via CLI `--json` and MCP | M1 | SPEC-002, SPEC-013 |
| OUT-06 | Controlled spend | M3 (arithmetic in M0) | SPEC-008, SPEC-009 |
| OUT-07 | A non-technical user trains a preset in the desktop app | M4 | SPEC-014 |
| OUT-08 | A new training backend is a package | M3 | SPEC-009 |

---

<a id="out-01"></a>

## OUT-01 A small local model beats the baselines on a real holdout

**Definition.** For a task, a model of at most 9B total parameters, running
locally, meets every gate threshold in the task spec on a real (or explicitly
designated) holdout. The gate is **relative to the best baseline** (majority
class, rules and each lower rung) **plus absolute floors**, and each gated metric
is judged on the **lower bound of a confidence interval** (Wilson or bootstrap),
not a point value ([ADR-019](adr/ADR-019-metrics-gates-splits.md)). The scorer
checks every output field, including signs and amounts. The comparison with the
teacher is an extra line in the report, and it applies only where the teacher is
allowed to see the data (not `local_only`). The margin is a field in the task
spec, not a global constant.

**How measured.** The scorer ([SPEC-007](spec/)) runs the candidate and every
baseline on the same locked holdout and writes `metrics.json` and a report. The
report states the isolation tier and scorer code hash, the holdout's origin (real
or designated), its split rule (time-based or grouped by default) and its size,
each gate threshold, each result with its interval, and the baselines table. It
also reports **accuracy at coverage**: accuracy on the rows the model answers at a
stated coverage, with the abstained rows routed to review. The coverage point is
chosen on the dev split, never on the holdout. A model scored only on synthetic
data is labelled `smoke` and does not count.

**Proven at.** M1, by two presets: categorisation on CPU and statement
extraction on MLX, each against a real holdout. A result from one set of books is
labelled as a single-entity result; a preset counts as proven when it has passed
on more than one unrelated set of books (the owner's own, plus the design
partners' from M1). M0 already produces the first real number, measured as
incremental automation over a payee lookup (next paragraph).

**The M0 real-data measure (D16).** The question M0 answers is not "is the model
accurate" but "how much extra automation does the learned candidate add over what a
bookkeeper's own rule already gives". On a time-based holdout from the owner's real
categorisation export, the report compares the candidate with a **train-only
recurring-payee lookup baseline**: for each normalised payee, the account it was
most often coded to in the training period, with a fallback for new payees. Both use the
same frozen dev threshold for evaluation and for prediction. The report states, **per 100
transactions**, the **reviews saved** and the **accepted errors** (rows the rule answers
and gets wrong) for the candidate against the lookup, with repeat and new payees
separated where that is safe. It records whether to ship rules, investigate missing
context or test a higher rung. The claim is limited to this entity and the measured
comparators, not to parity with a large model. **A negative result is valid M0
evidence.** If the candidate adds no reviews saved over the lookup at an acceptable error
rate, M0 is still complete, and the result is recorded as evidence for whether further
model investment is justified.

**Counter-metric.** *Field-level regressions and review load.* A model that
reaches the gate by returning confident wrong values (a flipped sign, a wrong
account) or by abstaining on many rows has not met the outcome. Track per-field
error rate, the share of rows routed to human review, and the gap between holdout
score and the correction rate in use ([RISK-15](risks.md)). Also hold latency and
memory inside the task's `limits`.

---

<a id="out-02"></a>

## OUT-02 Any task expressible as task spec plus shape needs no new core code

**Definition.** Adding a task whose input, output, checks and metric fit one of
a built shape (or a declared custom-shape plugin, once one exists) is a change to a task spec,
a preset package and, if needed, a recipe package. It is not a change to
`subledger` core, the CLI, the MCP server or the scorer.

**How measured.** For each new task or preset, a diff review: count of files
changed under core paths (everything outside `tasks/`, `presets/` and recipe
packages). The target is zero. Measured on every preset added in M1 and M3, and
on a held-out set of tasks drafted in M6.

**Proven at.** M3. A shape is defined by its scoring contract
([ADR-005](adr/ADR-005-six-shapes-custom-plugin.md), amended): Classify is built
in M0, Extract in M1, and the shape set closes at the M3 review. By then the M1
and M3 presets exist across the built shapes (Classify, Extract, and Match and
Detect if their presets are in M3). Transform and Explain have no preset until
later, so M6 (custom tasks) adds evidence for them. M0 gives first evidence: the
Classify example is a spec, not code.

**Counter-metric.** *Spec escape-hatch use and spec size.* If zero core change
is reached only by pushing logic into custom-shape plugins or very large
specs, the outcome is not met. Track how many tasks need a custom-shape plugin,
and the time an engineer needs to write a spec.

---

<a id="out-03"></a>

## OUT-03 Local first: real client data never leaves the machine without explicit per-task opt-in

**Definition.** For a task in privacy class `local_only` (the default for any
real client data), no byte of its data, labels, document text or derived
prompts reaches a cloud backend, a cloud teacher, a remote log or a telemetry
endpoint. The refusal is made in code, returns exit code 8 and error code
`E_PRIVACY_REFUSED`, and does not depend on a warning the user can ignore. Cloud
use needs an explicit opt-in recorded in the task, per task.

**How measured.**

1. Contract tests: every backend and teacher adapter, given a `local_only`
   task, is refused before any network call. A socket-blocking fixture proves
   zero outbound connections from the local backends and from the core.
2. An egress audit in CI: the core, CLI and MCP test suites run with the
   network disabled.
3. A log audit: seeded canary values in fixture data must not appear in any
   log, event stream, error message or MCP result that leaves the local
   boundary.
4. Before M7: a manual review of every outbound call site.

**Proven at.** M0 (the mechanism and the contract tests). Re-proven at M4 for
the desktop app and at M7 by the call-site review.

**Counter-metric.** *False refusals and bypass.* Track refusals on data that is
`public` or opted in (false refusals) and the rate at which users switch a
task's class just to get past a refusal. A privacy rule that blocks legitimate
work gets circumvented.

---

<a id="out-04"></a>

## OUT-04 Every promoted model has reproducible lineage

**Definition.** For every champion, the registry holds: the task spec version
(content hash), dataset version hashes and split seed, recipe and its version,
base model identity and revision, backend and job IDs, JobSpec hash, code
version, scorer version, scores and the approval record. Re-running the recipe
from the lineage on the same data version produces a model whose holdout score
is within the tolerance stated in the recipe.

**How measured.** A reproduction test: rebuild a promoted model's dataset from
hashes and verify byte-identical content hashes. Re-train on `local-cpu` with the
recorded seed and compare scores to the tolerance. A lineage completeness test
fails if any field is missing. `spec_check` rejects a promotion record without
all fields.

**Proven at.** M0, on the Classify example: lineage is recorded for every run and the
reproduction test passes. The first champion (M1) adds the approval audit row.

**Counter-metric.** *Lineage cost.* Track storage per run and the time added
to a run by recording lineage. Reproducibility that nobody can afford to keep
gets switched off.

---

<a id="out-05"></a>

## OUT-05 Agent native: every capability via CLI `--json` and MCP, with stable contracts

**Definition.** Every user-visible capability is available as a CLI command with
`--json` and, where the profile allows, as an MCP tool, both calling the same
core API function. Contracts are stable: result envelope
`{ok, data, warnings, errors:[{code,message,hint}], run_id, job_id, cost_usd}`
on stdout, logs on stderr, defined exit codes, `--dry-run` on costly or
mutating commands, content-hashed IDs with `--idempotency-key`, and
self-description through `subledger commands --json`, `subledger schema <type>`
and `subledger doctor`.

**How measured.**

1. A coverage test lists every core API function and fails if one lacks a CLI
   command (or a documented reason).
2. Schema snapshot tests fail on any breaking change to an envelope or
   exit code without a version bump.
3. **A fresh coding agent completes the Classify flow from
   `subledger commands --json` alone**, with no prior notes and no human text
   parsing. This is part 3 of the M0 gate. From M1 a scripted agent session does the
   same through the MCP server, which exists from M0.
4. For `local_only` tasks, CLI `--json` and MCP output redact row content by
   default (the agent transcript is a remote log).

**Proven at.** M1. M0 delivers the CLI and the MCP server over the same core API, and
proves agent-nativeness through the agent-driven CLI test in the M0 gate
([ADR-020](adr/ADR-020-mcp-server-in-m0.md)). The scripted MCP session is M1.

**Counter-metric.** *Surface drift and agent footguns.* Track differences in
behaviour between CLI and MCP for the same call (target zero), and the number
of agent sessions that needed a human to untangle an ambiguous error. Also
track holdout or budget exposure through any surface (target zero).

---

<a id="out-06"></a>

## OUT-06 Controlled spend: no job exceeds its cap, and estimates are reconciled

**Definition.** Every job has a hard USD cap. The core reserves the vendor quote
plus a 30% buffer before submission and refuses a job whose reservation exceeds
the cap or the remaining task budget (exit code 5). After the job, the ledger
records actual cost and the estimate error. No job's recorded cost exceeds its
cap. A job that approaches its cap is cancelled by the core, not left to the
vendor.

**How measured.**

1. Ledger invariants checked by tests and by a replay of the ledger after
   every run: reserved never below actual; released equals reserved minus
   actual; the sum over jobs never exceeds the task budget.
2. Fault-injection in the conformance suite: a fake vendor that undercounts its
   quote by about 27% (as observed in earlier work), a vendor that bills after
   cancel, and a vendor whose status lags.
3. Estimate error per backend (actual divided by quote) reported by
   `subledger doctor` and run reports.

**Proven at.** M3. M0 gives early evidence only: the reservation arithmetic, the
zero-cost path and the integer micro-USD types. At zero cost no job can approach a
cap, so the cap itself cannot be proven in M0. The full ledger (reservation, hash chain, in-flight cap)
is built at the first paid backend (trigger, ADR-016), and real vendor billing
reconciliation is confirmed when the first cloud backend package is added (M3).

**Counter-metric.** *Over-reservation.* A large buffer can lock budget that
the job never uses, so affordable jobs are refused. Track the ratio of
reserved to actual spend and the number of jobs refused for budget that would
have fit within the cap.

---

<a id="out-07"></a>

## OUT-07 A non-technical user trains a preset end to end in the desktop app, with no code and no API key

**Definition.** A user who is not a developer opens Subledger Desktop, picks a
preset, imports their history (past categorised transactions from their books),
verifies a sample of labels, trains and uses the model, without typing a command, editing a file or entering an API key. All steps work
with local training on supported hardware.

**How measured.** A moderated usability session with testers who are not
developers (for example bookkeepers). Record completion, time per stage,
errors, points where the tester asked for help and the number of items
reviewed. The session plan, the tester count and the pass thresholds are set in
SPEC-014 and recorded before the sessions, not after. Before M4, one or two
design-partner accountants are recruited during M1 and run a CLI-guided trial
(decision D15), and its result decides whether M4 proceeds as planned.

**Proven at.** M4, after the CLI-guided trial with design partners.

**Counter-metric.** *Silent quality loss and trust.* A simple flow must not
hide failures. Track the share of users who promoted a model that failed or
barely passed its gate (target zero: the app blocks promotion on gate
failure), and whether users can say, after the session, what the model will not
do. Also track install size and first-launch time (RISK-09).

---

<a id="out-08"></a>

## OUT-08 A new training backend is a package that passes conformance, with no core change

**Definition.** A training backend is an installable package that registers an
entry point, implements the backend interface (`capabilities`, `estimate`,
`submit`, `status`, `logs`, `cancel`, `fetch_artifacts`), declares
`data_leaves_machine`, and passes the shared conformance suite. Adding it
changes no file in core.

**How measured.**

1. The conformance suite runs against every backend using a fake server and
   recorded HTTP fixtures. CI spends no money.
2. A diff check on the pull request that adds a backend: files changed outside
   the new package and its fixtures must be zero.
3. A "third-party exercise": a backend written from the public docs by someone
   who did not write core, passing conformance with no core change.

**Proven at.** M3, by the first cloud backend package. M0 shows the interface
shape only: train and predict run in process behind the Backend method
signatures, so the interface survives. Entry points, the fake server and the
conformance suite are built at the second backend (named trigger), which is
`local-mlx` in M1.

**Counter-metric.** *Lowest-common-denominator interface.* If conformance forces
every backend to the weakest vendor's feature set, or backends carry
vendor-specific hacks in core, the interface is wrong. Track the number of
optional capabilities declared and the count of vendor names in core code
(target zero).
