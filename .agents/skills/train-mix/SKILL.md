---
name: train-mix
description: Plan or run local categorizer or matcher training on fictional plus real-train from a versioned recipe. Do not use for cloud training or LLM real-data LoRA.
---

# train-mix

Orientation: read [NORTHSTAR](../../../NORTHSTAR.md) first (Tickmark Open v0). This skill serves the **private real-data line**: anything trained on real rows stays local and never enters released weights (D-009, D-014). "GOAL bars" below means the [archived goal](../../../docs/archive/goal-2026-10-30.md).

Read [playbook](../../../docs/playbook.md), especially its shared skill execution
guard, and root AGENTS.md. Apply aggregates-only output and the holdout guard
before invoking anything. Refuse holdout paths/mixed roots without the explicit
release-gate `--allow-holdout` request; that flag exists only on the release-gate CLI. Never open private files or review_holdout.csv in agent
context. Missing enforcement means stop, not bypass. Commands are source-inspected
WSL Python interfaces, not evidence of successful execution. No spend is authorized.

## Inputs and outputs

Require recipe with older-work temporal cut, frozen statement groups/folds,
fictional/real-train hashes, dev/holdout exclusions, weights/mix ratio, seed,
contract/code version and local resource budget. Output private model/checkpoints,
recipe receipt and aggregate real-dev comparison. Select mix on real-dev only;
apply D-009 to every real-trained derivative. No holdout use is allowed here.

## Recipe commands

Install local optional estimators: `uv sync --extra lab-train --no-dev`.
Use a frozen recipe; see [recipe/schema and limits](../../../src/finlab/lab/train/README.md).

```powershell
python -m finlab.lab.train configs/lab/tiny-fictional-categorizer.yaml
python -m finlab.lab.ledger show --plan fictional-categorizer
python -m finlab.lab.plan next configs/lab/fictional-categorizer-plan.yaml
```

Register disjoint fictional train/dev sources first as shown in the README.
For real training, only the user-operated local runtime may invoke these commands.
Never let an agent open the private data tree. The recipe derives privacy from
registry manifests, requires reviewed real rows and train-only splits, checks all
source IDs/groups against eval before sampling, and records weighted estimator
fit, hashes, versions, metrics and failed attempts. Models stay below lab_root()/models.
Real-dev is the default target; registry eval is explicit. Temporal cuts/group
provenance must be frozen by the operator; automatic fold selection is not provided.
No holdout is accepted in training. No spend or upload is authorized.
