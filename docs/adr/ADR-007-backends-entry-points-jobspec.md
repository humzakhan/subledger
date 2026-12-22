# ADR-007 Backends as entry-point packages with one JobSpec

- Status: accepted
- Date: 2026-12-21
- Deciders: project owner (`plans/planning-brief.md`, sections 6 and 8)
- Serves: OUT-03, OUT-06, OUT-08
- Related: ADR-001, ADR-006, ADR-015, RISK-03, RISK-04, RISK-14

## Context

Training can happen on this machine (CPU, MLX), on a local NVIDIA GPU, or at a
vendor (Together, Tinker, RunPod and others). Vendor APIs change, vendors come
and go, and cost quotes were about 27% low in earlier work. The core must stay
free of vendor code, enforce privacy and budget in one place, and let a new
backend arrive without a core change (OUT-08).

## Options considered

| Option | For | Against |
|---|---|---|
| A. Backends as separately installable packages found through entry points, implementing one interface, taking one neutral JobSpec, proven by a shared conformance suite | Isolates vendor churn. New backend needs no core change. Privacy and budget enforced once in the core. CI needs no money (fake server and recorded fixtures) | An interface has to fit very different backends. Conformance suite is work to build and keep |
| B. Backends built into core | Simple at first | Vendor code in core. Every vendor change is a core change. Violates OUT-08 |
| C. Shell-out scripts per backend | Easy to start | No contract, no tests, hard to enforce privacy and cost |
| D. A single vendor | Least work | Lock-in (RISK-14). Fails local-first and cost control |

## Decision

A backend is a **package** that registers an entry point and implements one
interface:

`capabilities()`, `estimate(job)`, `submit(job)`, `status(handle)`,
`logs(handle)`, `cancel(handle)`, `fetch_artifacts(handle)`.

- Each backend declares `data_leaves_machine`.
- The input is a **neutral JobSpec**: base model, method, dataset content hash,
  params, budget cap, privacy class.
- Artifacts return as **safetensors plus a manifest**, then the core converts
  them for MLX or GGUF.
- A **shared conformance suite** runs against a fake server and recorded HTTP
  fixtures. CI spends no money.
- The core owns privacy gating, cost reservation (quote plus 30%) and
  reconciliation. Backends do not.
- Planned backends: `local-cpu`, `local-mlx`, `together`, `tinker`, `runpod`.

Detail: `docs/architecture/training-backends.md` and SPEC-009.

## Consequences

- No vendor SDK in core. A vendor name in core code is a review failure.
- The conformance suite is a contract that backends and the core share. It needs
  maintenance when the interface changes, and a version.
- Recorded fixtures go stale when a vendor changes its API. A maintainer
  refreshes them with a small, capped real spend outside CI (RISK-14).
- `local-cpu` is built against the same interface in M0. It is the first
  conformance subject and the reference.
- A vendor that cannot export weights cannot serve local-first tasks. It is
  flagged `serve_remote_only` and refused for tasks that need local serving.
