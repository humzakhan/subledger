# S-M1-01 Contracts: extras, lock, registration, protected tables, check runner

- Milestone: M1
- Status: ready
- Sensitive: yes (protected schema, licence, storage methods)

Everything that two later slices would otherwise both edit. Later slices fill stubs.

## Builds

- REQ-001-37
- REQ-002-26
- REQ-001-39
- REQ-001-40
- REQ-001-41
- REQ-001-42
- REQ-001-43
- REQ-001-44
- REQ-002-03
- REQ-002-28
- REQ-007-46
- REQ-009-03
- REQ-009-23
- REQ-010-17

## Owns

- `pyproject.toml`
- `uv.lock`
- `.gitattributes`
- `tools/check.py`
- `tools/licence_scan.py`
- `tools/licence_allowlist.txt`
- `tools/banned_deps.txt`
- `src/subledger/core/**`
- `src/subledger/storage/**`
- `src/subledger/api/features/**`
- `src/subledger/api/catalog.py`
- `src/subledger/api/registry.py`
- `src/subledger/surfaces/mcp_manifest.py`
- `src/subledger/backends/registry.py`
- `src/subledger/backends/base.py` (the `ArtifactManifest` fields of REQ-007-46)
- `src/subledger/scoring/models.py` (the `Lineage` fields of REQ-007-46)
- `src/subledger/registry/models.py` (`ModelEntry`, REQ-010-17)
- `src/subledger/checks/__init__.py`
- `src/subledger/registry/__init__.py`
- `src/subledger/hardware/__init__.py`
- `src/subledger/planner/__init__.py`
- `src/subledger/presets/__init__.py`
- `tests/conftest.py`
- `src/subledger/api/meta.py`, `src/subledger/api/predict.py`, `src/subledger/api/schemas.py` (import-cycle break only)
- `tests/backends/test_registry.py`
- `README.md` (the NVIDIA-terms note of ADR-022 only)
- `tests/repo/**`
- `tests/core/**`
- `tests/storage/**`

## Reads

- plans/M1-consolidated/INPUT.md
- ADR-021
- ADR-022
- SPEC-001 1.2, 1.4, 1.7b
- SPEC-007 1.1 (`Lineage`), SPEC-009 1.1, SPEC-010 1.1
- SPEC-007 1.6

## Depends

- none

## Size

M. Budget: 60 agent minutes.

## Team

- Build: Sonnet 5.5
- Review: Claude Fable, one review at a time, never the author
- Gate: the check run on WSL, native Windows and the Mac smoke run (plan "Gate")

## Platform notes

Windows: `uv lock` must resolve for win32 (`cuda` torch from the CUDA index). macOS: arm64 markers for `mlx`; no MLX wheel on other platforms.

## Notes for the builder

- One registration module per feature: `api/features/{jobs,hardware,data,promotion,presets,planning}.py`, each exporting its operations, commands and MCP tools. Move the M0 entries without changing their names.
- Entry points `subledger.backends` and `subledger.predictors` for `local-cpu`, `fake` (`subledger.testing.fake_backend`), `local-cuda`, `local-mlx`; a missing module gives `E_BACKEND_UNAVAILABLE`.
- Add the new packages to the import-linter layers. `jobs` must sit above `backends`; `checks`, `registry` and `hardware` below `backends`.
- Declare the signatures later slices share: `checks.run_default_checks(task, outputs)` (stub), `core/inputs.open_caller_file(path, root, *, store=None)` and `open_caller_output(path, root, *, store=None)` (confined as REQ-001-37 says), and the `ProtectedStore` methods `filter_excluded`, `write_receipt`, `get_receipt`, `insert_champion_with_audit`, `champion`, `set_agent_user`, `agent_user`.
- `.gitattributes`: `* text=auto eol=lf`, binary types marked binary; renormalise in one separate commit.
- Register the `gpu` marker; add `pytest-xdist`.
- Run the full suite on WSL and on native Windows before hand-back; fix POSIX-only assumptions in the files you own and report the rest.

## Done when

- [ ] Every REQ above has its AC test, named as in the spec, and it passes.
- [ ] `uv run --no-sync pytest tests/repo tests/core tests/storage -n auto` passes.
- [ ] `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` and `python -m tools.spec_check` pass.
- [ ] `git status` shows only owned paths. No spec edits.
