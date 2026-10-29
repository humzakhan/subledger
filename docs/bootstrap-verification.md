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
  candidate; the second read-only Claude review approved the core batch with no
  remaining material findings. Environment/source and architecture/docs commits
  were pushed individually to `main`.
- Core authoring review covered lock/project consistency, CPU index entries,
  editable package metadata pointing to `src/`, the console entry point, module
  boundaries, relative document links, and whitespace/newline hygiene. Parent
  `git diff --check` completed. CLI behavior has not been executed.
- Parent authoring checks parsed 13 Python source files as AST, project/lock TOML,
  and archived JSON without project imports or execution. All seven skills passed
  the skill-creator `quick_validate.py` metadata validator. UI prompt names and
  description lengths, seven relative skill symlinks, seven Claude persona YAML
  headers, and seven Codex persona TOML manifests are structurally consistent.
- Native-library inventory found missing Pango/HarfBuzz. Host sudo policy rejected
  system installation. Eight Ubuntu packages were downloaded and extracted into
  ignored `.venv/native/root`, with archive SHA-256 hashes in
  `.venv/native/manifest.json`. Expected library files are present; DejaVu fonts
  were already installed. Loading/rendering is **not** verified. See
  [native setup](native-dependencies.md) for versions and shell environment.
- Native file presence checked: `libpango-1.0.so.0`, `libpangoft2-1.0.so.0`,
  `libharfbuzz.so.0`, `libharfbuzz-subset.so.0`, `libthai.so.0`, `libdatrie.so.1`,
  and `libgraphite2.so.3`. Archive checksums are tracked in
  [native-packages.sha256](native-packages.sha256), outside the ignored environment.
- The first Claude agent-batch review covered every skill, both instruction files,
  all provider personas/symlinks, native setup, and related documentation changes.
  It reasoned through seven fictional role exercises and found a collection-policy
  conflict for sensitive public uploads. The skill and dataset plan now require
  metadata-only rejection without downloading them. Native checksum reproducibility
  and helper path notes were also tightened. The second Claude agent-batch review
  approved the complete corrected candidate with no remaining material findings.
  It reviewed the seven fictional role exercises again, including the corrected
  collection decision. These were reasoning exercises, not application tests or
  native skill/persona launch checks.
- Parent and reviewer verified all eight native archive checksums against the
  tracked snapshot. Parent `bash -n .venv/native/env.sh` checked helper syntax only;
  the helper and native libraries were not executed. All local Markdown links
  resolved across 30 candidate files, and the artifact inventory contained no
  tracked PDF, native archive, database, or model weights.
- Application CLI, lint/type checks, pytest, rendering, OCR, and benchmarks: **not
  executed**, under the account's remote-testing isolation restriction.
- No model weights, private statements, statement-source downloads, or generated dataset.
- No execution pipeline, unattended workers, runner integration, or universal
  extraction schema has been implemented.

Metadata/syntax review cannot establish successful native-library loading, CLI behavior,
OCR accuracy, cross-platform execution, or application correctness. Those require
approved isolated checks when execution becomes available.

## 2026-10-29 — Local encoder implementation child

Concrete source review covered shared v0 loader extraction, bounded encoder fit,
validation-only selection, hash-bound local v0 loading, exact scorer reuse and
artifact packaging. Local user-authorized GPU training and final scoring ran on
Humza-Desktop, not OVH. No tests/full suites. Detailed measured results and gaps:
[encoder report](../bench/reports/categorizer-encoder-cat-1k.md). Independent
Claude review was not performed: this implementation child's instructions prohibit
further delegation unless the task requests it. This entry does not claim that
review requirement is satisfied. Post-run packaging code has syntax/source review
only; offline artifact reload remains unverified.
## 2026-10-29 Windows v5.2 dataset authoring review

Scope: `experiments/v52/build.py`, `experiments/v52/report.py` and the
v5.2 plan. Two read-only Claude Code Opus 5.5 medium reviews were requested.
The first found a Transformers BatchEncoding length bug, schema holes,
incomplete split guards, and ambiguous cost calibration. The second confirmed
those original findings addressed and identified missing code provenance,
prefix-count wording, and statement namespace evidence. Final source changes
record and freeze the builder hash, compare the source/benchmark split-table
hashes, and count bare taxonomy text without invoking a user-required chat
template. Smaller guards check sidecar cardinality and terminal assistant shape.

Review one: <t3-thread://v2/a10f403c-ab3e-4232-9384-8aea0c4ac54f/thread:delegated-task:command%3Amcp%3Aabc3c6b8-0e32-410b-891d-ac48d07b309f%3Adelegate-task%3A6eeee16a-f43a-479f-916b-c9ddbd517955>

Review two: <t3-thread://v2/a10f403c-ab3e-4232-9384-8aea0c4ac54f/thread:delegated-task:command%3Amcp%3Aabc3c6b8-0e32-410b-891d-ac48d07b309f%3Adelegate-task%3Adfd95515-d59f-434e-8fc5-57d1245dd019>

Final small provenance/wording fixes were inspected by the author after the
second review. Neither independent reviewer executed code or reviewed row content.
The user explicitly authorized CPU dataset assembly on this Windows desktop;
the OVH execution restriction was not treated as lifted on OVH. No new tests,
lint/type/test suite, GPU, inference, private-data access, uploads or Together
jobs. Final build results and exact unverified limitations are recorded in
[the v5.2 report](../planning/reports/2026-10-29-v52-rebalance.md).
