# Bootstrap verification record

This document distinguishes installation and authoring checks from application
validation. It is updated with the final bootstrap review results before handoff.

## Current status

- Python 3.12.14 installed on the coding host.
- `uv lock` completed and `uv sync --frozen --all-extras --group dev` installed
  **127 packages**, including this project as an editable package. Metadata
  inventory inspected with `uv pip list --python .venv/bin/python --format json`.
- Installed direct tools: HTTPX 0.28.1, Jinja2 3.1.6, pdfplumber 0.11.10,
  Pydantic 2.14.0, PyYAML 6.0.3, Typer 0.26.8, WeasyPrint 70.0, Docling 2.135.0,
  Torch 2.14.1+cpu, TorchVision 0.29.1+cpu, Ruff 0.16.10, mypy 1.20.2, and
  pytest 9.1.1. No NVIDIA/CUDA packages are in the final installed environment.
- Claude Code Opus 5.5 (medium) completed the first core-scaffold review. It found
  no implementation blockers and requested minor documentation corrections for
  OCR wheel platforms, review status, and the upcoming separate agent commit.
  These corrections and optional fixture/ignore/link notes are addressed in the
  candidate and receive follow-up review before commit.
- Core authoring review covered lock/project consistency, CPU index entries,
  editable package metadata pointing to `src/`, the console entry point, module
  boundaries, relative document links, and whitespace/newline hygiene. Parent
  `git diff --check` completed. CLI behavior has not been executed.
- Application CLI, lint/type checks, pytest, rendering, OCR, and benchmarks: **not
  executed**, under the account's remote-testing isolation restriction.
- No model weights, private statements, source downloads, or generated dataset.
- No execution pipeline, unattended workers, runner integration, or universal
  extraction schema has been implemented.

Metadata/syntax review cannot establish native library availability, CLI behavior,
OCR accuracy, cross-platform execution, or application correctness. Those require
approved isolated checks when execution becomes available.
