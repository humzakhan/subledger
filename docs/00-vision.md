# Vision

Status: planning. This is the picture of Subledger in two to three years. It is
a direction, not a commitment. The commitments are in
[01-outcomes.md](01-outcomes.md) and [../plans/roadmap.md](../plans/roadmap.md).

## The one-paragraph version

A bookkeeper opens Subledger Desktop, picks "Transaction categorisation", points
it at last year's ledger export, reviews about 30 items the app is unsure about
and clicks Train. An hour later a small model that runs on the same laptop
categorises new transactions as well as a large cloud model did on a test the
bookkeeper's own data supplied. No data left the machine. The bookkeeper never
saw an API key. An accountant's coding agent can do the same thing through the
command line or MCP. A developer who needs a task nobody has built asks the
engineer agent to draft one, and the same code that decides quality for presets
decides it for the new task.

## Principles carried through every year

1. **The big model designs, the small model works, and code decides.**
2. **Local first.** Client data stays on the machine by default
   ([OUT-03](01-outcomes.md)).
3. **Real data decides.** No model is "done" on synthetic scores.
4. **Prove one task end to end before adding a platform.** Heavy infrastructure
   came before a working model in earlier work. It will not here.
5. **One core, many surfaces.** A capability exists once, in the core API, and
   every surface exposes it.

## 1. The desktop app with presets (M4)

Subledger Desktop is for accountants, bookkeepers and small businesses. These
users do not write code and do not have an API key.

- **Preset gallery.** Each preset is a packaged common task: a task spec, checks,
  a recipe, a starter model trained by the project on synthetic or public data,
  importers and review-layout hints. Day-one presets: statement to
  transactions, and transaction categorisation. Later: bank reconciliation,
  invoice and receipt extraction, sales tax code (GST, QST, HST, US),
  duplicate payments and vendor cleanup.
- **Import.** Drop in a CSV, a bank export or PDFs. The app profiles the data and
  tells the user in plain words what it found.
- **Review about 30 items.** The app chooses the items where a human label helps
  most (active learning) and shows them in a layout fitted to the task. Checks
  run on every label.
- **Train and use.** The planner picks the cheapest rung that can pass the gate,
  shows the cost (zero for local training) and asks for approval. After a
  passing score and the user's approval, the model becomes the champion and
  serves predictions. Corrections feed the next training round.
- **Hardware aware.** The app knows whether the machine is Apple silicon, NVIDIA
  or CPU only, and only offers what the machine can do.

The first release is Mac only. Windows, NVIDIA and CPU-only support follow in M5.

## 2. Agents using Subledger through MCP (from M1)

Coding agents and desktop assistants are first-class users.

- One MCP server with two profiles. The `use` profile lets an agent run a
  trained model and submit corrections. The `research` profile lets an agent
  plan, run and read reports for a task.
- Every capability is also a CLI command with `--json` output, stable error
  codes and exit codes, so a script and an agent behave the same way.
- Agents never see holdout labels, cannot promote a model and cannot raise a
  budget. Document text comes back in a delimited data field so a hostile
  document cannot give an agent orders.

The aim: an accountant tells their assistant "classify this month's
transactions", and the assistant calls the local model, gets checked answers,
and routes the doubtful rows to the accountant.

## 3. The custom-task engineer (M6)

For a task no preset covers, the engineer agent turns plain English into a task
spec.

- The user (or a developer) describes the task: "match supplier invoices to
  purchase orders, allowing for partial deliveries".
- The engineer agent drafts the spec, asks which of the six shapes fits, proposes
  checks, picks a starting rung on the ladder, estimates cost, runs
  experiments inside a budget and permissions sandbox, and diagnoses
  failures.
- It uses the user's own API key (bring your own key). It sees only what the
  privacy class allows. It cannot touch the holdout, the scorer or the budget
  ledger, and it cannot promote.
- If none of the six shapes fits, a declared custom-shape plugin is the escape
  hatch. It is flagged as unvetted until reviewed.

The success test: an accounting task that can be written as a task spec plus a
shape needs no new core code ([OUT-02](01-outcomes.md)).

## 4. A model-pack ecosystem (M7 and after)

A model pack is a distributable bundle of adapter weights, the task spec,
scores, the recipe and lineage. It contains no data.

- Export a trained model, share it, import it elsewhere. On import the registry
  checks the base model's licence, the checksum and the lineage, and the user
  re-scores it on their own holdout before adopting it. A pack's published
  score is a claim. The importing user's holdout is the evidence.
- Community presets: a task spec, checks, a recipe, importers and a starter
  pack, published as a package. Presets are reviewed before they join the
  official gallery.
- Backends follow the same pattern: a new training backend is a package that
  passes the conformance suite, with no core change ([OUT-08](01-outcomes.md)).

## What Subledger will deliberately never be

- **Not an accounting system or a ledger of record.** It does not post entries,
  file returns or hold the books. It produces suggestions and checked outputs
  that another system or a person acts on.
- **Not an unsupervised decision maker.** Doubtful outputs go to a human. A model
  is promoted only by a human approval, and outputs that fail checks are not
  returned as answers.
- **Not tax or audit advice.** Checks encode rules the user selects (for example
  a jurisdiction's tax codes). They do not guarantee compliance.
- **Not a cloud service that holds client data.** There is no hosted Subledger
  and no telemetry of client data. Cloud use is a per-task opt-in to the user's
  own vendor accounts.
- **Not a general fine-tuning platform.** It targets accounting tasks that fit
  the six shapes. It is not a place to train arbitrary chat models.
- **Not a large-model product.** Every model is at most 9B total parameters
  ([ADR-010](adr/ADR-010-9b-parameter-cap-qwen35.md)).
- **Not a self-grading system.** The model, or the agent that trains it, never
  writes its own scorer, holdout or thresholds.
- **Not a numbers engine for language models.** Models never add, convert or
  round. Code does.

## How the outcomes map to the milestones

| Outcome | Short form | Proven at | Evidence arrives first at |
|---|---|---|---|
| [OUT-01](01-outcomes.md) | Small local model meets the gate on real holdout | M1 | M0 (smoke test only) |
| [OUT-02](01-outcomes.md) | New task needs no new core code | M3 | M0 (Classify example) |
| [OUT-03](01-outcomes.md) | Local first | M0 | M0 |
| [OUT-04](01-outcomes.md) | Reproducible lineage | M0 | M0 |
| [OUT-05](01-outcomes.md) | Agent native | M1 | M0 (CLI) |
| [OUT-06](01-outcomes.md) | Controlled spend | M0 | M0 |
| [OUT-07](01-outcomes.md) | Non-technical user trains a preset | M4 | M1 (CLI) |
| [OUT-08](01-outcomes.md) | New backend is a package | M3 | M0 (local-cpu) |

Milestone detail, exit criteria and dependencies are in
[../plans/roadmap.md](../plans/roadmap.md).

## What could make this vision wrong

- The six shapes may not cover real accounting work ([RISK-07](risks.md)).
- Synthetic starter models may not transfer to real data ([RISK-01](risks.md)).
- Labelling real data may cost more user time than the design assumes
  ([RISK-12](risks.md)).
- A desktop app that bundles Python and downloads training runtimes may be too
  large or too fragile ([RISK-09](risks.md)).

The plan answers each by measuring early: M0 and M1 are built to find out
cheaply.
