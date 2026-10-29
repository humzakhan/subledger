# Local adapter evaluation tooling

Use Python 3.12.14 with the locked project dependencies; no new dependencies are
required. All commands below run from the checkout with `PYTHONPATH=src`.
These tools perform no downloads and no inference. Conversion/serving default to
printing commands; only `--execute` starts a process. Run one heavy process at a
time. Never point these tools at private statements.

## Conversion

`python -m finlab.bench.convert_adapter --adapter <export-dir> --base <pinned-HF-metadata-dir> --gguf <registered-base.gguf> --provenance <operator-receipt.json> --source <llama.cpp-source-b11972> --output <adapter-f16.gguf>`

The operator receipt must contain `base_repo` (Qwen/Qwen3.5-4B or Qwen/Qwen3.5-9B),
`base_revision` (40-character commit), `base_gguf_sha256`, and maps
`metadata_sha256` and `training_metadata_sha256` with identical digests for
config.json, tokenizer.json, tokenizer_config.json and all present optional
added_tokens.json, special_tokens_map.json, chat_template.jinja files. Include
special-token and template content hashes inside tokenizer_config.json when
embedded there. Exported copies must match too. Three operator attestations must
be true: `training_revision_verified`, `gguf_lineage_verified`, and
`template_token_ids_parity_verified`. These are external evidence prerequisites,
not evidence the script can establish from a model name. Save job/revision and
synthetic HF/llama template/token-ID parity evidence alongside this receipt.
Unknown lineage blocks conversion. Together adapters declare `togethercomputer/Qwen3.5-*` with revision null.
That alias is accepted only when the receipt sets `together_merged_metadata_dir` to
small metadata files extracted from the same job's merged export. Their config,
tokenizer, vocab, merges and weight index must be byte-identical to the pinned
base, and tokenizer_config must match apart from `chat_template`. For the 4B pilot
(ft-699ec7f1-e0c3) these files match Qwen/Qwen3.5-4B@851bf6e. The only template
difference is a dropped multi-step-tool `raise_exception` guard. Together's adapter export
re-serializes config/tokenizer with transformers 5.13 (a different pre-tokenizer
regex, plus 7 audio/TTS added tokens; shared token IDs are identical), so those
copies are not byte-compared. Mirror mode instead requires
`together_preview_token_parity_sha256`: the hash of evidence showing that the local
GGUF tokenizer reproduces Together preview input_ids exactly
(training/together-v51-20261029/together-preview-train-top3.json). The registered no-suffix instruct GGUFs must
not be confused with the distinct -Base models.

Dry-run prints the command and proposed receipt, without writing files. Execute
uses offline environment flags, refuses existing output/receipt, and writes an
output-adjacent `.receipt.json` containing input/output/converter hashes. Review
converter warnings and every trained target tensor before enabling the registry;
a zero exit code alone does not establish tensor completeness or equivalence to
Together inference. DoRA, RS-LoRA, trained bias and modules_to_save require a
separately reviewed merge path. Conversion dependencies belong in the separate
CPU conversion environment described in the local eval plan; invoke this module
using that environment's Python with PYTHONPATH pointing to this checkout.

Fallback (operator only, not implemented here): use the CPU HF merge script in
planning/plans/2026-10-29-local-eval-plan.md Step 4B, then:

```powershell
& $P "$S/convert_hf_to_gguf.py" $Merged --outtype f16 --outfile "$Work/merged-f16.gguf"
& "$L/llama-quantize.exe" "$Work/merged-f16.gguf" "$Work/merged-Q4_K_M.gguf" Q4_K_M
```

Do not merge an already merged export, and preserve the verified training
metadata. No merge/conversion has been exercised by this implementation task.

## Server and registry

The two `qwen3.5-{4b,9b}-ft` entries copy the corresponding instruct settings.
They are unverified templates. Fill lora_file/lora_sha256, reconcile provenance,
perform operator parity checks, then enable a local registry copy.

`python -m finlab.bench.serve --model qwen3.5-4b-ft --binary <llama-server.exe>`

This prints the exact launch command including --lora. `--execute` requires an
enabled registry entry and matching base/adapter hashes, then runs one foreground
server. Stop the current server first. Record its actual PID in the registry used
by `finlab bench run`; the existing HTTP runner connects to it. Adapter path/hash
participate in the runner's stable identity. Prompts, seed and temperature remain
shared with the base runner. Context and cache options come from the registry.

## Scoring and comparison

The scorer now emits headline_split_macro_interval without changing the existing
scalar headline. Cat headline_cat_l3_interval reuses its statement-grouped L3
accuracy interval. Both use the existing seed 20261028 and 400 resamples.
Extraction recomputes the equal test/unseen macro in each whole-statement draw;
a draw missing a required split makes the CI unresolved.

```powershell
$Scores = 'F:/projects/finance-models-data/bench/bench-v1/scores.json'
python -m finlab.bench.compare --base $Scores --candidate $Scores --base-key qwen3.5-4b-instruct-core300-matched --candidate-key qwen3.5-9b-instruct-core300-matched --size 9b
python -m finlab.bench.compare --base $Scores --candidate $Scores --base-key qwen3.5-4b-instruct-cat --candidate-key qwen3.5-9b-instruct-cat --size 9b
```

For FT replace candidate file/key, retaining its sibling runs/metadata and frozen
manifest/data. Inputs may be two score files or entries in one scores.json.
Aggregate score intervals alone cannot recover paired covariance: the command
requires saved per-example predictions. It verifies frozen sources and identical
selected rows, reconstructs metrics, and uses identical whole-statement draws
for both arms. Missing predictions score as empty, not omitted. Structurally
inapplicable row/unsupported-value metrics are excluded; undefined applicable
denominators remain unresolved. Point targets are separate from statistical
wins (paired delta CI excluding zero). PASS applies only to the displayed gate;
final Tier A needs all three cohorts and provenance/contamination review.
A template or incomplete cohort cannot establish final success.
