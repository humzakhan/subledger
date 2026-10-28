# v4 pilot results — independent review pending

The 300-statement pilot is complete. The universal gate reports **0 violations** across **1,800 examples**, including a fresh pass over saved evidence and complete training-chat token lengths. No examples were filtered. No full-build statements have been generated.

- Formats: 120 native PDFs, 75 capture/OCR, 105 CSVs (40% / 25% / 35%).
- Layouts: 12 presets, 25 statements each. Languages: EN 200, FR 100.
- Account currencies: CAD 180, USD 180. Products: chequing, savings, credit card and LOC, 90 accounts each.
- Tasks: full extraction 300, summary 300, QA 600, reconciliation 300, continuation 300.
- Captures: scan 19, photo 19, fax 19, rotated 18. Actual local RapidOCR CUDA sessions are recorded in OCR artifacts.
- Code: 1,614 Python source lines, including the permitted OCR/degradation reuse and full-build preparation.
- Generation: 216.98 seconds, mean 0.722 seconds per statement, maximum 5.267 seconds. CSV regeneration added 4.22 seconds; including it gives approximately 0.737 seconds per statement. The final gate pass is separate from generation timing.
- Complete chat tokens, cl100k_base: minimum 437, median 958.5, maximum 3,789; limit 8,192.
- Null field instances across task targets: not_printed 18,782; illegible 196. These counts include fields repeated across tasks and are not a human accuracy score.

Local artifacts: `F:/projects/finance-models-data/synthetic/llm-v4-pilot`. `reports/pilot.json` contains distributions, versions, source hashes and frozen-split hash. `reports/review_sample.md` contains 30 seeded full input/target examples, ten per format and six per task category; 20/30 are non-CSV. No implementation self-grade is provided.

Targets use the new `llm-v4-field-map-1` contract documented in README: account/transaction field paths with value, printed raw literal and null reason. This is a new v4 extraction contract; no legacy v3 label inference or schema adapter is imported.

The renderer was fixed so native transaction descriptions remain contiguous in extracted PDF text. Fee/interest summaries derive from the corresponding truth transactions. CSVs use bank-style metadata and transaction rows, with three delimiter dialects and uniform ISO dates plus separate signs. The final gate rejects missing native/CSV literals rather than hiding them as illegible. OCR permits bounded whitespace/Unicode/punctuation normalization, with no numeric or lexical substitution.

Preparation only: `llm-v4-full/splits.json` freezes 6,000 seeds with 4,000 train, 500 val, 500 test, and 1,000 unseen-layout statements. Whole layouts 0 (FR) and 1 (EN) are held out of train/val/test; pilot seeds are excluded. The batch runner and chat exporter are authored and syntax-checked, but the full pipeline has not been executed. They require the user's go after pilot review. A batch remains in staging unless its independent gate is zero; failed batches can be regenerated individually. No training release, human-reviewed gold, authentic-bank coverage or final readiness is claimed.

Implementation remains uncommitted on `experiment/statement-trial`. Only the plan/results documents are published through the temporary main worktree. Stop for independent review; do not scale before the user's go.
