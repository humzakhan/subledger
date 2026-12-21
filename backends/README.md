# Backends

This directory will hold the training backend packages. Nothing is built yet. A
backend runs a training job described by a neutral JobSpec, on this machine or at a
vendor, and returns artifacts. Architecture:
[docs/architecture/training-backends.md](../docs/architecture/training-backends.md).
Decision: [ADR-007](../docs/adr/ADR-007-backends-entry-points-jobspec.md).
Contract: SPEC-009. Outcome: OUT-08 (a new backend is a package that passes
conformance, with no core change).

## Planned packages

| Package | Runs on | `data_leaves_machine` | Planned |
|---|---|---|---|
| `local-cpu` | This machine, CPU | false | M0, in process behind the Backend method signatures. Entry points and conformance arrive with the second backend (M1) |
| `local-mlx` | This machine, Apple silicon, MLX-LM | false | M1 (the second backend: its arrival is the trigger for entry points, the fake server and the conformance suite) |
| `together` | Vendor fine-tuning API | true | M3 (first cloud backend; the first paid backend triggers the full ledger) |
| `tinker` | Vendor API | true | M3 or later |
| `runpod` | Rented GPU pod running a checksummed training image | true | M3 or later |
| local NVIDIA (Unsloth/PEFT) | This machine, NVIDIA GPU | false | M5 |

Vendor names are candidates, and are verified when the package is written.

## What a package contains

```
backends/<name>/
  pyproject.toml            declares the entry point; own dependencies
  src/<package>/            implements capabilities, estimate, submit, status,
                            logs, cancel, fetch_artifacts
  tests/fixtures/           recorded HTTP fixtures (scrubbed) and the fake-server config
  tests/                    runs the shared conformance suite
  README.md                 capabilities, cost model, privacy statement
```

The layout is confirmed in SPEC-009 when the second backend arrives.

## Rules

- A backend declares `data_leaves_machine` and `requires_network` truthfully. The suite tests them, and a backend that needs the network is refused for `local_only` tasks whatever it declares.
- A backend never reads the project directory, the holdout or the protected store. It
  receives staged data and a JobSpec.
- No vendor code goes into core. No core import beyond the public backend API.
- Credentials come from the OS keychain or the user's environment, never from files in
  the repo, JobSpecs or logs.
- CI spends no money. Fixtures are recorded and replayed.
- Licence: Apache-2.0, no AGPL dependencies ([ADR-011](../docs/adr/ADR-011-apache-2-no-agpl.md)).
