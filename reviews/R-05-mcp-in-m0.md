# R-05 MCP in M0

- Review: R-05
- Scope: `git diff origin/main...origin/docs/mcp-in-m0` at head `29344ab` (merge base `cb8f100`), 20 files, docs only: ADR-020, the amendments to ADR-008 and ADR-016, SPEC-013 (section 1.9, REQ-013-25 to REQ-013-32), SPEC-001 (sections 1.1, 1.2, 1.4), SPEC-008, S-M0-15, S-M0-01, S-M0-10, PLAN.md, the roadmap, the planning brief and the overview docs
- Reviewer: independent review sub-agent, Claude Fable 5.2 (owner-explicit review override). Not the author.
- Author(s) of the work: Claude Code (MCP spec writer), commits `42a9717`, `cdf1b53`, `29344ab`
- Date: 2026-12-22
- Verdict: approve with required fixes
- Serves: OUT-03, OUT-05, SPEC-013, SPEC-001, S-M0-15

## Summary

The change moves the MCP server into M0 without weakening a MUST, privacy, holdout or budget rule in the text. The tool table matches the nine M0 operations minus `model.promote`, the IDs are unique and the M0 count of 113 holds. Three gaps must be fixed before S-M0-15 builds: the server has no tested rule that rejects an argument outside a tool's input list (so `budget_usd` can reach `project.init`), the launcher that replaces the `subledger` script has no requirement or test, and the parallel-lanes override conflicts with AGENTS.md section 5. Six smaller findings are recorded. No blocker.

## What was checked

Checked, by reading the diff and with `grep` and `git` only:

- The tool table against the M0 command table (SPEC-013 section 1.3): nine operations, eight tools, `model.promote` excluded. `approval.issue` and `ledger.show` are excluded and do not exist in M0.
- Tool names and input field names against `FORBIDDEN_WORDS`: no match.
- Result types for leaks: `ImportResult` (totals only), `RunStartResult` (dev only), `ReportRef`, `PredictSummary`, `Report` (REQ-007-05: no class name, no row field), `DoctorReport`.
- `project_init` inputs (`{path, name?}`), the real-carve refusal (REQ-006-25, REQ-013-29) and the error rule (REQ-013-31).
- REQ and AC line format against the pattern in `tools/spec_check/__init__.py` on `origin/main`. Duplicate REQ and AC IDs: none. M0 tags: 113 (17, 13, 22, 18, 13, 12, 7, 3, 8). AC test names match the words in S-M0-15 "Builds".
- The deferred count: 145 minus the four re-tagged requirements that carried a `Trigger:` note (REQ-013-25 to REQ-013-28) is 141.
- S-M0-15 ownership exceptions against `pyproject.toml`, `tests/repo/test_core_only.py:71`, `tools/check.py` and `tools/licence_scan.py` on `origin/main`.
- `uv.lock` on `origin/main` resolves for `sys_platform == 'linux'` only, so the `mcp` extra adds no Windows-only package that the licence scan could not read (R-03 F-03-12 does not return).
- The S-M0-10 notes against `origin/slice/S-M0-10`: the `local_only` projection is already in the handlers (`api/predict.py`, `api/evaluation.py`), and `CommandSpec.mcp_tool` already exists (`api/models.py:205`, set to `None` in `api/catalog.py:89`). Both new notes are small and justified.
- The docs branch merges into `origin/main` (`e92ce30`) without conflict (`git merge-tree`).
- The amendments to ADR-008 and ADR-016 add a pointer and leave the decision text unchanged.

Not checked:

- No project code, test, `spec_check` or `tools.check` was run (host policy). Relative links were not resolved by a tool.
- The licence and dependency tree of the `mcp` package were not verified at the source. The slice makes the builder do it on the lock day.
- The behaviour of the MCP SDK (input validation, exception text) was not verified.
- Files outside the diff were read only where a finding needed them.

## Findings

### F-05-01 No rule rejects a tool argument outside the tool's input list

- Severity: major
- Claim: An MCP call `project_init {path, budget_usd}` can set the budget, because the server skips SDK input validation and the operation's request type accepts the field, and no requirement or server test forbids it.
- Evidence: SPEC-013 section 1.9 server rules: "The server does not use SDK input validation". REQ-013-25 says the tool "MUST NOT accept `budget_usd`, `eval_quota` or `min_cell_size`", but its AC is the static manifest test `tests/surfaces/test_mcp_manifest.py::test_req_013_25_tool_list_and_profiles`. The `project.init` request has the field: `origin/slice/S-M0-10:src/subledger/api/models.py:52` (`budget_usd: str | None`) and `api/project.py:18` writes it to the controls. This is the budget rule of ADR-008 and REQ-001-32.
- Fix: The spec writer adds one requirement and its AC, for example `REQ-013-37 [M0 · S-M0-15]`: "The MCP server MUST reject a call that holds an argument not in the tool's input fields in `TOOLS` with `E_VALIDATION` that names the argument only, and MUST NOT call the operation." AC: `tests/surfaces/test_mcp_server.py::test_req_013_37_unknown_arguments_rejected`, which sends `budget_usd`, `eval_quota` and `min_cell_size` to `project_init` and checks the protected controls. Update S-M0-15 "Builds" and the counts in PLAN.md.
- Status: fixed in 6bed64d

### F-05-02 The launcher has no requirement and no test

- Severity: major
- Claim: S-M0-15 points the `subledger` script at `subledger.surfaces.launcher:main`, and no REQ covers the launcher, so a top-level `mcp` import there breaks every CLI command on a core-only install and no check fails.
- Evidence: SPEC-013 section 1.9 "Launcher" states three behaviours (pass every other argument list to `cli.main` unchanged; import `mcp` only for `mcp serve`; without the extra, exit non-zero and name the extra). None is in REQ-013-25 to REQ-013-32: REQ-013-28 covers `mcp_manifest.py` only. AGENTS.md section 6 lets the builder write only the tests the AC lines name. The `core-only` job runs `python -c "import subledger"` and `pytest tests/repo` (SPEC-001 section 1.4), so it does not start the script. S-M0-10's tests run `python -m subledger`, which goes through `__main__.py`, not the launcher. "Exits non-zero" names no exit code.
- Fix: The spec writer adds one requirement and its AC, for example `REQ-013-38 [M0 · S-M0-15]`: "With the `mcp` package unimportable, `launcher.main` MUST pass every argument list other than `mcp serve` to `subledger.cli.main:main` unchanged, and `mcp serve` MUST exit 2 with a stderr line that names the `mcp` extra." AC: `tests/surfaces/test_launcher.py::test_req_013_38_cli_runs_without_mcp_extra` (block the import in a subprocess, as `tests/repo/test_core_only.py` does). Say in section 1.9 whether `python -m subledger mcp serve` works. Update S-M0-15 and the counts.
- Status: fixed in 6bed64d

### F-05-03 The execution override conflicts with AGENTS.md section 5

- Severity: major
- Claim: PLAN.md now lets a slice start before its dependencies merge, and AGENTS.md section 5 step 1 still says to stop, and AGENTS.md wins.
- Evidence: `plans/M0-foundation/PLAN.md`, "Execution override (2026-12-22)": "it replaces ... the 'dependencies are merged' condition for starting a slice". `AGENTS.md` section 5 step 1: "Confirm every slice named under 'depends' is merged. If not, stop." AGENTS.md line 4: a slice file "may not relax these". `.claude/skills/subledger-build-slice/SKILL.md:19` repeats the stop rule. AGENTS.md section 2 tells an agent that finds a conflict to stop and report it, so a builder that follows the rules cannot use the override.
- Fix: The coordinator (owner of `AGENTS.md` and `.claude/**`) changes section 5 step 1 in this pull request: "Confirm every slice named under 'depends' is merged. If not, stop, unless the milestone plan records an owner-authorised execution override. Then build against the pushed interface commits and the spec contracts. Merges stay in dependency order." Change `subledger-build-slice` step 2 to match.
- Status: fixed in 6bed64d

### F-05-04 The integration note asks for an edit that `tools/check.py` has no place for

- Severity: minor
- Claim: PLAN.md and S-M0-15 tell the integration task to add `--extra mcp` "to the check environment in `tools/check.py`", but the runner does not create that environment.
- Evidence: `git show origin/main:tools/check.py | grep -n sync` returns one line, 109: `["uv", "sync", "--locked", "--group", "dev"]`, the `core-only` environment. The main environment is created by the operator (SPEC-001 section 1.4, "Invocation"). Adding the extra at line 109 would remove the only environment without `mcp`.
- Fix: The spec writer deletes that item from PLAN.md ("When a slice fails") and from the last note of S-M0-15, and says that the `core-only` sync must stay without extras. The import-linter item stays.
- Status: fixed in 6bed64d

### F-05-05 `CommandSpec.mcp_tool` values are tested by no requirement

- Severity: minor
- Claim: S-M0-10 must now set `mcp_tool` to the tool names, and no REQ compares those values with `TOOLS`.
- Evidence: SPEC-013 section 1.4 states the rule in prose. REQ-013-27 compares `cli_path` only. REQ-013-12 is `[M1]`. `origin/slice/S-M0-10:src/subledger/api/catalog.py:89` sets `mcp_tool=None` for every command today.
- Fix: The spec writer adds to REQ-013-27: "and that command's `mcp_tool` MUST equal the tool's name, and MUST be null for a command with no tool."
- Status: fixed in 6bed64d

### F-05-06 REQ-013-32 does not say which profile, project or address serves a resource

- Severity: minor
- Claim: The resource rule moved to M0 unchanged and leaves the builder to choose whether the `use` profile serves `report.json`, of which project, and under which URI.
- Evidence: REQ-013-32: "MCP resources MUST be limited to output-type JSON Schemas and `report.json` files." Section 1.9 adds nothing. A resource read does not go through `run_operation`, so `check_binding` (REQ-013-36) does not run for it. The content itself is safe: REQ-007-05 keeps class names and row fields out of `report.json`.
- Fix: The spec writer states in section 1.9: schemas in both profiles; `report.json` in `research` only, for the project resolved at start; the URI form; no directory listing outside `runs/`.
- Status: fixed in 6bed64d

### F-05-07 "No M0 tool result holds row text" does not hold for `PredictResult.label`

- Severity: minor
- Claim: For a `cloud_allowed` or `public` task, `predict` returns label values learned from the data, outside the delimited field.
- Evidence: SPEC-013 section 1.4: `PredictItem.label: str`; the M0 tool table gives `PredictResult` for a task that is not `local_only`. Section 1.9 says "No M0 tool result holds row text". AGENTS.md section 3 rule 7 treats document text as data.
- Fix: The spec writer either passes `label` through the REQ-013-30 wrapper for MCP results, or states in section 1.9 why a label value is not document text. Decide before S-M0-15 builds.
- Status: fixed in 6bed64d

### F-05-08 REQ-013-29 holds four statements

- Severity: minor
- Claim: REQ-013-29 covers profile filtering, transport and SDK, the default profile, and the agent marker with the real-carve refusal, in one line.
- Evidence: REQ-013-29 text. AGENTS.md section 4: "A requirement is one line and one testable statement."
- Fix: Acceptable as one AC test with several assertions (AGENTS.md section 6). If the writer adds REQ-013-37 and REQ-013-38, move the `SUBLEDGER_AGENT` and real-carve clause to its own REQ at the same time. Optional.
- Status: open (optional. Left as is: a new REQ would change the fixed counts of 115 and 10)

### F-05-09 The override names a base branch that is already merged

- Severity: nit
- Claim: "Slices build ... from a base of `slice/S-M0-01`" should name `main`.
- Evidence: `git log origin/main`: `6400264 Merge pull request #1 from humzakhan/slice/S-M0-01`.
- Fix: The spec writer changes the base to `main`.
- Status: fixed in 6bed64d

## Recommendations on the writer's open questions

1. **AGENTS.md section 5 against the override.** Amend AGENTS.md and the build-slice skill in this pull request (F-05-03). Do not leave the override in PLAN.md alone.
2. **Q-013-4, default budget.** Take 0. `origin/slice/S-M0-04:src/subledger/storage/records.py:68` already defaults `budget_total_micro_usd` to 0. Write it into the defaults line of SPEC-001 section 1.5, say that 0 means "no spend allowed" and not "no limit", and close the question.
3. **`submit_correction`.** M1. The tool follows its operation, and `data correct` is M1 (SPEC-006 "Out of scope", SPEC-013 section 5). The roadmap M2 line is consistent as written.
4. **`data_carve` as a tool.** Keep it. Without it no task can be run through MCP, which is the owner decision. A real carve is refused (REQ-013-29, REQ-006-25) and the result holds totals only. The residual risk is the self-declared provenance, which ADR-020 records and which the CLI has too.

## Severity scale

| Severity | Meaning |
|---|---|
| blocker | Breaks a hard constraint, an outcome or a contract. Do not merge. |
| major | A requirement is unmet or a test is missing or wrong. Fix before merge. |
| minor | Real but small. Fix soon. May merge with a recorded plan. |
| nit | Style or wording. Optional. |

## Sign-off

- Reviewer confirms all findings are closed (no `open`): no
- Date closed:
