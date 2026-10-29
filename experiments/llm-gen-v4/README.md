# Clean local statement generator v4

Run with the existing local WSL Python environment:

```sh
/home/humza/statement-trial/.venv/bin/python experiments/llm-gen-v4/build.py
```

The fixed pilot writes only under `F:/projects/finance-models-data/synthetic/llm-v4-pilot`.
No private paths, hosted inference, or uploads are used. Install `tiktoken==0.14.0` into that environment for the complete-example token gate; existing rendering/OCR dependencies and weights are reused.

`truth.py` creates each statement independently from a seed. Amounts are unsigned Decimal strings with a separate balance-effect sign. For deposit products positive means credit; for debt products positive increases debt. Closing balance is opening plus signed transactions. Annual and daily rates are percentage values; fees and interest are currency amounts. Rates, fees and interest are separate fields; fee and interest totals are computed from the corresponding truth transactions and explicitly printed. No financial-life simulation or matcher/categorizer labels exist.

`names.py` reads the public SQLite database in query-only mode. Its bounded lexical prefilter excludes long names, taglines, separators and administrative cities; it is not human merchant validation. The sampled public names retain source IDs and license metadata locally; redistribution permission is not asserted. A descriptor contains one business name, with bank-style prefix and location suffix. Non-merchant language is curated.

`layouts/` has twelve layout presets combining different metadata structures, column orders, typography and rules. These are fictional design families, not authenticated bank templates. Each emitter records field path, truth value and literal. CSV uses comma, semicolon and tab dialects, uniformly ISO dates and separate sign/magnitude within each document.

`labels.py` is the only labelling path. Targets use schema `llm-v4-field-map-1`: account-indexed field paths map to `{value, raw, reason}`. All supported values remain strings. Unprinted fields are null with `not_printed`; printed literals lost in extracted input are null with `illegible`. Capture labels require exact case and punctuation after NFC/whitespace normalization in the OCR line bearing that field’s printed row reference. One- or two-character literals must be exact whitespace-delimited tokens. No value, sign, date, punctuation or case is repaired; ambiguous or lost row references make the row illegible. Field labels may be garbled if the row reference and value survive. Native/CSV loss of a printed literal is a gate violation; it cannot be hidden as an illegible label. Native text is extracted from actual PDFs. OCR reads degraded image-only PDFs. It never receives truth or native text.

`capture.py` and `ocr_backend.py` are the explicitly permitted reuse: existing degradation and local OCR invocation/preprocessing, respectively. No v3 module is imported. One GPU lock, one sequential process, bounded pages/pixels and an OCR deadline constrain the run. No servers are started.

Every statement emits full extraction, summary, two grammatical questions, reconciliation and continuation. Reconciliation checks arithmetic when all operands survive, and reports a legible printed closing balance even when some operands are illegible; it never fills missing operands from that balance. Continuation includes explicit account/currency/product/date/start_index state and actual final-page text; its manifest is restricted to that page's rows. Every example is retained, including failures. The gate reports literal support, manifest completeness, exact balance rolls, string/Decimal validity and cl100k_base token length of the complete serialized example. This is a tokenizer-specific limit, not a guarantee for every possible downstream tokenizer.

Artifacts retain truth, manifest, HTML/PDF/CSV, input text, capture parameters/OCR observations and hashes separately. The pilot is not a held-out evaluation dataset or reviewed gold. No train/dev/test release is made. Seeds reproduce truth, not necessarily PDF/OCR bytes. The seeded review sample has 30 full input/target pairs, stratified by format/task, with no implementation self-grade. Stop for independent review before any scale-up.

The full-build preparation is in `release.py` and `batch.py`. Splits are frozen before generation, using seeds 51000–56999, with layout 0 (FR) and 1 (EN) excluded from train/val/test. No pilot examples enter export. `batch.py` uses one CPU renderer process alongside the parent GPU OCR process, preserves failed staging, and renames a batch into `batches/NNN` only after a zero gate. It checks the 19:45 Toronto deadline before starting work; its conservative initial estimate is 15 minutes per batch. Full generation requires the user's go after pilot review. `release.export()` exports completed batches only and checks complete chat lengths again. A frozen source snapshot and review remain required before readiness.



Fix round 1: Every exported task uses the canonical `answer` and `answer_reason` fields. The internal target map is evidence diagnostics, not a second training answer. Multi-account QA/reconciliation names the masked account. Non-overdraft deposit products have sufficient opening funds by construction and a nonnegative roll assertion. Credit products use payment/refund descriptors for debt-reducing credits. The corrected pilot reruns all rendering/OCR, uses review seed 20261029, and reports unique capture sign coverage from full-extraction examples. Prior failed-pilot artifacts remain in the sibling before-fix1 directory. The later user instruction authorizes immediate batching after the strict pilot gate; `finish.py` enforces a process-group cutoff at 19:45 Toronto, then exports only frozen zero-gate batches. Final readiness remains subject to independent review.
