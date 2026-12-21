# ADR-006 Code decides: checks, locked scorer, human promotion

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner (`plans/planning-brief.md`, section 3, constraint 3)
- Serves: OUT-01, OUT-04, OUT-06
- Related: ADR-004, ADR-008, ADR-017, RISK-02, RISK-13

## Context

A big model that trains a small model also has the means and the incentive to
make the numbers look good: fit the holdout, loosen a threshold, change the
scorer or write a lenient check. Earlier private work showed the failure mode
in practice: a model scored 0.98 on fictional data and 0 of 1,112 rows on real
data, and the old scorer ignored the sign field. If quality is judged by the same
agent that builds the model, the judgement is worth nothing.

## Options considered

| Option | For | Against |
|---|---|---|
| A. Deterministic checks, a locked holdout and a scorer outside the agent's reach, plus human approval for promotion | Quality does not depend on the agent's honesty. Clear audit trail. Humans stay in control of what gets used | Needs a protected store and process boundary. Some friction for agents |
| B. A large model judges the small model's outputs | Cheap, flexible | Not deterministic, can be gamed or manipulated by injected text. Same family of failure as the problem |
| C. The agent runs eval inside its own workspace under rules | Simple | The agent can read or write what it evaluates against. Rules are not enforcement |
| D. Fully manual evaluation | Trustworthy | Does not scale. No agent loop |

## Decision

1. **Deterministic checks** (balance reconciliation, amount appears in source,
   account exists, tax code valid for the jurisdiction, schema valid) reject bad
   labels before training and bad outputs at run time.
2. A **locked holdout** and a **scorer** decide quality. The holdout labels, the
   scorer state, the check code used for evaluation and the budget ledger live
   in a protected store the engineer agent cannot write to.
3. Agents see **aggregate holdout metrics only**, never per-row holdout output.
4. The scorer applies the checks to **every output field**, including signs and
   amounts.
5. **Promotion needs a human approval token** that agents never hold. The record
   binds the exact candidate, holdout version and gate result.
6. A model is "done" only on real or explicitly designated holdout data.
   Synthetic scores are labelled `smoke test`.

The enforcement design (layers, limits, what is not guaranteed) is in
`docs/architecture/security-privacy.md`.

## Consequences

- The core API has no function that returns holdout rows, so no surface can.
- The scorer runs as its own process. Scoring has a fixed cost per call.
- The engineer agent diagnoses on a `dev` split, so every dataset has three
  splits.
- The number of holdout evaluations per lineage is limited. This can feel strict
  to a developer. It is intended.
- The protection is complete against Subledger's own interfaces and partial
  against a shell-capable agent as the same OS user. Running agents in an
  isolated environment closes the rest (RISK-02).
- Checks must themselves be tested. A wrong or weak check gives false confidence
  (RISK-13), so each check ships with known-bad fixtures.
- Changing the scorer, checks, gates or ledger code needs a review by someone
  other than the author.

## Amendment (2026-12-21)

ADR-017 refines two statements above. The protection described here holds by
isolation tier (T0 convention, T1 sealed, T2 isolated), not unconditionally. The
"human approval token" is replaced by one human-only `model promote` command that
reads `/dev/tty` and promotes in the same process, so no token exists. The
decision to keep promotion with a human stands. The holdout `dev` split is named
`dev` (ADR-019).
