# Data flow

Status: planning, revised 2026-12-21 for decisions D1 to D15. This file describes the target flow. M0 builds a minimal part of it (ADR-016). It describes how a task moves through the system, and
the improve loop that repeats until a model passes. Exact types are in the SPECs.
The commands shown are illustrative. SPEC-013 holds the real names.

Related: [overview.md](overview.md), [security-privacy.md](security-privacy.md),
[training-backends.md](training-backends.md).

## 1. The improve loop

```
                      +--------------------------------------------------+
                      |                                                  |
                      v                                                  |
  profile --> plan --> approve --> label+verify --> train --> score --> diagnose
     ^                                                          |          |
     |                                                          | gate     |
     |                                                          | passed   |
     |                                                          v          |
     |                                                       promote       |
     |                                                          |          |
     |                                                          v          |
  drift <------------ correct <------------------------------ use         |
     |                                                                     |
     +--> new data version --> plan (a new run) <--------------------------+
                                  (gate not passed: climb a rung or fix data)
```

Each pass through the loop is a **run**: one pipeline attempt for a task. A run
contains one or more **jobs** (one backend execution each). An **experiment**
groups runs that are compared.

## 2. Who may do what at each step

"Human" is a person using the desktop app or an interactive CLI. "Engineer" is
the optional engineer agent. "Code" is deterministic Subledger code.

| Step | What happens | Code | Engineer | Human |
|---|---|---|---|---|
| 0 Define | Pick a preset, or draft `task.yaml` | validates | may draft | approves a draft |
| 1 Import | Content-hashed dataset version; split; holdout lock | yes | may start | provides data |
| 2 Profile | Describe the data | yes | reads, within privacy class | reads |
| 3 Plan | Choose rungs, estimate cost | planner (rules) | may propose | reads |
| 4 Approve | Approve a plan that spends money or opts in to cloud (M1 onward) | records | cannot approve | **must approve** |
| 5 Label + verify | Import history as labels, teacher labels the rest, checks reject, humans verify a sample | yes | may configure | verifies a sample (about 30 items to start) |
| 6 Train | Backend job | yes | may start inside budget | - |
| 7 Score | Scorer on the locked holdout | yes | may request | - |
| 8 Diagnose | Read dev-split failures and aggregate metrics, propose a next step | - | yes, autonomously only at tier T2 | reads |
| 9 Promote | Gate result on real evidence, then `model promote` on `/dev/tty` (M1) | checks gate | cannot | **must confirm** |
| 10 Use | Serve predictions, run checks on outputs | yes | - | - |
| 11 Correct | Capture user corrections as labelled data | yes | - | makes corrections |
| 12 Drift | Detect change, propose retraining | yes | may propose | decides |

Two steps need a human for everything else to be trustworthy: approval of the plan
and budget (step 4) and promotion (step 9).

## 3. The steps in detail

### Step 0: define the task

A task is a task spec: `tasks/<name>/task.yaml`, versioned and content-hashed.
It has the name, shape, input and output schemas, context (looked up at run
time, not trained), checks, metric and gate thresholds, limits (`max_params`,
latency, memory), privacy class, optional teacher and `budget_usd`.

- A **preset** supplies a ready spec, checks, recipe, importers
  and review layout hints.
- A **custom task** is drafted by the engineer agent or by hand, validated by the
  task spec loader, and approved by a human before it runs.

Privacy class is set here. The default for real client data is `local_only`.

### Step 1: import and split

```
source files --> importer --> normalised rows --> content-hashed Parquet version
                                                      |
                              dedup by normalised content hash
                                                      |
                              split (salted, human-run carve): train | dev | holdout
                                                      |
                              holdout locked: moved to the protected store
```

- **Content-hashed IDs** make re-import a no-op. `--idempotency-key` is supported.
- **Three splits.** `train` is for training. `dev` is for tuning and diagnosis and
  the engineer agent may read it (within the privacy class). `holdout` is locked.
  The `dev` split exists so diagnosis never needs holdout rows.
- **Near-duplicates stay together.** Rows with the same normalised content hash
  (the same transaction repeated across statements, for example) go to the same
  split, so the holdout does not contain copies of training rows.
- **Time-based or grouped by default.** The holdout is the latest period of the data,
  or groups (vendor near-duplicates) are kept on one side. A random split needs an
  explicit flag and the report says so (ADR-019).
- **A human carves the holdout** in a separate step with a secret salt, before any
  agent sees the data, and the source file is moved or sealed (tier T1, ADR-017).
- **Holdout labels need real ground truth.** Holdout labels come from existing
  ground truth in the user's data (the premise: importing past categorised
  transactions from their books, ADR-019) or from human review. Teacher-only labels are
  not eligible for the holdout unless a human has verified them.
- **Locking.** After the split, the holdout rows and labels are written to the
  protected store. From then on the project directory contains only their
  hashes. Replacing a holdout creates a new holdout version. An old one is never
  edited.

### Step 2: profile

The profiler reads the training data and writes a profile: column types, null
rates, value distributions, format patterns, layout fingerprints (for known
statement layouts), amount ranges and currencies, and detected duplicates.

What the profile may include depends on the privacy class and the reader:

| Level | Contents | Allowed for |
|---|---|---|
| L0 | Schema, counts, rates, pattern shapes (for example `DD/MM/YYYY`, `9999.99`) | Everyone, including an engineer agent on `local_only` data |
| L1 | Masked samples: digits and letters replaced by class symbols, names removed | Local engineer agents; cloud agents only on opt-in |
| L2 | Raw samples | The local user; cloud engineer agents only on explicit opt-in recorded in the task |

### Step 3: plan

The planner is rule-based. Inputs: task spec, data profile and hardware profile.
Output: a plan with an ordered list of rungs to try, the backend for each, the
dataset hashes and split seed, the expected cost and time, and the
privacy-relevant facts (which data would leave the machine, if any).

- The planner starts at the lowest rung the hardware allows and climbs only when
  that rung is saturated. It stops on a plateau across rungs.
- A layout the profiler recognises goes to a **code parser** first. The LLM is
  the fallback.
- `--dry-run` returns the plan and the cost estimate and changes nothing.

### Step 4: approve

A human approves a plan that spends money or opts in to cloud. The approval is
recorded with the plan hash, and if the plan changes it no longer applies. It uses the
same human channel as promotion (`/dev/tty` in the same process, or the desktop dialog),
and **no approval token exists**. Budget increases work the same way. Without approval the
core returns exit code 6 (`E_APPROVAL_REQUIRED`).

In M0 there is no paid backend, so the human who drives the run is the approval: at
isolation tiers T0 and T1 a human drives each run, and an autonomous engineer loop
is allowed only at T2 (from M1).

An engineer agent cannot approve. It can only submit a plan and wait.

### Step 5: label and verify

```
unlabelled rows --> teacher (cloud opt-in | large local model | human review)
                         |
                         v
                    candidate labels
                         |
                    checks (deterministic code)
                         |
            +------------+-------------+
            | pass                      | fail
            v                           v
      accepted label            rejected: relabel, or human queue
            |
      sampled for human review (active learning picks the rows)
```

- **Teacher choice** follows the privacy class. Cloud teachers need a non-`local_only`
  class and an explicit opt-in. Otherwise the largest local model that fits is
  used, then human review.
- **Checks reject** bad labels before training: balance reconciliation, amount
  appears in the source, account exists, tax code valid for the jurisdiction,
  schema valid.
- **Importing history is the premise.** Past categorised transactions from the
  user's books are the main label source. A starter model is optional and
  `smoke`-labelled, and a preset never requires one.
- **Human review** verifies a sample. About 30 items is where review starts, not
  what a gate needs: the holdout comes from history and verified labels, and it has
  to be large enough for a useful interval. The app picks the rows where a
  human label helps most. A teacher that was wrong on reviewed rows is
  down-weighted or replaced.
- **Training inputs must look like production inputs.** The data build renders
  the same kind of input the model will see in use (for example raw PDF text).
  Pre-structured inputs caused a 0.98 synthetic score and 0 of 1,112 correct
  rows on real statements in earlier work.

### Step 6: train

```
plan rung --> JobSpec (base model, method, dataset hash, params, budget cap, privacy class)
                |
        privacy gate --> budget gate (reserve quote + 30%) --> backend.submit
                |
        events.jsonl <-- progress, metric, cost, log, state
                |
        backend.fetch_artifacts --> safetensors + manifest --> convert (MLX or GGUF)
                |
        register candidate in the model registry (not champion)
                |
        reconcile cost (release unused reservation, record the estimate error)
```

In M0 this step is one in-process call behind the Backend signatures, at zero cost, with
the baselines (majority class, keyword rules, TF-IDF with logistic regression). The
reservation, cap watcher and artifact conversion arrive at their triggers
([roadmap](../../plans/roadmap.md)).

Details: [training-backends.md](training-backends.md).

### Step 7: score

The scorer is a separate process. It loads the candidate, runs it on the
holdout inputs, applies the deterministic checks to every output field
(including sign and amount), compares with the teacher baseline and the gate
thresholds, and writes:

- `metrics.json`: aggregate metrics, with a minimum cell size for any breakdown;
- a report: pass or fail for each gate threshold (relative to the best baseline plus
  absolute floors, judged on the lower bound of a confidence interval), a baselines
  table, accuracy at coverage, the holdout's origin (real or designated), split rule
  and size, the `evidence` field (`smoke` or `real`), the isolation tier and the scorer
  code hash;
- an access record in the protected store.

Agents receive aggregate output only. Per-row holdout predictions stay in the
protected store.

A model scored only on synthetic data is labelled `smoke` in the report.

### Step 8: diagnose

Diagnosis uses the `dev` split and aggregate holdout metrics. The planner climbs a
rung only on dev results, never on holdout results:

- Which fields fail? Which input patterns? Which check rejects most outputs?
- Is the problem data (labels wrong, inputs not like production), recipe
  (hyperparameters, prompt template) or capacity (climb a rung)?

The engineer agent (or the planner's rules) proposes the next step: relabel,
change the data build, change a recipe parameter or climb one rung. Each is a
new plan and goes through approval again if cost or privacy changes. The number
of holdout evaluations per candidate lineage is limited (SPEC-007), so the
holdout cannot be fitted by repeated tries.

### Step 9: promote

Promotion makes a candidate the **champion** for the task. It needs:

1. A passing gate result from the scorer for this exact candidate and holdout
   version.
2. Reproducible lineage (data hashes, recipe, backend, scores): OUT-04.
3. `real` (or explicitly designated) evidence. A smoke result is refused.
4. A human confirmation: `subledger model promote` opens `/dev/tty` itself, shows the
   gate summary, the isolation tier and the spec hash, and promotes in the same process.
   No approval token exists. From M4 the desktop confirmation dialog does the same.

The previous champion is retained and can be restored. An agent cannot promote. There is
no promote tool in the MCP server. At tiers T0 and T1 an agent with a shell could open
a pseudo-terminal and type the confirmation (an accepted risk, [RISK-02](../risks.md)).
Tier T2 closes it. Promotion is built in M1. The M0 gate only proves that promoting a
smoke result is refused.

### Step 10: use

The runtime serves the champion. M2 builds a simple batch predict runtime (one
model per process, loaded on demand). Serving several adapters on a shared base is a
measured experiment, not a commitment. Each prediction passes through the task's checks before it is
returned.

| Outcome of a prediction | Result |
|---|---|
| Output valid, checks pass | Returned with its confidence. |
| Output invalid or a check fails | Not returned as an answer. Routed to review (exit code 6, `E_NEEDS_REVIEW`). A code parser may take over where one exists. |
| Document contains instructions | Treated as data. The output still has to pass checks. |

### Step 11: correct

A user correction (or an agent's `submit_correction` through the MCP `use`
profile, which a human can review) is stored as a labelled row in a new,
content-hashed dataset version. In M1 it names a train or dev row ID; any other ID is
queued for a person and not applied (SPEC-006 REQ-006-26). It inherits the task's privacy class. Corrections
never go into the existing holdout. A later holdout version may include
corrected rows if a human marks them as ground truth.

### Step 12: drift

The runtime tracks, per task and per window of use:

- the input profile compared with the training profile (new layouts, new
  vendors, new currencies);
- the check-failure rate and the review-routing rate;
- the correction rate.

When any crosses the threshold in the task spec, Subledger proposes retraining
and starts the loop at step 2 with a new data version. The current champion keeps
serving until a new candidate passes the gate and a human promotes it. Drift
detection uses only local data.

## 4. Job lifecycle

```
          +--------+  reserve  +----------+  submit  +---------+
 request->| queued |---------->| reserved |--------->| running |
          +---+----+           +-----+----+          +----+----+
              | gate refused         | submit fails      |
              v                      v              +----+---------------+
        refused (exit 5 or 8)     failed            |         |          |
                                    ^               v         v          v
                                    |          succeeded   failed    cancelled
                                    |               |         |          |
                                    +-----------reconcile cost (always)--+
```

- `job status | wait | cancel | events` work on any job.
- In M0 jobs run in process behind the same signatures. The detached worker, the ledger
  with reservation and the in-flight cap arrive at their triggers (first job over about a
  minute, first paid backend). See [ADR-015](../adr/ADR-015-job-runner-model.md).
- Reconcile always runs, including for failed and cancelled jobs, because
  vendors bill for them.
- A job near its cap is cancelled by the core. A cap is a hard limit.
- Events are typed: progress, metric, cost, log, state. They go to
  `runs/<id>/events.jsonl` and stream to the CLI, MCP and desktop.

Exact states and transitions: SPEC-008.

## 5. Cost over a run

```
 estimate (vendor quote)  --x 1.30-->  reservation  --> actual cost recorded
        |                                   |                    |
        |                           must fit under the       release =
        |                           job cap and the task     reservation - actual
        |                           budget_usd                 error = actual / quote
        +--- recorded: estimate error per backend (earlier work saw quotes about 27% low)
```

If the reservation does not fit, the core refuses with exit code 5 before any
money is spent.
