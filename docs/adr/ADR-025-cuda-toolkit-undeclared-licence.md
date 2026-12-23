# ADR-025 `cuda-toolkit` declares no licence

- Status: accepted (coordinator under the owner's overnight delegation; owner confirms at the M1 merge to main)
- Date: 2026-12-23
- Deciders: project owner (delegated)
- Serves: OUT-05
- Related: ADR-022, SPEC-013

## Context

ADR-022 allows NVIDIA proprietary licences for the `nvidia-*` distributions and the CUDA
libraries inside the CUDA `torch` wheels, reachable only from the `cuda` extra. The locked
CUDA `torch` wheels also pull `cuda-toolkit`, a metapackage published by NVIDIA whose
installed metadata declares no licence. ADR-022 item 5 says a licence must be read at the
source; there is none to read.

## Decision

1. `cuda-toolkit` is admitted under the ADR-022 exception, on the same terms: reachable
   only from `cuda`, never bundled, never redistributed.
2. Its line in `tools/licence_allowlist.txt` is pinned `name==version`, records the licence
   as `none declared (NVIDIA metapackage)` and cites this ADR. It does not assert a
   licence label the package does not carry.
3. Any other package outside `nvidia-*` that declares no licence, a proprietary licence or
   an unknown `LicenseRef-` fails the `licence` job unless it has such a pinned line.

## Consequences

- A new `cuda-toolkit` version needs a new reviewed line.
- The owner should confirm this decision before M1 reaches main.
