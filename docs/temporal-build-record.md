# Temporal and scale build record

This build authors local orchestration and dataset functionality. It does not
establish a working runtime or a training-ready dataset. **No project workloads
were executed and no tests were authored.** The account's per-job isolation rule
remains active. The operator owns the first local run.

## Scope and worker handoffs

Baseline main/origin: `80e681df044450c93c52c919c21d0466a250a6d6`.
Build contract commit: `e4800faf85d804c7860fabc632a739809a4cad25`.
Started 2026-10-09 00:39 UTC. Each lane used an independent app-bound worktree,
owned only its assigned files, and handed root provisional local commits.
Root integrated them without committing before independent source review.

| Lane | Implementation model | Worker commits integrated |
| --- | --- | --- |
| B recipes/scenarios | Sonnet 5.5 medium | `84dd4cd`, `5ffb4bf` |
| E coordinator/runtime | GPT-6.1-Sol medium | `ae0dc9c` |
| D Temporal | GPT-6.1-Sol medium | `65f2130`, `429c456` |
| C templates/variants | Sonnet 5.5 medium | `5d4c742` |
| A formats/OCR | GPT-6.1-Sol medium | `d3aa02d` |
| F sharded releases | GPT-6.1-Sol medium | `c29b428`, `344c802` |

Root added shared configuration/contracts, confined task dispatch, the scale
bridge, local CLI commands, dependency extras, reference preset integration and
the six-case runbook. Root fixed variant PDF object numbering before review.
Worker hashes are handoffs, not main publication SHAs; final checkpoints are
recorded in [the build ledger](../planning/temporal-build-ledger.md).

## Independent Claude source review

Opus 5.5 medium was used only for reviews. Maximum active implementation/review
threads was three plus root. Ordinary T3 threads were reused for finding-scoped
follow-ups; no delegated child backing thread was used as a review continuation.
Unchanged approved portions carry forward; new findings receive narrow fixes.

Temporal/reliability reviewer:
`mcp:3661a563-d937-4c50-9a4b-761457f91f8c`.

- Round 1 requested fixes to incomplete receipt handling, pending/running stage
  status, operator store-lock retries, cancellation across Continue-As-New and
  exact release/profile artifact identity.
- Round 2 approved those fixes. Busy retries are finite, and approval hashes are
  distinct from profile/release-spec hashes. No signal manufactures review.
- Round 3 approved paused receipt handling, typed malformed proposal handling,
  digest-pinned Compose images and prerequisite documentation.
- Round 4 approved the exact F shard-result vocabulary. Cut diff SHA:
  `7887ea26b6174489302d1ddd8cba791b323f1a852b66a7d453b025e9bb811a44`.
  The separately read untracked scale command adapter was included in round 2.
- Round 6 approved coordinator `domain_receipt_commands` delegation for
  `release.shard`/`release.finalize`. Request binding, cancellation, session
  affinity, the bounded queue and other commands' generic ledger are unchanged.
  Coordinator diff SHA:
  `ac0be6cc819e82da6b1dfe7b8d91ff2c921dc986bb32f9c8795c7a82d8304222`.
  An amendment approved the three blocked-finalize count keys; combined diff SHA:
  `16eba61f4d30406eb4bd0646d4cc281f2bbdb2788ca8e78c2cf827e2117cd79e`.
- The original categorical Docker internal-port failure claim was corrected
  after root supplied official Docker documentation. The extra host bridge is a
  compatibility mitigation, not a runtime-proven fix. Its outbound access is
  documented; private processing remains separately confined.

Security reviewer: `mcp:e3ebedca-c5c7-4337-9e90-d7df316166b1`.

- Round 1 approved the security surface with low findings for model ownership,
  approved-format result filtering and a missing Heron preprocessor file.
- Round 2 approved fixes and root integration. It identified host-root ownership
  appearing as overflow uid in the worker namespace, which would refuse OCR.
- Round 3 approved the narrow owner-check split: the host enforces ownership;
  the confined worker retains mode-bit, inventory and pinned hash checks.
  Root snapshot diff SHA:
  `2cb492284363d7453fa3796567b79c47f0a6de659bb2c69552d91b0e7767c383`.
  OCR file SHA:
  `14f89915f28e1d931487f9414659fc15b0c57fa5bdfb0e25edc49dedd6fd4eb4`.
  Worker file SHA:
  `7fdbaf130cfad751756b414687569d35ac9b0904c920cb0accc26efad5fed4e3`.

Domain reviewer: `mcp:57370cc7-31c7-4327-a165-be1da34a78be`.
Round 1 requested two material fixes: the coordinator's flat 4096-object receipt
list prevented larger shard/finalization commands, and alignment swallowed fatal
storage/cancellation errors. Root delegated the two release commands to their
existing streamed domain receipts while preserving all final permission/evidence
rechecks; alignment now re-raises the exact batch fatal-error set. The narrow fix
review approved both changes, and approved the corrected failed-variant wording.
Cooperative cancellation checks were added between release cases, audit units
and claim publications; their final narrow review approved all six calls.
Final `shards.py` SHA:
`634e0df851e72c3fd4ae5250d7268973854576f76cc2cad8cd80c9479c7f3cf1`.
The rest of the domain surface was approved. Operator runbook/configs were approved by the Temporal reviewer in
round 5, with source-only command checks; no commands were run.
Source snapshots can include unrelated uncommitted docs; a diff hash
identifies the read cut, not blanket approval of every repository file.

The Temporal reviewer also approved the final dependency/record handoff after
one factual round-6 omission was filled, with no new review required. The locked
CPU index and uv pin are unchanged. Final domain/security/source and runbook
approvals are complete; publication/settlement metadata are root's operations.

## Authoring and dependency evidence

Dependency resolution/installation used uv 0.12.11 and Python 3.12.14, with
`uv.lock`. Optional extras separate Temporal SDK, scan utilities and OCR.
The selected installed versions are Temporal SDK 1.34.0, Docling 2.135.0,
EasyOCR 1.7.2, Pillow 12.3.0 and pypdfium2 5.14.0; CPU Torch sources remain
explicit. `uv lock` and `uv sync --frozen --all-extras` completed successfully.
That includes normal package installation, not application verification.

Workers reported source syntax parsing and Git whitespace checks only. Root
parsed all 54 Python sources with `ast.parse`, three recipe/release JSON documents
with `json.loads`, and `pyproject.toml`/`uv.lock` with `tomllib`; all completed.
`git diff --check HEAD` completed with exit 0. These were authoring checks. Parsing
does not import application code or exercise contracts, rendering or workflows.

Public Docker Hub metadata was read on 2026-10-09 for Postgres 16.10-bookworm,
Temporal auto-setup 1.29.1 and UI 2.34.0. Compose uses the observed multi-platform
digests. No images were pulled or run. Vendor SDK source and official upstream
documentation were inspected for APIs; service compatibility remains unexecuted.

## Limits retained in the handoff

- Only three packaged layouts and approved numeric presets exist. Reference
  profiles do not clone arbitrary statements or establish bank coverage.
- Synthetic truth has one account per statement. Currency support depends on
  the actual frozen snapshot and validity intervals. The packaged snapshot is a
  fictional four-code subset, not authoritative worldwide metadata.
- Scan/OCR resources, native libraries, runtime isolation, replay, cancellation,
  service availability, generated-PDF quality and throughput are unmeasured.
  The coordinator holds one job slot and opens a store session per request.
- Wording integration accepts an already-reviewed local artifact; it runs no
  LLM. Its model/prompt provenance does not grant training/redistribution rights.
- Fixture template approval never promotes alignment to human gold. Nonfixture
  reviewed selection is bounded to 1000 total canonical/variant documents.
  Staging reserve is not a store quota; cleanup and migration are not automatic.

No application imports, CLI commands, Ruff/mypy/pytest, PDF renders, OCR/model
jobs, benchmarks, containers or probes were run. No private PDFs were received
or processed. No model was trained. Follow [the first-run guide](temporal-local-runbook.md)
on the separately authorized local machine for actual operational evidence.

## Publication and completion

Root pushed nine reviewed code/deployment/runbook checkpoints separately to main,
ending at `7dfeeef76bd9f7a25922a5f91ce5791a0052026d`, verified against
`origin main`. The complete implementation source checkpoint is
`6c85cd750503d3aec74d51fc1449a3eefab4670a`. A final metadata checkpoint adds
this record and the completed ledger. Code/infra/dependency bytes (45 files)
were compared with the approved cut and found unchanged.

All six implementation threads and three review threads were settled in T3 after
their reviewed scopes were pushed; the thread list confirmed all nine completed
and settled at 2026-10-09 01:20 UTC. This closes the authorized authoring build,
about 42 minutes after start. The first actual run remains the operator's task.
