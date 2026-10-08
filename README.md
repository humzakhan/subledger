# Finance Models Lab

Local tooling and datasets for financial statement extraction. The long-term
target is North American banks, statement formats, and currencies. The first
evidence-backed benchmark starts with Canada/Quebec statements in English and
French; the user's permitted documents have not yet been inspected.

**Status: development scaffold.** Dependencies are locked; module boundaries,
dataset design, seven skills, and development personas are prepared. The CLI
provides help and version only. Collection, parsing, normalization, annotation,
generation, evaluation, training, and release pipelines are not implemented.

```sh
uv python install 3.12.14
uv sync --frozen --all-extras --group dev
```

Use uv **0.12.11**. The full OCR lock supports Linux x86_64/aarch64, Windows
amd64, and macOS 14+ Apple Silicon. Other platforms can start with
`uv sync --frozen --group dev` (core/dev only). Runtime support has not been
tested across platforms. OCR packages are included above; pretrained weights are not.
See [development setup](docs/development.md) for native prerequisites and the
current OVH restriction on application validation. No application checks are
claimed as passed.

- [Architecture and module boundaries](docs/architecture.md)
- [Dataset and evaluation plan](docs/dataset-plan.md)
- [Technology decisions and sources](docs/technology.md)
- [Bootstrap verification](docs/bootstrap-verification.md)
- [Skills and agent personas](docs/agents.md)
- [Shared agent policy](AGENTS.md) and [Claude instructions](CLAUDE.md)
- [Native library setup](docs/native-dependencies.md)
- [Consolidated questions for later](docs/questions.md)
- [Archived CAD-only draft](schemas/archive/README.md)

Private statements and derived text belong outside this checkout on encrypted
local storage, under a runtime identity inaccessible to hosted coding agents.
Git ignore rules do not provide encryption or access control. The future
application runs locally after separately approved installation and model
prefetching. Public source discovery and package installation use the network.
