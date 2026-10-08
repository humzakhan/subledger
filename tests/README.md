# Future validation

There are no application tests yet because the processing stages are placeholders.
An empty pytest run is not a passing suite. Do not create tests that merely assert
placeholder existence.

When implementation begins, add meaningful fixtures for ambiguous EN/FR amounts,
including U+00A0 and U+202F non-breaking thousands separators,
multi-account currencies, missing OCR rows, PDF reading order, source permissions,
split leakage, worker recovery, and artifact integrity. All committed fixtures
must be fictional. Keep private benchmark fixtures outside the checkout.

Native-discovery smoke checks for provider personas are separate from skill
frontmatter checks and must follow the same applicable execution permissions.

See [development instructions](../docs/development.md) for the current execution
boundary and the future checks. Dependencies may be installed; project workloads
must obey the account's remote-testing restriction.
