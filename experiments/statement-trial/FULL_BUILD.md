# Local v3 full build

Run from `~/statement-trial` with the trial venv and Python `-I`.
Entry point: `experiments/statement-trial/full_build.py`.
Output: `synthetic/v3-full`; the approved pilot is preserved.
The prebuild check uses `synthetic/v3-prebuild-check`.
WORK-only profiles and ledgers are read only by local scripts.
No private contents are printed; holdout rows are excluded in code.
The full recipe has 1,000 fictional households and 6–60-month histories.
History-bucket weights 45/35/15/5% produced 93,191 statement truths.
Households checkpoint individually inside groups of 25.
Checkpoints omit calibration profiles, shapes, bounds and targets.
Receipt hashes and recipe/source identities protect resume.
At most three render/verification workers run beside the coordinator.
Up to 10,000 clean PDFs are selected by split/layout; all truths get CSVs.
About 30% of selected PDFs receive captures; packages retain frozen directives.
Task groups resume independently; LLM chats use the local real tokenizer.
Chats split into bounded excerpts instead of dropping overlength examples.
The local export contains chats, schema, README and a SHA256 manifest.
`export_guard.py` rejects prohibited lineage, symlinks and hash mismatches.
Progress and timings are recorded in `reports/full_build_progress.json`.
No upload, platform scripts, fine-tuning, commits or pushes are part of this run.
