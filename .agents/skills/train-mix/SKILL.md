---
name: train-mix
description: Plan or run local categorizer or matcher training on fictional plus real-train from a versioned recipe. Do not use for cloud training or LLM real-data LoRA.
---

# train-mix

Read [playbook](../../../docs/playbook.md), especially its shared skill execution
guard, and root AGENTS.md. Apply aggregates-only output and the holdout guard
before invoking anything. Refuse holdout paths/mixed roots without the explicit
release-gate `--allow-holdout` request; that future flag is not implemented by the
legacy commands below. Never open private files or review_holdout.csv in agent
context. Missing enforcement means stop, not bypass. Commands are source-inspected
WSL Python interfaces, not evidence of successful execution. No spend is authorized.

## Inputs and outputs

Require recipe with older-work temporal cut, frozen statement groups/folds,
fictional/real-train hashes, dev/holdout exclusions, weights/mix ratio, seed,
contract/code version and local resource budget. Output private model/checkpoints,
recipe receipt and aggregate real-dev comparison. Select mix on real-dev only;
apply D-009 to every real-trained derivative. No holdout use is allowed here.

## Existing interfaces and missing pipeline

Existing fictional smoke trainers (not mixed-training entrypoints):

```sh
"$PY" experiments/statement-trial/smoke_train_cat.py --data-root "$SYNTH" --save "$MODEL"
"$PY" experiments/statement-trial/smoke_train_match.py --data-root "$SYNTH"
```

Both require a writable synthetic data root; do not copy private rows there or
remove that guard. The categorizer saves a joblib bundle with --save; matcher
uses its fixed outputs under the supplied root. Matcher features and label/pair
guards are in matcher_contract.py, VERSION matcher-pairs-6. Preserve them.
catpatch2_train.py accepts only --control and fixed fictional roots; it is not a
recipe API. These scripts also evaluate fictional splits as part of training.

RESOLVED: `python -m finlab.lab.data` provides immutable JSONL registration,
ordered patch receipts, whole-group stratified sampling, and row/group leakage
counts. See [registry contract](../../../src/finlab/lab/data/README.md). Real-derived
registries are confined to `lab_root()`; holdout paths are refused. This does not
implement temporal-cut selection, training weights, trainers or calibration.

MISSING: local mixed-recipe trainers/adapters with sample weights, private output
roots, temporal/group exclusion checks, hash receipts and contract versions;
real-dev selection/calibration integration. Stop at this boundary. Never send
real-trained models or real rows to Together or any upload/publication command.
