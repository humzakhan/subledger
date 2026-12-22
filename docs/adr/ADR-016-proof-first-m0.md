# ADR-016 Proof-first M0 and MCP timing

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner and coordinator (`plans/planning-brief.md` section 14, D1, D9, D14, D15)
- Serves: OUT-01, OUT-05, OUT-06
- Related: ADR-008, ADR-015, ADR-017, ADR-019, RISK-06, R-01 (F-01-01, F-01-08, F-01-11, F-01-12, F-01-14), R-02 (F-02-14, F-02-26)
- Amends: `plans/planning-brief.md` section 11 (M0 and M2 outcomes) and section 2 (MCP "first class from M0")

## Context

The v0.1 plan made M0 a platform: 12 slices and 265 requirements, ending in a
synthetic smoke test with zero cost and nothing promotable. R-01 (F-01-01)
found this repeats the failure the brief names in section 4: platform before
proof. R-02 (F-02-26) found about 25 M0 requirements that the M0 gate does not
exercise. The brief also says agents are first class from M0, yet no M0 slice
builds an MCP server, and the planned MCP manifest has no consumer (F-01-12,
F-02-14).

## Options considered

| Option | For | Against |
|---|---|---|
| A. Keep the 12-slice M0 and the synthetic gate | Everything specified gets built early | Months before the first real number. Most of what is built is never exercised. Contracts are frozen before real data corrects them |
| B. Minimal M0 whose gate includes one real number; defer subsystems with named triggers | The first real result steers the design. Hard constraints that M0 can exercise stay. Less to review | Deferred requirements must be tracked so they are not lost. Some specs are written ahead of the code |
| C. Skip M0 and start with M1 presets | Fastest to a preset | No contracts for agents, privacy or money. Rework later |

## Decision

Take option B.

1. **M0 shrinks to about 6 slices and about 80 to 100 requirements:**
   1. skeleton, envelope, exit codes, money types, privacy refusal (exit 8);
   2. a task-spec loader that validates every shape name but implements Classify
      only, with no plugin hook;
   3. a human-run holdout carve with a secret salt, import, a sealed store, and
      time-based or group-based splits (ADR-017, ADR-019);
   4. in-process train and predict behind the Backend method signatures, with
      baselines for majority class, keyword rules and TF-IDF with logistic
      regression;
   5. scorer and report;
   6. about 9 CLI commands, plus the gate.
2. **The M0 gate has four parts:**
   1. the synthetic flow runs in CI and is labelled `smoke`;
   2. the owner runs a real categorisation export with a time-based holdout, and
      the report shows each rung against the baselines;
   3. a fresh coding agent completes the flow from `subledger commands --json`
      alone;
   4. a paper exercise writes the statement-extraction task against the M0
      contracts and lists every gap.
3. **Deferred requirements are re-tagged, not deleted.** Each carries a milestone
   and a named trigger in its spec and in `plans/roadmap.md`. Examples: the
   ledger hash chain and budget reservation wait for the first paid backend; the
   detached runner waits for the first long job (ADR-015); entry points and the
   conformance suite wait for the second backend; the registry and hardware
   profile wait for the first downloaded model; approval and promotion wait for
   the first real gate pass (ADR-017); the shape plugin waits for the first task
   that does not fit.
4. **MCP stays in M1.** The M0 tool manifest is dropped. M0 proves
   agent-nativeness through gate part 3, where a fresh agent drives the CLI.
   The `research` profile is built in M1, and the `use` profile arrives with the
   runtime (ADR-008).
5. **M2 becomes a simple batch predict runtime.** One model per process, loaded
   on demand. Adapter hot-swap becomes a measured experiment, not a commitment
   (D14, RISK-10).
6. **Outside user.** One or two design-partner accountants are recruited during
   M1, and a CLI-guided trial runs before M4 (D15, RISK-09).

## Consequences

- The hard constraints that M0 can really exercise stay in M0: integer money,
  micro-USD cost values, `enforce_privacy` with exit 8, the 9B cap check and the
  reservation arithmetic. Constraints that need a paid backend or a long job are
  built when their trigger fires.
- The roadmap records every deferral with its trigger. A trigger that fires and is
  ignored is a review finding.
- OUT-05 is proven at M1 when MCP exists. M0 gives the evidence that a fresh
  agent can use the CLI.
- OUT-06 is proven in M0 only as far as the reservation rule and the zero-cost
  path. Real billing reconciliation moves to the first paid backend (M3).
- Specs for deferred parts stay `draft` and are not built until the trigger.
- Reversing this needs a new ADR.

## Amendment (2026-12-22)

[ADR-020](ADR-020-mcp-server-in-m0.md) amends decision 4: the MCP server is built in M0. The owner decided it. The rest of this
ADR, including the gate, stands.
