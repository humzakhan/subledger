---
name: real-eval
description: Run or plan real-dev evaluation of extraction, categorizer or matcher with aggregate CIs, slices and baseline comparisons. Do not use for training or routine holdout access.
---

# real-eval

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

MISSING: unified real-dev adapter/scorer for arbitrary candidate/current and
rules/lookup baselines, reviewed gold, statement-group bootstrap, slices,
calibration and aggregates-only export. MISSING: enforced dev-only manifest/path
guard. Stop before model execution until these exist. Use the playbook metric
contracts; report unavailable slices and CIs as missing, never as passes.
