# Temporal build ledger

Baseline: `80e681df044450c93c52c919c21d0466a250a6d6` on `main`.
Started 2026-10-09 UTC. Root: `3b07ea14-ed11-46c2-9c07-9d0e0fbfe66d`.
Build contract: [Temporal synthetic dataset build](temporal-synthetic-dataset-build-plan.md).

| Lane | Model | Branch | Exact T3 thread | State |
| --- | --- | --- | --- | --- |
| D Temporal | GPT-6.1-Sol medium | `build/temporal-v2` | `mcp:db7e5428-134f-4be0-948a-fa0f0511f6aa` | RUNNING |
| E Coordinator/runtime | GPT-6.1-Sol medium | `build/runtime-v2` | `mcp:91bad344-84d5-4b70-a39a-3ddd5356e354` | RUNNING |
| B Recipes/scenarios | Sonnet 5.5 medium | `build/scenarios-v2` | `mcp:01e74073-5a7d-446b-bb1f-2bea166bf83a` | RUNNING |
| A Formats/OCR | GPT-6.1-Sol medium | `build/formats-v2` | pending | PLANNED |
| C Templates/variants | Sonnet 5.5 medium | `build/templates-v2` | pending | PLANNED |
| F Sharded releases | GPT-6.1-Sol medium | `build/curation-v2` | pending | PLANNED |

Maximum four active agents including root. Opus 5.5 medium is reserved for
independent domain, Temporal/reliability and security source-review portfolios.
Reviews consume implementation slots as they become available. Mechanical plan
and ledger metadata do not start additional review cycles.

For each coherent handoff, record worker SHA, exact reviewed cut, findings/fixes,
integration SHA, confirmed origin SHA and T3 settlement. HANDOFF_READY is not
DONE. DONE requires approved code integrated and pushed, then exact-ID settlement.
No runtime workloads have been executed for this build at ledger creation.
