# Development setup

This checkout implements the local native-PDF pilot plus Temporal orchestration,
scale recipes, optional local OCR/scan variants and streamed releases. Execution
is unverified until the operator runs it locally. No tests are authored; account
rules still block project workloads here. See the
[current build contract](../planning/temporal-synthetic-dataset-build-plan.md).

## Toolchain and installation

Use Python **3.12.14** and **uv 0.12.11**. The Python minor is deliberately narrow
for the first OCR environment. The lockfile fixes direct and transitive versions;
dependency ranges in `pyproject.toml` express upgrade boundaries.

```sh
uv python install 3.12.14
uv sync --frozen --no-dev
```

The original bootstrap installed core, development, and optional OCR dependencies.
The pilot needs only core dependencies; OCR is disabled. SQLite is part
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
validation on each platform. The original direct pilot needs no daemon;
the optional Temporal path uses a separate local PostgreSQL/Temporal stack.
The confined worker adapter requires systemd user services and delegated cgroups
v2; see [runtime preparation](storage-runtime.md).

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

## Review and user execution

This workstream authors no tests, runs no lint/type/test/application checks, and
creates no validation jobs. Reviews inspect source and concrete diffs, fix
material issues, and report limitations honestly. Installed development packages
from the scaffold do not imply that their tools were used.

The user-operated commands are in [the local pilot runbook](local-pilot.md).
For the new workflow use [the six-case Temporal runbook](temporal-local-runbook.md).
Running the application on the user's authorised local machine is separate from
this OVH authoring task. No test pass, runtime benchmark, measured resource use,
real-bank coverage or private isolation is claimed by the implementation.

## Dependency changes

Edit the appropriate dependency group, run `uv lock`, inspect the diff, and sync
with `--frozen`. Keep heavy OCR imports out of the CLI and basic module imports.
Use official version-specific documentation; current web examples can describe
APIs newer than the installed version. Do not add training stacks or servers until
a benchmark and concrete requirement justify them.
