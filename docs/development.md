# Development setup

This checkout contains the development scaffold, not a working ingestion pipeline.
Python modules other than the help/version CLI are documentation placeholders.

## Toolchain and installation

Use Python **3.12.14** and **uv 0.12.11**. The Python minor is deliberately narrow
for the first OCR environment. The lockfile fixes direct and transitive versions;
dependency ranges in `pyproject.toml` express upgrade boundaries.

```sh
uv python install 3.12.14
uv sync --frozen --all-extras --group dev
```

The bootstrap installs core, development, and optional OCR dependencies. For a
lighter future checkout, `uv sync --frozen --group dev` omits OCR. SQLite is part
of Python's standard library. Linux and Windows Torch dependencies use the CPU
wheel index; macOS uses standard wheels. GPU acceleration is a separate decision.
Installed dependencies do not include pretrained OCR/model weights.

The current full OCR lock has wheels for Linux x86_64/aarch64, Windows amd64,
and macOS 14+ Apple Silicon. Intel Macs, earlier macOS, and Windows ARM must use
the core/dev command above or resolve a separately reviewed compatible OCR stack.
Wheel availability is not a cross-platform runtime guarantee.

WeasyPrint requires native Pango/font libraries; see its
[platform installation instructions](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#installation).
Python package installation alone does not verify those libraries or document
rendering. Lockfile resolution across platforms is not evidence of runtime
validation on each platform. No system service, container, or database daemon is
needed by this scaffold.

On this host, missing native libraries were extracted without root from Ubuntu
packages under `.venv/native/`. From the repository root, source
`.venv/native/env.sh` before a future authorized renderer run. This shell setup
does not authorize execution. See [native library setup](native-dependencies.md)
for the reproducible host-specific recipe and extraction limitations.

## Execution boundary

On this OVH account, read
`/srv/t3code/.agents/skills/remote-testing/SKILL.md` at session start if present.
Its current rule is: **Test execution remains blocked until per-job isolation is
configured.** No direct SSH workaround, local workload fallback, T3 restart, or
change to active sessions is permitted. The skill does not authorize workloads.

The user authorized dependency installation for this bootstrap. Package resolution
and installation, inventory inspection, document review, syntax parsing, and Git
checks are distinct from application execution. Do not run the CLI, project test
suite, lint/type-check workloads, benchmarks, OCR, rendering, or model inference
on this account while the restriction remains. No runner integration is installed
or claimed by the scaffold. See [bootstrap verification](bootstrap-verification.md).

On a development machine without this account restriction, use that machine's
applicable instructions. Private-data processing needs its own offline deployment
and operating-system isolation as described in [architecture](architecture.md).

## Checks to run after execution is authorized

These are prepared commands, **not checks reported as executed**:

```sh
uv run --frozen ruff format --check .
uv run --frozen ruff check .
uv run --frozen mypy
uv run --frozen finlab --help
uv run --frozen finlab --version
uv run --frozen pytest
```

Run pytest only after meaningful tests exist; no-tests-collected is not a pass.
Rendering/OCR smoke checks will need fictional PDFs, confirmed native libraries,
approved model artifacts, and bounded isolated execution. Record exact source
commit, toolchain, environment, commands, exit codes, and output. Do not upgrade
the lockfile incidentally through a check command.

## Dependency changes

Edit the appropriate dependency group, run `uv lock`, inspect the diff, and sync
with `--frozen`. Keep heavy OCR imports out of the CLI and basic module imports.
Use official version-specific documentation; current web examples can describe
APIs newer than the installed version. Do not add training stacks or servers until
a benchmark and concrete requirement justify them.
