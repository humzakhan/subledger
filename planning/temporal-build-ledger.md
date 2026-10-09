# Temporal build ledger

Baseline: `80e681df044450c93c52c919c21d0466a250a6d6` on `main`.
Started 2026-10-09 UTC. Root: `3b07ea14-ed11-46c2-9c07-9d0e0fbfe66d`.
Build contract: [Temporal synthetic dataset build](temporal-synthetic-dataset-build-plan.md).

| Lane | Model | Branch | Exact T3 thread | State |
| --- | --- | --- | --- | --- |
| D Temporal | GPT-6.1-Sol medium | `build/temporal-v2` | `mcp:db7e5428-134f-4be0-948a-fa0f0511f6aa` | DONE; settled |
| E Coordinator/runtime | GPT-6.1-Sol medium | `build/runtime-v2` | `mcp:91bad344-84d5-4b70-a39a-3ddd5356e354` | DONE; settled |
| B Recipes/scenarios | Sonnet 5.5 medium | `build/scenarios-v2` | `mcp:01e74073-5a7d-446b-bb1f-2bea166bf83a` | DONE; settled |
| A Formats/OCR | GPT-6.1-Sol medium | `build/formats-v2` | `mcp:b3bbd637-fb63-410a-bf99-84a9270433aa` | DONE; settled |
| C Templates/variants | Sonnet 5.5 medium | `build/templates-v2` | `mcp:4e8a6432-eb7c-406a-aa7d-6751b960200f` | DONE; settled |
| F Sharded releases | GPT-6.1-Sol medium | `build/curation-v2` | `mcp:9fdcc63c-9e67-4800-b99f-fea8927009e0` | DONE; settled |

Maximum four active agents including root. Opus 5.5 medium is reserved for
independent domain, Temporal/reliability and security source-review portfolios.
Reviews consume implementation slots as they become available. Mechanical plan
and ledger metadata do not start additional review cycles.

For each coherent handoff, record worker SHA, exact reviewed cut, findings/fixes,
integration SHA, confirmed origin SHA and T3 settlement. HANDOFF_READY is not
DONE. DONE requires approved code integrated and pushed, then exact-ID settlement.
No runtime workloads have been executed for this build at ledger creation.

## Published checkpoints

Each commit below was pushed to `origin main` before the next was created.
The initial frozen build contract is `e4800faf85d804c7860fabc632a739809a4cad25`.

| Checkpoint | Main SHA | Change | Publication |
| --- | --- | --- | --- |
| 1 | `5945a09d306f87be24113c4c035f16343d97681c` | build: install optional Temporal scan and OCR dependencies | pushed |
| 2 | `631ddae132d6ef4be237d5f2d6942633b6d0c90a` | feat: add frozen scenario recipes and exact fictional truth | pushed |
| 3 | `531e8a91333aaf9e589393c2c49aa0b1e504646c` | feat: render trusted layout presets and bounded scan variants | pushed |
| 4 | `8dd7753ca9ab42a7d664aeae522bb45342eb32b6` | feat: register approved reference formats and pinned local OCR | pushed |
| 5 | `a2aecf80a8a807e97d914e6e52f73f57adf980e4` | feat: serialize dataset commands with cancellable confined workers | pushed |
| 6 | `a355c311ad6c696b3ca8aea228b1105fb6b63fe5` | feat: orchestrate local dataset stages with Temporal | pushed |
| 7 | `85a7b15c58c4d38297ff29197906222ac1510b74` | feat: publish bounded dataset shards with exact review gates | pushed |
| 8 | `6c85cd750503d3aec74d51fc1449a3eefab4670a` | feat: wire frozen recipes profiles and releases into the local CLI | pushed |
| 9 | `7dfeeef76bd9f7a25922a5f91ce5791a0052026d` | docs: add six-case local Temporal dataset runbook | pushed |

At 2026-10-09 01:20 UTC, `git ls-remote origin refs/heads/main` confirmed
`7dfeeef76bd9f7a25922a5f91ce5791a0052026d`. This ledger and the final record
are the subsequent metadata checkpoint; they change no implementation source.
The code/infra/dependency files compared with the approved snapshot are unchanged
(45 files). Syntax authoring parsed 54 Python sources, three JSON documents and
two TOML documents; Git whitespace checks completed. None is runtime evidence.

## Reviewer closeout and settlement

Temporal/reliability and operator docs: `mcp:3661a563-d937-4c50-9a4b-761457f91f8c`.
Security: `mcp:e3ebedca-c5c7-4337-9e90-d7df316166b1`.
Domain: `mcp:57370cc7-31c7-4327-a165-be1da34a78be`.
All final source portfolios are **APPROVED**, with no material findings open.
See [the build record](../docs/temporal-build-record.md) for fixes and cut hashes.

After all owned scopes were reviewed, integrated and pushed, root settled all
six implementation threads and these three reviewer threads using T3 exact IDs.
The T3 thread list confirmed all nine as `settled=true`, `status=completed` at
2026-10-09 01:20 UTC. Worktree/history are retained. Root remained active through
the final handoff. Actual processing/services remain unexecuted on this host.
