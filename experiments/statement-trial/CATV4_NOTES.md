# Categorizer dataset v4 handoff

Registration: 3313cbe. Overall PASS: Q1 PASS; Q2 PASS; Q3 PASS; Q4 PASS; Q5 PASS; Q6 PASS; Q7 PASS; Q8 PASS.
Output: F:/projects/finance-models-data/synthetic/categorizer-v4/
Rows: {"not_in_db_control": 83970, "test_fr_qc": 18680, "test_unseen_chain": 5250, "test_unseen_city": 228860, "train": 1166338, "val": 174338}
Shares: {"CA_merchant": 0.4995957514041945, "FR_of_CA": 0.351364018405345, "FR_of_QC": 0.7195401168670638, "QC_merchant": 0.20267088755341348}
Root bytes: 2546345787
reports/quality.json SHA-256: 979730fcba8ffbaab2ff2aae11216568486912b3dec9f556926d9c5d59330182
frozen_splits.json SHA-256: fb572fef7fd770514f5b503d28227381f0865dc09b20ccfac4c3b143e4f751db
reports/shard_sha256.json SHA-256: 2259041ebe0e3cb437cd080c8fc0e1f8f356cbc297de765437c9bbb7fb1af4fe
reports/artifacts.json SHA-256: a9371399febec1b5c201b86e83230a4da8b5d621acde2d9a8faff7f135874f30
See quality.md, datasheet.md, readback_audit.json and baselines.json for all measured values/limitations.
At most two heavy local WSL processes; no private roots, tests, full project checks, PDF/OCR, production training or final-error tuning.
Code/notes stay uncommitted. Only results plan/index and notebook appendices published.
Deviations: source-limited chain/FR quotas; no source government_taxes rows; generated amount/date/CAD context; bounded sanity samples; broad fictional amount priors and unresolved aliases.
Stopped after dataset and requested sanity baselines.

Publication: results commit 1481f637a56c89e27af6089a9e2135660c99a68b pushed to main; ls-remote confirmed the same origin/main SHA. Registration commit 3313cbe was pushed before generation. Only six plan/index/notebook documents were included in the results commit. Section 5 raw UTF-8 SHA-256 remained 0fc57c18d64dcdba8bbc60cd5a69130b0babea7d81d6a82e2d2dc678e3888f8d.
The clean publication worktree F:/projects/fml-catv4-wt is retained because the current uncommitted helper's TAX path reads its main taxonomy. The immutable taxonomy value snapshot is also stored under the dataset's contracts/taxonomy_v2.json. The new registration-check helper only checks document bytes and was authored after the dataset/report freeze; it did not generate or score data.
Final integrity round: 1,804 train descriptor-collision variants excluded; 1,154 LOC aliases normalized; 10 variants from one damaged-locality place excluded. Final readback zero violations; all shard hashes verified. No further work after publication.
