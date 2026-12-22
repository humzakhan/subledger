# Hand-back template

Copy this into your final message and the pull request description. Fill every
section. Write "none" when there is nothing to report; do not delete a section.

```
## Slice
S-M0-nn <title>, branch <name>, head <commit sha>

## REQ to test map
| REQ | Test (file::name) | Written failing first? |
|---|---|---|
| REQ-001-07 | tests/storage/test_runs.py::test_req_001_07_run_id_is_generated_once | yes |

## Done when (quote the evidence for each line)
- [x] <line from the slice file>: <command and the last lines of its output, or the test name>

## Checks run (real commands, real output)
- `uv run python -m tools.check` -> <result: one line per job>
- `uv run ruff check` -> <result>
- `uv run pyright` -> <result>
- `uv run lint-imports` -> <result>
- `uv run pytest` -> <result: N passed, M skipped (why)>
- `uv run python -m tools.spec_check` -> <result>
- Not run: <anything skipped, and why>

## Spec ambiguities or errors found
- <SPEC/REQ id>: <what is unclear, what you assumed, what you did not build>

## Changes needed outside Owns
- <path>: <change needed, why, which slice or the coordinator owns it>

## Time
Started <hh:mm>, finished <hh:mm>, actual elapsed <n> minutes (slice budget <N> minutes).
```
