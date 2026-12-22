# ADR-009 Desktop: Tauri 2, TypeScript UI, Python sidecar

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner (`plans/planning-brief.md`, section 7)
- Serves: OUT-03, OUT-07
- Related: ADR-001, ADR-014, RISK-09

## Context

Accountants and bookkeepers need an app: preset gallery, import, review, train,
use, with no code and no API key (OUT-07). The core is Python with a native ML
stack. The app must run local training and serving on the user's machine, keep
client data local, and install like normal software. Mac comes first (M4).

## Options considered

| Option | For | Against |
|---|---|---|
| A. Tauri 2 shell with a TypeScript UI and the Python core as a bundled sidecar behind a localhost API | Small shell (system web view). Rich UI in TypeScript. Core stays a single Python codebase used by all surfaces. Sidecar can be signed and notarised | Rust toolchain in the build. Bundling Python and ML runtimes is heavy and fragile (RISK-09) |
| B. Electron with a Python sidecar | Mature, consistent web engine | Large install. Same sidecar problem. Higher memory next to a model |
| C. Native SwiftUI (Mac only) | Best Mac feel | No path to Windows (M5). A second language for the UI and for talking to Python |
| D. Python-native UI (Qt or similar) | One language | Weaker UI and design tooling. Licensing care needed (Qt) |
| E. Local web app opened in the browser | Simplest | Not an app. Weak for non-technical users. Harder token and origin protection |

## Decision

Build Subledger Desktop with **Tauri 2** and a **TypeScript UI**. Run the **Python
core as a bundled sidecar** that serves a localhost API with a per-session
token (ADR-014). TypeScript types are generated from the Pydantic models
(ADR-002). Training runtimes (MLX, torch, converters) are downloaded on first use
and verified by checksum, so the base installer stays small.

## Consequences

- The desktop app is a surface. It holds no logic of its own, and calls the same
  core API as the CLI.
- Packaging is the biggest unknown. A packaging spike is part of M4 planning, and
  a size and first-launch budget is set in SPEC-014 before work starts.
  RISK-09 tracks it.
- The sidecar must exit when the shell exits. The token is passed at launch
  without appearing in a command line or URL.
- Mac signing and notarisation are required for distribution.
- Windows and NVIDIA come in M5, and reuse the same shell and sidecar.
- If the sidecar proves too fragile, the fallback is documented here as a
  superseding ADR, not a silent change.
