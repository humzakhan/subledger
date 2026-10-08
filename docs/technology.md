# Technology decisions and primary references

Research checked **2026-10-08**. Guidance is scoped to this repository. Exact
installed versions live in `uv.lock`; latest documentation can describe newer
APIs. Recheck the pinned version before implementation. Project policies such as
permission gates, split design, and worker ownership are design decisions rather
than guarantees supplied by a library.

## Initial choices

| Choice | Purpose and constraint |
| --- | --- |
| Python 3.12 + uv | One package, reproducible dependency lock and isolated `.venv` |
| Pydantic v2 | Future typed contracts; strict validation plus separate semantic checks |
| Typer | CLI boundary; initial help/version only |
| HTTPX | Future public downloads with bounded streaming, pools, and timeouts |
| pdfplumber | Inspect native PDF text, cells, and coordinates |
| Docling, Torch, TorchVision (`ocr` extra) | Optional local OCR/layout tools; CPU wheels, no weights yet |
| Decimal + SQLite (stdlib) | Exact arithmetic, single-writer manifest; no server |
| Jinja2 + WeasyPrint | Future fictional HTML/CSS-to-PDF generation with local assets |
| PyYAML | Safe configuration parsing; no arbitrary object construction |
| Ruff, mypy, pytest | Future lint/typing/behavior checks after execution is permitted |

No n8n, Temporal, Postgres, S3, API server, runtime agent framework, or container
stack is added initially. Reconsider an orchestrator only when durable multi-host
coordination or independently retried long-lived stages are demonstrated needs.
Reconsider storage when actual writer concurrency and measured access patterns
require it. Do not base upgrades solely on speculative record counts.

The package dependencies are open-source projects; code licenses do not cover
downloaded models, fonts, bank templates, documents, or datasets. Audit those
artifacts individually before acquisition/use/release. This scaffold does not
choose a repository distribution license on the user's behalf.

## Language and framework practices

- Python: typed explicit boundaries, narrow exception handling, closed resources,
  streaming and bounded queues. Measure Python allocations with
  [tracemalloc](https://docs.python.org/3.12/library/tracemalloc.html), and peak
  process RSS separately for native libraries. Use finite pending work on Python
  3.12; the later `Executor.map(buffersize=...)` API is unavailable here. Check
  [executor behavior](https://docs.python.org/3.12/library/concurrent.futures.html)
  before selecting a worker/cancellation design.
- Dependency management: inspect and commit the lockfile; use explicit frozen
  syncs per [uv's locking guide](https://docs.astral.sh/uv/concepts/projects/sync/).
  CPU index selection follows the
  [official PyTorch integration](https://docs.astral.sh/uv/guides/integration/pytorch/).
- Contracts: [Pydantic strict mode](https://docs.pydantic.dev/latest/concepts/strict_mode/)
  limits coercion but differs for JSON and Python inputs. It does not establish
  source evidence, permission, or financial meaning.
- Networking: reuse clients and set [pool limits](https://www.python-httpx.org/advanced/resource-limits/)
  and [timeouts](https://www.python-httpx.org/advanced/timeouts/). A read timeout
  measures inactivity, not total download duration; also enforce bytes and a
  wall-clock deadline.
- PDFs: [pdfplumber's project documentation](https://github.com/jsvine/pdfplumber)
  describes native text/geometry and page cache closing. Bound pages/pixels and
  normalize coordinates explicitly. OCR is a separate evidence backend; see
  [Docling offline and resource options](https://docling-project.github.io/docling/usage/advanced_options/).
- Money: construct [Decimal](https://docs.python.org/3.12/library/decimal.html)
  from strings, choose local precision/rounding rules explicitly, and serialize
  monetary decimals as strings. Version currency metadata from
  [SIX's ISO 4217 maintenance lists](https://www.six-group.com/en/products-services/financial-information/market-reference-data/data-standards.html).
- SQLite/SQL: use parameterized queries and explicit transactions, keep the
  writer centralized, and use a consistent snapshot for backups as documented by
  [SQLite](https://www.sqlite.org/backup.html). No SQL schema is implemented yet.
- HTML/CSS: use semantic tables and explicit print/page styles. Check the
  [W3C paged-media specification](https://www.w3.org/TR/css-page-3/) against the
  renderer's actual support. Fonts and page geometry are part of generation
  provenance. Use [Jinja autoescaping](https://jinja.palletsprojects.com/en/stable/api/#autoescaping)
  and controlled templates; apply the
  [WeasyPrint security guidance](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#security)
  with a fetcher restricted to allowed local assets and process resource limits.
- JSON/YAML/TOML: UTF-8, versioned contracts, no numeric monetary floats, no
  embedded executable configuration. Use [PyYAML safe loading](https://pyyaml.org/wiki/PyYAMLDocumentation)
  followed by schema validation; safe loading alone does not bound memory or
  validate business rules. TOML is parsed with Python's standard `tomllib`.

## Native skill and persona formats

[Codex skills](https://developers.openai.com/codex/skills/) use project
`.agents/skills/<name>/SKILL.md`. Current
[Codex custom agent documentation](https://developers.openai.com/codex/subagents/)
uses standalone `.codex/agents/*.toml` with name, description, and developer
instructions. This format may differ in older installed harnesses.

[Claude skills](https://code.claude.com/docs/en/skills) use
`.claude/skills/<name>/SKILL.md` and support individual skill-directory symlinks.
[Claude personas](https://code.claude.com/docs/en/sub-agents) live in
`.claude/agents/*.md`; their `skills` field preloads named skills. The scaffold
uses one canonical skill body and relative symlinks, with thin provider adapters.
No global agent configuration or current T3 session is changed.
