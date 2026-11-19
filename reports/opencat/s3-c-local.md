# S3 recipe C: local hardware reproducibility

Prepared for detached local execution; results pending. Exactly 135,000 frozen mix-pilot-v1 pairs, same stored order as recipe C and scale C3x. Six-hour deadline, 9 GiB allocator cap, approximately 85% duty pacing, 30-minute checkpoints; final adapter retained in local runs/s3-c-local/checkpoint.

Frozen E-dev-select v1 only (5,120 episodes), descriptions off. Report local minus Beam C delta and CI90 for top-1 all, top-1 k0, R@3 k0 and rename drop with 2,000 paired ledger-clustered bootstrap draws, seed 20261116. Reproducibility check only, no accuracy gate. No new tests, extra validation, cloud calls or spend.

Launcher: experiments/opencat/c_local_execute.py, adapted from scale_execute.py (ddf8105). Local state: F:/projects/finance-models-data/opencat/runs/s3-c-local-job.json. Machine-readable results: runs/s3-c-local/metrics.json. Automatic explicit-path commit and push at completion.
