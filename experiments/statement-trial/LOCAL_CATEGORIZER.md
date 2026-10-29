# Local fictional categorizer

From the repository root on Humza-Desktop:

```powershell
uv run --no-project --python 3.12.14 --with scikit-learn==1.9.1 --with joblib --with pyyaml python experiments/statement-trial/local_categorizer.py train --artifact-dir F:/projects/finance-models-data/models/local-categorizer-v45-20261029
uv run --no-project --python 3.12.14 --with scikit-learn==1.9.1 --with joblib --with pyyaml python experiments/statement-trial/local_categorizer.py evaluate --artifact-dir F:/projects/finance-models-data/models/local-categorizer-v45-20261029
```

Training refuses an existing artifact directory. Evaluation checks artifact,
dependency, contract, scorer and subset identity before loading the local joblib.
Never use it to load third-party pickle files. Exact dependency versions are in
the artifact manifest and report; the isolated uv environment leaves uv.lock alone.

The model uses raw descriptor only, consistently in training and inference.
The old v4.5 baseline used descriptor_norm, which is unavailable to the benchmark
and can contain source-derived cleanup. No source identity, location metadata,
amounts or labels enter the feature matrix. Locations printed within the descriptor
remain legitimate text features. The fixed 120k reservoir follows the documented
small baseline; this is not a full-population fit or a neural categorizer.

Before sampling, filter every TRAIN row sharing a cat-1k ID, nonempty group_ids
entry (including city), repetition_group, source_id, place_id, chain_id, or exact
casefold descriptor. Recover those keys from hash-verified source holdout shards
bound to the benchmark rows. Metadata is used only for exclusion, never prediction.
The manifest records all TRAIN shard hashes, sample ID hash and overlap counts.
This checks declared groups and exact text; it cannot prove semantic independence.

The evaluator scores exactly the committed 1000 IDs using finlab.bench.score
summarize, including its validity gate, truth-class macro-F1 convention and clustered
bootstrap draws/seed. It reports the four slices separately. Argmax answers every
row (coverage 1, abstention 0); there is no fitted confidence/ask-user policy here.
It does not replace the product's lookup → confident LLM → user design.

Throughput includes vectorization and prediction after imports/loading. Wall time
includes source checks and scoring as recorded separately. CPU energy assumes
65W average package draw multiplied by elapsed time; no power sensor was used.
Package installation, host idle power and other processes are excluded. READY
review supersedes stale CATV45 notes but uses a relaxed minor-error acceptance
bar: 1.3% WRONG and 9.3% MINOR. Benchmark scores are fictional-data evidence only.
