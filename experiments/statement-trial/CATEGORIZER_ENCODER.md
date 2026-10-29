# Encoder experiment (Humza-Desktop only)

`categorizer_encoder.py` reuses `local_categorizer.training_pool()`; it asserts the
120,000 sampled IDs match the committed v0 manifest. Only descriptor text enters
the encoder, with the fixed `query: ` prefix and length 64. Classification uses
masked mean pooling and a linear L3 head. The public base is MIT licensed:
https://huggingface.co/intfloat/multilingual-e5-small . Its resolved immutable
revision and dependency versions are recorded in the artifact manifest.

Run with the isolated CUDA environment outside git:

```powershell
F:/projects/finance-models-data/models/encoder-env/Scripts/python.exe -u experiments/statement-trial/categorizer_encoder.py
```

Environment: Python 3.12.14; torch 2.10.0 from the official cu128 index;
transformers 4.57.3; scikit-learn 1.9.1; joblib; PyYAML. This standalone experiment
does not change the application dependency lock. CUDA is required to train.
One training process, two CPU threads, no DataLoader workers. At most four epochs,
90-minute fit bound, early stopping after two nonimproving epochs. Validation is
a seeded 6,000-row reservoir from hash-verified v4.5 val, excluding retained TRAIN
identity keys and exact descriptors (cities may recur by split design). The best
epoch and probability mixing weight are selected using val alone. First weight
wins ties, preferring encoder. Final cohort inference occurs after manifest freeze.

Artifact creation refuses an existing directory. A failed run leaves partial
artifacts; preserve them and choose a new explicit directory before a fresh run.
`weights.pt` contains encoder and head state dictionaries; load with
`torch.load(..., weights_only=True)` after verifying hashes. Offline reload uses
`AutoModel.from_config` with saved encoder-config, the saved tokenizer, and the
head dimensions/labels in the report. Inference averages masked token features
and applies the head; chosen blends additionally require the hash-bound v0 bundle.
The final bundle manifest includes the v0 bundle and L2 map, packaged after scoring. The recorded artifact hash is SHA256 of canonical `json.dumps(hashes,
sort_keys=True)` bytes for the relative-path/file-hash map, not a single file hash.

The exact v0 scorer supplies clustered CIs and four slices. CPU and GPU timings
include tokenization, model forward, softmax, and v0 prediction after loading;
CPU gets one warmup batch. GPU timing includes the first measured inference on
the final cohort after validation inference. Energy is a disclosed estimate,
not a sensor reading. Public weight download/setup and host idle are excluded.
No production latency, private-data accuracy, or real-bank support is established.
