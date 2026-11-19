# Real-data playbook

This playbook covers the **private real-data line** (models trained with real
rows; they stay local, D-009). Its bars come from the
[archived goal](archive/goal-2026-10-30.md); Open v0 bars are in
[north-star acceptance](northstar/03-acceptance.md). See also
[decisions](decisions.md) D-005/D-008/D-009/D-010/D-014. This playbook authorizes no jobs or spending.

## What makes a great dataset

Feed each component the same extraction-pipeline output it sees at inference.
Never substitute structured generator fields for raw PDF text (D-005/D-008).
Keep correct labels with provenance: code verification via reconciliation and
Amex CSV is evidence; require user review before calling it reviewed gold.
Measure unseen merchant, FR, fees/interest, transfers, refunds, FX and truncated
descriptor slices; report missing slices, denominators and unresolved labels.

Freeze grouped, leakage-free, time-based splits before augmentation. Keep each
statement, duplicate, pair-connected statements and derivatives together; prevent
correlated account/source/template leakage. Reserve separate unseen-merchant and
new-bank groups. Where longitudinal accounts cross a temporal cut, declare that
correlation and do not claim account-independent generalization. Version datasets
and hash manifests, input artifacts, labels, split assignments and contracts.
Keep private manifests local; publish only approved aggregates.

Size evaluation for useful uncertainty. Approximate independent Bernoulli 95% CI
half-width at p=0.9 is 1.96 sqrt(0.9 * 0.1 / n):

| n | Half-width (percentage points) |
| ---: | ---: |
| 100 | 5.88 |
| 250 | 3.72 |
| 500 | 2.63 |
| 1,000 | 1.86 |
| 2,500 | 1.18 |
| 10,000 | 0.59 |

These are planning approximations, not statement-cluster CIs. Correlated rows
reduce effective sample size; count independent statements and report clustered
uncertainty rather than claiming the table's precision.

## What makes a great model

Beat the simplest rules/lookup baseline on real-dev with CI-separated margins.
Calibrate on work data; judge precision at coverage with abstention and report
all deferred rows. Freeze the threshold before candidate gating. Measure unseen
merchants and new banks separately. Keep inference local and cheap: record target
hardware, model size, peak memory and latency; compare against the baseline.

## Eval tiers

[Chronological replay](../src/finlab/lab/replay/README.md) is the product metric:
questions per cycle, silent errors, auto-coverage and cumulative questions.
The release gate must not let replay regress; compare frozen stacks and
thresholds on reviewed work labels. Replay reports are descriptive and do not
implement that gate or replace component acceptance bars.


| Tier | Use |
| --- | --- |
| real-dev | Work split; iterate freely; agents see aggregates only |
| real-holdout | Frozen; user or guarded gate script runs once per release candidate; never tune on it |
| fictional smoke | Must not regress; never decides |
| public external | E.g. Bankstatemently; check access, evaluation and redistribution permissions first |

Use the following component contracts; read [benchmark index](benchmarks.md)
for populations and historical scores, not acceptance claims.

| Component | Label source | Metrics and GOAL bar | Slices |
| --- | --- | --- | --- |
| Code parser / LLM extraction | Reconciled parser output + paired Amex CSV, user-reviewed; independent user audit for parser scoring | Row recall and precision >=.98; signed amount exact >=.99 on matched rows; statements reconciling >=.90; strict JSON >=.99 | Bank/layout, native/scan, FR, FX, truncation, fees, refunds; count missing/spurious rows |
| Categorizer | User-reviewed category queue, versioned taxonomy | Auto precision >=.95 at coverage >=.70; report macro-F1, calibration and deferral | Seen/unseen merchant, new bank, FR, fees/interest, transfers, refunds, FX, truncation |
| Matcher | User spot-checked pair proposals plus independently reviewed positives/negatives and missed links | Precision >=.99, recall >=.95; report F1 and candidate-generation recall | Transfer/card payment/refund, new bank, FX, lag, ambiguity, missing counterpart |

Bootstrap whole statements, not rows: 2,000 seeded resamples, percentile 95%
intervals; recompute each metric and paired candidate-minus-baseline difference
on the same samples. For pairs spanning statements, resample connected statement
groups together. Report group counts, seed, undefined replicates and sparse slices;
mark insufficient evidence rather than passing an empty slice. Compare candidate
and current on identical frozen inputs; require separated CIs for baseline gains
and 9B versus 4B. Do not score a parser against its own output as independent truth.
GOAL fictional bars: extraction 9B >=.86 / 4B >=.81 headline and row precision/
recall >=.98; categorizer cat-1k L3 >=.79; matcher F1 >=.99. Preserve existing
smoke performance as well as these floors.

## Real labels workflow

Build extraction reference labels from reconciled code-parser output (+ Amex
CSV). Retain unresolved fields and source evidence; reconciliation alone is not
gold. Have the user review categories in `labels/review.csv`. Propose transfer/
card-payment pairs with `experiments/real-extract/match.py`; have the user
spot-check them and audit missed pairs so recall is measurable.

Give every label `label_source`, reviewer status (`pending`, `reviewed`,
`rejected`, `unresolved`), source hash, contract/rubric version and review audit.
Keep proposals separate from approved gold. Existing scripts do not yet implement
this unified schema; see [real-labels](../.agents/skills/real-labels/SKILL.md).

## Mixed training recipe

Freeze real holdout before training. Draw real-train only from older work months;
leave newer work months as real-dev. Record the temporal cut and group exclusions.
Use grouped k-fold by statement when real-dev is too small; fit/calibrate only
within each training fold and report out-of-fold results. Prefer forward-time
folds; never use a fold to claim final holdout performance.

Use fictional data for volume and rare cases. Calibrate the generator only to
real aggregate lengths, casing, prefixes, truncation and digit noise; never copy
real strings. Upweight real rows; choose the mix ratio on real-dev and record
weights, hashes, seed, code and contract versions in a local recipe manifest.
Exclude dev/holdout labels and predictions from training and learned lookup rules.

## Privacy consequences, as decisions

D-009: Any model trained on real rows is a private derivative. Keep weights,
checkpoints, caches and recipes containing private metadata local; never upload,
publish or send them to Together. Train mixed categorizer and matcher locally.
Keep LLM extraction fictional-only with real-looking pipeline inputs unless the
user approves local LoRA on real data. Track [local 4B LoRA](questions.md) as an
open question. No real content enters Git, prompts, logs or agent reports.

### Shared skill execution guard

Apply this guard in all four linked skills. Agents never open private trees or
`review_holdout.csv`; an explicit gate flag does not waive those access rules.
Only a user-operated local process may read real rows. Emit allowlisted aggregate
metrics, counts and timings; omit descriptors, IDs, per-row errors and tracebacks.
Review small slices for disclosure before sharing. Keep detailed artifacts local.

Resolve input paths/symlinks and verify split-manifest membership before any read.
Refuse holdout paths or mixed roots unless a user explicitly requests release-gate
with `--allow-holdout`. This is a required future gate interface, NOT an existing
script flag. Check an atomic local candidate/hash receipt to prevent reruns;
record failed/partial attempts too. Until enforced guards exist, stop at the
MISSING boundary; never pass an invented flag to a legacy script. Training and
label-refresh skills never consume holdout even with a gate request.

## Loop

Pre-register a [plan](../planning/plans/template.md) -> build reviewed labels ->
baseline on real-dev -> fix the biggest failing slice -> retrain mix -> gate ->
holdout once -> update STATUS, benchmarks and notebook. A failed holdout is a
release failure, not another tuning set; record contamination before redesigning.

Published real-gold registry splitting, tier-weighted recipes and gold-only real-dev
metrics are documented in [lab training](../src/finlab/lab/train/README.md#published-real-gold-training).
