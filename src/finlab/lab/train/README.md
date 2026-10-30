# Local recipe training

Install the optional local estimators with `uv sync --extra lab-train --no-dev`.
E5 additionally needs a separately installed local torch/transformers environment
and prefetched encoder; `encoder_path` never downloads weights. No E5 workload
was run for this implementation. Joblib is executable: load only locally authored,
trusted artifacts, even when their hash matches a manifest.

```powershell
python -m finlab.lab.data --fictional register fictional-cat-train v1 $TRAIN_JSONL
python -m finlab.lab.data --fictional register fictional-cat-dev v1 $DEV_JSONL
python -m finlab.lab.train configs/lab/tiny-fictional-categorizer.yaml
python -m finlab.lab.ledger show --plan fictional-categorizer
python -m finlab.lab.plan next configs/lab/fictional-categorizer-plan.yaml
python -m finlab.lab.gate $CANDIDATE_MANIFEST --current $CURRENT_MANIFEST
```

For a temporary fictional exercise, set FINLAB_DATA_ROOT to an empty temporary
directory before every command. Never point an agent at a private runtime.
Registry defaults to lab_root()/registry. Separate fictional and real registries
may be selected per source and eval target with `registry: <local path>`.
Classification comes from each immutable registry manifest. Source entries have
name, version, weight. Sample_size is tiny (100), pilot (1000), full, or a positive
integer, **per source**; grouped sampling approximates this target. Weights affect
estimator loss, not sampling proportions. Total materialized rows are capped at
100,000. Training sources must have train/real-train splits. Frozen registry eval
must have work/dev/real-dev splits. All source rows are leakage-checked before
sampling. Overlapping source IDs/groups are also refused. Group IDs must include
all correlated accounts, statements, templates and pair-connected endpoints.
The registry cannot infer missing provenance or temporal cuts: operators must
freeze those before registration. This pipeline does not implement fold selection.

Categorizer rows require id, group, split, raw_description, gold, account,
account_type, sort_date, cycle_id and amount (signed string). Gold uses the
harness taxonomy; unmapped predictions count as errors. Real-train rows require
reviewed: true or yes. Matcher rows require id, group, split, label
(positive/negative), left and right in matcher-pairs-6 format; real rows also
require reviewed. PairGuard retains contradiction/dedup checks; engineered
features are imported from the existing matcher contract. No IDs become features.

Eval_target defaults to real-dev, using FINLAB_REAL_ROOT's frozen work-only
export and the existing harness schema. An explicit target is a registry object
{name, version, registry?}. Registry evaluation uses the same adapters and 2,000
grouped bootstrap estimator. Missing/sparse slices stay insufficient. Every run
writes a local model directory, hashed manifest and aggregate metrics under
lab_root()/models/<run_id>. Any non-fictional source makes private true. This
flag cannot be overridden by the recipe. exportable() refuses private or unknown
privacy; no upload helper is provided. Training failures after recipe acceptance
are counted in the ledger with timings; invalid recipes fail before run creation.

Plan decisions are one JSON object. Count/time budgets and post-incumbent patience include failed attempts;
patience compares successful metric CIs against the best prior metric value.
Scale_up advances one rung in the declared ladder (the caller edits sample_size).
Full_run requires the pilot lower CI already to reach the bar; no speculative
learning-curve extrapolation is implemented. Only higher-is-better metrics are
supported. Empty/suppressed error shapes stop rather than inventing a slice.

## Release gate

The gate re-scores candidate and current locally on identical frozen real-dev
inputs (at least 20 independent groups), checks GOAL lower CI bars, positive paired headline improvement and
nonnegative paired precision/coverage or precision/recall. Thresholds come from
frozen estimator artifacts; it never tunes them. Fictional-only evidence blocks.

```powershell
python -m finlab.lab.gate $CANDIDATE --current $CURRENT --smoke-candidate $SMOKE --smoke-current $OLD_SMOKE
# User-operated only, after dev passes, with a separate frozen holdout-only export:
python -m finlab.lab.gate $CANDIDATE --current $CURRENT --smoke-candidate $SMOKE --smoke-current $OLD_SMOKE --allow-holdout --holdout-root $HOLDOUT_EXPORT
```

Smoke reports have fictional: true, candidate_sha, input_sha256, results.metrics
in harness estimate format. Categorizer reports additionally require population:
cat-1k, with accuracy representing L3 exact accuracy (floor .79); matcher uses F1
(floor .99). Reports must be operator-produced, frozen and attributable. Smoke
and optional --replay-candidate/--replay-current compare identical input hashes
and nonregressing point estimates, refusing missing/undefined metrics. Replay
reports must be supplied together. These supplied aggregate reports are trusted
operator evidence, not signed attestations.

The atomic O_EXCL holdout receipt is keyed by model artifact SHA, written and
fsynced before any holdout read. Failed or partial attempts consume the receipt.
Do not remove receipts to retry. Holdout export follows the harness directory
schema using labels/review.csv and holdout-only split fields; never pass the
mixed original private root. Only this gate calls evaluate(gate=True). Holdout
reports contain aggregates; no per-row detail option exists here. Missing bars
fail confirmation. STATUS.md is never edited; the command prints a row suggestion.
GOAL bars remain proposed pending user confirmation. OS privacy isolation and
review/split provenance remain operator responsibilities.


## Published real-gold training

User-operated local commands (agents use temporary fictional fixtures only):

```powershell
python -m finlab.lab.data split-real --source real-gold --version v1 --dev-fraction 0.3 --seed 42
python -m finlab.lab.train configs/lab/mixed-tfidf.yaml
# Optional explicit fallback for unmapped fictional L3 labels:
python -m finlab.lab.train configs/lab/mixed-tfidf.yaml --unmapped other
```

`split-real` creates immutable `real-gold-split/v1` in the same registry. It
accepts only work rows, requires at least two statement groups, and assigns whole
statements using seeded hash order and nearest row-count target. The fraction is
approximate because groups stay whole. Receipts store source and group-list
hashes, group lists and row/group counts privately. A changed seed/fraction under
the same version conflicts. This random split is not a temporal or account-independent
benchmark; freeze a new version for changed labels and document correlations.
Maximum source size is 100,000 rows.

Recipes select only real-train before sampling and leakage checks. Real gold
gets tier weight 1 and silver 0.3, multiplied by each source weight. The examples
are `real-only-tfidf`, `mixed-tfidf`, `fictional-only-tfidf`, and `mixed-e5`.
Mixed recipes use real weight 1 and fictional weight 0.3. Set the prefetched local
encoder directory in mixed-e5 before use; no model download is attempted.
Fictional categorical labels map through `evaluate/taxonomy.py:L3_TO_REAL`;
unmapped rows drop by default. Existing real class names remain supported.
Manifest mapping receipts include version, crosswalk hash, dropped and fallback
counts. The manifest records the effective weight sum and sampled population hashes.

`eval_target: real-dev` reads real-dev from the frozen registry specified by
`real_dataset` (default real-gold-split/v1), without reading the legacy review queue.
`results` and run-ledger metrics contain GOLD only; `silver_agreement` is a
secondary agreement report with `gate_metric: false`. Both include tier counts,
statement bootstrap CIs, per-class accuracy and coverage at 95% precision.
`new_merchant` compares merchant keys against actual sampled training rows.
The gate re-reads the frozen registry and uses gold only. Ordinary registry scoring
refuses silver. A dev set without gold is refused.

Baselines include no-ML rules with lookup history frozen from training, and a
local sealed `models/categorizer-v3-lite-*` e5 bundle when present. The latter
uses local-only CPU inference, maps L3 to real classes, and reports skipped_absent
when absent. Invalid bundles fail closed. No legacy training module is executed.
All models trained with real rows remain private under lab_root/models; export
is refused. Only aggregate metrics/counts are printed; detailed local manifests
remain private. The silver report never supplies a gate or planner metric.
