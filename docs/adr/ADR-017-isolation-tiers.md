# ADR-017 Isolation tiers and the single approval design

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner and coordinator (`plans/planning-brief.md` section 14, D2, D3, D10)
- Serves: OUT-01, OUT-03, OUT-04
- Related: R-03 (F-03-02, F-03-03, F-03-06, F-03-07, F-03-10), ADR-006, ADR-008, ADR-019, RISK-02, RISK-04, R-01 (F-01-02, F-01-14), R-02 (F-02-01, F-02-02, F-02-08, F-02-19)
- Amends: ADR-006 (consequences: the protection claim and the approval token)

## Context

ADR-006 says the scorer, holdout and ledger are outside anything the engineer
agent can write to, and that promotion needs a human approval token that agents
never hold. Two reviews found the claims stronger than the mechanisms.

- From M0 to M5 the agent that is really used is a coding agent with a shell, as
  the same OS user. Against it, file modes and a separate process do not stop
  reads or edits (F-01-02). A holdout carved from a source file the agent can
  still read can be recomputed by that agent.
- Gate thresholds, budgets, quota and the protected-store path sat in files or
  environment variables the agent can edit (F-02-02).
- Two different approval designs existed, and a bearer token carried to a
  non-interactive command is a token an agent can hold (F-02-01).
- The CLI host transcript has the same exposure as the MCP host (F-02-08).

## Options considered

| Option | For | Against |
|---|---|---|
| A. Keep the single claim ("the agent cannot change the scorer") | Simple message | Not true against a same-user shell. A false guarantee destroys trust in every score |
| B. State the guarantee by tier; stamp the tier on every report; autonomous loops only at the isolated tier | Honest. Each tier has a clear meaning and a test. The owner can climb tiers as needed | More concepts. Tier T2 needs an isolation environment |
| C. Require full isolation from M0 | Strongest | Blocks M0. Heavy before proof (RISK-06) |

For approval: (i) a signed token carried by a flag, (ii) one human-only command
that reads `/dev/tty` and promotes in the same process. Option (i) lets the token
travel to whoever runs the command; option (ii) keeps no token.

## Decision

### Isolation tiers

| Tier | Name | What it means | Guarantee |
|---|---|---|---|
| T0 | convention | Rules and defaults only | Stops accidents and honest agents. Does not stop an agent that reads files or edits code |
| T1 | sealed | The holdout is carved by a human in a separate step with a **secret salt** kept in the protected store. The source file is moved or sealed. The protected store is outside the project directory, bound to the project root by an owner-controlled binding outside project configuration. The gate, metric and split are frozen into the protected store at lock. Budget and quota are kept out of `project.toml`. Holdout membership is not queryable | An agent that uses only Subledger's interfaces cannot read or alter the holdout or the thresholds. A shell as the same user can still read the files |
| T2 | isolated | The scorer and the holdout run under a separate OS user, container or VM. The agent runs where the store is not mounted | Holds against a shell-capable agent. Arrives in M1 |

Rules:

1. **Every report stamps its tier** and the scorer code hash. A `real` gate pass at
   T0 or T1 with an agent in the loop says so on its first line.
2. **An autonomous engineer loop runs only at T2.** At T0 and T1 a human drives
   each run.
3. **Holdout membership is not queryable.** No counter or error, such as a
   duplicate-in-holdout count, may reveal whether an input is in the holdout.
4. **Store identity.** An owner-controlled root-to-store binding, kept at a fixed
   location outside project configuration, is created at `project init` and only
   opened afterwards. A different `project_id`, path or environment override, or a
   missing store, fails closed (see Amendment, R-03).
5. **Locked gate.** `holdout lock` copies the gate, metric and split into the
   protected store. Scoring uses the locked values and refuses if `task.yaml`
   has changed since the lock. Changing a gate means locking a new holdout
   version.

### One approval design

`subledger model promote` opens `/dev/tty` itself (not stdin), shows the gate
summary and the spec hash, reads a typed confirmation, and promotes **in the same
process**. **No approval token ever exists.** A hashed approval row is kept only
as an audit record. Budget increases use the same mechanism. Without a terminal
the command refuses with exit 6 (`E_APPROVAL_REQUIRED`).

- Promotion is built in M1, when the first real gate pass exists. The M0 gate
  only proves that promoting a smoke result is refused.
- The **pty bypass** (an agent allocating a pseudo-terminal with a tool such as
  `script`) is an **accepted risk at T0 and T1** and is **closed at T2**, where
  the agent cannot reach the same user's terminal and the desktop dialog (M4) is
  a separate process.

### Agent transcript is a remote log (D10)

For `local_only` tasks, CLI `--json` output redacts row content by default, as
the MCP server does. Row text appears only in the caller's own input and inside a
delimited untrusted data field. A human sets `expose_to_host` in the protected
config to allow more. Teacher prompts are hardened against injected text.

## Consequences

- ADR-006's claim is restated by tier. Where ADR-006 mentions a human approval
  token, read "the single approval design above".
- `doctor` and every report print the tier. Documentation states the guarantee
  for the tier in force.
- The carve step is a human action before any agent sees the data. It adds a step
  to M0.
- T2 needs an isolation environment (a Boat sandbox, container or separate OS
  user). The owner already has Boat, so T2 is built in M1 for the owner's use.
- Same-user isolation before T2 and the pty bypass are recorded as accepted risks
  under RISK-02.
- Specs SPEC-001, SPEC-006, SPEC-007, SPEC-008 and SPEC-013 follow this ADR where
  they differ.

## Amendment (D16, 2026-12-21)

R-03 found that several T1 claims were not yet backed by a mechanism. The decisions
above stand. These rules make them consistent with
`docs/architecture/security-privacy.md` sections 4.7 and 6.1.

1. **Membership oracle (F-03-06).** Post-lock agent imports are removed from M0, or
   are a human-only workflow outside the agent surface. Imports must not reveal
   holdout membership through counts, dataset identity or visible rows. Every new
   disclosed evaluation, including a failed gate that returns metrics, is charged
   atomically before release. Replaying a protected score is not charged twice.
2. **Store binding (F-03-07).** The project root is bound to its store by a binding
   outside project configuration. Create and open are separate operations. Missing or
   mismatched state fails closed. Relocation is a human step.
3. **Privacy bound at carve (F-03-03).** Task, project, dataset, run and effective
   privacy class are bound at the carve. An inconsistent binding is refused before any
   import, training, evaluation, prediction or report disclosure. Relaxing a class
   needs protected consent through the human channel.
4. **CLI output and `expose_to_host` (F-03-02).** The default CLI returns a typed local
   result reference and redacted counts, on success and on failure, on both streams.
   `expose_to_host` is not a flag. It does not exist in M0, and later needs protected
   human consent.
5. **Promotion receipt (F-03-10).** Promotion is bound to a protected evaluation receipt
   (project, task, holdout, scorer, report body, serving artifact digest, decision
   threshold), revalidated before the champion is committed and loaded. At T2 only the
   human-side process holds promotion authority. Built in M1. The receipt inputs are
   defined now.
