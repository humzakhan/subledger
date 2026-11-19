---
name: real-eval
description: Run or plan real-dev evaluation of extraction, categorizer or matcher with aggregate CIs, slices and baseline comparisons. Do not use for training or routine holdout access.
---

# real-eval

Orientation: read [NORTHSTAR](../../../NORTHSTAR.md) first (Tickmark Open v0). This skill serves the **private real-data line**: anything trained on real rows stays local and never enters released weights (D-009, D-014). "GOAL bars" below means the [archived goal](../../../docs/archive/goal-2026-10-30.md).

Read [playbook](../../../docs/playbook.md), especially its shared skill execution
guard, and root AGENTS.md. Apply aggregates-only output and the holdout guard
before invoking anything. Refuse holdout paths/mixed roots without the explicit
release-gate `--allow-holdout` request; that future flag is not implemented by the
legacy commands below. Never open private files or review_holdout.csv in agent
context. Missing enforcement means stop, not bypass. Commands are source-inspected
WSL Python interfaces, not evidence of successful execution. No spend is authorized.

## Inputs and outputs

Require component, candidate/current/baseline hashes, frozen work-only real-dev
manifest, reviewed labels and threshold/config. Output an aggregate report with
statement/group counts, grouped-bootstrap CIs, paired differences, slices and
GOAL-bar verdicts; keep predictions and detailed manifests local.

## Existing interfaces and missing pipeline

Parser/reference preparation (user-operated local runtime only):

```sh
"$PY" -I experiments/real-extract/extract.py --root "$ROOT" --split work
"$PY" -I experiments/real-extract/validate.py --root "$ROOT" --split work
```

Set PY to the approved local Python and ROOT to the approved private runtime
root; execute from the repository root. These verify extraction, not independent
model accuracy. Do not use validator `--diagnostics` in shared output.
`experiments/statement-trial/categorizer_eval.py --probe <path>` and
`--headline-only` exist, but use fixed fictional model/data roots and are not a
real-dev harness. Do not redirect them at private data.

## Guarded work harness

Use a user-prepared frozen work-only export; the harness refuses mixed-split
ledger/label files. Agents never run these commands against private roots.
The ordinary evaluate CLI has no holdout flag; only `finlab.lab.gate` exposes guarded confirmation.

```powershell
python -m finlab.lab.evaluate --component categorizer --root $WORK_EXPORT --predictions $PREDICTIONS --baseline no_ml --out $OUT
python -m finlab.lab.evaluate --component matcher --root $WORK_EXPORT --predictions $PREDICTIONS --out $OUT
python -m finlab.lab.evaluate --component extraction --root $WORK_EXPORT --predictions $PREDICTIONS --out $OUT
python -m finlab.lab.evaluate --component end_to_end --root $WORK_EXPORT --predictions $PREDICTIONS --out $OUT
```

See [harness contracts](../../../src/finlab/lab/evaluate/README.md) for input
schemas, the callable predictor, optional `--baseline places`, privacy details,
shared path guards, 2,000 statement/connected-group resamples, paired differences,
curves, sparse slices and k>=5 error shapes. Reports include public unmapped L3
classes; unmapped predictions remain errors. Default exports are aggregates only.
Detailed rows require `--keep-private-details` and are restricted to generated
`lab_root()/runs/<run_id>/private/` directories.

Remaining limits: the shared guard is not split-manifest membership enforcement
or OS isolation. The operator must supply a frozen work-only export and reviewed
pair labels, and must establish parser reconciliation/provenance. Extraction
strict JSON checks the envelope, not full schema-v2. Coverage at .95 is a dev
estimate, not a frozen gate verdict. No real-data scores or model execution were
produced by implementation. Release-gate receipts live in `finlab.lab.gate`; independent parser audits remain outside this harness.

## Product replay

Use [chronological replay](../../../src/finlab/lab/replay/README.md) for the
product metric: questions, silent errors, immediate answer memory and cumulative
question curves. It shares work-only loaders, reviewed gold and aggregate-only
reports. Compare memory+rules, model thresholds and ask_everything. Release gates
must not let it regress; replay alone does not implement a release verdict.
