# Finance Models Lab: local dataset pipeline and pilot build plan

Prepared: 2026-10-08. Baseline repository: `humzakhan/finance-models-lab`,
`main` at `c42466790837fa0fc41458ad57793a9844592ec3`.

This is a self-contained implementation handoff for a coding agent or engineer.
The current deliverable is this plan. No pipeline implementation, PDF processing,
rendering, OCR, model execution, training, or private-data transfer is authorized
by the act of writing or reviewing it. The user will review the approved plan
before implementation begins. Proposed commands and checks below do not exist
yet unless explicitly identified as existing scaffold commands.

## 1. Outcome and acceptance boundary

Build a local command-line application that can:

1. Initialize a dataset store on a configured local directory or external volume.
2. Import permitted PDFs without duplicating their original bytes on retries.
3. Extract versioned page evidence and make a bounded extraction draft.
4. Normalize supported financial fields with exact, explicit rules.
5. Support a human annotation and review workflow against the original PDF.
6. Produce a corresponding transaction CSV and complete structured JSON record.
7. Generate fictional financial truth, render synthetic PDFs, extract actual PDF
   evidence, and align visible answers to that evidence.
8. Freeze grouped splits, score extraction, and export a permission-checked,
   reproducible dataset manifest and JSONL examples.
9. Run a small fictional end-to-end pilot through the same modules and CLI that
   will later process permitted real statements on the user's private machine.

The first evidence-backed real pilot remains Canada/Quebec, English and French.
Design contracts for multiple accounts and currencies from the beginning. Actual
automatic extraction support is declared by adapter and observed slice, never
inferred from the contract. All North American banks, providers, languages,
currencies, and formats remain the long-term objective. Expansion into the US,
Mexico, Spanish, loans, investments, and other products requires explicit later
coverage and product rules; it is not a first-pilot claim.

The first model-shaped task, if the benchmark later justifies it, is copying
visible statement fields into structured output with evidence. Deterministic
code handles normalization and arithmetic. This build produces datasets and
baselines; it does not select or train a foundation model.

**Build completion means a runnable, tested fictional pilot on an authorized
local/isolated environment, plus a documented private-runtime setup and intake
workflow.** Private real-data readiness is a separate gate requiring the user's
actual operating system, drive, deployment isolation, and permitted documents.
Do not call an unexecuted implementation complete because tests were blocked.

## 2. Existing state and decisions already settled

The repository contains one installed `src/finlab` Python package. Its existing
CLI only displays help/version; stage modules are docstring placeholders. There
are no application behavior tests or working data adapters. No user statements
have been inspected. There is no external drive configured in this checkout.

Use the existing toolchain and lockfile:

| Component | Existing choice | Build use |
| --- | --- | --- |
| Python | 3.12.14 | Runtime, exact rules, process coordination, SQLite |
| uv | 0.12.11 | Frozen dependency installation |
| Typer | Locked dependency | One CLI; no service API |
| Pydantic | Locked dependency | Typed, versioned boundary validation |
| PyYAML | Locked dependency | Safe configuration loading |
| pdfplumber | Locked dependency | Native PDF words, tables, geometry, previews |
| Jinja2 | Locked dependency | Reviewed fictional HTML templates |
| WeasyPrint | Locked dependency | Bounded local PDF rendering |
| SQLite | Python standard library | Single-coordinator manifest and attempts |
| HTTPX | Already installed | Reserved for later permitted public acquisition |
| Docling / CPU Torch | Existing optional OCR extra | Conditional local OCR adapter |
| Ruff / mypy / pytest | Existing development group | Authorized implementation checks |
| bubblewrap + systemd user services / cgroup v2 | Operator-provisioned Linux tools; not installed by this plan | Worker confinement, hard limits, whole-cgroup termination |

Install from `uv.lock`; exact installed versions are recorded in each run's
environment manifest. Do not incidentally upgrade the scaffold. Native renderer
libraries and fonts need platform provisioning independent of Python wheels.
The current ignored `.venv/native` extraction is an OVH-host-specific workaround,
not a portable deployment bundle or proof that rendering works.

No n8n, Temporal, Redis, PostgreSQL, object-storage service, Docker requirement,
web application framework, runtime agent framework, or always-running scout is
needed for this milestone. No dependency is added merely to implement interfaces.
If implementation needs a newly imported third-party package, add it directly
and intentionally to the appropriate group, update the lock, and review the diff.

Use the existing canonical skills for development: Python engineering, document
intake, financial normalization, dataset curation, synthetic statements, data
collection, and evaluation review. They describe engineering responsibilities;
they are not unattended pipeline workers. Preserve their single canonical source
in `.agents/skills`; provider wrappers continue to reference it.

## 3. Execution, privacy, and handoff rules

This checkout runs on OVH with hosted coding agents. Private originals, OCR text,
financial values, account identifiers, annotations, previews, source filenames,
and sensitive derivatives must not enter this checkout or hosted-agent prompts,
tool results, logs, or review attachments. Develop and review using fictional
fixtures. Actual statement processing runs on the user's hardware and encrypted
local storage, using a runtime identity/storage boundary inaccessible to coding
agents and outbound network denial.

On this account, read `/srv/t3code/.agents/skills/remote-testing/SKILL.md` at the
start of a session. Its current rule is: **Test execution remains blocked until
per-job isolation is configured.** Do not bypass through OVH, direct SSH, CI,
another account, or a wrapper. Do not restart T3, change active sessions, grant
root, change network policy, or configure that account's runner as part of this
build. Package/document authoring permissions do not lift workload restrictions.

The implementation agent may author source and tests under the applicable task
authorization. Runtime verification must use an authorized isolated executor or
an authorized local development machine whose own instructions allow it. Record
blocked checks honestly. Runner availability is an external prerequisite, not
an invitation to silently deliver untested code as ready.

Networked package/font/model acquisition is a separate setup activity. Private
processing uses verified prefetched artifacts. `uv run` must not resolve or
download packages during private runs: invoke the prepared environment's `finlab`
binary directly. Disable remote OCR services and enforce network denial at the
OS boundary; an OCR option alone does not stop first-use model downloads.

The reference acceptance environment is **Linux on local block storage with
POSIX locking, rename, and directory-sync semantics**. Do not claim macOS or
Windows runtime support from wheel availability. Portable contracts and business
logic should avoid unnecessary Linux coupling; mount verification, file locking,
worker confinement, and durability sit behind platform boundaries. Unimplemented
platform safety adapters return `unsupported_platform`. Another target OS can be
added deliberately once its filesystem and isolation tests are available.

## 4. Architecture and module ownership

Keep the existing flat package. Add focused helpers where their responsibilities
would otherwise overload the placeholders; do not create a second application.

| File / directory | Responsibility |
| --- | --- |
| `src/finlab/cli.py` | CLI argument parsing, exit codes, safe summaries |
| `config.py` (new) | Validated config, relative-path resolution, effective hashes |
| `contracts.py` | Versioned artifact, evidence, field, record and release types |
| `store.py` | Volume guard, immutable objects, coordinator lock, manifest |
| `platforms/` (new) | Linux mount identity and worker confinement boundaries |
| `batch.py` | Sequential coordinator, bounded subprocesses, retries and recovery |
| `sources.py` | Local source registration and provenance; no internet crawler |
| `intake.py` | Native PDF adapter and lazy optional OCR adapter |
| `extract.py` (new) | Conservative table/layout extraction adapters |
| `normalize.py` | Versioned exact financial and date rules |
| `review.py` | Blind annotation packets, validation, approval and revisions |
| `synth/truth.py` (new) | Fictional numeric truth and independent arithmetic checks |
| `synth/render.py` (new) | Reviewed templates, bounded renderer, provenance |
| `synth/align.py` (new) | Actual PDF evidence to visible-truth alignment |
| `synth/templates/` (new) | Packaged fictional HTML/CSS and licensed local assets |
| `evaluate.py` | Frozen gold comparison and complete row metrics |
| `release.py` | CSVs, grouped JSONL export, permissions and release manifests |
| `tests/` | Meaningful fictional behavior, integration and fault tests |
| `configs/` | Nonsensitive example configs and inert coverage registry |
| `docs/` | Current setup, contracts, CLI and local pilot runbook |

Update stale bootstrap-only language in root instructions and documentation
when implementation is authorized. Preserve execution restrictions, privacy,
financial invariants, and honest support claims. Archived CAD-only schemas remain
historical. Produce current schemas from current contracts into `schemas/current/`;
do not revive the archived fixture as a universal schema.

Logical flows:

```text
local PDF -> immutable original -> canonical page evidence
          -> raw extraction draft -> deterministic normalized draft
          -> human gold revision -> reviewed normalized record -> CSV

fictional truth -> frozen split assignment -> reviewed template -> actual PDF
                -> same intake -> evidence alignment -> visible-answer labels
                -> validated synthetic examples

reviewed eligible records -> frozen grouped splits -> evaluation / dataset export
```

Imports, stage attempts, human labels, synthetic truth, and releases have separate
identities. Normalization does not mutate originals or raw extraction. Reviewed
labels are not overwritten by a new parser run. Export consumes selected immutable
revisions rather than whichever mutable file happens to be newest.

## 5. Configuration and replaceable storage

Use one UTF-8 YAML configuration, validated strictly after `yaml.safe_load`.
Reject unknown fields, invalid limits, unsupported contract versions, and unsafe
paths. Resolve relative config paths against the configuration file's directory,
never the shell's current working directory. No environment-variable expansion
or shell execution inside YAML. Explicit CLI options override only documented
config keys; hash the resolved effective stage options.

An illustrative **fictional-development** config:

```yaml
config_version: "1"
runtime:
  profile: fictional_development
storage:
  mode: directory
  root: ./fictional-store
  binding_file: ./fictional-store.binding.json
  mount_root: null
  expected_volume_id: null
  expected_dataset_id: null
sources:
  - source_id: fictional-pilot
    path: ./fictional-store/pilot-input
    kind: fictional
    permission_record: ./fictional-permissions.json
    recursive: false
limits:
  max_pdf_bytes: 26214400
  max_pages: 100
  max_page_pixels: 20000000
  max_worker_seconds: 120
  max_worker_memory_bytes: 2147483648
  max_worker_tasks: 64
  max_worker_open_files: 256
  max_worker_output_bytes: 134217728
  max_rows_per_account_for_scoring: 1000
  max_pending_tasks: 1
  workers: 1
  native_threads: 1
intake:
  native_backend: pdfplumber
  ocr_backend: disabled
normalization:
  ruleset_version: "1"
  currency_snapshot: ./currency-metadata.json
logging:
  include_source_paths: false
```

These are proposed conservative starting limits, not measured performance claims.
Apply per-stage settings for heavier optional OCR only after measuring the actual
machine. Keep OCR off by default. The example permission and currency files must
be supplied as complete fictional fixtures by the build; do not reference missing
files in the shipped pilot configuration.

For an external drive use `storage.mode: external_volume`, an explicit
`mount_root`, and a data root below that mount. The expected volume identifier is
obtained by a read-only probe and intentionally bound at initialization. The
dataset identifier is generated once and stored in a versioned marker. A private
config remains outside the repository and contains those local deployment values.

Implement a concrete `LocalStore` with `probe`, `initialize`, `read_object`,
`publish_object`, `verify_object`, and manifest sessions. Directory and external
profiles share these operations; `VolumeGuard` handles mount/device validation.
A storage protocol or plugin registry is unnecessary for one implementation.
Do not implement speculative cloud adapters. Never let stages concatenate the
configured root with arbitrary user-supplied path strings.

Required storage behavior:

| Situation | Required result |
| --- | --- |
| Directory profile, explicit first initialization | Create the requested development root and marker |
| Expected external volume mounted, dataset folder absent | Initialize child folders only after volume validation |
| Existing bound store | Verify marker/schema, preserve contents, return idempotently |
| External volume absent | `storage_unavailable`; no directory/DB creation beneath its mount path |
| Different volume at the configured mount | `volume_mismatch`; no writes |
| Wrong dataset marker or unbound processing config | `dataset_mismatch` / `storage_unbound`; no writes |
| Read-only volume or full disk | Explicit operational failure; no success publication |
| Same dataset/volume remounted at a new path | Update config; internal relative object references remain valid |
| New empty drive | New dataset initialization; existing data migration is explicit |
| Missing input directory | Source marked unavailable; batch report remains inspectable |
| Corrupt committed object or manifest | `integrity_failure`; affected cache/release is blocked |

Never create the external mountpoint itself. Its presence is insufficient:
validate OS mount information, stable volume identity, device relationship, and
dataset marker. For Linux v1, `expected_volume_id` is `fsuuid:<filesystem-UUID>`
for the mounted filesystem, including ext4 on an already unlocked LUKS/dm-crypt
device. Resolve `/dev/disk/by-uuid/<UUID>` to the block device and compare its
current major:minor pair with the exact `mount_root` entry in
`/proc/self/mountinfo`. Major:minor and `st_dev` are session checks, not persistent
identity. Decode mountinfo path escapes before exact comparison; require its
filesystem-root field to be `/` and reject duplicate/ambiguous entries and bind
mounts. Read-only probe reports the UUID without writing or automatically binding.
V1 filesystem allowlist is **ext4 only**. Network filesystems, exFAT, NTFS, FUSE,
other filesystems, absent UUID resolution and unsupported mounts fail with typed
reasons. Add another filesystem only after its locking/publication/durability
suite passes. Mount labels, names and `Path.is_mount()` are not identity checks.

Directory mode uses the same ext4-only reference filesystem acceptance; it relaxes
the external mount/UUID binding requirement for explicit fictional development,
not locking/durability requirements. Kernel mountinfo root `/` rejects subdirectory
binds but does not alone distinguish a whole-filesystem bind. Reject additional
mount aliases for the selected device and require the external deployment's
trusted operator record to declare its direct mount. Mount administration is an
operator trust boundary; do not claim generic detection of all privileged mount
manipulations from one mountinfo field. Never infer physical drive identity from
a user-provided label, and test the supported direct-mount/no-fallback profile.

Retain an opened root directory anchor and use descriptor-relative, no-symlink
artifact operations where supported. Recheck the volume before publications and
manifest writes. Path validation followed by an unchecked absolute-path write is
not sufficient against a mount change. The private deployment must also make the
underlying unmounted mount location unwritable to the runtime identity, including
existing child paths, so a race cannot create data or SQLite journals on the
internal disk. Provision this on the user's machine as an operator setup step;
the application must not mount/format drives, change ownership, or acquire root.
Document and test the SQLite database/journal path behavior under mount removal
in addition to artifact operations. If this boundary cannot be established,
`doctor` must refuse private external-volume readiness.

The application cannot guarantee an unplugged device loses no data. It detects
and reports unavailable storage, preserves verifiable completed work, and checks
integrity before resuming. Recommend clean application shutdown and OS safe eject.
Do not claim transactional atomicity across SQLite and arbitrary filesystem files.

## 6. Store layout, identity, and durability

Everything sensitive is under the configured data root, including temporary
files, labels, previews, logs and reports. Do not default to `/tmp`, the checkout,
or a user's home directory for private content. Worker temporary directories and
library caches must be explicitly redirected or denied by confinement.

```text
<data-root>/
  store.json                       # dataset ID, schema, creation metadata
  manifest.sqlite3                 # coordinator-owned catalog
  coordinator.lock                 # OS lock, not a PID-only sentinel
  objects/sha256/<prefix>/<digest>  # immutable bytes; media type in manifest
  staging/<attempt-id>/             # worker-owned temporary output
  review/work/<opaque-doc-id>/      # editable local annotation working files
  pilot-input/                     # explicit fictional pilot source; initialized empty
  exports/{drafts,reviewed,fixtures,releases}/ # separate immutable output namespaces
  reports/<run-id>/                 # local reports and safe event logs
```

Output subtrees are `exports/drafts/<doc-id>/<draft-artifact-id>/` with a `DRAFT`
marker, `exports/reviewed/<doc-id>/<revision-id>/` for private reviewed companions,
`exports/fixtures/<release-id>/` for labelled fixture-test packages, and
`exports/releases/<release-id>/` for eligible frozen datasets. Assemble bundles
in staging and publish immutable manifests; consumers require a manifest success
reference, not mere directory existence. Drafts are never approved releases.

Content hashes are SHA-256 of actual bytes, computed while streaming. Original
deduplication is byte-level: the same PDF has one original object and multiple
source observations when appropriate. Legitimate repeated transactions are never
deduplicated because their text or amounts match. Near-duplicate grouping is a
curation decision with an audit trail, not byte-hash import behavior.

Stage identity includes stage name, all ordered input artifact hashes, contract
version, backend/code version, effective options, and any relevant rule/font/model/
currency snapshot hashes. Define canonical JSON encoding for identity manifests:
sorted keys, UTF-8, fixed separators, no NaN/Infinity, decimal values as strings.
Hash the full declared inputs, not a short concatenation with ambiguous separators.
Record source commit and dirty state; require a source tree content fingerprint
for dirty development runs or reject them for reproducible release construction.

Repeated import must not add duplicate observations for the same source event.
The default observation key is the canonical identity hash of `(source_id,
normalized source-root-relative path, original byte hash)`. Normalize separators
and reject traversal; preserve filesystem case instead of folding distinct names.
Re-importing that tuple is a no-op, retaining its first acquisition timestamp.
`import --new-acquisition` explicitly adds a new opaque acquisition event ID to the
key and records new permission evidence where appropriate. Stage
success is cached only when all committed artifacts verify and their dependencies
match. A random renderer/OCR output is recorded as observed bytes; the stage key
does not imply bitwise determinism.

Publication protocol, owned by the coordinator:

1. Obtain the data-root OS lock; reject a second coordinator with `store_busy`.
2. Validate mount, root and dataset identity. Create a unique staging attempt.
3. Execute a bounded worker. It writes only in its permitted staging area.
4. Treat worker output as untrusted: open declared outputs relative to the attempt
   directory with `O_NOFOLLOW`, require regular files with `st_nlink == 1`, bound
   sizes, and reject symlinks, special files and extra undeclared files. Never
   accept a worker's claimed hash or arbitrary path. After worker termination,
   copy output through the opened descriptor into coordinator-owned staging
   inaccessible to the worker, hash copied bytes, validate contracts and fsync.
5. Publish the coordinator-owned, closed, validated file with same-filesystem
   `os.link` to its hash path. `EEXIST` means verify existing bytes; never overwrite
   them with `os.replace`. Sync the containing directory and remove the staging
   link when safe. Never hardlink worker output directly into the final store.
   No cross-filesystem atomic publication claim is made.
6. After all referenced objects are durable, commit manifest references and the
   success state in one short SQLite transaction.
7. On failure retain a bounded recovery record if storage is available. Completed
   but unreferenced objects are safe orphans; missing published references are
   integrity failures. SQLite and object writes do not form one global transaction.

Use local filesystem SQLite with foreign keys enabled, parameterized SQL,
explicit transactions, a bounded busy timeout, and one writer. Start with rollback
journaling (`journal_mode=DELETE`) and `synchronous=FULL`; inspect the effective
settings instead of assuming pragmas succeeded. This is a design choice for the
single-writer removable-store pilot. Durability still depends on filesystem and
device behavior; reject unsupported/network filesystems. Do not disable sync or
automatically enable WAL for performance.

Manifest entities: documents, source observations and permissions, artifact
objects, stage executions, attempt history, annotation revisions, group/split
assignments, evaluation runs, and releases. Keep private row/field values in
artifact JSON rather than mirroring them across SQL tables. Schema migration is
versioned, backed up, and explicit. Unknown newer schema versions fail safely.

Before launch, durably record the opaque transient unit name in the attempt row.
If this write fails, do not launch. A worker service can outlive the coordinator:
`--die-with-parent` concerns processes inside that service, not coordinator death.
Recovery queries that exact recorded unit and confirms it is inactive with no
remaining cgroup processes before inspecting/copying staging or retrying. Stop it,
wait up to five seconds, then kill its cgroup if needed. Unavailable unit state
means `recovery_blocked`, not permission to assume it is dead. Normal timeout/
cancellation explicitly stops/kills the recorded unit and verifies inactivity.
Unit names contain attempt IDs only; the coordinator never targets another job.

Recovery runs only with the coordinator lock and validated volume. Inspect
unfinished attempts, SQLite consistency, and referenced object hashes; distinguish
retryable interrupted work from corrupt committed work. Do not delete stale
staging or orphan objects automatically. Provide an inspection report and an
explicit cleanup command later if needed. An interrupted attempt becomes
`interrupted`, not a fabricated success.

Backup uses the SQLite backup API to create a consistent snapshot, then copies
all immutable objects referenced by that snapshot. Hold the coordinator lock for
the small pilot backup so the snapshot, labels, and selected releases are clear.
Verify snapshot references/hashes on restore. Database corruption halts ordinary
processing and requires an explicit restore decision; never silently start anew.
No automatic drive migration or destructive repair is in this milestone.

## 7. Contracts and evidence

Every artifact envelope has `contract_version`, `artifact_type`, opaque document
ID, input artifact hashes, producer/version, effective configuration hash,
creation timestamp, and payload. Sensitive original names/paths stay local in
source observations; public run summaries use opaque IDs.

Define these current contract families and derive JSON schemas from their types:

| Contract | Minimum contents |
| --- | --- |
| Source / permission record | Origin, acquisition event, access/training/redistribution states and evidence |
| Document evidence | Original hash, page geometry, words/cells/lines, origin and warnings |
| Extraction draft | Accounts/sections, raw visible fields, rows, evidence, adapter confidence/status |
| Prediction-set manifest | Selected draft hashes, original/evidence hashes, adapter/options/version and evaluation scope |
| Gold-set manifest | Selected immutable human, fixture-reference or synthetic-alignment label hashes; original/evidence hashes; task/purpose; provenance/review state; group/split and eligibility |
| Normalized record | Exact normalized values, input fields, rules, ambiguities, reconciliation |
| Annotation revision | Visible gold fields/rows, evidence, reviewer, rubric, parent revision, review state |
| Synthetic truth | Fictional numeric records, seed, parent/group, product and expected rendering fields |
| Render manifest | Parent truth hashes, PDF original hashes, family/template/assets/backend/options, page counts and frozen split; subsequent alignment records reference it |
| Alignment record | Visible truth to actual PDF evidence, missing/ambiguous render fields |
| Template-review record | Template/asset hashes, representative render hashes/pages, method/reviewer/date and findings |
| Split manifest | Frozen group IDs, assignments, method, version and provenance |
| Release manifest | Selected artifact hashes, eligibility, formats, groups, counts, versions and gaps |

Page evidence uses zero-based page indices, PDF points, and a top-left origin in
a declared canonical displayed-page coordinate system. Preserve media/crop boxes,
display dimensions, rotation and backend-to-canonical transforms. Word/cell boxes
must fit their page bounds. Record backend, raw lexemes, reading order, and origin
(`native` or `ocr`). Never manufacture boxes from plain extracted strings. Evidence
IDs resolve within a specific evidence artifact; they are not globally stable
across parser/options changes. Fields reference artifact hash plus evidence ID.

A field wrapper distinguishes `present`, `absent`, `ambiguous`, `unreadable`, and
`unsupported`. It preserves raw printed text, evidence references, alternatives
when justified, and any normalized/inferred value with rule provenance. A blank
cell differs from an explicit zero. A missing field is not silently an empty
string, numeric zero, guessed date, or USD amount.

Records support multiple account sections and products; each transaction belongs
to a local account/section ID. Include statement period, printed account currency,
opening/closing balance where printed, transaction/posting/value dates when
distinct, descriptions, debit/credit fields, signed amount under a product rule,
running balances where printed, original/posted FX amounts and currencies, printed
rates/fees, and uncertainty. Preserve additional visible statement fields in typed
extensions with raw evidence rather than inventing universal semantics.

Product v1 semantics cover deposit accounts and credit cards. Loans, investments,
unknown products and unsupported fields remain representable with explicit status;
they are not assigned deposit or card arithmetic automatically. Printed totals
and fees are not accidentally treated as transaction rows.

## 8. Local intake and extraction

Local source registration is manual and permission-aware. Process explicit files
or a bounded configured directory; recursive scanning is off by default. Do not
follow directory symlinks or inspect unrelated files. Reject unsupported input
types and paths outside the registered root. Stream import with byte bounds and
record the original hash before deriving anything. A source modified during copy
must yield an explicit changed-input failure or a clearly recorded snapshot, never
a hash inconsistent with the stored bytes.

Classify pages as usable native text, image-only, mixed, rotated, encrypted,
malformed, oversized, or unsupported. Selectable text alone does not prove correct
reading order. Process pages incrementally, close pdfplumber page caches, and
close PDFs/files deterministically. Bound words/cells/output bytes as well as
input bytes, pages, raster pixels and worker resources.

Native extraction first records evidence. A separate conservative adapter uses
observed header aliases, column geometry, and account/period context to propose
rows and fields. Start with fictional reference adapters and a generic table
candidate adapter; add real-bank adapters only from the permitted exploration
corpus. Adapters declare supported layouts/features and abstain on incompatible
structures. Keep wrapped descriptions and repeated headers, preserve legitimate
duplicate rows, and represent uncertain row boundaries. Generic extraction is
not a claim to support every bank.

For mixed/image pages, the default result is `needs_ocr` with preserved original
and page classification. Never silently omit such pages and declare the document
complete. Optional OCR imports lazily, requires a verified local artifact bundle,
and records exact backend/options/languages/model hashes and transforms. If weights
are absent, return `model_artifacts_missing` without downloading. OCR must feed the
same evidence contract. Do not prefer OCR/native disagreements without recording
them and preserving unresolved cases.

The core fictional pilot must run without OCR weights or an extraction LLM. An
optional OCR acceptance suite is required before calling scanned real documents
supported. The installed OCR extra is not that evidence. Full-document status is
derived from all pages and required fields; `partial` is different from complete.

## 9. Financial normalization

Use `Decimal` constructed from strings; reject binary-float amounts at contracts.
Serialize decimal strings and preserve raw lexemes/precision. Use an explicit local
decimal context and documented rounding only where a product rule requires it.

| Input issue | Rule |
| --- | --- |
| `$` without currency context | Unresolved currency; no bank-country shortcut |
| `1,234` with unclear separators | Preserve ambiguity; require field/statement evidence |
| French spaces and comma decimals | Interpret only with documented context; preserve raw Unicode |
| Parentheses, minus, debit/credit suffix | Versioned product rule, retain printed sign evidence |
| Two populated debit/credit cells | Review conflict; do not subtract opportunistically |
| Blank amount vs `0,00` | Absent versus exact zero |
| Missing transaction year | Infer only under a stated period/year-rollover rule |
| `01/02` without sufficient context | Ambiguous day/month |
| Original FX amount plus posted amount | Preserve both currencies/amounts; do not invent conversion |
| JPY / other non-two-decimal currencies | Explicit currency snapshot and preserved printed precision |
| Unknown product | No automatic signed-amount/reconciliation rule |

Provide a versioned authoritative currency metadata snapshot with source/license
notes; include historical effective dates where needed. Unknown/out-of-snapshot
codes remain explicit. The first pilot's fixture snapshot must include its declared
currencies and make no all-currency claim. Non-ISO assets need separate later rules.

Deposit convention v1: signed amount is the change to the account balance; credits
increase it and debits decrease it. Card convention v1: signed amount is the change
to the outstanding liability; purchases/fees increase it and payments/refunds
decrease it. Statement-specific presentation still needs evidence. Preserve
debit/credit columns separately and identify the applied convention in output.

Reconcile only equations whose required fields and product semantics are known.
Represent `pass`, `fail`, `not_applicable`, or `insufficient_evidence`; never change
extracted numbers to force a match. Card summary categories can overlap printed
transaction amounts; count each once under a documented rule. Matching totals
cannot establish row completeness or label correctness.

Maintain separate visible extraction targets and normalized targets. The eventual
extraction model is trained to recover visible fields with evidence. Code-derived
dates, signs and arithmetic do not become falsely printed model answers.

## 10. Human annotation, review, and CSV companions

The pilot needs a usable local review workflow, without a web server dependency.
`review prepare` creates a private packet with original references, rubric,
per-page evidence index (line/word IDs, raw text, canonical boxes) as CSV/text,
blank `fields.csv` for account/statement fields, blank `rows.csv` for transactions,
and a small review metadata file. Use a local PDF viewer and tabular/text editor;
annotators do not hand-author nested JSON or look up every word ID in source code.
Working sheets accept raw values, account/section, one-based displayed page number,
line references and field/column roles. The binder converts pages to canonical
zero-based indices and matches values to unique words/cells on the stated page/
lines/column. Ambiguous matches require explicit word ranges or unresolved status;
no global fuzzy auto-accept. `review validate --bind` produces candidate JSON with
actual evidence IDs and reports unmatched/ambiguous fields. Record any whitespace
matching transforms and preserve printed lexemes. Evidence tokens are not
extraction predictions: blindness hides proposed rows and inferred financial
answers, not the visible document. Optional actual-PDF previews stay in the store.
Supply worked fictional sheet examples and field/reference instructions.

The first annotation pass is blind to extraction predictions. The packet's default
working sheets start empty, not prefilled with a model draft. The reviewer records
visible fields, all transaction rows, ambiguity, and evidence. `review validate`
checks contracts, account/row relationships, evidence resolution/geometry, missing
required review decisions, and normalization diagnostics. A later comparison pass
via `review validate --against-draft` can reveal disagreements. Critical fields need
verification against the PDF, not merely acceptance of matching totals.

`review approve` creates an immutable revision with rubric version, reviewer ID,
review method, parent revision, outstanding issues and exact source/evidence hashes.
Independent annotation/review and single-annotator two-pass review are different
recorded methods. The tool cannot prove someone read the PDF; report review claims
honestly. Approval does not conceal unresolved fields. A reviewed record can remain
partial; required resolved-field criteria decide export eligibility for each task.

Reviewer IDs and working labels are private runtime data. Editing a working file
does not mutate committed gold. A new evidence backend requires revalidation or
a new revision; old IDs must not be automatically attached to new evidence.

Each processed PDF can export its selected JSON record and a transaction CSV.
`export document` requires `access=permitted` and marks companions private;
unknown training/redistribution permission does not block the user's own CSV.
Dataset training/redistribution gates apply separately to `dataset export`.

```text
exports/reviewed/<opaque-doc-id>/<revision-id>/
  record.json
  transactions.csv
  document-manifest.json
```

CSV contract `transactions-v1` pins this exact ordered header:

```text
document_id,account_id,section_id,row_id,transaction_date_raw,transaction_date,transaction_date_status,posting_date_raw,posting_date,posting_date_status,value_date_raw,value_date,value_date_status,description,description_status,debit_raw,debit_status,credit_raw,credit_status,amount_raw,amount_status,signed_amount,signed_amount_status,sign_convention,posted_currency,posted_currency_status,original_amount_raw,original_amount,original_amount_status,original_currency,original_currency_status,running_balance_raw,running_balance,running_balance_status,evidence_refs,row_status,record_state
```

Use UTF-8 without BOM, comma delimiters, double-quote escaping, RFC 4180 field
quoting rules (`csv.QUOTE_MINIMAL`, `doublequote=True`), and explicitly LF `\n`
record endings. LF is a deliberate profile choice rather than RFC 4180's CRLF.
Open Python CSV files with `newline=""`. Null values serialize as empty cells;
`*_status` disambiguates absent/ambiguous/unreadable/unsupported from a present
empty string or exact zero. One row per transaction across all accounts; account
and section IDs are mandatory. Amounts are decimal strings; normalized dates are
ISO only when resolved. Preserve raw descriptions, including newlines/accents.
`evidence_refs` is a compact canonical JSON array of field/path/artifact/ID objects
in one quoted CSV cell. `record_state` is `draft`, `fixture_reference`, or `reviewed`.
The document manifest records `csv_contract_version: transactions-v1`, selected
record/evidence hashes and review state. A schema change requires a new version.

`--state draft` permits clearly marked draft JSON/CSV inspection. Reviewed export
requires an exact approved revision. An unsupported/scanned-only document can have
a metadata/status companion and an empty header-only draft CSV, explicitly partial;
it is not a successful extraction or a training example. JSON remains the complete
record; CSV does not replace evidence, balances, account metadata or review history.

`export document --revision <fixture-revision>` accepts a valid `fixture_authored`
revision only as a fixture companion, with `record_state=fixture_reference`, under
`exports/fixtures/documents/<doc-id>/<revision-id>/`. It never enters
`exports/reviewed/` or claims genuine human approval. Genuine approvals use the
reviewed namespace; drafts use the draft namespace.

Machine CSV retains exact text. Spreadsheet-safe display export, if added, must be
a separately named derivative with documented formula escaping; do not silently
alter canonical merchant descriptions or training labels. No generated file opens
a spreadsheet or external application automatically.

### Static reference fixture and approval boundaries

Ship one fixed fictional PDF at `tests/fixtures/pilot-reference.pdf`, a provenance/
license file and developer-authored expected labels for its exact SHA-256. The
labels use page, canonical bounding box and visible text rather than backend IDs.
Create/inspect this static artifact only in an authorized rendering environment;
add a narrow `.gitignore` exception for this exact fictional path, not all PDFs.
Do not regenerate it on every pilot run. Record author type honestly, including
AI-assisted fixture authorship; do not invent a human annotation history.

`review import-fixture` requires the exact original hash and binds each expected
span to unique current evidence using page/text/box constraints. Ambiguous or
incompatible evidence fails the fixture binding; it does not guess or transfer
old IDs. The resulting revision has method `fixture_authored`, state
`fixture_reference`, and eligibility only for fixture tests. It is not independently
reviewed human gold, a real-bank benchmark or a training-ready source. This fixed
artifact gives automated CSV/evaluation tests stable expectations while generated
PDF byte hashes remain free to differ between environments. Genuine human
approvals use `independent_review` or `single_annotator_two_pass` and the separate
`review approve` workflow. Approval provenance cannot be supplied by extraction.

## 11. Synthetic truth, rendering, and alignment

One freezing path: `dataset freeze --spec <synth-spec>` materializes a split
manifest containing declared family IDs, parent IDs, correlation links and
train/dev/test assignments before generation. `synth generate` requires that
frozen manifest ID and refuses undeclared parents/families. Real-data freeze specs
contain private document/group IDs and explicit account/period/near-duplicate/
template correlation links; unresolved grouping blocks a distributable release.

`synth generate` publishes each rendered PDF as an original through `LocalStore`,
with source kind `synthetic` and source ID tied to the generator/template version.
It creates a permission record derived from template/font/asset licenses and
declared fictional provenance. Unknown or incompatible asset permissions keep
the affected training/redistribution state unknown or denied. No second import
is needed to establish its original identity. Pilot duplicate import registers
the rendered originals as a local source and must reuse their byte objects.

Optional `synth generate --copy-to-source <configured-source-id>` also publishes
named copies as `<opaque-doc-id>.pdf` into that explicitly registered source root
for pilot duplicate-import checks. The copy manifest includes each generated
permission record, hash and original identity; generic source metadata cannot
replace it with more permissive claims. Copies use coordinator-controlled guarded
publication, stay in the configured fictional pilot input directory, and are
not additional original objects. Do not write to an arbitrary unregistered path.

Reference extraction adapters apply only to separate M3 hand fixtures and synthetic
train-family development. Score synthetic dev/test families with the frozen generic
adapter only; do not tune it on those targets. Record adapter-known versus withheld
families explicitly. The builder sees generator designs, so synthetic results are
diagnostics and never claimed to prove unseen real-bank performance.

Fictional numeric truth is generated in code before PDF rendering. Use seeded local
random generators and explicit distributions/ranges. No private customer content,
account IDs, transactions or prompt examples are copied into generator inputs.
Use fictional institution/person/account names and licensed local assets; documents
are recorded as synthetic and are not represented as bank-issued originals.

Generate deposit and card records with exact arithmetic, statement periods,
transactions, fees, balances, descriptions and declared currencies. Validate truth
with independent arithmetic assertions and deliberate difficult cases. Preserve
printed-vs-derived distinctions and full source truth outside model inputs.

The first generator uses three independently designed fictional layout families,
each supporting EN/FR deposit/card cases through reviewed templates. Assign each
family to one synthetic split; keep all related templates and derivatives together.
Create parent truth records within their assigned split. Reusing a parent across
families connects those families into one group and cannot cross splits. The
initial proposed smoke budget is 24 PDFs: three families, two products, two languages,
two distinct parent records per combination. This is a test budget, not a claim
about real-bank coverage or an adequate training dataset.

Freeze template design and split assignments before final real holdout content is
opened. Future changes informed by that holdout invalidate its unseen-layout status.
Public or private exploration documents may inform permitted abstract structure;
do not copy sensitive content or assume layout/assets are redistribution-permitted.

Use Jinja escaping, explicit paged HTML/CSS, local licensed fonts, and packaged
templates. WeasyPrint runs in a restricted worker with an allowlisted asset fetcher,
no network URLs, no arbitrary file access, and bounds. Allow only the packaged
template asset root after resolved-path/symlink checks; never accept arbitrary
source-PDF HTML/CSS. Record font/asset/template/renderer hashes and options. Native
library setup and actual rendering must be verified on the acceptance machine.

Vary semantic/structural conditions deliberately: column order, whitespace,
French accents and U+00A0/U+202F spaces, wrapped descriptions, dates, currency
precision, page breaks, repeated headers, transaction counts and account sections.
Raster noise alone cannot simulate native PDF reading-order failures. Initial
scan variants are optional and must use a reviewed image dependency already
available or intentionally declared; they do not bypass the OCR readiness gate.

Every rendered PDF passes through the same intake module as real statements.
Alignment consumes generator truth and parser-produced words/cells/geometry and
outputs visible field labels. Generator-only marker IDs, answer sidecars and
hidden PDF metadata are excluded from model input. Prefer alignment using visible
row text plus account/column/occurrence context; repeated identical values cannot
be matched by a global string search alone. Ambiguous alignment is rejected or
marked unresolved, never silently assigned a fabricated box.

If a value is clipped, omitted, rasterized without usable evidence, or made
unreadable, the visible target cannot retain a fully recoverable answer. Record
render/alignment loss separately against full truth. Require field/row completeness
for the chosen synthetic task and human-review representative pages per template
version; generator assertions alone do not validate the renderer. Record eligible,
ineligible and unresolved counts, plus reasons.

LLM assistance is optional and outside the required runnable pilot. A future local
LLM may propose fictional descriptions or wording for reviewed templates, with
validated length/character limits and escaped output. It does not calculate money,
approve gold, choose permissions, change frozen splits, or access private statements.
Do not add an inference stack or hosted API merely to implement this optional hook.

## 12. Split freezing, evaluation, and release

Synthetic release eligibility additionally requires a template-review artifact
for the exact template/asset version: representative PDF hashes and page numbers,
reviewer identity, review date/method, visible field/row checks and unresolved
findings. `synth approve-template --render-manifest <id> --reviewer <id>` records
a genuine local human review; it does not assert that the CLI can prove attention.
A new template/asset version invalidates that approval. No missing-review auto-pass.

The automated pilot can always produce candidate companions and explicitly labelled
fixture-test JSONL packages. It tests that missing real template review blocks a
training-ready release. Fixture review method `fixture_authored` is confined to
`--purpose fixture_test`, every source must be explicitly fictional/synthetic,
and manifests carry `FIXTURE_ONLY_NOT_TRAINING_READY`. Never invent human reviewers
or promote simulated fixture approvals into gold/training readiness. A human
template review after the build enables the genuine synthetic release path.

Maintain distinct exploration/development and final evaluation inventories. Choose
real final holdouts from metadata before content inspection. With a small corpus,
report missing slices rather than manufacturing an unseen-bank claim. User-owned
private statements are benchmark-only by default and excluded from released-model
training/public releases unless explicit scoped permission and eligibility exist.

Correlation grouping includes original hash, near-duplicate decisions, source,
private account/period relationships, template family, parent truth, and all
rendered/scan variants. Use opaque group IDs in shared reports; private mappings
stay local. Assign groups, not individual rows/pages, to train/dev/test. Freeze a
hashed split manifest before augmentation. Do not silently rebalance a release.

Construct model input from an explicit allowlist: declared evidence text/layout
for the first text-oriented export, task instructions, and public contract context.
Preserve images/evidence so a later image-input exporter is possible. Do not include
gold files, normalized answers, generator IDs, source paths, reviewer metadata,
full synthetic truth, or release labels in the model prompt. Evidence IDs must be
resolvable from the supplied input. Oversized documents need explicit truncation/
chunking policy; dropped rows cannot remain targets. Initial oversize inputs fail
or remain ineligible rather than silently truncating financial rows.

JSONL export contains versioned input/output examples plus a release manifest with
hashes, source/permission evidence, schema/rule/backend/template versions, grouping,
selected review revisions, observed counts, annotation method and known gaps.
Keep `train.jsonl`, `dev.jsonl`, and `test.jsonl` disjoint by frozen group. This is a
framework-neutral dataset artifact; conversion into a trainer's conversational or
image format is a later adapter, not a reason to install a training framework now.

Effective document permission for each action is the most restrictive live state
across **all** its source observations (`denied` > `unknown` > `permitted`). The
release manifest lists every observation/permission revision used and reports
conflicts. A duplicate import cannot launder restricted provenance. Permissions
can be corrected only by an explicit audited superseding revision with evidence;
never by selecting the friendliest observation. Fixture-test eligibility requires
every observation's origin to be fictional/synthetic, not just one source flag.
Document companion access uses that access state only. Private benchmark dataset
export requires access; training export also requires training permission;
redistributable export additionally requires redistribution permission.

Separate targets/tasks: visible statement extraction, deterministic normalization
evaluation, and end-to-end extraction. Do not mix inferred arithmetic into the
visible-copy target. Release eligibility is task-specific and requires resolved
required fields, valid evidence, review/alignment provenance and the applicable
training/redistribution permissions. Unknown permission blocks the relevant export.
Private benchmark exports remain private and visibly marked; no network publication
or sharing occurs as a side effect of any command.

The scorer compares selected predictions against frozen gold and counts:

- Gold transaction rows recovered and completely missed.
- Unsupported/spurious rows, extra copies, and duplicate-collapse errors.
- Exact dates, amounts, currencies, signs, balances and account attribution.
- Evidence correctness and invalid/missing evidence references.
- Ambiguities, unresolved/abstention rates, and coverage of eligible fields.
- Applicable reconciliation, separately from extraction correctness.
- Eligible/ineligible document counts and per-slice uncertainty/sample counts.

Map gold and predicted local account/section IDs by unique same-document canonical
header anchors (same page/text and box overlap at least 0.80). If anchors are
unavailable, permit only a unique exact printed account-identifier/product match;
otherwise record unmatched/ambiguous sections. Do not require opaque IDs from two
artifacts to coincide. Wrong printed account fields still score wrong even if
header geometry identifies the section. Then, for each mapped section, use
order-preserving one-to-one dynamic programming
alignment against predictions assigned to that section. Gap cost is 300 integer
units. Substitution cost is 200 per disagreement in resolved date, signed amount,
or currency, plus `100 - description_similarity_percent`, plus capped positional
distance of 25 units. Scale each index with integer floor division to 0..25 using
`floor(25 * index / max(1, row_count - 1))`, then take absolute difference.
Description similarity is token-set Jaccard percent, rounded
down, with NFC/casefold/collapsed-whitespace normalization for matching only; retain
raw text for output scoring. Define empty/empty similarity as 100 and empty/nonempty
as 0. Compute position from indices scaled to 0..25; no money float conversions.
Ignore a key dimension with unresolved gold in matching cost, but report its
unresolved status/coverage. This permits matching a row with one wrong critical
field so that field is scored wrong; entirely unrelated rows prefer gaps. Tie order:
lowest cost, most exact critical-key matches, highest total description similarity,
least positional distance, then earliest indices and match/delete/insert priority.
Bound rows per account (initially 1000); oversized evaluation requires explicit
later segmentation and is not silently truncated. Unmatched gold is missed;
unmatched predictions are spurious. Wrong-account rows are unmatched in the
correct section and penalized for attribution. Never allow one prediction to
match multiple gold rows or predictions to redefine the gold denominator.

Evidence scoring resolves each artifact's IDs independently, then compares original
document hash, canonical page and geometry/text. Version-1 span correctness requires
same page, exact raw visible text after recorded whitespace-only equivalence,
and at least 0.80 intersection-over-union of the enclosing canonical boxes; for
multi-line spans compare the corresponding component boxes rather than a broad
page-sized enclosure. Evidence ID equality is not cross-backend correctness.
Report geometric/text disagreement separately; changing intake remains a separate
experiment. Maintain
adversarial fixtures where plausible wrong rows balance exactly. Report metrics for
known layouts, held-out layout families, text/scan/mixed inputs, product, language
and currency separately. Tiny pilot results are diagnostic, not support guarantees.

First compare the conservative extraction baseline against manual gold. An
unmodified local-model baseline is a later optional experiment once hardware,
model license/artifacts and execution are approved. Fine-tuning begins only when
frozen real evaluation identifies an extraction error a model can reasonably
improve. Determine later dataset scale from measured coverage and learning curves;
do not promise an arbitrary PDF count guarantees a useful model.

## 13. CLI contract and failure handling

Use one root option: `finlab --config <path> <command>`. Global options precede
subcommands. Print concise opaque IDs/statuses by default; a JSON summary option
supports scripts. Never echo private paths or financial rows on failure. Local
review/report artifacts can contain private data inside the configured store.

`evaluate --selection <path>` is an alternative to supplying existing gold and
prediction manifest IDs. Its strict versioned selection file lists exact document,
label and draft artifact hashes plus task/purpose; no wildcard/latest selection.
It validates original/evidence relationships and label provenance, materializes
immutable gold-set and prediction-set manifests through `LocalStore`, then scores
those IDs. `pilot fictional` uses this same helper with its explicit fixture and
aligned-synthetic selections. A selection cannot turn a draft into reviewed gold
or bypass purpose/permission gates. Exactly one selection mode is accepted.

| Proposed command | Behavior |
| --- | --- |
| `doctor [--scope setup|processing]` | Read-only environment/setup or full processing-readiness diagnosis |
| `storage probe --mount-root <path>` | Read-only volume identity inspection |
| `storage init --bind` | Explicit initialization and atomic sidecar binding to dataset ID; preserve YAML |
| `storage verify` | Validate identity, manifest and referenced objects |
| `storage recover` | Inspect interruptions and recover retryable attempts; no destructive cleanup |
| `storage backup --destination <path>` | Explicit consistent snapshot plus referenced objects |
| `storage restore-verify --backup <path>` | Restore into explicitly empty target and verify all references; no overwrite |
| `runtime verify --fictional` | Authorized executor capability probes and environment-bound receipt |
| `import --source <id> [--new-acquisition]` | Bounded import; deterministic observation reuse or explicit new acquisition |
| `process --document <id>` | Evidence, extraction and normalized draft for one document |
| `process --pending` | Finite bounded batch; no infinite watcher |
| `review prepare --document <id> --blind` | Local blank annotation packet and rubric |
| `review validate --packet <path> --bind [--against-draft <id>]` | Sheet binding/validation and optional post-annotation comparison |
| `review approve --packet <path> --reviewer <id> --method <method>` | Immutable genuine reviewed revision with honest provenance |
| `review import-fixture --spec <path>` | Bind static fictional fixture references; fixture-only provenance |
| `export document --document <id> --state draft` | Clearly marked draft CSV/JSON companion |
| `export document --document <id> --revision <id>` | Selected reviewed CSV/JSON companion |
| `synth generate --spec <path> --split-manifest <id> [--copy-to-source <id>]` | Bounded batch, originals/provenance and optional registered pilot copies |
| `synth approve-template --render-manifest <id> --reviewer <id>` | Genuine representative-page template review record |
| `dataset freeze --spec <path>` | Explicit group/split manifest freezing |
| `dataset export --split-manifest <id> --task <name> --purpose <name>` | Gated private benchmark / training / redistributable / fixture-test export |
| `evaluate --gold <manifest-id> --predictions <manifest-id>` | Complete row/field report |
| `evaluate --selection <path>` | Validate explicit selections, publish gold/prediction manifests, then score |
| `pilot fictional --spec <path>` | Finite core acceptance run using fictional inputs |

Commands that alter state acquire the coordinator lock. `doctor` is observational:
it does not create directories, download models, or repair configuration. Binding
is explicit: first init writes `storage.binding_file`, a small JSON sidecar outside
the checkout containing dataset ID, selected mode and volume ID. It never rewrites
YAML/comments. An explicit config dataset ID must agree with the sidecar; a null
config ID requires the sidecar for processing. Sidecar write failure leaves a
valid unbound initialized store; a repeat bind can finish safely. The sidecar stores
no absolute artifact paths, so relocating the same root does not invalidate it.
Existing stores with incompatible identity are never rebound
implicitly. Expected external volume identity must already be explicit before
creating its child data root; probe output is not silently trusted on every run.

Import and process are separable and idempotent. Batch mode continues independent
documents on document-level errors but stops publication on storage/integrity
failures. `--pending` runs the finite selection made at batch start. An absent
source or disconnected drive does not crash with an opaque traceback and does
not count as success. No credentials, authenticated bank automation, public
collection loop, or cloud fallback is implemented.

Suggested stable exit codes: `0` completed requested work; `2` invalid config/
usage; `3` storage/source temporarily unavailable; `4` incompatible identity/
platform/integrity; `5` partial or failed document batch; `6` permissions/review/
release gate failure. Typed error codes in JSON/logs are the primary contract.
Keep diagnostic command success distinct from processing readiness: `doctor`
returns nonzero when requested readiness checks fail, with individual statuses.

Stages: `pending`, `running`, `succeeded`, `partial`, `failed`, `interrupted`,
`blocked`. Attempts record reason codes and timestamps. No retries for bad schema,
permission denial, wrong drive, unsupported product, or missing model artifacts.
Bounded retries are for identified transient I/O after volume revalidation;
resume interrupted computation only from verified stage inputs. Waiting for a
drive is a reported blocked state; this build has no daemon continuously waiting.

If the drive disappears before a failure can be written, emit a safe stderr
status and leave the prior in-store attempt unfinished for next-start recovery.
Do not write a sensitive emergency journal elsewhere. A failed success-state
commit means the requested operation has not completed successfully.

## 14. Worker resources and confinement

The reference executor is **bubblewrap plus a transient systemd user service on
cgroup v2**, for both fictional and private PDF/render/OCR jobs. There is no
unconfined fallback. Operator prerequisites: unprivileged user namespaces allowed
by kernel/AppArmor policy, working user systemd manager, delegated memory/cpu/pids
controllers, and installed bubblewrap/systemd tools. These are local-machine
deployment prerequisites, not packages installed or policy changed on OVH.

Launch with a unique transient service using `systemd-run --user --wait --pipe`,
`MemoryMax=<max_worker_memory_bytes>`, `MemorySwapMax=0`, `TasksMax=<max_worker_tasks>`,
`CPUQuota=100%`, `RuntimeMaxSec=<limit>`, `TimeoutStopSec=5`, `KillMode=control-group`
and core dumps disabled. The worker launcher applies configured `RLIMIT_NOFILE`, a bounded
`RLIMIT_CPU` and `RLIMIT_FSIZE`; Linux `RLIMIT_RSS` is not a memory limit. Verify
actual cgroup files/settings, including swap and descendant termination. MemoryMax
bounds the whole worker cgroup rather than a single process's observed RSS.

Bubblewrap creates private user, PID, mount and network namespaces, a new session
and die-with-parent behavior. Bind only the approved interpreter/runtime/libraries,
input object, template/assets and optional model bundle read-only. Bind the
attempt staging directory read-write at `/work`; map its temporary subdirectory
at `/tmp`, with all cache/TMP environment variables confined there. Do not expose
the manifest, final object tree, homes, credentials, user bus, host sockets or
unrelated data roots. Use a minimal private `/dev` and PID-namespace `/proc`; no
host `/sys`, block devices or network interface access. Pass no sensitive command
arguments or service-unit descriptions. All runtime/store/asset bind paths use
operator-selected opaque directory names; no customer names, bank filenames or
account details in paths visible to systemctl/journals. Clear inherited environment
and close unrelated descriptors before worker launch. Workers return bounded opaque output
references, not statement text on service stdout/stderr. Do not log payloads to
the system journal. Bubblewrap arguments define policy and require review/tests.

Provide `runtime verify --fictional` as an explicitly executable capability suite
on an authorized environment; it exercises forbidden file/network access, memory
limits and worker descendants using fictional probes. Store a versioned receipt
with source, executor policy, kernel/tool/controller/environment fingerprints and
observed results. Read-only `doctor` inspects this matching receipt and current
capabilities; it does not launch probes or change AppArmor/cgroup policy. A missing,
stale or failed receipt prevents processing readiness. A blocked user namespace
or undelegated controller is a typed readiness failure, including for the fictional
pilot. OS-specific capability tests are required, not waived by a config flag.

Start with one coordinator and one isolated worker at a time, one pending task,
one native thread, streamed imports and page-by-page processing. Do not implement
an executor pool or scheduler before measuring a bottleneck. The worker has no
manifest connection, no final-publication privileges and no network access.

Use subprocess task protocols containing bounded artifact references/options,
not private values in command-line arguments. Restrict read access to necessary
inputs and allowlisted assets, write access to the attempt's staging directory,
and deny access to credentials, coding-agent homes, arbitrary host files and
other data roots. Run PDF/render/OCR work inside an OS confinement mechanism
verified on the acceptance environment; ordinary subprocesses are not isolation.
The chosen Linux executor and its operator setup must be documented and tested
before readiness. The application does not grant itself privilege.

Enforce time, input/output bytes, pages, pixels, file descriptors, process/thread
count and memory through the available OS boundary. A coordinator RSS monitor is
useful telemetry but not a substitute for a hard memory limit. If the environment
lacks a required hard limit or network/filesystem restriction, report readiness
failure rather than pretending an option flag enforces it.

On timeout/cancellation stop the recorded transient unit, wait a bounded grace
period, kill its remaining cgroup processes, confirm inactivity, reap the client
launcher, and record the interruption as specified in section 6.
Never equate a future wait timeout with stopping computation. Clean up owned
resources without deleting evidence needed for recovery. Observe total peak RSS
and native allocations separately from Python `tracemalloc`; report hardware,
backend, versions, input size and method rather than guessed efficiency.

## 15. Ordered implementation milestones

Each milestone delivers meaningful behavior and tests; later milestones reuse
the same boundaries. Small commits should group one coherent reviewed change.
Follow the user's branch/push authorization for the implementation task; do not
assume this plan's main-branch authorization applies to every future task.

### M0 — Turn this plan into current implementation instructions

Update root bootstrap boundary language to the authorized implementation scope.
Add fictional example config, fixture permission/currency files and a contract
rubric. Document the reference platform, execution restrictions and private setup
gate. Keep existing skills canonical and route responsibilities by module.

Done when a fresh reader can distinguish implemented behavior, proposed behavior,
allowed authoring, blocked validation and private-runtime prerequisites.

### M1 — Contracts, config, and local storage

Implement typed contracts, generated schemas, config resolution, directory store,
external-volume guard, explicit initialization/binding, OS lock, manifest migrations,
streamed object hashing and immutable publication. Add source/attempt identity.
Implement `doctor`, storage commands and local-source registration. Include backup
and interrupted-attempt recovery; no cleanup/migration automation.

Done when authorized tests show duplicate import identity, mount absence/wrong
volume refusal, same-store relocation, writer exclusion, immutable reuse, disk-full
failure, interruption recovery, backup/restore references and no fallback writes.

### M2 — Native evidence and bounded worker execution

Implement confinement integration for the reference environment and native PDF
intake with actual words/cells/geometry. Add page classification, output/resource
bounds, complete/partial states and group termination. Keep heavy imports lazy.
Optional OCR can be added behind artifact readiness; native intake is independent.

Done when fictional native, rotated, mixed, encrypted, malformed and oversized
fixtures produce evidence or honest typed failures, and resource/isolation tests
verify the promised boundaries. Scan support remains conditional on OCR checks.

### M3 — Extraction, normalization, and draft companions

Implement fictional layout adapters plus conservative generic table candidates.
Add exact product/date/currency rules and explicit unresolved cases. Produce
draft record JSON/CSV through selected artifacts; ensure no unsupported input
is marked complete because the output schema validates.

Done when EN/FR deposit/card fixtures, repeated/wrapped rows, ambiguity, multi-account,
FX and non-two-decimal cases have expected raw/normalized outputs and honest errors.

### M4 — Annotation and reviewed companions

Implement blind local packets, working-label validation, post-annotation comparison,
immutable approvals, revisions and selected reviewed CSV/JSON exports. Add a
static fictional PDF and developer-authored fixture-reference labels with
`fixture_authored` provenance, never fabricated human/independent review claims.

Done when a person can follow the runbook to annotate one fictional PDF, approve
a revision and export its companion without modifying original/evidence artifacts.
Invalid evidence, pending review and ambiguous required labels fail the right gate.

### M5 — Synthetic generation and visible-answer alignment

Implement code-owned truth, three frozen fictional layout families, EN/FR deposit/
card cases, constrained renderer, same-intake processing, contextual alignment and
loss reporting. Package templates/assets correctly for an installed wheel.
Optional raster/OCR variants wait for their explicit dependencies and validation.

Done when the small synthetic batch renders, evidence is produced from those
actual PDFs, duplicate values align correctly, and invisible/ambiguous answers
are rejected. Record repeatable truth separately from observed PDF byte hashes.

### M6 — Frozen exports and evaluation

Implement grouped split freezing, permission/task eligibility gates, input allowlists,
JSONL release manifests, complete row scoring and local reports. Support private
benchmark exports separately from distributable synthetic/public-permitted data.

Done when release references are verifiable, correlated variants never cross
splits, answer leakage fixtures fail, and missed/spurious/duplicate rows appear
in metrics even when emitted-row precision is high or balances match.

### M7 — End-to-end fictional pilot and real-pilot handoff

Implement finite `pilot fictional`, update CLI/docs, run required authorized
checks, and record exact environment/results. Include duplicate reruns and a
controlled interrupted attempt. Deliver a fresh-install runbook with complete
fixture config and native prerequisites. No private data is used for this check.

Done when the definition of done below is satisfied with actual artifacts and
exit codes, and the private setup checklist is explicit about what is verified
and what still depends on the user's machine.

## 16. Required tests and verification evidence

Run meaningful tests once implementation exists and execution is permitted.
Do not create tests that merely assert placeholder files exist. Use fictional
PDFs/labels and controlled faults. Some fault tests need an isolated Linux mount
fixture or operator-provisioned volume test; ordinary path mocks alone do not
establish removable-drive safety.

| Area | Required cases |
| --- | --- |
| Config | Relative path resolution, unknown fields, unsafe roots, invalid limits, missing fixtures |
| Store | Import twice, changed source during copy, hash collision-path corruption, wrong marker |
| External volume | Unmounted path, wrong volume, remount elsewhere, removal during DB/artifact write, no fallback |
| Concurrency | Second coordinator rejected; worker cannot publish or write manifest |
| Recovery | Interrupt before publish, after publish/before DB commit, during DB commit; verified retry |
| Durability | Disk full/read-only, corrupt reference, explicit backup/restore verification |
| Evidence | Actual page geometry, rotation/crop transforms, repeated headers, mixed page status |
| Resources | Oversized PDF/pixels/output, hung worker descendants, hard cgroup memory/network/file restrictions |
| Money/date | EN/FR separators, spaces, zero/blank, signs, card/deposit distinction, FX, JPY, ambiguous dates |
| Review | Blind packet, invalid spans, immutable revision, unresolved fields, single-annotator provenance |
| CSV | Quoted/multiline/accented descriptions, exact decimals, null/status semantics, account identity |
| Synthetic | Independent arithmetic, page breaks, duplicate values, clipped fields, actual evidence alignment |
| Dataset | Parent/template grouping, frozen manifests, unknown permissions, task gates, hidden-answer leakage |
| Evaluation | Completely missed rows, invented/duplicated rows, tied matches, balanced wrong outputs |
| CLI | Exit codes, safe errors, help without heavy imports, repeatable finite pilot and installed assets |

Use configured Ruff format/lint and mypy checks, plus pytest unit/integration suites,
on the exact source/toolchain. Record source commit or reviewed snapshot hashes,
environment/native/model/font versions, command, exit code, duration and artifacts.
Run core tests without OCR extras as well as conditional OCR checks when supported;
do not require OCR weights for core CLI startup or core pilot. Broaden testing only
when changes/failures justify it; do not rerun costly workloads as ceremony.

Release tests should independently reopen/exported files, verify hashes and resolve
references rather than simply compare an exporter with itself. Resource/safety
checks are observed behavior; installed packages or successful imports do not prove
them. Report skipped OCR/platform/private tests explicitly.

## 17. Fictional pilot runbook contract

The build must ship complete fictional inputs/specifications and documented native
prerequisites so no private file, API key, model download or hand-authored missing
config is needed for the core acceptance run. The CLI should orchestrate the
following steps, with equivalent individual commands available for diagnosis:

1. Copy the shipped config/spec and permission/currency metadata out of the
   checkout into the explicit fictional working area. Do not copy a PDF into an
   uninitialized store or mutate tracked fixtures. The setup guide supplies exact
   metadata copy commands and explains resolved configuration paths.
2. Run setup diagnosis, initialize/bind the directory store, execute authorized
   fictional capability probes, then require processing readiness. Preparation
   and initialization do not require a pre-existing capability receipt; parsing/
   rendering do. `doctor --scope setup` does not claim processing readiness.
3. After initialization, `pilot fictional` verifies and copies fixed
   `tests/fixtures/pilot-reference.pdf` into the registered
   `<data-root>/pilot-input/pilot-reference.pdf`, preserving the declared SHA-256.
   Init creates that source folder empty; readiness does not require a nonempty
   corpus. The pilot's controlled copy is hash-verified and duplicate-safe.
   Import the configured source and process the reference PDF. Call
   `review import-fixture` with its spec to bind static labels to its
   current evidence. Export that revision to
   `exports/fixtures/documents/<doc-id>/<revision-id>/` with
   `record_state=fixture_reference`. There is no automatic human approval.
4. Freeze synthetic families/parent groups with `dataset freeze`.
5. Generate the bounded 24-PDF batch using that frozen manifest and
   `--copy-to-source fictional-pilot`. Preserve truth separately; rendered copies
   go to `<data-root>/pilot-input/<opaque-doc-id>.pdf` with per-file provenance.
6. Import the registered source twice. Reuse originals already published by the
   generator; first copied-file observations can be new, subsequent identical
   observations are no-ops. Verify one original object per distinct byte hash.
7. Run native evidence, generic/reference extraction under their declared scopes,
   deterministic normalization and synthetic visible-target alignment. Reject
   incomplete/ambiguous examples and report reasons.
8. Prepare one blind annotation packet for a manual reviewer exercise. Automated
   tests use static fixture references and synthetic alignment targets, never
   simulated genuine human approvals.
9. Export batch draft companions and the selected fixture-reference companion.
10. Export grouped fixture-test train/dev/test JSONL with the fixture-only marker.
    Assert that training-ready export is blocked without genuine template review;
    perform the production export only if the exact reviewed templates qualify.
11. Score extraction against valid fixture/synthetic references and report all
    missing/spurious/unresolved cases; this is fictional accuracy only.
12. Rerun, verify committed cache reuse and unchanged selected revisions, and
    produce a final report listing hashes, counts, versions and failures.

Example future invocation on an authorized fictional-development machine:

```sh
uv sync --frozen --group dev
.venv/bin/finlab --config /absolute/path/to/fictional-config.yaml doctor --scope setup
.venv/bin/finlab --config /absolute/path/to/fictional-config.yaml storage init --bind
.venv/bin/finlab --config /absolute/path/to/fictional-config.yaml runtime verify --fictional
.venv/bin/finlab --config /absolute/path/to/fictional-config.yaml doctor --scope processing
.venv/bin/finlab --config /absolute/path/to/fictional-config.yaml pilot fictional --spec /absolute/path/to/pilot-spec.yaml
```

The build supplies the config/spec copy procedure and explains path resolution.
These commands are proposed, not executed in this planning task. Package sync is
networked setup; private runtime invokes its already provisioned binary offline.
Fictional development data must still be outside the checkout's source tree.

## 18. Private real-statement pilot after build

Do not ask the user to upload private PDFs to a hosted coding session. The local
operator places them in an explicitly registered input folder and supplies local
provenance/permission metadata. The external drive is mounted independently of
the application. No formatting, drive erasure, account login or credential access
is performed by this pipeline.

Before import, verify encrypted storage, separate runtime identity, coding-agent
inaccessibility, network denial, worker confinement/hard limits, external volume
identity and unwritable fallback paths, tested filesystem/native setup, enough
space, and an explicit backup location. `doctor` reports observed capabilities
and unmet gates; human deployment evidence is identified as such rather than
converted into a fictional automated safety proof.

Inventory available bank/product/layout/language/input-type slices using private
metadata. Reserve final holdouts before content inspection/template changes;
use the remaining exploration set to assess real intake and adapters. Begin with
a small available set rather than promise a minimum sample count the user may
not have. Native-text EN/FR deposit/card statements are the first automatic path;
scans need the optional OCR readiness suite or remain `needs_ocr`.

Annotate visible reference fields blind, verify critical fields, resolve/adjudicate
disagreements and record single-annotator review honestly where applicable. Export
private reviewed companions and score the baseline. Keep full real reports local;
only nonsensitive aggregate summaries with no identifying data may inform hosted
development discussions. A small pilot identifies gaps; it cannot establish support
for all Canadian banks, much less all North American formats.

Choose the next increment from observed errors: native layout adapter, OCR, missing
normalization rule, annotation improvement, synthetic coverage, or a justified local
model baseline. Larger collection and model training remain separate later tasks.

## 19. Definition of done and deliverables

The implementation handoff must include:

- Working core CLI and contracts with current generated schemas.
- Configurable store, explicit external-volume behavior, duplicate-safe imports,
  verified immutable publication, single-writer manifest and recoverable attempts.
- Native page evidence, conservative extraction and exact EN/FR deposit/card rules.
- A usable blind annotation/review workflow and draft/reviewed JSON/CSV companions.
- Code-owned fictional truth, three frozen template families, actual PDF evidence
  alignment and visible-target loss reporting.
- Frozen grouped synthetic JSONL exports with manifests and permission/task gates.
- A scorer that counts missing and unsupported rows and critical exact fields.
- A finite fictional pilot runnable from a fresh provisioned checkout/environment.
- Actual authorized checks and pilot artifacts, with unrun OCR/platform/private
  checks clearly identified; no fabricated passes or universal-support claims.
- Updated root/docs instructions and a local private-pilot runbook with prerequisites.

Fail the readiness claim if native rendering is unverified, the pilot needs a
hosted model/API, core tests require absent OCR weights, artifacts contain hidden
answer leakage, unmounting redirects writes to the internal disk, a subprocess is
called isolated without evidence, or skipped checks are presented as successful.

No implementation should end with placeholders for required commands. Optional
OCR/model/other-platform capabilities may be explicitly unsupported or gated.
Deliver known limitations and the next evidence-based increment, not an artificial
promise of all-bank extraction or a dataset large enough for every model.

## 20. Decisions to collect later; defaults used now

These are a consolidated list for later discussion, not questions requiring an
answer to finish the plan:

1. User's runtime OS, CPU/RAM, drive filesystem/encryption, capacity and mount
   mechanism. Default: Linux reference implementation; other platforms gated.
2. Actual bank/provider, product, month, language and text/scan inventory. Default:
   Canada/Quebec EN/FR exploration, no claimed observed coverage.
3. Permission scope for private benchmarking, training and redistribution for each
   source. Default: private benchmark only; no public release or model training.
4. Reviewer availability and critical-field rubric. Default: support independent
   review and honestly recorded single-annotator two-pass review.
5. Which record fields matter first beyond transactions and printed balances.
   Default: raw/evidence-preserving deposit/card contract with explicit extensions.
6. Safe deployment/isolation mechanism and authorized test executor. Default:
   requirements remain gates; no OVH/SSH/CI bypass or application-granted privilege.
7. Optional OCR models, languages, artifact licenses and offline prefetch location.
   Default: no weights needed for core; scans explicitly conditional.
8. Later model family, text/layout versus image input, context/hardware budget,
   desired extraction quality and training rights. Default: no model dependency.
9. Backup destination/retention and explicit future drive migration needs. Default:
   verified explicit backup, no destructive cleanup or automatic migration.

## 21. Primary references and relationship to repository policy

Checked 2026-10-08. These are API/security references; architecture choices,
sample budgets, acceptance gates and proposed CLI names above are project design
decisions. Compare implementation APIs with the locked versions, not newer examples.

- [Python 3.12 file operations](https://docs.python.org/3.12/library/os.html):
  descriptor-relative operations, flushing and same-filesystem rename behavior.
- [SQLite atomic commit](https://www.sqlite.org/atomiccommit.html) and
  [locking](https://www.sqlite.org/lockingv3.html): journaling and storage assumptions.
- [SQLite backup API](https://www.sqlite.org/backup.html): consistent database snapshots.
- [pdfplumber](https://github.com/jsvine/pdfplumber): page objects, geometry and caches.
- [WeasyPrint security](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#security):
  untrusted HTML/CSS, resource access and bounded rendering considerations.
- [Jinja escaping](https://jinja.palletsprojects.com/en/stable/api/#autoescaping):
  explicit escaping for reviewed rendering templates.
- [Python Decimal](https://docs.python.org/3.12/library/decimal.html): exact decimal arithmetic.
- [Docling advanced options](https://docling-project.github.io/docling/usage/advanced_options/):
  local model artifacts and OCR configuration; OS isolation remains separate.
- [TRL dataset formats](https://huggingface.co/docs/trl/dataset_formats): possible
  later prompt/completion, conversational and image training adapters; TRL is not
  required or installed as part of this build plan.
- [bubblewrap policy and limitations](https://github.com/containers/bubblewrap):
  namespace isolation is defined by the reviewed argument policy, not the tool name.
- [systemd transient jobs](https://github.com/systemd/systemd/blob/main/man/systemd-run.xml),
  [resource controls](https://github.com/systemd/systemd/blob/main/man/systemd.resource-control.xml)
  and [termination](https://github.com/systemd/systemd/blob/main/man/systemd.kill.xml):
  reference service/cgroup capabilities; verify the actual installed versions.
- [Kernel mount information](https://www.kernel.org/doc/Documentation/filesystems/proc.txt):
  mountinfo fields used by the reference Linux volume guard.

Within the repository, read `AGENTS.md`, `CLAUDE.md`, `docs/architecture.md`,
`docs/dataset-plan.md`, `docs/development.md`, `docs/native-dependencies.md`, and
the relevant `.agents/skills/*/SKILL.md` before implementation. This file contains
the build decisions in full so it can be passed independently to another builder;
it does not override execution/privacy instructions or silently approve its build.

## 22. Independent review record

Initial author: Codex. Requested reviewer: Claude Code, Opus 5.5, medium effort.
Review scope: this entire plan against the current repository, user scope,
storage correctness, financial/dataset rules, simplification and runnable-pilot
acceptance. Reviews are read-only design reviews, not runtime validation.

Round 1: `finlab-local-dataset-plan-review-r1-20261008`, Claude Opus 5.5 medium.
Decision: **CHANGES REQUESTED**. Six high/blocking gaps, eleven medium gaps and
three optional simplifications were identified. The full scope was the initial
1063-line plan plus repository instructions, architecture/dataset/development
documents, dependency metadata and relevant skill excerpts. No workloads ran.

Author responses incorporated before round 2:

| Finding | Resolution in the revised plan |
| --- | --- |
| R1-1 Worker mechanism/hard memory unspecified | Bubblewrap + systemd/cgroup v2, explicit limits/receipts, same confinement for fictional/private work |
| R1-2 Drive identity/filesystem unspecified | Filesystem UUID + mountinfo/device verification; ext4 only; reject unsupported/bind mounts |
| R1-3 Fixture labels unstable/approval missing | Fixed fictional PDF hash + geometry/text references, `review import-fixture`, fixture-only provenance |
| R1-4 JSON annotation impractical | Tabular sheets, per-page evidence index, unique page/line/column binder |
| R1-5 Private CSV permission ambiguity | Access-only private companions; separate dataset purpose gates |
| R1-6 CSV unspecified | Exact 37-column transactions-v1 contract, UTF-8/quoting/LF/null/status rules |
| R1-7 Import event key unspecified | Hash of source/relative path/original bytes; explicit new-acquisition option |
| R1-8 Synthetic ingestion/provenance unclear | Generator publishes originals through LocalStore; asset-license-derived permission records |
| R1-9 Synthetic held-out family adapter leakage | Reference adapters restricted; generic adapter for withheld families; honest diagnostic claims |
| R1-10 Row matching undefined | Bounded one-to-one DP, declared costs/ties, missing/spurious denominators |
| R1-11 Cross-backend evidence matching undefined | Page/text/canonical box comparison with declared threshold, not ID equality |
| R1-12 Prediction-set contract absent | Explicit selected-draft prediction manifest |
| R1-13 Two split-freezing paths | One dataset-freeze command; generator requires frozen manifest |
| R1-14 Template review gate unverifiable | Versioned review artifact and genuine approval command; fixture-only automated pilot path |
| R1-15 Restore command absent | Non-destructive restore-verify into empty target |
| R1-16 Drafts confused with releases | Separate draft/reviewed/fixture/release namespaces and state markers |
| R1-17 Hostile staged output publication | No-follow regular-file validation, coordinator-owned copy/hash, no-overwrite hardlink publication |
| Optional simplifications | Concrete LocalStore; binding sidecar preserves YAML; comparison folded into review validate |

Round 2: `finlab-local-dataset-plan-review-r2-20261008`, same reviewer/settings.
Decision: **CHANGES REQUESTED**. All seventeen round-1 findings were confirmed
fixed. Four medium follow-up gaps required the following refinements:

| Finding | Resolution before round 3 |
| --- | --- |
| R2-1 Worker service survives coordinator | Persist exact unit before launch; stop/kill and prove inactivity before recovery/copy/retry |
| R2-2 Duplicate provenance/permissions conflict | Most restrictive live observation state; all observations in eligibility/audit; explicit superseding corrections |
| R2-3 Pilot fixture/duplicate-import steps missing | Explicit checkout-to-local copy, reference import/process/bind/export, generated source copies and observation semantics |
| R2-4 Gold/render manifest contracts missing | Explicit selection/provenance/task/split gold manifest and complete render manifest |

Optional polish was adopted: actual export tree, cgroup-memory terminology,
configuration-driven task/file limits, directory filesystem acceptance, integer
positional rounding, opaque bind paths, and the M4 article correction. Additional
author clarifications define section-ID mapping for evaluation and acknowledge
mountinfo's limit for whole-filesystem bind detection. No safety proof is inferred
from a label or one mountinfo field.

Round 3: `finlab-local-dataset-plan-review-r3-20261008`, same reviewer/settings.
Decision: **APPROVED**, with no material blockers. The reviewer confirmed all
round-2 fixes and optional polish in the actual plan. Four optional handoff
clarifications were adopted: explicit evaluation selection/manifest creation;
render manifest published before alignment with no cyclic hash references;
fixture copying after store initialization and explicit pilot-input directory;
and cgroup-based cancellation wording consistent with recovery.

Round 4: `finlab-local-dataset-plan-review-r4-20261008`, same reviewer/settings.
Decision: **APPROVED**. The bounded consistency review confirmed all four final
clarifications, their surrounding contracts/gates and the accuracy of this review
record. No required fixes remain. One nonblocking display suggestion remains:
the store-layout prose could also show the reserved fixture `documents/` branch;
its exact path is already defined in sections 10 and 17 and does not collide
with opaque release IDs. No technical changes were made after this approval.

Planning authoring checks completed: UTF-8/newline and whitespace checks,
sequential sections and closed fenced blocks, safe parsing of the example YAML,
37 unique ordered CSV columns, and read-only Git scope/upstream inspection.
Only this planning file is added; existing scaffold/dependencies remain unchanged.
These are document checks, not application behavior or runtime verification.

**Final status: Claude-approved build plan, ready for the user's review and a
subsequent authorized implementation task.** No material objection was waived.
No PDFs were collected or processed; no application CLI, tests, rendering, OCR,
models or training ran. Actual hardware/private documents, operator setup,
native libraries, authorized isolated validation and genuine human reviews
remain the explicit future gates described above.
