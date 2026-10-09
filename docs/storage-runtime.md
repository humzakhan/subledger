# Storage and confined local runtime

This implementation is authored and execution-unverified. **NO EXECUTION
PERFORMED**: no tests, CLI, readiness inspection, probes, rendering, OCR, model,
lint/type workloads, or remote validation ran during implementation.

The user explicitly deferred the approved plan's executable capability suite and
receipt gate. `runtime inspect` and the historical `runtime verify --fictional`
entry point return **INSPECTION_ONLY**, `configured: true`, `verified: false`.
They inspect prerequisites and fingerprint policy; they do not certify isolation.
There are no fabricated verification receipts or permanent unimplemented gates.
Actual jobs enforce hard limits, inspect those limits and namespace/mount policy
at a startup gate, and require confirmed cgroup termination before consuming
outputs. These inspections are application boundary code, not tests run here.

## Store API and identity

`LocalStore(config)` provides `probe()`, `initialize(bind=False)`,
`session(write=True)`, `verify()`, `recover(*, abandon_unavailable=None)`, `backup(target: Path)`, and
`restore(backup: Path)`. Session signatures follow
[the workstream](../planning/implementation-workstream.md). Extra session helpers
are `guard(write=False)`, `verify_object(sha256)`, `attempts()`, `verify()`,
`recover()`, `start_attempt(task)`, and `finish_attempt(id, status, reason=None)`.

Linux ext4 is the only accepted filesystem. Directory mode is explicitly
fictional development only. External mode requires an exact direct mount,
filesystem UUID resolution through `/dev/disk/by-uuid`, matching block-device
major/minor and directory `st_dev`, and no additional mount aliases for that
device. The filesystem-root mountinfo field must be `/`. No missing external
mountpoint is created. Mount configuration remains an operator trust boundary;
these observations do not detect every privileged mount manipulation.

The immutable `store.json` marker records store/schema version, opaque dataset
ID and volume ID. `initialize(bind=True)` exclusively publishes a versioned JSON
binding sidecar without editing YAML. Existing conflicting markers/sidecars are
never overwritten. Explicit matching expected dataset/volume IDs can also bind
processing. An interrupted nonempty initialization without its marker requires
an explicit operator recovery decision; it is not silently initialized anew.

Every session holds an OS flock (exclusive writer/shared reader), opened root
anchor, marker and mount checks. Read-only sessions open an existing catalog
without creating paths, reject rollback journals, and cannot publish. SQLite uses
schema `1`, foreign keys, a two-second busy timeout, DELETE journaling and FULL
synchronization. Newer/unknown schemas require explicit migration. No automatic
migration, WAL enablement, or corrupt-database reset exists.

Object reads/publications use no-symlink descriptor walks. Reads are bounded;
publication streams through coordinator staging, detects input changes, hashes
actual bytes, fsyncs, links exclusively into a hash address, verifies existing
bytes on reuse, and commits catalog metadata afterward. One content address has
one catalog media type: repeated publication returns its existing type rather
than introducing contradictory object references. Publication and SQLite are
separate durability steps; orphan objects can remain after failure.

SQLite is supplied a Linux `/proc/self/fd/<root>/manifest.sqlite3` pathname, with
mount/root checks before writes. SQLite VFS pathname canonicalization and journal
behavior under real device removal remain **unexecuted**. The operator must make
the covered, unmounted mountpoint and existing underlying child paths unwritable
to the runtime identity. This OS boundary is mandatory for external deployment;
path checks and directory descriptors alone are not a safe-unplug guarantee.

## External/private operator declaration

`storage.operator_record` points to trusted local JSON. The following exact
required values are inspected; arbitrary extra administrative notes are ignored:

```json
{
  "operator_record_version": "1",
  "direct_mount": true,
  "covered_mountpoint_unwritable": true,
  "runtime_uid": 1234,
  "volume_id": "fsuuid:operator-observed-filesystem-uuid",
  "encrypted_storage": true,
  "separate_runtime_identity": true,
  "coding_agents_denied": true,
  "outbound_network_denied": true
}
```

`runtime_uid` must match the invoking OS identity and `volume_id` the observed
mount. The last four declarations are mandatory for `private_local`, along with
external-volume mode. They are trusted setup declarations, not an assertion that
this application established or independently verified those boundaries. The
operator separately mounts/unlocks the drive, protects covered paths, provisions
a separate runtime identity and denies agent read access/outbound network. The
application does not acquire root, mount/format drives, change ownership or modify
kernel/AppArmor/systemd/Tailscale policy.

## Runtime setup schema

`configure_runtime(session, setup: dict) -> ArtifactRef` registers this strict JSON
schema under immutable named reference `('runtime_setup', 'linux-v1')`:

```json
{
  "setup_version": "1",
  "runtime_root": "/opt/finlab-r1",
  "interpreter": "/runtime/bin/python3.12",
  "library_binds": [
    {"source": "/opt/finlab-r1/native/lib", "target": "/lib/x86_64-linux-gnu"},
    {"source": "/opt/finlab-r1/native/lib", "target": "/usr/lib/x86_64-linux-gnu"},
    {"source": "/opt/finlab-r1/native/lib64", "target": "/lib64"},
    {"source": "/opt/finlab-r1/native/fonts", "target": "/usr/share/fonts"},
    {"source": "/opt/finlab-r1/native/fontconfig", "target": "/etc/fonts"},
    {"source": "/opt/finlab-r1/native/fontconfig-data", "target": "/usr/share/fontconfig"}
  ]
}
```

No extra top-level/bind keys are accepted. Paths are absolute, opaque and
symlink-free in directory components. The interpreter is an executable regular
file inside the runtime root, not a managed-Python/venv symlink escaping it.
Runtime root must be a provisioned opaque child under `/opt` or `/srv`, outside
the invoking home and configured source/store paths, owned by root or the runtime
identity with no group/other write permission. Library binds have exactly `source`
and `target`; at most sixteen unique targets
are allowed. Targets are `/lib`, `/lib64`, `/usr/lib`, `/usr/lib64`, architecture
subdirectories `x86_64-linux-gnu`/`aarch64-linux-gnu` under `/lib` or `/usr/lib`,
`/usr/share/fonts`, `/etc/fonts`, and `/usr/share/fontconfig`. Sources must be
subpaths of the prefetched runtime bundle. Copied native/font/linker snapshots
using the `cp -aL` recipe are mandatory; direct host system-root binds are refused.
Host absolute symlink resolution is not sandbox-target resolution, so all bundle
symlinks (including dangling links) fail with `unsafe_runtime_bind`. `/lib` aliases
are materialized during preparation, then bound to their required sandbox targets.
Store ancestors, store descendants, homes, sockets and arbitrary sources/targets
are rejected.
Runtime sources must contain only regular files and directories. A bounded streamed inventory fingerprints actual
runtime/native/asset bytes (100,000 entries, depth 32, eight GiB total) **once per
session/run**, avoiding repeated tree hashing across the 24-document pilot. Every
use rechecks setup/root inode/device/timestamps; jobs also compare worker package
source/assets with the coordinator. The operator must keep the provisioned runtime
and system-library snapshots immutable for the entire session. Nested file edits
that leave root metadata unchanged are not independently redetected by this
cached inventory; close the session before changing the environment. This is an
explicit no-environment-change assumption, not a claimed immutable OS snapshot.

Setup identity is immutable. Re-registering identical bytes is idempotent;
changing paths or interpreter under `linux-v1` fails with `immutable_conflict`.
There is no automatic reconfiguration/"latest" pointer. Versioned setup selection
or a reviewed migration must precede supporting a different setup reference.
Updating files at the same paths changes runtime/cache fingerprints and requires
source identity compatibility with the coordinator; it does not erase history.

## Complete local preparation recipe (not executed here)

These commands are for the user's separately authorized local Linux machine,
after integrated sources are committed. They prepare software without any private
statement data. Networked installation and offline processing are separate phases.
The example is Debian/Ubuntu x86_64; aarch64 needs its corresponding native-library
directory and linker target. Other distributions must supply their actual linker
layout; an incompatible layout is a real prerequisite failure.

1. Provision **bubblewrap >=0.7.0**, a functioning systemd user manager, cgroup v2 with
   delegated memory/cpu/pids controllers, Python 3.12.14 and uv 0.12.11. A local
   administrator installs Pango, HarfBuzz, Fontconfig, FreeType and licensed fonts
   (Debian/Ubuntu packages `bubblewrap`, `libpango-1.0-0`, `libpangoft2-1.0-0`,
   `libharfbuzz0b`, `libfontconfig1`, `libfreetype6`, `fonts-dejavu-core`). Kernel and
   AppArmor policy must permit unprivileged user/mount/PID/network namespaces.
   This project does not install or change those host policies.

   Bubblewrap [0.7.0 introduced `--size` for a subsequent `--tmpfs`](https://github.com/containers/bubblewrap/releases/tag/v0.7.0).
   Releases 0.8/0.9 meet this version minimum. User-invoked readiness reads actual
   `/usr/bin/bwrap --version` metadata with a two-second timeout (plus at most
   two seconds to reap a killed metadata process) and a 256-byte
   output bound, accepting only `bubblewrap MAJOR.MINOR.PATCH`. Missing,
   unreadable/malformed metadata refuses with `runtime_bwrap_version_unavailable`;
   versions below 0.7.0 refuse with `runtime_bwrap_version_unsupported`. The observed
   version is cached against the existing tool inode/timestamp anchor once per
   session and included in inspection output and policy fingerprints. Version
   metadata does not establish kernel/namespace capability or certify isolation.

2. Build a noneditable wheel and create a self-contained base-Python bundle.
   Run these in the integrated checkout, using fresh operator-owned opaque roots
   disjoint from the future store. Replace example paths with writable,
   operator-approved paths; directory ownership changes are a separate setup step.

   ```sh
   uv python install 3.12.14
   finlab_python=$(uv python find --managed-python 3.12.14)
   finlab_prefix=$("$finlab_python" -c 'import sys; print(sys.base_prefix)')
   finlab_runtime=/opt/finlab-r1
   finlab_native=/opt/finlab-r1/native
   mkdir "$finlab_runtime"
   cp -aL "$finlab_prefix"/. "$finlab_runtime"/
   mkdir "$finlab_native"
   uv build --wheel --out-dir /opt/finlab-wheel
   uv export --frozen --no-dev --no-editable --no-emit-project --format requirements-txt --output-file /opt/finlab-core.txt
   uv pip install --python "$finlab_runtime/bin/python3.12" --target "$finlab_runtime/lib/python3.12/site-packages" --require-hashes -r /opt/finlab-core.txt
   uv pip install --python "$finlab_runtime/bin/python3.12" --target "$finlab_runtime/lib/python3.12/site-packages" --no-deps /opt/finlab-wheel/finance_models_lab-0.1.0-py3-none-any.whl
   ```

   Copying the **base prefix** includes Python stdlib, extension modules and
   libpython, instead of copying a venv whose base interpreter remains outside.
   `cp -aL` materializes links. The wheel installs package code/templates/assets
   without an editable `.pth` pointing to a host checkout. Do not reuse a bundle
   with stale editable installs. The coordinator should use this same packaged
   interpreter, so its package fingerprint matches the worker's package.

3. Snapshot the approved native-library/font directories and dynamic linker.
   Use the resolved physical architecture directory; `/lib` itself is often a
   symlink to `/usr/lib` and is deliberately not traversed by the store helper.

   ```sh
   mkdir "$finlab_native/lib" "$finlab_native/lib64" "$finlab_native/fonts" "$finlab_native/fontconfig" "$finlab_native/fontconfig-data"
   cp -aL /usr/lib/x86_64-linux-gnu/. "$finlab_native/lib"/
   cp -L /lib64/ld-linux-x86-64.so.2 "$finlab_native/lib64/ld-linux-x86-64.so.2"
   cp -aL /usr/share/fonts/. "$finlab_native/fonts"/
   cp -aL /etc/fonts/. "$finlab_native/fontconfig"/
   cp -aL /usr/share/fontconfig/. "$finlab_native/fontconfig-data"/
   ```

   The source layout is a declared native-library directory snapshot, not a bind
   of `/`, `/usr`, a home, the checkout, or the store. It includes native Pango/
   Fontconfig dependencies and the interpreter's system dynamic linker. Keep
   library/font license provenance; availability does not grant redistribution
   permission. Synthetic assets retain their separate permission gates.

4. Save the strict setup JSON above outside the checkout/store using the actual
   opaque paths, initialize/bind the ext4 fictional store, and register setup
   with the coordinator's installed interpreter. Root owns the CLI wiring:

   ```sh
   /opt/finlab-r1/bin/python3.12 -m finlab --config /absolute/fictional.yaml storage init --bind
   /opt/finlab-r1/bin/python3.12 -m finlab --config /absolute/fictional.yaml runtime configure /absolute/runtime-setup.json
   /opt/finlab-r1/bin/python3.12 -m finlab --config /absolute/fictional.yaml runtime inspect
   ```

   Inspection reports configuration/prerequisites, not a verification pass. All
   recipe commands and CLI examples are unexecuted here. Private deployment also
   needs the OS/storage/operator boundaries above, then network denial before
   importing any private originals. No private data is needed during preparation.

## Worker lifecycle and outputs

`run_worker(session, *, task, inputs, options)` accepts the finite `intake`,
`render`, `ocr` and `variant` tasks. OCR and variants are explicit optional paths;
the native pilot needs neither. All use the same inspected mount/cgroup policy.
It durably records `finlab-<attempt-id>.service` before launch. The task spec,
startup handshake, gate and fixed task output inodes reside under
`staging/<attempt-id>/job`. Scratch and caches reside only in private tmpfs.
`accepted` is a separate coordinator staging directory
that is never bound into the worker. Input bind names are `original` or `truth`;
source filenames and financial content never enter command arguments or journals.

The transient service sets MemoryMax, MemorySwapMax=0, TasksMax, CPUQuota=100%,
RuntimeMaxSec, TimeoutStopSec=5, KillMode=control-group, no core dumps and bounded
NOFILE/CPU/FSIZE. Bubblewrap clears environment, drops capabilities, uses separate
user/PID/mount/network namespaces and a read-only root, binds only approved
runtime/library roots and hash-addressed input. `/work` is read-only except for
the exact precreated output file and `ready.json`/`done.json` file binds. Spec and
`go.json` are explicit read-only file binds. The worker cannot add/remove host
output files or replace these inodes. Scratch, fonts' writable cache and rendering
temporary PDFs use `/tmp`, a private tmpfs with an explicit `--size` equal to
`max_worker_output_bytes`, rounded up to a host memory page. Its memory is charged
to the job cgroup with swap disabled. The renderer keeps its new-file contract:
it creates `/tmp/statement.pdf`, then bounded stream-copies it to the precreated
`/work/statement.pdf`. The configured scratch limit must fit the temporary PDF
and font/cache working set together, and MemoryMax must also fit library/process
memory. Exhaustion is a typed worker refusal with no unbounded scratch fallback.
The worker lazily imports PDF/render libraries after the startup gate.
Worker/coordinator installed source/asset fingerprints must match.

File-size limits alone do not bound physical allocations: ext4
`fallocate(KEEP_SIZE)` can allocate without extending the file or invoking the
file-size check ([Linux ext4 source](https://github.com/torvalds/linux/blob/v6.8/fs/ext4/extents.c)).
Before signaling READY, the single-threaded worker installs an inherited native
seccomp filter with no-new-privileges. It denies fallocate, ioctl (including extent
reservation/cloning), extended-attribute writes, legacy AIO, io_uring setup and
copy_file_range. Syscall numbers beyond the reviewed native table and other ABIs
are refused. This deliberately narrow allocation policy supports Linux native
x86_64/aarch64; denied optional native-library operations may cause a real refusal.
Ordinary synchronous writes remain subject to the hard per-file limit. Thus each
worker can write at most three fixed host files, each bounded by
`max_worker_output_bytes`, plus finite ext4 block/extent metadata overhead; it
cannot preallocate beyond that data bound. This is a live-staging bound, not a
quota for the complete dataset, accepted copies or backup. Immutable store growth
still requires operator-managed capacity. The seccomp policy is application code
and has not been executed or independently certified here.

The coordinator inspects actual service limits, cgroup memory/swap/pids/cpu files,
worker namespace identities, seccomp/no-new-privileges/empty effective capability
state, declared read-only and exact writable mounts, tmpfs type/capacity, and
precreated file-bind inode identities before releasing the
gate. Service and launcher output both go to `/dev/null`. After termination,
outputs are opened relative to the job directory with O_NOFOLLOW, required to be
regular single-link files, bounded and copied through coordinator-owned staging.
Extra declared-root output files fail. Temporary cache content disappears with
the private tmpfs. Final store publication always copies/hashes accepted
bytes; worker files are never directly hardlinked into the object store.

After dispatch, the worker fsyncs/closes each output and the job directory,
publishes bounded `done.json`, then waits at a finite shutdown gate
without further output edits. The coordinator deliberately SIGKILLs only this
recorded job cgroup. `CollectMode=inactive` preserves the resulting failed service
metadata for inspection: task completion is distinct from the intentional unit
failure. Normal completion, timeout, cancellation and running-attempt recovery use
this same forceful shutdown policy. Graceful transient-service stopping is deferred
because clean success can garbage-collect unit state before death is inspected.
After empty-cgroup confirmation, accepted-output fsync and durable completed
attempt state, only that owned unit's retained failure metadata is reset. If
metadata release is unavailable it remains retained, with no active worker.

Lifecycle control frames are JSON capped at **4096 bytes**, independently of the
larger hard output-file limit. All three control files are fixed precreated
inodes: writers take nonblocking exclusive flock, write once and fsync; readers
take nonblocking shared flock and treat empty/busy as pending. `go.json` is written
by the coordinator under this lock without link/rename replacement. These locks
support coherent protocol reads, not worker trust; malformed, oversized or
changing frames refuse the job. Worker protocol **2**, sandbox policy
`bubblewrap-systemd-v2` and `fixed-output-allocation-v1` enter stage identity,
invalidating earlier policy cache keys. A packaged runtime must contain the same
new worker/helper sources as its coordinator.

Success is not consumed until the recorded unit is inactive/failed and its cgroup
is absent or unpopulated with no processes. Cancellation explicitly kills only
the recorded cgroup, waits at most five seconds, and inspects termination. Unavailable unit
state is `recovery_blocked`, including a unit garbage-collected before death could
be established. Unfinished attempts block new work; recovery targets recorded
opaque units only, marks attempts interrupted and preserves staging. A durable
`prepared` attempt has not passed the prelaunch transition and can be interrupted
without querying a nonexistent unit. A `running` attempt always requires unit
termination inspection, including the crash window before actual service launch.
An exited launcher or missing cgroup alone does not prove descendant death.

After the operator establishes external quiescence, an explicit
`recover(abandon_unavailable=["<exact-attempt-id>"])` may mark only the selected
running attempts interrupted when their recorded unit returns **LoadState=not-found**.
Unavailable manager responses, loaded/active units, unknown IDs and prepared or
finished attempts refuse this option. No unavailable unit is stopped/killed/reset.
The durable reason is `operator_asserted_unit_quiescent`; the recovery report
separates these assertions and explicitly says they do not verify death. Ordinary
recovery retains its conservative termination requirements. Root's CLI exposes
repeatable `storage recover --abandon-unavailable <attempt-id>`; supplying that
option is an operator assertion, not an automatic fix for a failed launcher.
No stale staging/orphan cleanup, watcher or background worker fleet exists.

## Sources, permissions, batch and backups

`import_source(session, source, new_acquisition=False) -> ImportSummary` accepts
only configured local PDF files/directories, reads permission metadata first,
requires explicit access, detects symlinks and changes, and streams originals.
Missing sources return typed `status='unavailable'` without creating them. Source
enumeration is finite (10,000 entries, depth sixteen). Summaries contain source
IDs, counts, opaque document IDs and reason codes, never private filenames/text.
Default observations deduplicate source/path/byte-hash tuples; explicit new
acquisitions get separate opaque events. Superseding permission revisions need
explicit acquisition, matching provenance and evidence. Most restrictive live
access/training/redistribution states join every observation; correction scope
is the same source/path lineage, so another observation cannot be laundered.

`process_document(session, id, adapter='generic-v1')` produces selected artifacts
`evidence`, `draft`, and `dependencies`. The draft is normalized and remains a
draft. Cache keys include exact original/snapshot hashes, document ID, coordinator
source fingerprint, runtime byte inventory, backend/Python/contract/rule/options
identities. Cache reuse verifies every referenced object. Worker evidence identity
and backend version must match the inputs. No output is human-approved gold.

Bundles publish only below guarded `exports/{drafts,reviewed,fixtures,releases}`
using validated components and filenames, with bounded bytes and an immutable
`bundle.json` success manifest plus catalog reference. Completed conflicting
bundles fail before adding files. Consumers require the catalog manifest; a
partially assembled directory alone is not success.

Backup holds the coordinator lock, snapshots SQLite with its backup API and
copies/hash-checks all catalog objects into an explicitly empty ext4 destination.
`backup.json` is published last. Backup excludes mutable review work and attempts'
staging; all immutable revisions, selected releases and bundle objects remain in
the catalog. The operator supplies an appropriate encrypted/private backup
location; filesystem compatibility is not an encryption assertion.

`LocalStore.restore(backup)` verifies snapshot consistency/references/object bytes
and restores only into an empty **uninitialized** configured target, preserving
dataset ID and explicitly binding its current filesystem UUID. A completed marker
is published last. The intended new dataset/volume binding is preflighted before
target creation or any copies. A conflicting old-volume sidecar fails with
`restore_binding_conflict`: explicitly configure a new sidecar pathname before
migration. The old binding is never implicitly overwritten. Interrupted restore never silently resumes/overwrites a
nonempty target. Restored immutable export objects are present; exported bundle
folder materializations can be recreated from their immutable manifests. Mutable
working packets and abandoned staging are intentionally absent. No destructive
repair or automatic drive migration occurs.
