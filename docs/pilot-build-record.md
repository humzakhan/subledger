# Local dataset pilot build and review record

## Scope and execution status

Authoring began **2026-10-08 23:00:37 UTC**. The user's hard deadline is
2026-10-09 06:00:37 UTC; work aims to finish earlier. The approved behavior plan
is [the pilot specification](../planning/local-dataset-pilot-build-plan.md), with
the later no-tests/no-validation scope in
[the workstream](../planning/implementation-workstream.md).

The user authorized implementation, parallel ordinary T3 worktrees, code review,
and publishing reviewed work. **No tests were authored or run. No application,
PDF rendering, OCR, inference/training, benchmark, runtime probe, Ruff, mypy or
pytest execution was performed.** The review/CSV worker disclosed one incidental
`python3 -m py_compile` invocation on its two owned files before rereading the
scope; generated cache files were removed. This deviation is recorded honestly
and is not a runtime pass. No repeat syntax/validation run was performed.

Dependency metadata resolution (`uv lock --offline`) updated WeasyPrint's declared
minimum to 68 for its URLFetcher API; the locked installed version remains 70.0.
Source/diff reads, filesystem metadata inventory and Git operations are distinct
from application execution. No private statement has been supplied or processed.
There are no generated PDFs, extracted datasets, scores, or trained models in
this authoring checkout.

## Worktree ownership

| Workstream | Model | Provisional owned implementation |
| --- | --- | --- |
| Storage/runtime | Codex gpt-6.1-sol, high | `f41b13f`, follow-up fixes `a9b0673`, `28ddba1`, `5390b8d` |
| Native intake/normalization | Codex gpt-6.1-sol, high | `958814c`, `9593c3a` |
| Fictional generation/alignment | Claude Sonnet 5.5, medium | `ce2ad20` |
| Blind review/CSV | Claude Opus 5.5, medium | `a4e95f8` |
| Grouped release/evaluation | Codex gpt-6.1-sol, high | `2a74ab6`, follow-up fixes `4d5bcfa` |

The orchestrator owns shared contracts/configuration/CLI/pilot/runbooks and
integration corrections. Each implementation uses a separate T3-bound worktree;
workers do not push or merge. At most three workers/reviewers run alongside root.
The user authorized settling a thread after its work is approved and merged.
Worker hashes identify local worktree handoffs; `main` contains their corresponding
integration commits and the orchestrator's reviewed corrections.

## Independent Claude review

Claude Opus 5.5 at medium effort reviews exact source cuts in a separate worktree.
Review is read-only and executes no application workloads.

1. **Foundation round:** `0c633d4..2c7c8e8`, changes requested. Material findings
   were loss of existing ambiguity during normalization and unavailable-unit
   recovery getting permanently blocked. Additional findings covered native
   source symlinks, total writable disk space, late restore-binding conflict,
   fixture row status and currency-snapshot provenance.
2. **Review/export and correction round:** `2c7c8e8..b2c8529`, changes requested.
   This includes blind packets/binding/approvals, the 37-column CSV contract,
   expanded CLI, finite pilot glue and the first financial-provenance corrections.
   Earlier ambiguity/row-status/alignment-snapshot fixes were accepted. New
   findings covered inline values inside PDF words and reviewed-gold snapshot
   provenance, plus a known final packet-report API mismatch. These are corrected
   in subsequent root commits and await the final concrete review.
3. **Release/evaluation round:** `b2c8529..ce8aad4`, changes requested. The earlier
   inline binding, immutable candidate snapshot, CLI report, scoped recovery,
   copied runtime and restore-preflight fixes were accepted. Account anchors
   differed between whole-line drafts and value-only gold, blocking correct row
   matching. A second finding separated visible printed labels from semantic
   normalization abstention. Both corrections are integrated in `c930e91`, with
   shared word indexes in `5ff99de` to avoid rebuilding documents per account
   pair; those corrections were approved in the final integration review. Multiple
   non-shareable fields inside one evidence word remain a documented binder
   limitation. The current synthetic spec intentionally requires unique parents.
4. **Bounded runtime round:** `ce8aad4..299b18d`, read-only review accepted
   fixed writable inodes, bounded private tmpfs, fixed-inode lifecycle signals
   and the inherited allocation syscall guard. The initial version finding
   incorrectly placed bubblewrap's `--size` introduction at 0.10.0.
5. **Version correction:** the reviewer withdrew that compatibility claim after
   root supplied [the upstream 0.7.0 release](https://github.com/containers/bubblewrap/releases/tag/v0.7.0).
   The runtime cut has no material findings remaining. The clear 0.7.0 minimum
   prerequisite is implemented in `85a7e7e`; optional syscall errno changes are
   deferred.
6. **Final integration:** **APPROVED**, exact source
   `85a7e7e713bdaeceb0dda11d08abdfed21d519d3`, range `299b18d..85a7e7e`, on
   **2026-10-09 00:02:25 UTC**. Claude Opus 5.5, medium, found no remaining
   material defect in the account/visible-task corrections, minimum-version
   metadata, source-copy cleanup, private CLI summaries and reviewed record.
   This is source/diff review, not runtime validation. Table-cell-only account
   anchors retain strict matching; the new contained-word shortcut fails safe
   when no actual word evidence exists.

Responses so far: all ambiguous/unreadable/unsupported values stay unresolved;
missing visible fixture fields retain issues; normalization snapshots are exact
immutable inputs; human review revisions keep separate genuine operator
attestations. Missing unit metadata requires an explicit scoped operator
quiescence assertion, with no automatic claim of death. Unique inline values
can bind to actual whole-word boxes with explicit coarse-geometry provenance;
multiple matches remain errors. Native libraries/fonts
must be copied under the runtime root without symlinks. Restore binding is
preflighted. The writable-space correction is reviewed and integrated: only three
fixed host files are writable per job, each size-limited; private scratch is a
sized tmpfs. An inherited syscall guard blocks physical-allocation paths that
bypass file-size limits. These authored mechanisms have not been exercised.

The approved source was published to `main` and `origin/main` on
**2026-10-09 00:03 UTC**. The orchestrator advanced all **37** implementation
checkpoints in order, pushing after each; read-only remote-head inspection
confirmed `85a7e7e713bdaeceb0dda11d08abdfed21d519d3`. This final documentation
handoff follows that source cut without changing package code. Historical
provisional commits are implementation checkpoints, not statements that those
intermediate trees were usable or runtime validated.

## Practical limits

- Linux/direct ext4 and the documented systemd/cgroup/bubblewrap packaged runtime
  are the current adapter. No macOS/Windows execution fallback is provided.
- Generic native drafts remain partial; mixed/image pages, including logos,
  report `needs_ocr`. OCR is disabled and private bank formats remain uninspected.
- The pilot declares 24 fictional cases, three related layouts, English/French,
  and CAD/USD/EUR/JPY. This is planned inventory, not observed output coverage.
  English JPY grouping can remain ambiguous under the documented money parser.
- JSON retains provenance and unsupported fee/FX-rate extensions; CSV is a flat
  companion. Fixture labels never become human gold or training readiness.
- Runtime inspection and startup guards are authored mechanisms. Their OS/VFS,
  native-library and device-loss behavior remains unexecuted. Private coordinator
  encryption, identity isolation and network denial are operator responsibilities.

The user's next execution path is [the local runbook](local-pilot.md), after
[runtime preparation](storage-runtime.md). Keep private content on the user's
encrypted local storage; share only stable error codes and opaque IDs with hosted
coding agents.
