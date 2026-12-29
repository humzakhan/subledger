# S-M3-05 Match task, case import and split

- Milestone: M3
- Status: ready
- Sensitive: yes (carve and split)

## Builds

REQ-004-26, REQ-004-27, REQ-006-29 to REQ-006-32.

## Owns

- `src/subledger/shapes/**`, `src/subledger/taskspec/**`, `src/subledger/data/**`
- `tools/synth_match/**`, `tasks/examples/match-transfers/**`
- `tests/shapes/**`, `tests/taskspec/**`, `tests/data/**`, `tests/tools/**`

## Reads

ADR-027, SPEC-004 section 1.4a, SPEC-006 section 1.3a, `tools/synth_classify/`.

## Depends

S-M3-00 (this document set).

## Size

L. Budget: 60 agent minutes.

## Rules for this build

- The owner authorised this build on 2026-12-28. ADR-026 to ADR-028 are proposed; build against them as written.
- You work in your own worktree and branch. Edit only the paths under "Owns". Commit there in small Conventional Commits,
  scope = the slice ID, author = the configured git user, no AI attribution or co-author line. Never push, stash or rebase.
- Run `uv sync --locked --extra train --extra mcp` once, then `uv run --no-sync`. Install or download nothing else.
- Synthetic data only. Do not read `F:/projects/finance-models-data`. Do not use drive D: or WSL.
- Do not weaken a test, a check or the scorer. An unclear requirement goes in the hand-back note.

## Notes for the builder

- Classify behaviour and hashes must not change. Keep the Classify path and add a Match path beside it. Do not add shape
  conditions through the whole importer: group and validate cases in a new module, and return the existing `Validated` type.
- Put the case date in one function that `holdout.py` and `later_import.py` both call.
- Money parsing uses the existing code. A transfer has one negative and one positive leg.
- `tools/synth_match` writes one CSV and is deterministic, with `--out`, `--cases` and `--seed`. It includes tied amounts, records with no
  match, near-miss amounts, links with a gap of several days, and links between two accounts. All names are fictional.
- An existing test may use Match as its example of a shape that is not built. Use Detect there instead.
- Code outside your paths that assumes Classify is a finding for the hand-back note, not an edit.

## Done when

- [ ] Every AC test for the requirements above exists under its given name and passes.
- [ ] The generated file carves with the example task, and a second run gives the same bytes and dataset ID in a new project with the same salt.
- [ ] `pytest tests/shapes tests/taskspec tests/data tests/tools -n 6` passes.
- [ ] `ruff check`, `ruff format --check`, `pyright` and `lint-imports` pass for the owned paths.
