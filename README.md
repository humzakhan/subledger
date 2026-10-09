# Finance Models Lab

Local tooling and datasets for financial statement extraction. The long-term
target is North American banks, statement formats, and currencies. The first
evidence-backed benchmark starts with Canada/Quebec statements in English and
French; the user's permitted documents have not yet been inspected.

**Status: local pilot and Temporal dataset code authored; execution unverified.** The package contains
guarded local storage, native PDF evidence, conservative normalization, blind
annotation, selected JSON/CSV companions, fictional PDF generation, frozen grouped
JSONL releases, and row/field evaluation. The new path adds compact scenario
recipes, approved reference-layout presets, optional prefetched OCR/scan variants,
local Temporal workflows and bounded streamed release shards. Code review is separate from execution.
No private PDFs have been processed, no tests were authored or run, and no trained
model is included.

```sh
uv python install 3.12.14
uv sync --frozen --no-dev
```

Use uv **0.12.11** and Python **3.12.14**. Execution currently requires Linux,
direct ext4 storage, systemd user services/cgroups v2, bubblewrap, and a prefetched
packaged runtime with renderer libraries/fonts. It refuses missing prerequisites.
OCR defaults to disabled and can be explicitly provisioned; LLM extraction,
crawlers and training are deferred.

For the new build, start with [the six-case Temporal runbook](docs/temporal-local-runbook.md).
The original direct pilot below remains available without Temporal.

Start with [the local pilot runbook](docs/local-pilot.md), including the required
[runtime preparation recipe](docs/storage-runtime.md). After local setup:

```sh
/opt/finlab-r1/bin/python3.12 -m finlab --config configs/pilot.yaml \
  pilot fictional --spec configs/pilot-synth.json
```

The pilot declares 24 fictional cases across three related layouts, English and
French, and CAD/USD/EUR/JPY. Fixture labels remain
`FIXTURE_ONLY_NOT_TRAINING_READY`; real human label/template review and applicable
permissions are required for other releases. Synthetic output is not bank coverage.

- [Architecture and module boundaries](docs/architecture.md)
- [Exact CLI commands](docs/cli.md)
- [Native extraction and unresolved cases](docs/native-extraction.md)
- [Blind review and CSV companions](docs/review-workflow.md)
- [Synthetic generation](docs/synthetic-generation.md)
- [Grouped releases and evaluation](docs/dataset-release.md)
- [Dataset and evaluation plan](docs/dataset-plan.md)
- [Technology decisions and sources](docs/technology.md)
- [Bootstrap verification](docs/bootstrap-verification.md)
- [Pilot build and Claude review record](docs/pilot-build-record.md)
- [Skills and agent personas](docs/agents.md)
- [Shared agent policy](AGENTS.md) and [Claude instructions](CLAUDE.md)
- [Native library setup](docs/native-dependencies.md)
- [Consolidated questions for later](docs/questions.md)
- [Archived CAD-only draft](schemas/archive/README.md)

Private statements and derived text belong outside this checkout on encrypted
local storage, under a runtime identity inaccessible to hosted coding agents.
Git ignore rules do not provide encryption or access control. Processing runs
locally after operator setup; private coordinator storage/network boundaries
remain operator responsibilities. Package prefetching and public discovery use
the network; this pilot has no network collector or cloud fallback.
