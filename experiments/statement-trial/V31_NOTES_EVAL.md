## CHECKPOINT

**Full-build gate run COMPLETE:** frozen gate4 v2 and gate4b completed
sequentially on v3.1-full (world 47593B8C, descriptors 06BF976A). Requested
calibrated row hard criterion PASS: AUC 0.699013; overall gate4 report retains
FAIL on other criteria. The final full-build section records the distinction
and top three gate4 features. Gate4b published only to the specified private
path; no scores are shared. No EVAL process remains; the heavy slot is released.

**Current shakedown baseline COMPLETE:** gate4 v2 and gate4b finished
sequentially on the verified 24-household 627520E9 sample. The final shakedown
section below contains the preserved gate4 comparison and restricted gate4b
report path/status only. No gate4b scores are shared. No EVAL process remains;
the heavy slot is released. This old-generator baseline is not a release decision.

**Latest gate4 measurement task COMPLETE:** `gate4-realism-v2` normalizes sign,
uses assigned printed date columns and controls account-type composition.
Both matched 30-household inputs have been measured. See the final "Gate4 v2
measurement correction" section below for AUCs/CIs, sign audit, genuine amount
gaps and top-10 permutation importances. No EVAL heavy process remains; the
one newly authorized CPU slot is released. This task's one-slot authorization
after INT OCR exited superseded the earlier blanket deferral for this work only.
No gate4b scores are included or rerun.

**Earlier pilot slot transfer (historical):** INT has started the 50-household pilot and
owns all four heavy slots. EVAL has no running heavy job and will launch none
while the pilot is active; any further EVAL heavy work is deferred. Authoring
may continue without blocking INT. Current EVAL code is available immediately;
INT need not wait for another EVAL handoff. INT owns the world process, then
three render workers, and OCR acquires the GPU lock after rendering. EVAL will
not start OCR or acquire the GPU lock.

Resumed after machine updates on 2026-10-26; this checkpoint records current
handoff state.

**Binding sequence update:** eval protocol `tickmark-eval-3.1-2` reserves output
inside the shared 8192-token sequence. Cap is
`min(8192-max_input,12288,max(1024,4*max_input))`, with max_input the larger
4B/9B input count; input >=8192 raises ValueError. Serving input remains <=3072;
INT owns the <=12-row chunk and full-chat <=8192 checks. At input 3072 the cap
is 5120. This changes no gate4b result or classifier and requires no baseline rerun.
Updated self-check passed locally, including the 8191/8192 boundary and the
larger-tokenizer input count. No pilot or model inference was run for this edit.

- **Done:** authored export version allowlist, disk-backed bounded categorizer
  loader, schema-v2 prediction-file evaluation with slice/bootstrap metrics and
  input-only output caps, gate4 nonzero FAIL exits/AUC CIs/full+calibrated reports,
  and the restricted gate4b classifier. Interfaces are documented below.
- **Checks completed:** syntax compilation of the five assigned Python files;
  evaluation self-check (gold-vs-gold and perturbed gold), including normative
  schema validation. No deployed-model accuracy or pilot pass is claimed.
- **Source review finished:** fixed manifest checks before reads, malformed
  model refs/paths, exact-match reservation in field alignment, task-specific
  row denominators, consistent not-evaluable AUC CI shape, and input fingerprints
  in restricted gate4b provenance. Features/classifier/thresholds remain frozen.
- **Baseline complete:** the authorized rerun finished with exit 0 and published
  `F:/projects/finance-models-data/synthetic/_orchestrator_only/gate4b/v3-full-baseline.json`.
  A bounded local script confirmed both comparison structures are evaluated,
  provenance hashes are present and the lock is released, without printing
  scores. No EVAL workload remains running; the heavy slot is released.
  There are no gate4b scores in these notes.
- **Files touched:** `export_guard.py`, `smoke_common.py`, `eval_protocol.py`,
  `gate4_realism.py`, `gate4b_ngram.py`, `V31_NOTES_EVAL.md` (all in this directory).
  No commits, uploads, LLM training or holdout run.
- **Completed baseline command** (do not rerun; the run ID is now published):
  `wsl -e /home/humza/tickmark-train/.venv/bin/python experiments/statement-trial/gate4b_ngram.py --synthetic-root /mnt/f/projects/finance-models-data/synthetic/v3-full --run-id v3-full-baseline`
  Results go exclusively to the orchestrator-only directory documented below.
  **Exact next step:** INT applies the pilot-only gate4 exit handling noted below,
  then runs export guard/gate4 on the pilot artifacts using the commands below.
  Orchestrator alone reads the restricted baseline report. EVAL handoff is done.

## Pilot handoff

Source review and bounded syntax/self-check work are complete; interfaces below
are ready for INT. The baseline completed and EVAL's heavy slot is released.
No EVAL process remains running. Do not rerun the completed baseline implicitly
from the pilot.

From repository root, WSL uses the existing tickmark-train environment:

```powershell
wsl -e /home/humza/tickmark-train/.venv/bin/python experiments/statement-trial/eval_protocol.py --self-check
wsl -e /home/humza/tickmark-train/.venv/bin/python experiments/statement-trial/export_guard.py /mnt/f/projects/finance-models-data/synthetic/v3.1-pilot/export
wsl -e /home/humza/tickmark-train/.venv/bin/python experiments/statement-trial/gate4_realism.py --data-root /mnt/f/projects/finance-models-data --synthetic-root /mnt/f/projects/finance-models-data/synthetic/v3.1-pilot
```

The latter two commands require INT's pilot artifacts and have not been run by
EVAL. Gate4 returns 1 for FAIL; pilot orchestration must record that diagnostic
under the preregistered pilot policy, not mistake exit 0 for completion-only.
The calibrated AUC threshold remains hard for full build per V31_CONTRACTS.
**INT integration finding:** current `full_build.py` calls
`step('gate4', lambda: checked('gate4_realism.py', ...))`; `checked` propagates
nonzero. Handle completed FAIL (exit 1) under the pilot diagnostic policy at
that call site, while errors (exit 2) remain errors and full-build FAIL remains
hard. EVAL did not edit INT's file or weaken gate4's exit contract.
No source-row misses are charged to QA/summary even when INT attaches the full
scoring sidecar; unexpected predicted transaction rows still count unsupported.

# EVAL v3.1 interfaces

Binding schema/serialization: `V31_CONTRACTS.md` and the on-disk
`tickmark-extract-2.schema.json` have been read. Exact flat v2 shape is supported,
including metadata/answer evidence refs, empty answer trace and document_flags.
No LLM training, uploads or commits. No private text in agent context.

## Export guard

Callable: `export_guard.verify(root: Path) -> dict`.
CLI: `python export_guard.py <synthetic-version>/export`.
Approved parent names: `v3-full`, `v3.1-pilot`, `v3.1-full` only.
Existing private/real-v1/holdout/variants, symlink, escaped-text, SHA256 and
inventory checks remain. The manifest is confined/checked for symlinks before
opening, capped at 16 MiB, and required to map string keys to SHA256 digests.
Success JSON: `{pass:true,files:int,bytes:int}`; exit 0.
Failure JSON has `pass:false,exception_type`; exit 1. No data echoed.

## Categorizer loader

The categorizer is **logistic regression**, with character TF-IDF and contextual
features. It is not LightGBM. No classifier change is included here.

`smoke_common.rows('categorizer', split, root, *, limits=None)` now returns a
reiterable `StreamingRows` sequence rather than retaining decoded dictionaries.
The existing caller's `len`, iterations and integer indexing work unchanged.
`root` is the version root, not `tasks`. Splits: train/val/test/ood_test.
`StreamingRows(path, LoaderLimits(...))` is also directly callable.
Bounds: 16 GiB input file, 2 MiB per JSONL line, 10 million records, 128 MiB offset
index, 6 GiB process RSS. Offsets cost 8 bytes/row; one decoded row is live in
the loader. File size/mtime and RSS checked at entry and every 1024 records.
Integer access checks each time; materialized slices capped at 4096 records.
Bounds raise errors instead of returning a truncated dataset. RSS checks include
caller allocations but are sampling guards, not OS-enforced memory isolation;
vectorizer/model allocations after iteration remain the caller's responsibility.
Other task loaders retain their prior limits/return type. No new loader CLI.

## Frozen evaluation protocol

Callable:
`evaluate(examples: Iterable[dict], predictions: dict[str, Any], *, bootstrap=1000, seed=3101, deployment=None) -> dict`.
`score_example(example, prediction, validator=None) -> Counter` exposes raw counts;
pass `validator()` for normative schema checks.
`output_cap(input_tokens_4b:int, input_tokens_9b:int|None=None) -> int` implements
`min(8192-max_input,12288,max(1024,4*max_input))`, where max_input is the larger
count; input >=8192 raises ValueError. Serving must supply both counts and
enforce its separate <=3072 input budget. Shared training sequence is 8192.
The scorer never generates tokens and never uses expected output size for caps.

CLI:
`python eval_protocol.py --gold EXAMPLES.jsonl --predictions PREDICTIONS.jsonl --output REPORT.json [--bootstrap 1000] [--deployment Q4_FACTS.json]`.
`python eval_protocol.py --self-check [--output REPORT.json]` scores fictional
gold-vs-gold and perturbed gold and asserts metric direction. No model loaded.
CLI exit 0 means scoring completed, not an accuracy gate; errors exit 2 and print
only the exception type. Stdout is aggregate completion status. JSON files are
written atomically by smoke_common.write. Limits: 200,000 records, 2 GiB/file,
8 MiB/line, sampled 4 GiB process RSS guard (not OS-enforced isolation).
Prediction files are JSONL, not JSON arrays. Invalid gold fails rather than
silently grading against a malformed target; malformed predictions are scored.

Example record:
`{id, gold:<v2 object>, input_text:<serialized prompt text>, source_id, household?, split, input_format, language, length_bucket, source_row_count?}`.
Existing training records with `messages` (assistant JSON last) work instead of
`gold`/`input_text`; input text is assembled only from non-assistant messages.
IDs use `id`, then `example_id`, then zero-based file index. Prediction records:
`{id, prediction:<v2 object or raw JSON string>}`. Duplicate and extra prediction
IDs fail. Missing predictions count as failures/abstentions across the whole
cohort; there is no first-200 subset. Do not pass source_index as id unless the
gold records also use those indices. Missing slice tags report `unknown`.

`scoring_rows` optionally carries the complete per-chunk v2-shaped row list from
an independent scoring sidecar, including rows omitted by target construction.
It sets the row-coverage denominator only on full_extraction/reconciliation;
QA/summary prompts do not request rows and their sidecars create no row misses.
Visible target values still determine field/QA accuracy. INT must carry source-row coverage sidecars through task
construction: a scorer cannot discover omitted rows from an incomplete target.
Never inject hidden canonical truth into model messages.

Row identity is the multiset of **account + (posting_date else transaction_date)
+ amount + currency + description**. Dates/descriptors/account/currency are
literal, amounts compare exact Decimal numeric values (no rounding, no FX).
Duplicate rows retain multiplicity. Both dates, posted/original money and FX
currency, raw_amount and the other row fields are also scored individually.
Field alignment first uses exact row identity, then a unique shared evidence ref
for diagnostics only; that fallback cannot repair row precision/recall.

Metric denominators:

- Row recall/missed rate: all scoring rows. Precision/unsupported rate: all
  predicted rows. Wrong keys produce both a miss and an unsupported prediction.
- Critical-field exact match: correct non-null gold values / all non-null gold
  row and metadata values. Missing rows remain in this denominator.
- Critical value accuracy: correct / attempted non-null-gold values. Abstention:
  missing or null predictions / non-null gold values, reported separately.
- Critical-row exact match: every critical field agrees for a gold row with at
  least one resolved value; expected-null fields cannot acquire invented values.
- Summary accuracy/recall: printed non-null gold values, keyed by field/account/
  unit; currency must agree. Accuracy uses attempted values, recall uses all gold.
- QA value accuracy: typed, strict printed value match / attempted non-null gold
  answers. Recall uses all non-null gold answers. Gold-null abstention is a
  separate metric; **null==null never earns value credit**. No QA arithmetic.
- Evidence-ref validity: valid predicted references / all predicted references.
  IDs must occur as `[pNlM]` line prefixes in actual input. Item coverage requires
  nonempty, unique, valid refs for resolved predicted metadata/answer/rows/summary.
  A null answer or null summary value does not require an invented evidence ref. This
  establishes ref existence, not semantic evidence support.
- Null-reason coverage reports predicted null row/metadata fields, summary values/
  account/currency, QA values and unrequested top-level arrays/answer/explanation
  with nonblank reasons. Schema validation is separate from this
  semantic diagnostic. Flags exact match is also reported.

Output: protocol/schema/examples/missing_predictions/bootstrap/deployment/
inputs_sha256/output_cap_policy/slices. Each slice contains examples, clusters, ci_status and
metrics. Each metric is `{value,numerator,denominator,ci95:[low,high]}`; undefined
denominators yield null. Slices: all, each task/format/language/length/split and
joint task/format/language/length, plus each dimension and joint within each
split, keeping test and OOD reports separate. Length is source-row bucket (<=25/75/150/>150)
or supplied length_bucket, never prediction length. `input_format` is recognized.
95% intervals are seeded percentile cluster bootstraps, preserving household
else source_id else example ID. Single-cluster intervals are flagged. CI is
conditional on the frozen cohort, not a claim of bank-population coverage.
Pass aggregate deployment facts (Q4 build/hash, latency and memory) through
`deployment` or `--deployment` (JSON object capped at 64 KiB);
absent facts are explicitly not_measured, never inferred from predictions.

## Gate4 v1 handoff (superseded by the v2 measurement section below)

No feature, classifier, threshold or marginal calculation changed.
Callable `make_report` remains unchanged; classifier result dictionaries add
`auc_ci95`, bootstrap details, scored_rows and unscored_rows.
`auc_confidence_interval(y,prediction,groups,replicates=499,seed=4105)` is reusable.
CIs use class-stratified account/household cluster bootstrap of fixed out-of-fold
predictions; they do not refit the classifier or estimate training uncertainty.
Marginal tests retain their original statistics/p-values; CIs apply to AUCs.

CLI: `python gate4_realism.py --data-root DATA --synthetic-root VERSION_ROOT`.
Default now publishes **both** `reports/gate4.json` and
`reports/gate4-calibrated.json`, with aggregate summaries/CIs on stdout.
`--profile-calibrated-only` retains the prior calibrated-only behavior.
Exit 0 only if every requested report passes, 1 for any FAIL, 2 for errors.
Do not run this on read-only v3-full: it writes reports there.

## Gate4b (interfaces only; scores intentionally absent)

Callable: `gate4b_ngram.run(synthetic_root:Path, *, run_id:str|None=None) -> Path`.
CLI: `python gate4b_ngram.py --synthetic-root VERSION_ROOT --run-id RUN_ID`.
Default root v3-full; default run ID `<version>-baseline`. Run IDs allow only
ASCII letters/digits/dot/underscore/hyphen, at most 80 chars. Existing report
or active lock refuses the same run; no implicit reruns or overwrites.

ALL results/error receipts/locks are restricted to
`F:/projects/finance-models-data/synthetic/_orchestrator_only/gate4b/`
(WSL spelling `/mnt/f/projects/...`). No output-dir override. Stdout reports
completion/error type only, never AUC, features, strings, vocabulary or IDs.
Exit 0 means report published, **not a realism pass**; exit 2 is an error.
The orchestrator alone reads `<run-id>.json` for results/full and calibrated.
No scores are to be copied into these notes or DESC-visible artifacts.

Real loading reuses gate4's WORK manifest/source-ref filters. No holdout files
are opened. Synthetic inputs are plan-proven train households only, CAD credit
card/chequing accounts; calibrated subset follows gate4's profile_source rule.
Held-out **classifier folds** group real accounts and synthetic households,
not statement rows. Character TF-IDF vocabulary/IDF is fitted inside each fold;
HistGradientBoostingClassifier uses those n-gram features directly. Frozen recipe:
2-5 grams, 1024 max features, 80 iterations, .08 learning rate, 15 leaves,
depth 6, min leaf 20, L2 1, balanced classes, no early stopping, seed 4131.
Up to four grouped folds; no hyperparameter search or tuning. Deterministic
reservoirs cap each class/comparison at 16,000 rows. Native threads capped at 4,
dense feature arrays at 256 MiB, sampled RSS guard 3 GiB. CI uses the same
class-stratified grouped OOF bootstrap as gate4. Threshold is AUC <=.75.
Aggregate JSON contains schema/results/counts/recipe/provenance/wall_seconds/
final_rss_bytes/privacy, including code/plan/classifier-input sample hashes and
sklearn version. SIGINT releases the lock and exits 130 with aggregate status.

## Execution status

- Syntax compilation of all five assigned Python files completed locally.
- `eval_protocol.py --self-check` completed successfully in the existing
  `/home/humza/tickmark-train/.venv` environment (Python 3.12.14).
- v3-full gate4b baseline rerun completed with exit 0 after the authorized
  resume. Restricted aggregate report structure/provenance presence and lock
  cleanup were checked without printing scores. No EVAL process remains running.
- Pilot/model evaluation and full gate4 execution have not been run by EVAL.
  The scorer self-check is metric logic evidence, not deployed-model validation.

## DESC ATM identity contract handoff

- Final DESC producer hashes: `descriptors.py` `B0B397098FF1EB3CDF17612A2416B57A50FB37E134988D4C6A071BA3D0D71612`; `world.py` `A04774E130ECE93C9B4BA98B19C4637476F648A9158D20862D4228B9AC1CF44C`.
- ATM-category rows use bank boilerplate with `merchant_id: null`; ATM is excluded from held-out merchant-family selection. The held-out count remains 15% of the full catalogue.
- Keep export/reserved-merchant guards strict on merchant-identity rows. No descriptor-string whitelists; reserved merchants still require zero train collisions on their own descriptors. The old A770 train sample is superseded and should not be used for comparisons.

## Gate4 v2 measurement correction ? 2026-10-26

Completed within the 30-minute task timebox. One CPU-heavy process at a time, started only after INT OCR exited; native thread limits 4. No active EVAL process remains. Only gate4_realism.py and these notes changed for this task. No generator changes, uploads, commits, LLM training or holdout evaluation. Real inputs remained WORK-only under the existing manifest/source-ref filters; only aggregates are reported.

Aggregate artifact: `F:/projects/finance-models-data/synthetic/v31-desc-train-20261026/reports/gate4-measurement-correction-v2.json`. Source v3-full was read-only; neither world nor descriptors were regenerated. The 30 frozen train identities come from the B0B39709 plan and are checked against v3-full train ownership; eight calibrated households are evaluated in each input. Real WORK has 1,862 rows: 1,688 card and 174 chequing.

**Result:** correcting the measurement lowers the stratified pooled AUCs, but this is **not a realism pass**. Worst-within-type row and account-month AUCs still exceed 0.75 on both inputs. The amount-distribution gap remains in the feature set and is the leading corrected row permutation importance.

### Corrections and callable/CLI contract

- Output schema is `gate4-realism-v2`; comparison artifact is `gate4-measurement-comparison-2`. The `corrections` object logs sign/date/composition/fold changes. Classifier feature-input SHA256s and source/plan hashes pin the measured inputs/code.
- Both sides use holder cashflow: negate declared debt-positive real card amounts, retain declared credit-positive real chequing and fictional ledger amounts. Unexpected source sign declarations fail closed. No amount magnitudes are changed, and refunds/credits are not forced negative. Transaction-class arithmetic follows the declared convention.
- The suspected old card sign mismatch was not present in the loader: it already flipped synthetic holder cashflow into the same debt-positive convention as real cards. The aggregate positive-rate difference was therefore substantially a composition effect. The new convention is explicit and consistent on both sides.
- Synthetic date presence is derived from the assigned renderer: Amex/Tangerine card families print two date columns; Tangerine chequing prints one. Other families use the exact seeded layout.family_layout column grammar used by pilot_render. Single-date layouts have one primary printed date and posted_date=None for this measurement, including single-post layouts whose printed date supplies the primary date. This is a measurement adapter, not a change to extraction gold or schema field semantics. No missing-date rate is hard-coded.
- Synthetic ROW units are sampled without replacement to real WORK row account-type shares, using fixed seed 4106 and maximum feasible sample size. Account-MONTH units are built from complete accounts first, then sampled to real account-month type shares, so rows_per_month is never corrupted by row downsampling. Within-type classifiers and their maximum are also reported; no feature is removed.
- The original five-fold splitter skipped single-class test folds. Corrected folds are class-stratified account/household groups, at most four pooled and two within type, and every unit is scored. Shared-fold before/after stages below separate this coverage change from input/composition corrections.
- All original features remain, including amount, timing, shape, sign flags and account type. SimpleImputer, StandardScaler and LogisticRegression(max_iter=1000,class_weight=balanced,random_state=4104) are unchanged. Default gate4 reports both stratified pooled and within-type maximum criteria at the unchanged 0.75 threshold; either remaining failure keeps verdict FAIL.
- AUC intervals use 499 class-stratified account/household cluster bootstrap replicates of fixed OOF predictions (seed 4105), with cached score ordering and exact weighted tied-rank AUC. Legacy AUC/CIs reproduce the prior DESC values to six decimals. Maximum intervals combine per-type 97.5% cluster intervals using a nominal simultaneous 95% Bonferroni construction. Small real account counts and no model refitting limit inference.
- Permutation importances use held-out fold feature units, three permutations per feature per fold, seed 4107+fold, mean AUC drop and SD. Correlated features and the two account-type indicators mean drops are diagnostic, not causal or additive. Full mean/median feature aggregates, within-type importances and account-month importances are in the JSON.
- Existing CLI still publishes gate4.json/gate4-calibrated.json; exit 1 is FAIL, exit 2 is error. `load_real(...,corrected=True)` and `load_synthetic(...,corrected=True,household_ids=None)` now default to v2 adapters; corrected=False is reserved for historical comparison. `grouped_auc(...,match_composition=False,permutation_repeats=0,legacy_folds=False)` exposes the diagnostics. Comparison completion exit 0 is not a gate pass.

Exact completed comparison command:

```powershell
wsl -e env OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/humza/tickmark-train/.venv/bin/python experiments/statement-trial/gate4_realism.py --data-root /mnt/f/projects/finance-models-data --synthetic-root /mnt/f/projects/finance-models-data/synthetic/v3-full --compare-root /mnt/f/projects/finance-models-data/synthetic/v31-desc-train-20261026 --output /mnt/f/projects/finance-models-data/synthetic/v31-desc-train-20261026/reports/gate4-measurement-correction-v2.json
```

### Before and after: pooled AUC [95% CI]

| Input | Measurement | Row | Account-month |
| --- | --- | --- | --- |
| Old matched v3-full | Legacy inputs / original five folds | 0.870442 [0.795617, 0.995567] | 0.700852 [0.577337, 0.999115] |
| Old matched v3-full | Legacy inputs / corrected shared folds | 0.856552 [0.755246, 0.991463] | 0.708678 [0.601930, 1.000000] |
| Old matched v3-full | HCF + printed dates / natural mix | 0.787261 [0.440192, 0.863242] | 0.687336 [0.587970, 0.973724] |
| Old matched v3-full | HCF + printed dates / stratified mix | 0.732443 [0.577608, 0.810955] | 0.643223 [0.531541, 0.971567] |
| B0B39709 sample | Legacy inputs / original five folds | 0.885037 [0.779969, 0.991284] | 0.766150 [0.630540, 0.999835] |
| B0B39709 sample | Legacy inputs / corrected shared folds | 0.878168 [0.790709, 0.989145] | 0.786392 [0.686775, 1.000000] |
| B0B39709 sample | HCF + printed dates / natural mix | 0.793746 [0.529980, 0.867245] | 0.756066 [0.667969, 0.954482] |
| B0B39709 sample | HCF + printed dates / stratified mix | 0.722566 [0.638847, 0.783285] | 0.696667 [0.587933, 0.922505] |

The legacy scorer omitted 7,683 row units / 209 account-month units on the old input and 7,471 / 209 on B0B39709. All corrected comparisons have zero unscored units. Legacy baseline changes and composition changes must not be interpreted as a descriptor-generation improvement.

### Within account type and maximum: AUC [95% CI]

| Input | Type | Row | Account-month |
| --- | --- | --- | --- |
| Old matched v3-full | credit_card | 0.794278 [0.703628, 0.862278] | 0.662936 [0.523322, 0.939777] |
| Old matched v3-full | chequing | 0.689389 [0.537961, 0.989668] | 0.961798 [0.892891, 0.996066] |
| Old matched v3-full | Maximum (simultaneous interval) | 0.794278 [0.696129, 0.991076] | 0.961798 [0.879096, 0.996743] |
| B0B39709 sample | credit_card | 0.793909 [0.680484, 0.865446] | 0.708721 [0.564507, 0.937384] |
| B0B39709 sample | chequing | 0.723928 [0.596833, 0.979700] | 0.948927 [0.853897, 0.996423] |
| B0B39709 sample | Maximum (simultaneous interval) | 0.793909 [0.668149, 0.983616] | 0.948927 [0.844965, 0.997128] |

### Sign audit: corrected card purchases

Purchase kinds on real data are extractor classifications, not human-reviewed charge/refund gold. Category-defined merchant spending is a separate proxy and includes refunds. Original loaders already had matching debt-positive card conventions; the table verifies the common holder-cashflow result, rather than asserting that the original aggregate rate proved a sign bug.

| Source | Card rows | Extractor/fictional purchase rows | Purchase negative share | Category-defined merchant rows | Merchant negative share |
| --- | ---: | ---: | ---: | ---: | ---: |
| Real WORK | 1688 | 1614 | 0.996902 | 1493 | 0.995311 |
| Old matched v3-full | 16141 | 14382 | 1.000000 | 13904 | 0.982307 |
| B0B39709 sample | 14346 | 12642 | 1.000000 | 12235 | 0.983980 |

Real purchase-kind rows are 1,609/1,614 negative after conversion; five
nonnegative purchase-kind rows remain as a label/convention diagnostic. They
were not forced negative or reviewed row by row. Thus the dominant purchase
sign agrees on both sides, while exact purchase-kind agreement is not claimed.

### Remaining genuine gaps and composition checks

Values are mean / median. Natural synthetic distributions are retained alongside the stratified evaluation sample. In particular log_abs_amount is neither removed nor calibrated to real values; matching account mix exposes a larger card-dominated amount gap.

| Input | Feature | Real WORK | Synthetic natural mix | Synthetic stratified mix |
| --- | --- | --- | --- | --- |
| Old matched v3-full | log_abs_amount | 3.311185 / 3.214868 | 2.422213 / 2.495682 | 1.610560 / 1.469025 |
| Old matched v3-full | posted_date_present | 0.906552 / 1.000000 | 0.466808 / 0.000000 | 0.789542 / 1.000000 |
| Old matched v3-full | account_type_credit_card | 0.906552 / 1.000000 | 0.536014 / 1.000000 | 0.906594 / 1.000000 |
| Old matched v3-full | amount_is_positive | 0.061762 / 0.000000 | 0.107495 / 0.000000 | 0.060043 / 0.000000 |
| B0B39709 sample | log_abs_amount | 3.311185 / 3.214868 | 2.418142 / 2.484907 | 1.628610 / 1.488400 |
| B0B39709 sample | posted_date_present | 0.906552 / 1.000000 | 0.446742 / 0.000000 | 0.843655 / 1.000000 |
| B0B39709 sample | account_type_credit_card | 0.906552 / 1.000000 | 0.480072 / 0.000000 | 0.906598 / 1.000000 |
| B0B39709 sample | amount_is_positive | 0.061762 / 0.000000 | 0.106214 / 0.000000 | 0.061805 / 0.000000 |

### Corrected pooled row top-10 permutation importance: Old matched v3-full

| Feature | Mean AUC drop | SD | Real mean / median | Synthetic matched mean / median |
| --- | ---: | ---: | --- | --- |
| log_abs_amount | 0.206800 | 0.154600 | 3.311185 / 3.214868 | 1.610560 / 1.469025 |
| account_type_chequing | 0.070203 | 0.095233 | 0.093448 / 0.000000 | 0.093406 / 0.000000 |
| account_type_credit_card | 0.067642 | 0.096110 | 0.906552 / 1.000000 | 0.906594 / 1.000000 |
| descriptor_shape_words | 0.066905 | 0.039736 | 4.698174 / 4.000000 | 3.848742 / 4.000000 |
| descriptor_shape_spaces | 0.056718 | 0.055056 | 0.119031 / 0.111111 | 0.166534 / 0.125000 |
| posting_lag_days | 0.028616 | 0.041634 | 0.905478 / 1.000000 | 1.202932 / 1.000000 |
| descriptor_shape_letters | 0.028089 | 0.011500 | 0.755174 / 0.760000 | 0.725828 / 0.750000 |
| amount_endswith_99 | 0.008678 | 0.004400 | 0.009667 / 0.000000 | 0.035385 / 0.000000 |
| amount_endswith_00 | 0.004917 | 0.008634 | 0.103652 / 0.000000 | 0.089587 / 0.000000 |
| amount_is_zero | 0.002663 | 0.005184 | 0.000000 / 0.000000 | 0.015446 / 0.000000 |

### Corrected pooled account-month top-10 permutation importance: Old matched v3-full

| Feature | Mean AUC drop | SD |
| --- | ---: | ---: |
| share_category_income | 0.231540 | 0.346982 |
| median_log_abs_amount | 0.084543 | 0.092513 |
| share_amount_endswith_99 | 0.050425 | 0.060576 |
| share_weekend | 0.042619 | 0.047653 |
| share_dow_5 | 0.033792 | 0.034952 |
| share_category_fees_interest | 0.020391 | 0.030700 |
| sd_log_abs_amount | 0.018750 | 0.071503 |
| share_posted_date_present | 0.014485 | 0.063465 |
| share_category_groceries | 0.010824 | 0.056236 |
| share_category_government_taxes | 0.007570 | 0.013303 |

### Corrected pooled row top-10 permutation importance: B0B39709 sample

| Feature | Mean AUC drop | SD | Real mean / median | Synthetic matched mean / median |
| --- | ---: | ---: | --- | --- |
| log_abs_amount | 0.214476 | 0.161930 | 3.311185 / 3.214868 | 1.628610 / 1.488400 |
| account_type_chequing | 0.052141 | 0.066849 | 0.093448 / 0.000000 | 0.093402 / 0.000000 |
| account_type_credit_card | 0.050591 | 0.067924 | 0.906552 / 1.000000 | 0.906598 / 1.000000 |
| descriptor_shape_runs | 0.047734 | 0.057022 | 10.411923 / 9.000000 | 6.939396 / 7.000000 |
| descriptor_shape_words | 0.039707 | 0.035445 | 4.698174 / 4.000000 | 3.700834 / 4.000000 |
| descriptor_shape_punctuation | 0.026782 | 0.044206 | 0.050848 / 0.033333 | 0.014331 / 0.000000 |
| posting_lag_days | 0.020966 | 0.029065 | 0.905478 / 1.000000 | 1.288739 / 1.000000 |
| amount_endswith_99 | 0.006138 | 0.005173 | 0.009667 / 0.000000 | 0.038423 / 0.000000 |
| amount_endswith_00 | 0.004464 | 0.006512 | 0.103652 / 0.000000 | 0.090748 / 0.000000 |
| amount_is_zero | 0.002389 | 0.003017 | 0.000000 / 0.000000 | 0.016936 / 0.000000 |

### Corrected pooled account-month top-10 permutation importance: B0B39709 sample

| Feature | Mean AUC drop | SD |
| --- | ---: | ---: |
| share_category_income | 0.239534 | 0.353010 |
| median_log_abs_amount | 0.072842 | 0.075524 |
| share_amount_endswith_99 | 0.039050 | 0.051344 |
| share_weekend | 0.036191 | 0.048134 |
| share_dow_5 | 0.033556 | 0.028857 |
| share_category_groceries | 0.017175 | 0.048332 |
| share_category_government_taxes | 0.014612 | 0.025585 |
| share_category_other | 0.011884 | 0.018129 |
| share_category_professional_services | 0.010420 | 0.020938 |
| share_dow_4 | 0.009251 | 0.013983 |

### Execution evidence and limits

Final source syntax compilation completed. Both input comparisons completed with exit 0; measured source SHA256 matches the current gate4_realism.py. The old/new legacy row AUCs exactly reproduce 0.870442 and 0.885037. Every corrected pooled/within-type result reports zero unscored units. No new test files or broad validation suite were authored/run. No full-scale performance or dataset release pass is claimed. Gate4b was not run and its results are not disclosed here.

## real rows per account-month

Pilot volume reference: real WORK, replacing v3-full as the reference. Same gate4 v2 manifest/source-ref filters and date basis (posted_date else txn_date); 1,688 card + 174 chequing rows. Each account is counted separately. Zero-row calendar months between that account's first and last observed WORK month are included; no extension into holdout months or across accounts. This is the observed WORK-span denominator, not a claim of verified financial inactivity in an unobserved month. Quantiles use linear interpolation at (n-1)*p. No row content or account identities were printed.

| Type | Median | p10 | p90 | Account-months | Zero months included |
| --- | ---: | ---: | ---: | ---: | ---: |
| card | 49.5 | 14.1 | 88.8 | 32 | 0 |
| chequing | 10.5 | 2.2 | 32.6 | 12 | 1 |

## Shakedown baseline ? world 627520E9, 24 train households

Baseline on the old generator before DESC budget-fill; **not a release decision**. Exactly 24 plan households match the on-disk household directories and all are train. Their recorded world producer hash is `627520e9a0e48db146b3f7458aea4baf24ed24e589b7ac74a919fe4dca0ffc3d`. Gate4 v2 code/settings are unchanged and its source SHA matches the previous v2 artifact. Same real WORK basis: 1,688 card + 174 chequing rows. One heavy process at a time, gate4 then gate4b, with four native threads. No generator/data edits, uploads, commits, LLM training or holdout scoring.

Current calibrated cohort: 6 households and 11209 synthetic CAD card/chequing rows. Prior B0B39709 reference was 30 train households / 8 calibrated households / 29,883 calibrated rows. These cohorts differ, so metric deltas are descriptive; they do not establish a controlled improvement from any one generator change. Account-month classifier bucketing is unchanged (nonempty row-based units); the separate pilot volume reference above includes zero months.

Preserved aggregate artifact: `F:/projects/finance-models-data/synthetic/v31-desc-train-20261026/reports/gate4-calibrated-shakedown-627520e9.json`. The standard CLI report is also at `reports/gate4-calibrated.json`. Previous v2 artifact is preserved at `synthetic/v31-desc-train-20261026.dry-run-20261026/reports/gate4-measurement-correction-v2.json` (B0B39709 after-correction branch).

### Comparison: AUC [95% CI]

| Metric | Previous v2 reference | Shakedown | Point delta |
| --- | --- | --- | ---: |
| Calibrated stratified row | 0.722566 [0.638847, 0.783285] | 0.659689 [0.482569, 0.744658] | -0.062877 |
| Within-type row maximum | 0.793909 [0.668149, 0.983616] | 0.705143 [0.567924, 0.986326] | -0.088766 |
| Calibrated stratified account-month | 0.696667 [0.587933, 0.922505] | 0.565982 [0.378345, 0.785871] | -0.130685 |
| Within-type account-month maximum | 0.948927 [0.844965, 0.997128] | 0.801624 [0.578199, 0.966144] | -0.147303 |

### Current within-type AUC [95% CI]

| Type | Row | Account-month |
| --- | --- | --- |
| credit_card | 0.672627 [0.556268, 0.714078] | 0.588379 [0.473466, 0.796278] |
| chequing | 0.705143 [0.584559, 0.975224] | 0.801624 [0.595507, 0.954130] |

Pooled/within-type row point estimates are below 0.75, while the account-month maximum remains above 0.75. The CLI returned exit 1 (FAIL), as expected for remaining failing criteria; the run completed. CIs remain wide with the small real account count and six synthetic calibrated household clusters. Maximum CIs retain the v2 nominal simultaneous Bonferroni construction.

### Top five calibrated row drivers

Fold-wise permutation mean AUC drop, unchanged v2 settings. Account-type flags remain correlated conditional predictors even though pooled sampling matches type shares; drops are not independent causal effects.

| Driver | Mean AUC drop | Real mean / median | Synthetic matched mean / median |
| --- | ---: | --- | --- |
| descriptor_shape_words | 0.069015 | 4.698174 / 4.000000 | 3.569156 / 4.000000 |
| account_type_credit_card | 0.065793 | 0.906552 / 1.000000 | 0.906665 / 1.000000 |
| descriptor_shape_runs | 0.063500 | 10.411923 / 9.000000 | 6.645327 / 7.000000 |
| account_type_chequing | 0.060240 | 0.093448 / 0.000000 | 0.093335 / 0.000000 |
| descriptor_shape_punctuation | 0.026692 | 0.050848 / 0.033333 | 0.014201 / 0.000000 |

### Commands and gate4b privacy/status

The amount feature is retained: `log_abs_amount` mean/median is
3.311185/3.214868 for real WORK, 3.621011/3.532226 for the natural synthetic
mix, and 3.394997/3.392997 for the stratified synthetic mix. It was not removed
or tuned away because it ranked below the top five in this run.

```powershell
wsl -e env OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/humza/tickmark-train/.venv/bin/python experiments/statement-trial/gate4_realism.py --data-root /mnt/f/projects/finance-models-data --synthetic-root /mnt/f/projects/finance-models-data/synthetic/v31-desc-train-20261026 --profile-calibrated-only
wsl -e env OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/humza/tickmark-train/.venv/bin/python experiments/statement-trial/gate4b_ngram.py --synthetic-root /mnt/f/projects/finance-models-data/synthetic/v31-desc-train-20261026 --run-id shakedown-24-world-627520e9
```

Gate4b classifier recipe is unchanged. Its root guard was narrowly extended to the explicitly authorized `v31-desc-train-20261026` sample name; approved release names and all output/privacy guards remain. Gate4b completed with exit 0; both comparison structures are evaluated, the lock is released and the input plan hash is unchanged. Its aggregate result is written only to `F:/projects/finance-models-data/synthetic/_orchestrator_only/gate4b/shakedown-24-world-627520e9.json`. No gate4b scores are included here.

Shakedown execution complete: gate4 returned 1 (completed FAIL diagnostic); gate4b returned 0 (restricted publication, not a public realism verdict). No EVAL process remains running and the one heavy slot is released.

## Full build gate4 v2 HARD ? world 47593B8C

Frozen gate4 v2 configuration on `synthetic/v3.1-full`; 999 plan households exactly match the data directories. All recorded world producers match `47593b8c16ead5620416ce4f430b99b57dc6fe542ccd0c5856e04ac08277020b` and descriptor producers match `06bf976a579428d62a9485eeff76e53cb3ce9980b93c2cfc5f3abdfe873949c5`. Plan SHA256 remained `29cba75d967a99423457fe7628d5a17ca76a5522a83c00638ef907be52e03c42`. One authorized EVAL heavy process at a time during OCR; gate4 then gate4b, four native threads. No config/source changes, LLM training, uploads, commits or holdout evaluation.

**Requested calibrated row hard criterion: PASS** at AUC 0.699013; 95% CI [0.581580, 0.742434]; threshold <=0.75. Zero unscored row units. Same 1,862 WORK rows (1,688 card + 174 chequing); 266 calibrated households / 413768 synthetic rows before composition sampling.

**Overall gate4 report verdict remains FAIL**, distinct from the specifically requested pooled-row hard criterion. CLI returned exit 1 because its other frozen criteria remain active. Failing aggregate criteria: log_abs_amount_purchases (credit_card); log_abs_amount_credits (credit_card); log_abs_amount_payments (credit_card); rows_per_account_month (credit_card); posting_lag_days (credit_card); descriptor_length (credit_card); descriptor_shape_js (credit_card); log_abs_amount_purchases (chequing); log_abs_amount_credits (chequing); log_abs_amount_payments (chequing); posting_lag_days (chequing); dom_distribution_js (chequing); category_mix_js (chequing); share_amount_endswith_00_absolute_difference (chequing); descriptor_length (chequing); descriptor_shape_js (chequing); account_month_classifier_auc (all); account_month_within_type_maximum_auc (all). No overall gate4/dataset-release pass is claimed.

### Top three calibrated row discriminating features

Unchanged held-out fold permutation mean AUC drop; correlated account-type indicators are not independent causal effects.

| Feature | Mean AUC drop | Real mean | Synthetic matched mean |
| --- | ---: | ---: | ---: |
| account_type_credit_card | 0.106171 | 0.906552 | 0.906553 |
| account_type_chequing | 0.102415 | 0.093448 | 0.093447 |
| descriptor_shape_runs | 0.067254 | 10.411923 | 6.842546 |

Gate4 aggregate report: `synthetic/v3.1-full/reports/gate4-calibrated.json`; preserved identical snapshot: `reports/gate4-calibrated-full-47593b8c.json`. No gate4b results are included in either file.

```powershell
wsl -e env OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/humza/tickmark-train/.venv/bin/python experiments/statement-trial/gate4_realism.py --data-root /mnt/f/projects/finance-models-data --synthetic-root /mnt/f/projects/finance-models-data/synthetic/v3.1-full --profile-calibrated-only
wsl -e env OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/humza/tickmark-train/.venv/bin/python experiments/statement-trial/gate4b_ngram.py --synthetic-root /mnt/f/projects/finance-models-data/synthetic/v3.1-full --run-id full-47593b8c
```

Gate4b completed with exit 0; aggregate structures are evaluated, its input plan hash is unchanged and the lock is released. Its output is restricted to `F:/projects/finance-models-data/synthetic/_orchestrator_only/gate4b/full-47593b8c.json`. No gate4b numbers or score-derived verdict are shared here.

Full-build EVAL run complete. No EVAL process remains running; the one heavy slot is released. Gate4b completion is publication status only and discloses no score-derived verdict.
