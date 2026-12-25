# Docs-as-spec, IDs and document style

Full text of AGENTS.md sections 4, 13, moved here so the always-loaded file stays short. The rules are unchanged. [AGENTS.md](../../AGENTS.md) wins if the two ever disagree.

Read this file when: you write or edit a spec, ADR, slice, review, plan or any document, or you cite or add an ID.

## 4. Docs-as-spec and IDs

The docs are the specification. Code, tests and slices point back to them by ID.
IDs are stable. Never renumber one and never reuse one.

| ID | Meaning | Lives in |
|---|---|---|
| `OUT-nn` | Outcome | `docs/01-outcomes.md` |
| `SPEC-nnn` | Specification | `docs/spec/` |
| `REQ-nnn-nn` | Requirement inside a SPEC (one testable line) | `docs/spec/` |
| `AC-nnn-nn` | Acceptance criterion for a requirement | `docs/spec/` |
| `RISK-nn` | Risk | `docs/risks.md` |
| `ADR-nnn` | Architecture decision | `docs/adr/` |
| `S-Mx-nn` | Slice (a unit of work for one worker) | `plans/M<x>-*/` |
| `R-nn` | Review | `reviews/` |
| `F-nn-nn` | Finding inside a review | `reviews/` |
| `Q-nnn-n` | Open question | the SPEC that owns it |

Rules:

- A requirement is one line and one testable statement. If you cannot test it,
  rewrite it.
- Spec status moves `draft` to `reviewed` to `accepted` to `built`. Do not mark
  a spec `built` until every AC has a passing test.
- Every link to an ID must resolve. `tools/spec_check` (built in S-M0-01) fails
  CI on a REQ without an AC, an AC without a test (from status `built`), a
  slice without a REQ, a dangling link, a RISK without a mitigation and a
  citation of a superseded ADR.
- To change a decision, write a new ADR that supersedes the old one. Do not
  edit an accepted ADR's decision. Fix typos only.
- To change a spec, change the spec first and the code second, in the same
  pull request, with the reason in the description.

## 13. Style for documents and code comments

- Plain, direct English. Short sentences. State what is true and what is
  decided. Say "must" for a rule and "may" for a permission.
- No marketing language. No invented numbers. If you do not have a measurement,
  say so and name how it will be measured.
- Name models as candidates ("candidate: Qwen3.5-4B"). Scores decide, not names.
- An unresolved point goes under "Open questions" with an owner and a due
  milestone. It is never hidden in prose.
- Use the glossary terms exactly.
