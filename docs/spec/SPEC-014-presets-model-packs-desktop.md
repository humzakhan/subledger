# SPEC-014 Presets, model packs, desktop surface

- ID: SPEC-014
- Status: draft
- Serves: [OUT-01](../01-outcomes.md#out-01), [OUT-02](../01-outcomes.md#out-02), [OUT-03](../01-outcomes.md#out-03), [OUT-04](../01-outcomes.md#out-04), [OUT-07](../01-outcomes.md#out-07)
- Milestone: M1 (first presets), M3 (more presets), M4 (desktop), M7 (model packs)
- Built by: none in M0. This spec is an outline.

A preset is a packaged common task. A model pack is a distributable bundle of an
adapter and its evidence, with no data. The desktop app lets an accountant pick a
preset, import their history, verify labels for the holdout, train and use, with no code and no API key. Importing the user's own history is the premise; a starter model is optional and always labelled `smoke` (D7). The project recruits one or two design-partner accountants during M1 and runs a CLI-guided trial before M4 (D15, RISK-09).

Decisions behind this spec: [ADR-009](../adr/ADR-009-desktop-tauri-sidecar.md).

## 1 Contract (outline)

### 1.1 Preset

```
presets/<id>/
  preset.yaml        PresetManifest
  task.yaml          a normal task spec (SPEC-003)
  context/           optional lookup tables
  starter/           optional starter model pack (section 1.2); never required (D7)
  importers/         importer definitions (column maps for common bank and accounting exports)
  review.yaml        review layout hints for the desktop
```

```python
class PresetManifest(BaseModel):
    preset_version: Literal[1]; id: str; title: str; shape: Shape
    task_spec: Literal["task.yaml"]
    starter_model: StarterModel | None
    importers: list[str]; review_layout: str
    min_app_version: str
class StarterModel(BaseModel):
    pack: str                            # path inside the preset
    trained_on: Literal["synthetic", "public"]
    evidence: Literal["smoke"]           # never "real"; real evidence comes only from the user's own holdout
```

M1 recipes (ADR-021), all Classify: transaction categorisation, sales-tax code, business or personal, capitalise or expense.
Later: statement to transactions (Extract), bank reconciliation (Match), invoice and receipt extraction (Extract),
duplicate payments (Detect), vendor cleanup (Match) and the other Transform and Explain recipes.

### 1.2 Model pack (M7)

```
<name>.sbpack            a zip file
  pack.json              {pack_version, pack_id, task_spec_hash, base_model, licence, recipe_id, lineage, files:[{path, sha256, bytes}]}
  task.yaml
  report.json            aggregate scores (SPEC-007 Report)
  adapter/               manifest.json + weights.safetensors (SPEC-009 artifact format)
```

A pack contains no data: no dataset, holdout, row text or prediction files.

### 1.3 Desktop (M4)

Tauri 2 shell, TypeScript UI, Python core as a sidecar over a localhost API with a per-session token (SPEC-013 section 1.10).
Flow: preset gallery, import, review (default batch of 30 items, configurable), train, use. Training runtimes are
downloaded on first use and checksummed. Approval is a native dialog.

## 2 Requirements

- **REQ-014-01** `[M1 · S-M1-06]` A preset's `preset.yaml` MUST validate against `PresetManifest`, and its `task.yaml` MUST load with the SPEC-003 loader and pass `validate_check_refs`.
- **REQ-014-02** `[withdrawn]` Withdrawn, replaced by REQ-014-15. The ID stays so links keep resolving.
- **REQ-014-03** `[M1]` A starter model is OPTIONAL and MUST NEVER be required by a preset. When one exists it MUST be built from synthetic or public data only, MUST carry `evidence = "smoke"`, and every surface MUST show it as a smoke result until the user's own holdout evaluates the model. A preset MUST work with no starter model, from the user's imported history. Trigger: the first preset that benefits from a zero-label baseline.
- **REQ-014-04** `[M1 · S-M1-06]` Installing a preset MUST copy its task spec and context into the project and MUST NOT modify files inside the preset.
- **REQ-014-05** `[M3]` Each preset listed in section 1.1 for M3 MUST validate as in REQ-014-01.
- **REQ-014-06** `[M7]` Importing a model pack MUST recompute every file hash in `pack.json`, MUST refuse a pack whose base model is unverified or above 9,000,000,000 total parameters, and MUST record the licence.
- **REQ-014-07** `[M7]` A model pack MUST contain no data file, as checked by an allow-list of file types and a scan for dataset and holdout paths.
- **REQ-014-08** `[M7]` A model pack's lineage MUST hold the dataset hash and recipe ID and MUST NOT hold any row.
- **REQ-014-09** `[M4]` The desktop shell MUST start the sidecar with a fresh random token per session, MUST bind it to `127.0.0.1`, and MUST stop it on exit.
- **REQ-014-10** `[M4]` The first-run runtime download MUST verify a checksum and MUST refuse a file that does not match.
- **REQ-014-11** `[M4]` Training a preset on a `local_only` task MUST need no API key and MUST make no network call, as checked with egress blocked.
- **REQ-014-12** `[M4]` The review screen MUST show a default batch of 30 items, configurable by the user, and the screen is for label verification of the holdout and for corrections, not a source of the training set.
- **REQ-014-13** `[M4]` Promotion in the desktop MUST need a click in a native dialog and MUST NOT be reachable through the local API.

M1 consolidation (ADR-021, `plans/M1-consolidated/INPUT.md`):

- **REQ-014-15** `[M1 · S-M1-06]` The repository MUST ship four Classify recipes: `transaction-categorisation`, `sales-tax-code`, `business-or-personal` and `capitalise-or-expense` (ADR-021); this replaces REQ-014-02.
- **REQ-014-16** `[M1 · S-M1-06]` Each recipe MUST have a generator that gives identical synthetic data for the same seed, with integer minor units, an ISO currency and `provenance = synthetic`, and no real name or account.
- **REQ-014-17** `[M1 · S-M1-06]` `preset list` MUST return each recipe with the rungs this machine can train and a reason for each rung it cannot, using the registry and the hardware profile, without reading project data.
- **REQ-014-18** `[M1 · S-M1-06]` Each `preset.yaml` MUST state `metric_tolerance_bp`, an integer number of basis points of the primary metric that a repeat run may differ by, and a custom task, which has no recipe, MUST get the default of 100.

## 3 Acceptance

- **AC-014-01** `[REQ-014-01]` `tests/presets/test_manifest.py::test_req_014_01_manifest_and_task_load`
- **AC-014-03** `[REQ-014-03]` `tests/presets/test_starter.py::test_req_014_03_starter_evidence_label`
- **AC-014-04** `[REQ-014-04]` `tests/presets/test_install.py::test_req_014_04_install_copies_and_never_mutates`
- **AC-014-05** `[REQ-014-05]` `tests/presets/test_manifest.py::test_req_014_05_m3_presets_validate`
- **AC-014-06** `[REQ-014-06]` `tests/packs/test_import.py::test_req_014_06_hashes_size_and_licence`
- **AC-014-07** `[REQ-014-07]` `tests/packs/test_import.py::test_req_014_07_no_data_in_pack`
- **AC-014-08** `[REQ-014-08]` `tests/packs/test_lineage.py::test_req_014_08_lineage_has_hashes_not_rows`
- **AC-014-09** `[REQ-014-09]` `desktop/tests/sidecar.test.ts::req_014_09_session_token_and_localhost`
- **AC-014-10** `[REQ-014-10]` `desktop/tests/runtime_download.test.ts::req_014_10_checksum_enforced`
- **AC-014-11** `[REQ-014-11]` `tests/presets/test_offline.py::test_req_014_11_local_only_training_offline`
- **AC-014-12** `[REQ-014-12]` `desktop/tests/review.test.ts::req_014_12_default_batch_size`
- **AC-014-13** `[REQ-014-13]` `desktop/tests/approval.test.ts::req_014_13_promotion_needs_native_dialog`
- **AC-014-15** `[REQ-014-15]` `tests/presets/test_recipes.py::test_req_014_15_four_recipes`
- **AC-014-16** `[REQ-014-16]` `tests/presets/test_generators.py::test_req_014_16_deterministic_synthetic`
- **AC-014-17** `[REQ-014-17]` `tests/presets/test_list.py::test_req_014_17_trainable_on_this_machine`, `tests/presets/test_wheel.py::test_req_014_17_preset_list_runs_from_a_wheel`
- **AC-014-18** `[REQ-014-18]` `tests/presets/test_recipes.py::test_req_014_18_tolerance_declared`

## 4 Failure modes

- [RISK-01](../risks.md#risk-01) Synthetic-to-real gap. A starter model, when one exists, is labelled `smoke` and is not evidence (REQ-014-03). The user's own holdout is the only gate.
- [RISK-09](../risks.md#risk-09) Desktop packaging size and sidecar fragility. Runtimes download on first use with a checksum (REQ-014-10). The sidecar is the same core behind a localhost API.
- [RISK-12](../risks.md#risk-12) Labelling bottleneck. The review screen asks for about 30 items at a time (REQ-014-12); the number is a default, not a promise that 30 labels are enough. Past categorised history is the main label source (D7).
- [RISK-11](../risks.md#risk-11) Model and licence churn. A pack records the licence and base model revision; import refuses an unverified base model (REQ-014-06).
- [RISK-04](../risks.md#risk-04) Real data leaks. A pack holds no data (REQ-014-07); the desktop trains offline for `local_only` tasks (REQ-014-11).
- A preset that works on synthetic data and fails on real statements (the lesson from the private lab). The preset's importer and its training rows must have the production input form (SPEC-006 REQ-006-03), and the gate is the user's real holdout.

## 5 Out of scope

- The scoring and promotion logic (SPEC-007), the runtime (SPEC-012), the local API transport (ADR-014).
- Community preset sharing and signing of packs (M7 planning).
- Desktop visual design.

## 6 Open questions

- **Q-014-1** Do packs need a signature, or is a content hash enough for M7? Owner: coordinator. Due: M7 planning.
- **Q-014-2** Where do starter models live (in the repository, a release asset, or built on first use)? Owner: coordinator. Due: M1 planning.
