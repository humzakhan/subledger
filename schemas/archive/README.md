# Archived design fixtures

[v0.1 schema](statement-v0.1.schema.json) and
[fictional pair](statement-v0.1.synthetic.pair.json) illustrate an earlier
CAD chequing, single-account, text-only proposal. They are not current application
contracts, have no parser-produced PDF evidence, and are excluded from training.
The JSON schema has not been executed against the fixture in this bootstrap.

The old fixture maps placeholder dashes to null and uses integer cents in an
illustrative sidecar. Those historical conventions do not define the future
exact-decimal-string and unresolved-field contracts.

The wider scope needs separate versioned contracts for provenance, page evidence,
raw predictions, normalization, verified labels, and release manifests. Contract
implementation follows inspection of permissioned statements and is outside this
scaffolding task. No universal schema or coverage is claimed.
