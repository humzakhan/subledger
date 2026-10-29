# Together CLI operator handoff

Install with `uv sync --extra together --no-dev`. The pinned tokenizer measurement
stack conflicts with the OCR extra; uv records this explicitly. No weights are needed.

```
uv run --extra together --no-dev finlab train together --help
uv run --extra together --no-dev finlab train together preflight --source v5.1 --attest-fictional --run-dir F:/projects/finance-models-data/training/together-v51-20261029
uv run --extra together --no-dev finlab train together quote --run-dir F:/projects/finance-models-data/training/together-v51-20261029
```

For cached assets, pass `--tokenizer-root <directory>` containing `4B/` and `9B/`.
Preflight refuses an already frozen run directory. It creates both full and pilot
files; `--pilot` on network commands requires `--job pilot-4b` (the default job).
Only train and val upload files are produced. No test export is opened.

`--source` accepts `v4` or `v5.1` (default), using fixed synthetic allowlisted roots.
The combined source binds recorded v4 inputs to live READY metadata and exports,
rebuilds v4 messages from all five batches, and requires every base hash exactly
once in the shuffled combined export. All chats receive the same key/role checks.
Three zero-overlap fields must be present integer zeros and cat-1k must record
1,000 bound rows. This evidence and pending review status are retained; preflight
does not independently repeat the source identity-closure audit.
v4 retains 100 MB/file and 30,000 rows/file; v5.1 permits 200 MB and 55,000.
Both retain 2 MB/line. The pilot keeps the original 333 whole statements (1,998 rows)
plus 222 categorization rows (220 compact, two full-prefix), hash-seeded within
proportional strata. Pilot validation uses the entire validation split.

`--max-seq-length` overrides the sequence limit. Otherwise the selected export's
reported maximum above 8192 selects 16384, else 8192. Examples above the chosen limit fail;
no truncation occurs. Packing is always true, so the quote counts actual templated
tokens rather than rows multiplied by sequence length. The chosen limit is frozen
in the manifest, printed by quote, and passed to launch.
Together's supported-models LoRA table documents SFT context limits 131072 for
Qwen/Qwen3.5-4B and 65536 for Qwen/Qwen3.5-9B, both allowing 16384:
https://docs.together.ai/docs/fine-tuning/supported-models (checked 2026-10-29).
The adapters accept READY llm-v4-full and explicitly versioned llm-v5.1-cat-sft.
The longer-context selection logic does not confer provenance on arbitrary JSONL.

All network commands require `--approve-spend` to leave dry-run, including reads.
`--budget-cap-usd` defaults to 185 and cannot exceed it. SDK/key import and key read
occur only after this gate. The key must be one trimmed UTF-8 line in the protected
Windows secret file specified by the plan; no key was created or read here.
Never copy credentials, raw responses or signed URLs into the ledger.

The append-only events.jsonl retains intents and conservative reservations;
ledger.sqlite indexes events. Both are written under an OS lock. No automatic
reservation release/refund is implemented. All launch intents count, including
unknown outcomes; a repeated named-job launch is refused. Reconcile unknown
requests with the provider before any retry; do not delete ledger events. A new
run directory is not a new approved campaign budget. This is a local guard,
not a provider-enforced cap. Keep all campaign jobs in one run directory.

Before launch, create operator-reviewed `launch-review.json` with
`manifest_sha256`, `config_sha256` (SHA256 of canonical sorted compact UTF-8 request
config including verified training_file/validation_file IDs, before suffix),
`remote_quote_usd`, `source_leakage_reviewed: true`,
`remote_mask_preview_reviewed: true`, and for full/retry jobs `pilot_gate_passed: true`.
The review must come from actual source/leakage and provider preview evidence.
Pilot defaults to LR 1e-4; full/retry to 1e-5; `--learning-rate` overrides either.
No CLI command manufactures that review evidence. Upload checks processing,
validation, bytes and row count before binding a remote ID. Missing metadata blocks.

Known gaps relative to the larger plan: no automatic remote estimate/preview,
unknown-intent reconciliation, checkpoint enumeration, normalized near-duplicate
review, benchmark scored-ID audit, structured SQLite runs/files/jobs/artifacts
projection or automatic charge settlement. Monitor retrieves status every 60s,
with a 48h deadline; events/checkpoints are not fetched. Cancel confirms terminal
state but does not release reservations. Downloads are bounded raw archives with
local receipt hashes; verify-download verifies receipt integrity only, without
archive extraction, independent authenticity, offline model load or quality claims.
No extraction means archive links/traversal/pickle/custom code are never executed.
Live SDK calls have not been exercised. These gaps require operator review before
spending; the wrapper alone does not satisfy all campaign acceptance gates.

Desktop evidence on 2026-10-29: help passed, strict preflight completed against
READY v4 with exact source-message binding and whole-statement pilot selection.
Train 20004 rows / 31944149 tokens; val 2496 / 3980419; pilot 1998 / 3281901.
Maxima 4909 / 4824 / 4845. Chosen context 8192. Quote: pilot USD4, full per model
USD36.64305936; pilot plus two full jobs USD77.28611872. Launch dry-run showed LR
0.0001, LoRA rank32/alpha64/dropout.05/all-linear, no remote call.
No tests authored, full suites, paid calls, network mutations, private reads,
model-weight downloads or independent review performed. Dependency resolution,
syntax parsing and diff review are distinct from live API verification.
