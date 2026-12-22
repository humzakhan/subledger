# ADR-001 Python 3.12 and uv for the core

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner (recorded in `plans/planning-brief.md`, section 7)
- Serves: OUT-02, OUT-05, OUT-08
- Related: ADR-002, ADR-009, ADR-011

## Context

The core holds the task spec loader, checks, scorer, ledger, planner and the
backend interface. It also drives the ML tools (sentence-transformers, LightGBM,
scikit-learn, MLX-LM, Unsloth/PEFT, llama.cpp bindings), and all of these are
Python-first. The core must run on a Mac, on Windows and on Linux, install without
torch, and be easy for coding agents to read and change. The desktop app will
bundle it as a sidecar (ADR-009).

## Options considered

| Option | For | Against |
|---|---|---|
| A. Python 3.12 with uv, Pydantic, pyright strict, ruff, pytest | Native fit with every ML tool. One language for core, backends and recipes. uv gives fast, locked, reproducible environments and handles Python version installs. Strong typing is possible with pyright strict. Agents know it well | Packaging into a desktop sidecar is work. Python is slower than a compiled language for the glue (the heavy work is in native libraries anyway) |
| B. Python with pip or Poetry | Familiar | Slower resolves, weaker lockfile and Python-version management than uv. Two tools to maintain |
| C. Rust core with Python for ML | Small binary, fast, safe | Two languages from day one. Every ML integration crosses an FFI or process boundary. Slower to change while contracts are still settling |
| D. TypeScript core | One language with the desktop UI | The ML ecosystem is not there. Local training and serving would all sit across a process boundary |

## Decision

Use **Python 3.12** with **uv** for environments, lockfile, builds and Python
version management. Use **Pydantic v2** (ADR-002), **pyright in strict mode**,
**ruff** (lint and format) and **pytest**.

- ML dependencies are optional extras: `subledger[train]`, `[mlx]`, `[cuda]`.
  The core installs and passes its tests without torch.
- 3.12 is the baseline. A newer Python is added to the CI matrix when the ML
  extras support it. A new minimum needs an ADR.
- All checks (`ruff format --check`, `ruff check`, `pyright`, `pytest`,
  `spec_check`) run in CI and must pass for merge.

## Consequences

- Backends, recipes, presets and the core share a language and typing discipline.
- Strict typing means every contract has a type. This supports ADR-002.
- The desktop sidecar needs a bundled Python runtime. ADR-009 and RISK-09 track
  the size and fragility.
- The core's tests run fast and offline because the ML stack is optional.
- Contributors need uv. The README states the one-line install.
- A later move of a hot path to Rust or C is possible behind the same Pydantic
  contracts, and needs its own ADR.
