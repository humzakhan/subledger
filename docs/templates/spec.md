# SPEC-nnn Title

- ID: SPEC-nnn
- Status: draft            <!-- draft | reviewed | accepted | built -->
- Serves: OUT-nn, OUT-nn   <!-- link as [OUT-nn](../01-outcomes.md#out-nn) -->
- Milestone: Mx
- Built by: S-Mx-nn        <!-- M0 specs only; later specs name the milestone -->

## 1 Contract

Exact types and schemas. Pydantic-style class sketches or JSON Schema, enums, error
codes, file layouts, command tables, event types. A builder must not need to guess a
field name, a type or a path.

## 2 Requirements

One testable sentence each. Use MUST or SHOULD. Never renumber.

- **REQ-nnn-nn** `[Mx · S-Mx-nn]` The <thing> MUST <observable behaviour>.

## 3 Acceptance

One AC per REQ at least. Each AC names a test path and a test name
`test_req_<spec>_<req>_<what>`.

- **AC-nnn-nn** `[REQ-nnn-nn]` `tests/<area>/test_<file>.py::test_req_nnn_nn_<what>`

## 4 Failure modes

Link risks as [RISK-nn](../risks.md#risk-nn). Then list spec-specific failures and
what the code does about each.

## 5 Out of scope

What this spec does not cover, and where it goes instead.

## 6 Open questions

- **Q-nnn-n** Question. Owner: <name>. Due: <date or milestone>.
