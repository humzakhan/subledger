# Local architecture

## Scope and deployment

One installable Python package, a command-line interface, SQLite, and immutable
filesystem artifacts form the domain architecture. Optional local Temporal and
PostgreSQL provide durable orchestration; domain artifacts remain in SQLite/store.
Coding personas help developers work on modules; they are
not unattended data-processing workers.

The product target covers North American institutions, products, currencies,
languages, and PDF structures. Coverage must be demonstrated per slice. Starting
with Canada/Quebec EN/FR is a sampling priority, not a CAD-only contract. Scans,
mixed text/image documents, multi-account sections, and foreign-currency entries
must be represented in the future contract before claiming support.

The private runtime will run on the user's own hardware and encrypted storage.
This OVH checkout is for code, fictional fixtures, documentation, and reviews.
Hosted Claude/Codex sessions are external coding tools. Their existence does not
make statement processing local or offline. Do not give those sessions private
PDFs, OCR text, identifiers, paths exposing personal details, or gold labels.

Separate discovery and private processing deployments. Discovery may use the
internet to inspect permitted public samples. Private processing denies outbound
network access and uses separately prefetched, hashed, licensed model artifacts.
Disabling Docling remote services does not prevent first-use weight downloads;
enforce offline behavior at the OS/network boundary as well. Code authors this
boundary and refuses missing prerequisites; no exercised private deployment or
isolation is claimed by code review.

## Data flow

```text
permissioned originals
    -> canonical page evidence
    -> raw extraction predictions
    -> deterministic normalized records
    -> human review / adjudication
    -> frozen evaluation and permission-checked releases

frozen recipe -> fictional numeric truth -> trusted HTML/CSS -> actual PDF
    -> optional raster variant -> actual native/OCR intake -> fixture alignment
    -> reviewed template receipt -> permission/task gates -> streamed shards
```

Each stage has its own versioned input/output contract.
Predictions, normalized results, and human-approved gold are distinct artifacts.
An extraction model copies visible values and references evidence. Code performs
arithmetic. Schema validity alone cannot establish that a result is correct.

Evidence should preserve original object hash, backend/options/version, page
index, dimensions, coordinate origin/units, stable word/cell IDs, reading order,
raw text, and native/OCR origin. Preserve uncertainties and disagreement; never
fabricate bounding boxes from strings. Models see only their declared input
representation; gold sidecars and hidden source truth are excluded.

Financial records need explicit account/section relationships, product semantics,
currency at the appropriate account/transaction/amount level, raw lexemes, exact
decimal strings, source evidence, and unresolved states. Currency precision is
not universally two digits. Dates need statement-period evidence and explicit
interpretation rules. Preserve FX original and posted amounts separately; do not
invent rates or conversions. Historical currency metadata needs a versioned
source snapshot appropriate to the statement date.

## Execution model

One Temporal coordinator holds a distinct lifetime lease for a data root. Store
sessions and their writer lock open per request, freeing operator review between
jobs. Domain access stays on the dedicated owner thread. Workers receive
bounded tasks and write only to their own staging directories. The coordinator
checks object hashes and contracts, promotes complete immutable artifacts, then
commits their references to SQLite. No worker writes the manifest or final store.

Use a single manifest writer and short transactions on local storage. Do not put
an active SQLite database on a network filesystem. Recovery occurs only after
acquiring the coordinator lock: detect orphaned work, check committed references,
and retry or quarantine incomplete attempts. A cached success is accepted only
after verifying its identity and committed artifacts.

Limits include bytes, pages, rendered pixels, pending tasks, worker count, RSS,
native library threads, and wall time. A future wait timeout does not kill a
process; cancellation must terminate the worker process group and preserve a
failure record. Do not use unbounded task submission or default CPU-count pools.
Choose limits from measured laptop resource use, with no fabricated performance
targets. OCR/model nondeterminism needs recorded observed artifacts; a seed alone
does not guarantee identical outputs.

Back up with a consistent SQLite snapshot using its backup API (or another
documented consistent method), followed by all immutable objects referenced by
that snapshot. Copying an active database file alone can lose WAL state. Restore
validation must verify every reference before the backup is called complete.

These mechanisms are the implementation scope and remain execution-unverified.
The user requested no new tests or validation jobs; source review and user-run
processing are separate. See [the current workstream](../planning/implementation-workstream.md).

## Repository ownership

| Location | Purpose | Implementation scope |
| --- | --- | --- |
| `src/finlab/cli.py` | Configuration, store/source/process/review/release CLI | User-run interface |
| `contracts.py`, `config.py` | Versioned contracts and bounded config loading | Shared typed boundaries |
| `store.py`, `batch.py`, `platforms/`, `worker.py` | Manifest, immutable objects, bounded confined coordinator/worker | Linux/ext4 reference |
| `sources.py` | Permission-aware manual local source import | No internet collector |
| `intake.py`, `ocr.py`, `extract.py` | Actual native/OCR evidence and conservative table candidates | OCR explicit and prefetched |
| `normalize.py` | Exact financial/date/currency rules | Explicit unresolved states |
| `review.py`, `csv_export.py` | Blank annotation packets, revisions, exact CSV | Human approval separate |
| `synth/`, `scale.py` | Frozen recipes, fictional truth, trusted templates, actual-PDF alignment | Three packaged layouts; reference presets |
| `orchestration/`, `infra/temporal/` | Opaque workflow envelopes, local service deployment | One domain activity; bounded history/retries |
| `evaluate.py`, `release.py`, `shards.py` | Frozen selections, row metrics, gated streamed JSONL | Fixture-only until human/permission gates |
| `configs/` | Fictional pilot and external-drive examples | Nonsensitive metadata only |
| `schemas/archive/` | Historical CAD-only design fixtures | Excluded from training |
| `tests/fixtures/` | Fictional fixtures only | Policy only |
| `.agents/skills/` | Canonical Codex/Claude skill content | Seven focused skills |
| `.claude/agents/`, `.codex/agents/` | Provider-specific persona discovery | Seven roles per provider; native launch unverified |
| `datagen/`, `baselines/`, `eval/`, `train/`, `export/` | Reserved research outputs/scripts | Empty legacy directories |

Runtime data is outside the checkout. Logs should contain opaque document IDs,
stage/status/timing/version metadata, and failure codes; never raw financial
values or text. `.gitignore` is a backstop, not a security boundary.
