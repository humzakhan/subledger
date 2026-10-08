# Local pilot runbook

This is the user-operated path for the authored pilot. No application execution,
PDF rendering, test runs, lint/type workloads or benchmarks were performed during
the build. Independent code review is separate from running these commands.

## Prepare a fictional environment

Use Linux with local ext4 storage. The store and isolated worker adapter refuse
unsupported platforms/filesystems rather than choosing an unsafe fallback.
The fictional profile can use the ignored `local/` subtree; private documents
must remain outside the checkout on encrypted user-controlled local storage.

Install Python 3.12.14, uv 0.12.11, the locked core dependencies, systemd user
service support, bubblewrap, and WeasyPrint's native Pango/font prerequisites on
your local machine. Do not copy `.venv` or account credentials from OVH.
No pretrained OCR weights or inference server are needed for this pilot.

```sh
uv python install 3.12.14
uv sync --frozen --no-dev
```

This setup uses the network. Once packages and licensed local renderer assets are
prepared, invoke the installed `finlab` binary directly for processing. Do not
use `uv run` during a private offline session, because it can resolve dependencies.
Workers receive no network access; the private coordinator also needs operator
network denial and a separate OS identity inaccessible to hosted coding agents.

## Storage first

From the repository root, explicitly inspect then initialize the fictional store:

```sh
.venv/bin/finlab --config configs/pilot.yaml storage probe
.venv/bin/finlab --config configs/pilot.yaml storage init --bind
.venv/bin/finlab --config configs/pilot.yaml runtime inspect
```

Inspection is labeled inspection-only. It is not a proof that the executor has
been exercised. Missing prerequisites return a typed refusal. No command mounts
or formats a disk, changes host policy, or writes below an absent external mount.
Binding is idempotent for the same dataset; a different marker is a mismatch.

The finite `pilot fictional` command will freeze the declared synthetic families,
generate the 24 original PDFs, run the native evidence path, save draft companions
and fixture-only aligned labels, and report unresolved/ineligible cases. It will
not claim a training-ready dataset or manufacture human review. See the command
reference and synthetic/release module runbooks for the final argument names.

## Private external drive

Copy `configs/external-volume.example.yaml` outside the checkout. Replace the
mount path, stable filesystem UUID, input source and permission metadata paths.
Keep the trusted operator record, binding sidecar and permission files locally.
Use an already unlocked ext4 filesystem on encrypted storage; provisioning and
OS isolation are operator responsibilities, not actions performed by this CLI.

Every path in YAML is resolved relative to that YAML file. Replacing the mount
path while keeping the same UUID/dataset identity supports relocation. A new
empty drive is explicitly initialized as a new dataset. Data migration is never
automatic. An absent drive/source produces an unavailable status instead of
creating replacement storage on the internal disk.

Register only input files you may access. Access, training and redistribution
permissions are separate. Private documents are benchmark-only by default; your
own CSV requires access permission, not an invented publication/training license.
Do not share originals, financial values, OCR text or review packets with OVH
coding agents when reporting errors. Share safe error codes and opaque IDs.

## What this pilot produces

- Immutable original PDF objects and source observations/permissions.
- Actual page/word/cell evidence plus clearly marked normalized drafts.
- Local blank annotation packets and immutable human review revisions when used.
- Selected JSON records and `transactions-v1` CSV companions under distinct
  draft, reviewed or fixture namespaces.
- Frozen grouped split manifests and explicitly fixture-only JSONL until real
  template/label review and applicable permission gates are satisfied.

Generic native extraction is a conservative first adapter. Image-only, encrypted,
malformed, unknown-product and ambiguous documents can remain partial or fail
with an explicit reason. Fictional output demonstrates neither real-bank coverage
nor model quality. OCR, LLM extraction, crawlers and model training are deferred.
