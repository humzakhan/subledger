# S-M3-11 Agent session and GPU smoke

- Milestone: M3
- Status: waits for its dependencies
- Sensitive: no

## Builds

REQ-015-60 and REQ-015-61.

## Owns

- `tests/e2e/**`, `tools/agent_session/**`, `README.md`
- `plans/match-and-pipelines/AGENT-SESSION.md`

## Reads

SPEC-015 section 1.11, SPEC-013.

## Depends

S-M3-04, S-M3-08, S-M3-10. S-M3-09 is not needed.

## Size

M. Budget: 45 agent minutes.

## Rules for this build

- The owner authorised this build on 2026-12-28. ADR-026 to ADR-028 are proposed; build against them as written.
- You work in your own worktree and branch. Edit only the paths under "Owns". Commit there in small Conventional Commits,
  scope = the slice ID, author = the configured git user, no AI attribution or co-author line. Never push, stash or rebase.
- Synthetic data only. Do not read `F:/projects/finance-models-data`. Do not use drive D: or WSL. No cloud job and no spending.
- Do not weaken a test, a check or the scorer. An unclear requirement goes in the hand-back note.

## Notes for the builder

- The scripted test starts the real MCP server and calls only its tools. It takes every name it uses from a tool answer.
- The live session runs one Claude agent with only the Subledger MCP tools: no shell, no file reader and no repo access.
  Record the goal, the tool calls, the number of tries, what confused it and the result. Record a failure as a failure.
- The agent must be able to supply a pipeline file with those tools. If it cannot, report the gap before you build around it.
- Run one GPU pipeline with `train.pair_reranker@1` and one with `train.lora@1`, one at a time, and record time and peak memory.

## Done when

- [ ] Every AC test of the requirements above exists under its given name and passes.
- [ ] `pytest tests/e2e -n 3 -m "not gpu"` passes.
- [ ] `ruff check`, `ruff format --check`, `pyright`, `lint-imports` and `spec_check` pass.
