# Evaluation harness implementation record

- Date: 2026-10-30
- Size estimate supplied by user: L, about 2 hours.
- Base: origin/main b36f995.
- Scope: guarded work-only component adapters, shared grouped bootstrap extension,
  confidence curves, paired baselines, slices, anonymized error shapes and CLI.
- Pre-registration: this record was written after implementation; it is not a
  pre-registered experiment or evidence of real-model improvement.

Verification: syntax parsing and temporary fictional_step4 fixture exercise.
The callable stub and module CLI both produced categorizer reports with no_ml:
18 work rows, 6 groups, 2,000 fixed-seed statement resamples. Holdout split and
review_holdout.csv path checks raised HoldoutRefused without opening the file.
No real/private root was opened. No tests were authored; no Ruff/mypy/pytest,
model inference, OCR or real-data evaluation ran. Other components and present-DB
Places are source-reviewed, not runtime-validated. No independent delegate review
was requested or performed; this implementation sub-agent did not delegate.

The original branch name existed at old parent 143ea2c with clean status; it was
preserved as t3/lab-eval-harness-old-parent. The task branch was recreated from
origin/main. Shared paths.py is unchanged. The 338-leaf public taxonomy crosswalk
contains 130 explicit unmapped leaves; reports enumerate them and count unmapped
predictions as errors. Full split-manifest enforcement, release-gate receipts,
independent parser truth and actual reviewer-time history remain operator/future
contracts, documented in the harness README.

Actual implementation/verification time: approximately 5 minutes (local branch
creation 16:46:11 EDT through final review around 16:51 EDT), versus supplied
L / 2-hour estimate. This is bounded fictional verification, not broad component
validation. The saved fictional aggregate report records the pre-commit source
HEAD plus exact authored module hashes; it is not a post-commit runtime claim.
