# V3 lite: oracle-free e5-small round

**Target missed:** cat-1k L3 .7690, clustered 95% CI [.7177, .8172]. V1/v2 figures below are inherited, not remeasured. Point gains do not establish a significant improvement.

| Slice | V1 | V2 | V3 lite | V3 clustered 95% CI |
|---|---:|---:|---:|---|
| all | 0.7450 | 0.7530 | 0.7690 | [0.7177, 0.8172] |
| not_in_db_control | 0.9000 | 0.8960 | 0.9120 | [0.8528, 0.9598] |
| test_fr_qc | 0.8040 | 0.8280 | 0.8080 | [0.7133, 0.9102] |
| test_unseen_chain | 0.5360 | 0.5440 | 0.5560 | [0.4065, 0.7159] |
| test_unseen_city | 0.7400 | 0.7440 | 0.8000 | [0.7419, 0.8492] |

CPU rows/s: v1 58.79, v2 18.70, v3 **62.39**. One process/two CPU threads; warmup 64 rows, timed 1000 rows including normalization, tokenization, encoder and raw TF-IDF, excluding load. Selected encoder weight is 1; timing still includes TF-IDF for method comparability. Batched throughput is not interactive latency. GPU predictions were scored once; CPU encoder argmax agreement .999. CPU accuracy was not separately scored. Wall 1879.33 seconds.

## Validation ablation

| Configuration | Selected blend VAL L3 | Encoder weight | Fit seconds |
|---|---:|---:|---:|
| full | 0.883000 | 1 | 390.52 |
| no-normalization | 0.879833 | 0.75 | 392.61 |
| no-augmentation | 0.850333 | 1 | 530.81 |
| no-hierarchy-smoothing | 0.882333 | 0.5 | 507.62 |

Full wins: epoch 1, .8830, encoder-only. No-normalization selects epoch 1; no-augmentation and no-hierarchy-smoothing select epoch 3. Single-seed leave-one-component-out comparisons; hierarchy and smoothing are ablated together. Their selected-blend difference is only .000667. No statistical component attribution is established. No ensembling/SWA.

## Frozen confidence cascade

Same scalar temperature search and ranked-coverage method as categorizer_cascade.py. Temperature **.8511792973176712**; threshold **.6006933979864602**, selected for exactly 90% VAL coverage, ties retained. Applied unchanged: **85.1% coverage, 84.7239% covered accuracy, 14.9% deferred**. No LLM evaluated.

| Ranked coverage | Covered accuracy | Deferred | Descriptive cutoff |
|---:|---:|---:|---:|
| 100% | 76.9000% | 0% | 0.094324249 |
| 95% | 79.7895% | 5% | 0.368938826 |
| 90% | 82.5556% | 10% | 0.495002989 |
| 85% | 84.7059% | 15% | 0.602405115 |
| 80% | 86.5000% | 20% | 0.662714688 |
| 70% | 91.8571% | 30% | 0.818093420 |

Ranked cutoffs describe holdout confidence only; they are not selected operational thresholds. Exact ranked coverage uses stable cohort order for ties. Predictions/confidences and deferred IDs are retained externally.

## Inputs, artifacts and gaps

Same 120000 TRAIN and 6000 VAL rows/exclusions as v1, with ID hashes checked at runtime. Initial pretrained model/revision reused from v1, not its fine-tuned weights. No NSI, Wikidata, gazetteer or brand catalog is loaded as an input/feature. Taxonomy labels and L2 parent mapping remain the inherited training targets. TRAIN augmentation is applied after cleaning so injected noise survives; validation/inference use cleanup without augmentation. Raw TF-IDF is unchanged.

Descriptor cleanup is syntax-only: payment prefixes, marked store/card numbers and separator-marked location suffixes. Unmarked city words are retained to avoid silently deleting merchant tokens. Augmentation uses case, suffix truncation, store digits, EN/FR prefixes and a small paired transaction-term vocabulary; it adds no rows or brands.

External directory: `F:/projects/finance-models-data/models/categorizer-v3-lite-20261029`. Contains four checkpoints, per-run validation probabilities/history, selected config/tokenizer/L2/labels/TF-IDF, frozen selection, executed source snapshots, result, predictions, deferred IDs, and per-file hashes. No weights/data committed.

Bundle SHA256 (sorted JSON file/hash map): `7ea376e2685fe55c06c2d5aa6930f90e8d9558d91c059a440a375e328f948d6a`.
Selected weights SHA256: `bd83a75462f0dda9947906f2a2b378403d0c586a5fe22fd00077beca7ed407ce`.
Frozen selection SHA256: `087aa5d25850f3e11dfbe80d01bfc500ddfb7cbf06002f20b9956483f30fd4e4`.
TRAIN IDs SHA256: `c7b7d8ca81444d37c6c607ded8c9115635f6498cd5cabae333fdbb403bb9c6d1`.
VAL IDs SHA256: `17eda045842a9954ad3e1c095536efa388f3f6a073ffedfb6ff1fb4fcedd61d5`.

Gaps: below target; unseen-chain .556 remains weak; broad clustered uncertainty. Benchmark labels are fictional/model-audited, not independent human gold. Existing semantic alias overlap remains; no holdout-informed alias/label repair was made. Selection and calibration reuse VAL. No real-statement accuracy established. Offline packaged reload was not exercised; dependency versions are inherited from the existing encoder environment, not newly captured. No tests authored or full suites run. Local GPU/evaluation explicitly authorized on Humza-Desktop; no private paths accessed. Source/whitespace review is distinct from the measured experiment. No independent Claude review was delegated from this implementation child; requested co-author trailer is attribution, not review evidence.

## Preregistered protocol (authored before training)

# Oracle-free e5-small round

- Status: completed; target failed
- Executor: implementation child, Humza-Desktop; local GPU authorized

## Problem and first principles
V1 .745 and v2 .753 miss .79. No catalog, NSI, Wikidata or retrieval features.

## Decisions, scope and constraints
Same v1 train and validation IDs, exclusions, pretrained revision, optimizer,
four epochs maximum and blend grid. Four sequential fits: full, no normalization,
no augmentation, no hierarchical/smoothing loss. Same seed per fit. Normalizer
uses descriptor syntax only, no city/name catalog. Augmentation uses TRAIN only.
L3 loss smoothing .05 plus .3 L2 loss smoothing .05. No optional ensembles.
Select configuration and blend by validation accuracy; ties retain earlier run.
Temperature and 90% coverage threshold use categorizer_cascade method on val.
Score selected model on cat-1k once; CPU timing repeats inference without scoring.
One heavy process, two CPU threads; artifacts under external models root.
No new tests or full suites. Never access private inputs.

## Expected outcomes (frozen)
Target >=.79 L3, plausible .73-.81. Preserve small encoder CPU architecture.
Normalization or augmentation may hurt; report all validation ablations honestly.

## Procedure and acceptance
Hash-check rows and v1 artifacts; freeze selection before holdout inference.
Report clustered CI, four slices, cascade and throughput, external file hashes.
Commit explicit code/report/plan paths and push feature branch, no main merge.

## Results
See measured results below.

## Expected vs actual
Target >=.79: actual .769, FAIL. Plausible .73-.81: within range. CPU architecture retained; measured 62.39 rows/s.

## Deviations and follow-ups
No child delegation; requested co-author trailer does not assert Claude review.
