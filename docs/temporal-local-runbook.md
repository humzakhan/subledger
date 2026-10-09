# First local Temporal dataset run

Start with six fictional statements using [scale-small.recipe.json](../configs/scale-small.recipe.json).
These instructions are authored, **not executed**. Code review does not establish
that the runtime, PDFs, OCR, service stack or dataset quality work. No tests were
written. Account rules prohibit those workloads on this hosted coding machine.

## 1. Prepare software and storage

On your authorized local Linux machine, use Python 3.12.14 and uv 0.12.11.
Install the locked orchestration extra during networked setup:

```sh
uv python install 3.12.14
uv sync --frozen --no-dev --extra orchestration
```

For raster variants add `--extra synthetic --extra ocr`. Installing these extras
does not download model weights or configure native libraries. Follow
[runtime preparation](storage-runtime.md) to create a copied base-Python runtime,
noneditable wheel and native/font snapshots. In its requirements export command,
add `--extra orchestration` and, when used, `--extra synthetic --extra ocr`.
Run both coordinator and workers with that packaged interpreter. A venv pointing
back into this checkout is not a worker runtime. Do not use `uv run` while private
offline processing is active.

Use [scale-native.yaml](../configs/scale-native.yaml) for fictional work. Its
synthetic source ID matches both example recipes. For private documents, copy
[external-volume.example.yaml](../configs/external-volume.example.yaml) outside
the checkout, retain a synthetic source for generation, and supply actual local
paths, permissions, filesystem UUID and dataset binding. An absent external drive
does not initialize replacement storage. Changing mounts is separate from
migrating datasets. No command mounts, unlocks or formats a drive.

Examples below assume the runtime was provisioned at `/opt/finlab-r1` and the
fictional config remains in this checkout. Replace both paths for your deployment.

```sh
/opt/finlab-r1/bin/python3.12 -m finlab --config configs/scale-native.yaml storage probe
/opt/finlab-r1/bin/python3.12 -m finlab --config configs/scale-native.yaml storage init --bind
/opt/finlab-r1/bin/python3.12 -m finlab --config configs/scale-native.yaml runtime configure /opt/finlab-runtime-setup.json
/opt/finlab-r1/bin/python3.12 -m finlab --config configs/scale-native.yaml runtime inspect
```

Inspection reports prerequisites and `INSPECTION_ONLY`, not a runtime pass.
Processing requires ext4, a systemd user manager, delegated cgroups v2 and
bubblewrap >=0.7.0. The runtime and all descendant model files must remain
unchanged during a session; reject group/world-writable models and unsafe owners.

## 2. Start the local orchestration service

Follow [Temporal deployment](temporal.md) for Docker Engine >=28, Compose,
digest-pinned image prefetch and a local `0600` environment file holding the
PostgreSQL password. Temporal history contains opaque metadata only. PostgreSQL
has no published port; gRPC/UI bind localhost, with UI optional. Auto-setup is a
deprecated upstream development helper; upgrading it needs a schema migration
plan. No services are started by installing the Python package.

```sh
docker compose --env-file /local/operator/temporal.env -f infra/temporal/compose.yaml up -d postgresql temporal
/opt/finlab-r1/bin/python3.12 -m finlab temporal namespace-init
/opt/finlab-r1/bin/python3.12 -m finlab --config configs/scale-native.yaml temporal worker
```

Keep the worker in its own local terminal. Start only one worker for this data
root: a lifetime `temporal-worker.lock` prevents a second coordinator. The store
session lock is held per request, so operator review commands can run between
jobs. Brief operator lock contention retries with bounded backoff.

Private workers have no outbound network. The coordinator needs an OS identity
and network policy that permit only local Temporal/systemd communication while
denying external access. Compose alone does not enforce that private boundary.
Hosted T3/Claude/Codex must not be able to read private storage or receive it in
prompts/logs. Docker's control-plane bridge is separate from worker confinement.

## 3. Register and run six fictional cases

In a second local terminal:

```sh
/opt/finlab-r1/bin/python3.12 -m finlab --config configs/scale-native.yaml synth recipe-register configs/scale-small.recipe.json --recipe-id first-scale
/opt/finlab-r1/bin/python3.12 -m finlab --config configs/scale-native.yaml temporal start dataset first-scale-build --recipe-id first-scale --window-size 2
/opt/finlab-r1/bin/python3.12 -m finlab temporal status first-scale-build
```

The workflow freezes the recipe, snapshot and family/group/split declaration,
generates one canonical case at a time, renders it, runs actual intake, and
stores truth, PDF, evidence, draft and fixture alignment separately. Temporal
receives only IDs, hashes, counts and status. Processing `completed` means its
artifacts were produced; alignment can still be partial. It is not dataset or
model-quality approval.

For a direct single-case operation without Temporal, explicitly freeze first:

```sh
/opt/finlab-r1/bin/python3.12 -m finlab --config configs/scale-native.yaml synth recipe-freeze first-scale
/opt/finlab-r1/bin/python3.12 -m finlab --config configs/scale-native.yaml synth case first-scale --case-index 0
```

IDs bind immutable inputs. Repeating the same recipe/case reuses verified
artifacts; changing a definition requires a new recipe ID. A seed identifies
choices, not byte-identical rendering/OCR across environments. Keep the first
recipe small; the 600-case example is for a later operator run.

## 4. Review representative outputs and release shards

Privately inspect actual generated PDFs and evidence for one representative per
family: indices 0, 2 and 4 for the six-case recipe. Use the existing document CSV
export/review packet workflows when useful. Template approval records your
declaration; neither the agent nor a Temporal signal can perform human attention.
Only set these flags after the checks are complete:

```sh
/opt/finlab-r1/bin/python3.12 -m finlab --config configs/scale-native.yaml synth approve-recipe first-scale opaque-reviewer --representative 0 --representative 2 --representative 4 --method single_annotator_two_pass --human-reviewed --visible-fields-checked --rows-checked
```

Copy [scale-release.example.json](../configs/scale-release.example.json) to a
local operator file. Replace its zero SHA with the actual approval receipt SHA;
the placeholder grants nothing. Keep `fixture_test` and `visible_extraction` for
the first run. A normalization release may exclude unresolved financial fields.

```sh
/opt/finlab-r1/bin/python3.12 -m finlab --config configs/scale-native.yaml dataset release-register /local/operator/first-release.json --release-id first-release
```

Registration returns `artifact_sha256` (the exact release spec, distinct from
`registration_artifact_id`) and `shard_count`. Use those exact values below:

```sh
/opt/finlab-r1/bin/python3.12 -m finlab temporal start release first-release-build --release-id first-release --artifact-sha256 ACTUAL_SPEC_SHA --shard-count 3 --approval-artifact-sha256 ACTUAL_APPROVAL_SHA
/opt/finlab-r1/bin/python3.12 -m finlab temporal status first-release-build
```

Each shard streams JSONL examples and audit counts into immutable objects.
Finalization rechecks permissions/selected artifacts and writes per-split indexes
plus the final manifest. Missing/ineligible cases stay visible in coverage or
exclusions; a missing shard cannot become a completed release. No eligible
examples blocks finalization. Fixture references remain
`FIXTURE_ONLY_NOT_TRAINING_READY`, regardless of template review. Training and
redistribution need their own permissions and genuine reviewed label selections.
This version caps a nonfixture reviewed selection at 1000 total documents.

## Reference formats, scans and accepted wording

For a permitted reference statement, use a private configured source and the
existing `source import` command to obtain its opaque document ID. Start
`temporal start format FORMAT_WORKFLOW_ID --document-id DOCUMENT_ID`. The domain
produces a content-free proposed geometry profile and waits for a registered
format approval. Locally run `format approve PROFILE_SHA OPAQUE_REVIEWER LAYOUT GROUP_ID
--template-family-id FAMILY_ID --visible-layout-checked --permission-checked`,
then send `temporal signal FORMAT_WORKFLOW_ID approve --approval-artifact-sha256 APPROVAL_SHA`.
The receipt must match the exact proposal; signals do not fabricate review.

The recipe's family/layout/group must match that approval. `synth recipe-from-profile
BASE_RECIPE_PATH APPROVAL_SHA --recipe-id NEW_RECIPE_ID` registers a new immutable
definition with approved geometry presets. It derives horizontal margins only,
keeps private financial content out, and selects packaged templates. It does
not reproduce every layout or clone a bank's PDF automatically. Reference-source
access and applicable training/redistribution rights are checked separately.

For scans, follow [the Docling bundle manifest](formats.md) before freezing a
new recipe. Set `intake.ocr_backend: docling`, its exact manifest SHA, and
`ocr_artifacts_subdir: models/docling`. Prefetch listed Heron, TableFormer and
EasyOCR EN/FR files, including `preprocessor_config.json`; license each artifact.
No first-use download is allowed. Add explicit recipe `variants` presets such
as `clean-scan` or `cropped-scan`. OCR always remains unreviewed/partial evidence.
Scan variants must undergo their own intake; lost/cropped values remain unresolved.
Representatives must include every declared preset for every family.

Native defaults are one job, one native thread, 2 GiB RSS and 120 seconds.
OCR can need more memory/time, especially at model startup. Adjust local limits
from measured machine capacity; no throughput/RSS claim has been established.
Tmpfs scratch counts against the worker memory limit, and defaults reserve at
least `max_pdf_bytes + 4 * max_worker_output_bytes` free blocks before dispatch.
This is a staging bound/reserve, not a whole-store quota or automatic cleanup.

`synth wording-register ACCEPTED_JSON_PATH` registers an offline description pool
with model/prompt/seed provenance. Set its exact returned SHA as `wording_id` in
a new recipe. This adapter does not run an LLM. Code owns dates, amounts, signs
and balances; wording only changes fictional descriptions. Unknown wording
rights keep training/redistribution unknown. Built-in wording needs no model.

## Pause, cancel and recover

```sh
/opt/finlab-r1/bin/python3.12 -m finlab temporal signal WORKFLOW_ID pause
/opt/finlab-r1/bin/python3.12 -m finlab temporal signal WORKFLOW_ID resume
/opt/finlab-r1/bin/python3.12 -m finlab temporal signal WORKFLOW_ID cancel
/opt/finlab-r1/bin/python3.12 -m finlab temporal signal WORKFLOW_ID cancel-active
```

Pause and cooperative cancel take effect between stages; `cancel-active` uses
Temporal cancellation and awaits scoped cleanup. A timeout is not proof that a
worker died. Unconfirmed cgroup termination quarantines admission and requires
operator recovery. Stop the worker before storage recovery, reconcile its
recorded attempts with `storage recover`, then restart. Only the recorded owned
unit may be killed. Missing-unit recovery needs the exact operator assertion
documented in [storage recovery](storage-runtime.md); never abandon blindly.

After missing media or an uncertain storage failure, reconnect the same bound
volume and restart the coordinator. It does not hot-swap or auto-create a store.
Start a new workflow ID with the same immutable recipe/release ID and known
`--start` cursor; domain receipts reuse completed work. Query final cancelled
results in local Temporal UI/history for its cursor. Closed workflows do not
accept `resume` signals. Changed source/environment/release inputs can require a
new identity. Preserve staging and receipts for recovery; no cleanup is automatic.

The current workflow capacity is one physical job. Scale comes from compact
recipes, bounded windows, Continue-As-New and streamed shards. Multiple data
roots/machines, dynamic collectors, arbitrary bank adapters, live LLM wording
generation, multi-account synthetic truth and model training are follow-up work.
