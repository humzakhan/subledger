# ADR-022 NVIDIA CUDA wheel licences, for the optional `cuda` extra only

- Status: accepted
- Date: 2026-12-23
- Deciders: project owner
- Serves: OUT-07
- Related: ADR-011, ADR-021, SPEC-001, AGENTS.md section 10
- Amends: ADR-011 (adds one named exception; its other rules stand)

## Context

CUDA training needs NVIDIA's runtime libraries. They arrive as `nvidia-*` wheels, or
inside the CUDA build of `torch`, under NVIDIA's proprietary licences. ADR-011 allows
Apache-2 compatible dependencies and needs an ADR for any exception. The owner
approved this exception on 2026-12-23 (decision 3 of `plans/M1-consolidated/INPUT.md`).

## Options considered

| Option | For | Against |
|---|---|---|
| A. No proprietary wheels | Strict ADR-011 | No CUDA training |
| B. Allow them in the optional `cuda` extra only | CUDA works; core stays clean | Users of `cuda` accept NVIDIA's terms |
| C. Require the user to install CUDA by hand | Nothing in the lock | Not reproducible; the licence scan sees nothing |

## Decision

Take option B.

1. NVIDIA proprietary licences are allowed for the `nvidia-*` distributions and the
   CUDA libraries inside the CUDA `torch` wheels, and only when they are reachable
   from the `cuda` extra and no other group.
2. The core install and every other extra stay Apache-2 compatible. The `licence` job
   fails when an NVIDIA-licensed package is reachable without `cuda`.
3. Each exempt package has a line in `tools/licence_allowlist.txt` with its licence
   and a reference to this ADR. The exception covers no AGPL or GPL package.
4. The project wheel does not bundle or redistribute any NVIDIA file.
5. The lock now covers Linux, Windows and macOS arm64. The scan cannot read the
   metadata of a package that the current platform cannot install. Such a package
   needs a reviewed `name==version` entry with its licence, read at the source. A
   missing entry fails the job; nothing is skipped.

## Consequences

- The README says that `subledger[cuda]` installs software under NVIDIA's terms.
- A new NVIDIA package or version needs a new allowlist line in review.
