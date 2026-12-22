# ADR-012 Docs-as-spec with stable IDs and spec_check

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner (`plans/planning-brief.md`, section 12)
- Serves: OUT-02, OUT-04
- Related: ADR-006, RISK-06

## Context

Most of the work will be done by coding agents working in parallel from written
briefs. They cannot ask a colleague what a document meant. Ambiguous, drifting or
unlinked docs produce code that does not match intent, and reviews that cannot
point at a line. The owner also needs to know what is built, what is tested and
what is only planned.

## Options considered

| Option | For | Against |
|---|---|---|
| A. Docs as the spec, with stable IDs for outcomes, specs, requirements, acceptance criteria, risks, ADRs, slices, reviews, findings and questions, and a tool (`spec_check`) that fails CI on broken links and gaps | Every test traces to a requirement and an outcome. Agents get exact work briefs. Drift is caught by CI | Discipline and tooling cost up front. IDs must never be renumbered |
| B. Free-form docs and tickets | Fast to start | Drift. No traceability |
| C. Issue tracker as the spec | Workflow support | Not versioned with the code, harder for agents to read in context |
| D. Formal methods | Rigour | Out of proportion for this project |

## Decision

Adopt the **docs-as-spec** conventions:

- **Stable IDs, never renumbered or reused:** `OUT-nn`, `SPEC-nnn`, `REQ-nnn-nn`,
  `AC-nnn-nn`, `RISK-nn`, `ADR-nnn`, `S-Mx-nn`, `R-nn`, `F-nn-nn`, `Q-nnn-n`.
- **Test names:** `test_req_<spec>_<req>_<what>`.
- **Spec sections, in order:** header (ID, title, status, serves OUT-*), 1
  Contract, 2 Requirements, 3 Acceptance, 4 Failure modes, 5 Out of scope, 6 Open
  questions.
- **Spec status:** `draft`, `reviewed`, `accepted`, `built`.
- **Slice file sections:** builds (REQ IDs), owns (paths), reads, depends, size,
  team, done when. The slice file is the worker brief.
- **Reviews** are files `reviews/R-nn-<name>.md`. Each finding has severity, claim,
  evidence, fix and a status of fixed, accepted risk or rejected. A rejection needs
  a reason and an accepted risk is added to `docs/risks.md`.
- **`tools/spec_check`** is built in S-M0-01 and fails CI on: a REQ without an AC,
  an AC without a test (from status `built`), a slice without a REQ, a dangling
  link, a RISK without a mitigation and a citation of a superseded ADR.

## Consequences

- Every change to behaviour starts with a change to a spec.
- The planning docs and tooling are a real cost, and RISK-06 (platform before
  proof) applies to the tooling as well: `spec_check` stays small and only checks
  the six rules above until a later ADR adds more.
- ADRs are append-only. To change a decision, write a new ADR that supersedes the
  old one. `spec_check` then fails any document that still cites the superseded
  one.
- Agents quote IDs in commit messages, tests and reviews.

## Amendment (2026-12-21, R-03 F-03-12)

In M0, `spec_check` enforces SC-01 only: every REQ has an AC. The other five
rules (SC-02..SC-06) are deferred to M1, with the trigger "first slice built
after M0". SPEC-001 records the M0 scope. The full rule set above remains the
target.
