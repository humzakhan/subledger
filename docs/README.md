# Subledger documentation

> [!WARNING]
> **Research preview under active development.** Use synthetic data for
> experiments. Features and file formats may change without notice.
> Do not rely on this preview for production accounting.

Start with the [synthetic CPU quickstart](exercises/synthetic-quickstart.md).
It includes Bash and PowerShell commands and produces a report from fictional
transactions.

## Use your own data

The owner runs these exercises locally. Keep exports, projects and reports
outside the checkout.

- [Train and evaluate on a real export](exercises/real-export-runbook.md)
- [Compare with the categoriser you already use](exercises/replace-a-model-runbook.md)
- [Get next steps from a monthly replay](exercises/replay-advice.md)
- [Choose a Classify preset](../presets/README.md)

## Build or integrate

- [CLI and Python examples](../README.md#cli-and-python)
- [Connect an MCP client and set its access](../README.md#mcp-and-privacy)
- [Compose a Match pipeline from an example](../tasks/examples/match-transfers/)
- [Contribute code or docs](../CONTRIBUTING.md)

The CLI describes its installed version with `subledger commands --json`,
`subledger schema <type>` and each command's `--help`.

## Understand the design

- [Architecture overview](architecture/overview.md) and [data flow](architecture/data-flow.md)
- [Security, privacy and isolation tiers](architecture/security-privacy.md)
- [Specifications](spec/) and [architecture decisions](adr/README.md)
- [Research library](research/README.md) and [glossary](glossary.md)
- [Roadmap](../plans/roadmap.md) and [changelog](../CHANGELOG.md)
