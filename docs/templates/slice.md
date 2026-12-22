# S-Mx-nn Title

- Milestone: Mx
- Status: planned          <!-- planned | building | in review | done -->

One short paragraph: what this slice delivers and why it sits at this point in the DAG.

## Builds

REQ IDs this slice implements. Every M0 REQ appears in exactly one slice.

- REQ-nnn-nn ...

## Owns

Exact paths this slice may create or edit. No other slice owns any of them.

- `src/subledger/<module>/**`
- `tests/<module>/**`

## Reads

Specs, ADRs and code this slice reads but does not change.

- docs/spec/SPEC-nnn-<title>.md

## Depends

Slices that must be merged first.

- S-Mx-nn

## Size

S or M. Split anything larger.

## Team

- Build: Sonnet 5.5
- Slice review: Sonnet
- Gate: Opus

## Done when

Checkable items. Each can be answered yes or no by running a command or reading a file.

- [ ] Every AC for the REQs above passes: `pytest tests/<module> -q`.
- [ ] `ruff check`, `pyright` (strict) and `python -m tools.spec_check` pass.
- [ ] Only paths listed under Owns changed.
