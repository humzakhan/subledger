# Local evaluation of Together fine-tunes and the small categorizer

- Status: ready (evaluation not executed)
- Written: 2026-10-29 by Codex research sub-agent on Humza-Desktop
- Executor: Humza, step by step with Claude; private evaluation is operator-only
- Related: [targets](../reports/2026-10-29-bench-v1-baseline-targets.md), [strategy](../../docs/models.md), [benchmark](../../bench/README.md), sibling `2026-10-29-together-finetune-plan.md` (not present in this checkout at authoring)

## 1. Problem

Evaluate Qwen3.5-4B and 9B instruct fine-tunes locally on Windows 11, RTX 3080 Ti 12GB, Ryzen 5900X, 64GB RAM. Together output is assumed to be a downloadable HF LoRA and/or merged checkpoint; neither availability nor compatibility has been verified. No weights were downloaded and no inference, training, conversion or benchmark was executed while writing this plan.

Evidence inspected: `src/finlab/bench/score.py`, `bench/models.yaml`, `bench/subsets/cat-1k.json`, `bench/reports/bench-v1.md`, `experiments/statement-trial/CATV45_NOTES.md`, `catv45_baselines.py`, `categorizer_eval.py`, and public runtime notes under `F:/projects/finance-models-data/bench/`. Neither prohibited private directory was read. The OVH execution restriction does not apply to this desktop; this research task still permits only read-only checks.

## 2. First principles

Tier A uses frozen fictional data at `F:/projects/finance-models-data/bench/bench-v1/`. Extraction headline is the equal mean of test and test_unseen_layout field exact accuracy, not all-row accuracy. Cat measures exact L3 plus L2/L3 macro-F1. The synthetic family overlap limits generalization claims. Tier B, the latest six months per bank, becomes eligible only after human label review and stays entirely outside cloud-agent access.

An adapter adds a low-rank update to a particular base. Matching parameter count or model name is insufficient: exact base revision, tokenizer, special tokens, template, tensor mapping and adapter scaling must agree. Applying a full-precision-trained adapter to Q4 weights introduces drift; merging into full precision and then quantizing introduces a different drift. Neither path establishes equivalence to Together inference.

## 3. Decisions

Recommend **path A: F16 GGUF adapter on the existing Q4_K_M base** for the first pilot, conditional on exact provenance and converter support. It avoids downloading roughly 8GB/18GB of BF16 base tensors for 4B/9B. Use path B if converter/runtime cannot represent all trained tensors, if embeddings/tokenizer changed, or if path A degrades. Prefer Together's merged HF export when supplied; do not merge an adapter twice.

Run Q4 first for both models. Q8 is a diagnostic for the selected candidate, initially core300 and cat-1k only; full Q8 is conditional on disagreement/material gain. 9B Q8 plus 32k context may exceed available VRAM; CPU offload is allowed but invalidates Q4 throughput estimates. Never run two servers/GPU jobs together. Do not change training after seeing held-out errors and continue calling that set untouched.

## 4. Scope and constraints

This commit contains this plan only. No registry/code edits, new tests, paid calls, model downloads or long jobs. Commands below are future operator actions, not actions performed by the research agent. Use PowerShell unless marked Python. Keep project Python 3.12.14 / uv 0.12.11 and `uv.lock` unchanged. Conversion gets a separate environment. Native Windows is recommended for conversion and serving; WSL is useful for Linux-only categorizer scripts (`resource` import), with `/mnt/f/...` paths and its own environment, never Windows venv executables.

Unknowns are blocking checkpoints: Together job/base revision, export checksums, tokenizer changes, architecture/LoRA target support, actual saved categorizer checkpoint, and private runner implementation. No automatic fallback to cloud. Do not recursively inventory the data drive.

## 5. Expected outcomes (pre-registered, do not edit after start)

Thresholds below copy the target report; they are goals, not forecasts. Absolute gates use point estimates, accompanied by clustered 95% intervals. Missing/undefined evidence is unresolved, never pass.

| Metric | 9B must | 9B stretch | 4B must | 4B stretch |
|---|---:|---:|---:|---:|
| Extraction split macro | >=0.86 | >=0.87 | >=0.81 | >=0.83 |
| Cat exact L3 | >=0.79 | >=0.86 | >=0.71 | >=0.77 |
| Row recall | >=0.98 | same | >=0.98 | same |
| Row precision | >=0.98 | same | >=0.98 | same |
| Unsupported-value hallucination | <=0.001 | same | <=0.001 | same |
| Strict JSON validity | >=0.99 | same | >=0.99 | same |
| Absolute test vs unseen field-exact gap | <=0.03 | same | <=0.03 | same |

Require all must thresholds for a model's Tier A go. Apply extraction gates on full and matched core300 separately; report split and all-example rates so aggregation cannot hide failures. Cat JSON must also be >=0.99. Stretch is separate. Complete coverage (300/300, 1000/1000, 1000/1000) with zero unresolved errors is an administrative gate. A partial pilot cannot pass final gates.

## 6. Procedure

### Step 1: inventory and freeze receipts (5–15 minutes)

```powershell
git status --short
uv --version
.\.venv\Scripts\python.exe --version
$D = 'F:/projects/finance-models-data'
$L = "$D/runtime/llama.cpp/b11972"
$E = "$D/models/finetuned/2026-10-29"
New-Item -ItemType Directory -Force $E | Out-Null
& "$L/llama-server.exe" --version
& "$L/llama-server.exe" --help
& "$L/llama-quantize.exe" --help
Get-FileHash bench/subsets/cat-1k.json -Algorithm SHA256
```

Expected runtime: b11972 / cf24317be (receipt describes CUDA 12.4). Existing binaries do not include conversion Python sources. Cat subset SHA256 must be `ddea4cca572b8a12d4e797b4b5410a5fc91ca6a15ee7edd6ae422e23d194b82a`; parent cat SHA256 is `a9467b499da744a4dfbecdbef7dea1635fad8dbcb58319d694fb6b73725ac029`. It records seed 20261028, explicit IDs, 250 each test_unseen_city, test_unseen_chain, test_fr_qc and not_in_db_control. Run `--set cat`, not `--set cat-1k`. Never regenerate it or apply an unrelated 1k sample.

Checkpoint: save model job ID, training-data/split hashes, base HF repo **and immutable revision**, adapter configuration, licenses, export filenames and externally supplied SHA256 in a local receipt. Check training IDs and correlated groups against all evaluation IDs; contamination makes the affected result development-only.

### Step 2: retrieve and verify outputs (networked setup; operator only)

For each file listed by the Together job, download to a new model-specific directory. Obtain signed URLs through the operator's Together session; keep URLs/credentials out of shell history, transcript, Git and receipts. Example uses an in-memory URL supplied locally, never echoed:

```powershell
$Name = 'qwen3.5-4b-ft' # repeat with 9b
$Work = "$E/$Name"
New-Item -ItemType Directory -Force "$Work/adapter" | Out-Null
# Operator sets $ArtifactUrl and $ExpectedSha256 locally for this exact file.
$Out = "$Work/adapter/adapter_model.safetensors"
Invoke-WebRequest -Uri $ArtifactUrl -OutFile "$Out.partial"
$Actual = (Get-FileHash "$Out.partial" -Algorithm SHA256).Hash.ToLowerInvariant()
if ($Actual -ne $ExpectedSha256.ToLowerInvariant()) { throw 'Export checksum mismatch' }
Move-Item -LiteralPath "$Out.partial" -Destination $Out
Remove-Variable ArtifactUrl
```

Repeat for adapter_config.json and tokenizer/config files; merged export requires all weight shards and index. For archives verify archive hash before extracting into a fresh staging directory and reject absolute/parent traversal members. If Together provides no authoritative digest, retain the download's locally computed hash and job provenance, clearly marked **integrity fingerprint only, not independently verified**; request a provider checksum before declaring verification complete. Transfer time depends on export size/link; do not invent a fixed estimate.

Checkpoint: compare adapter `base_model_name_or_path` and revision to Together's actual job config. Existing base GGUF hashes in `bench/models.yaml` are 4B `00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4`, 9B `03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8`. Hash match verifies those files, **not** their upstream HF lineage. Reconcile GGUF producer revision from download receipts against training revision; unknown lineage blocks path A. If necessary convert the exact HF base yourself and use a new matched base baseline.

Fetch metadata from that pinned base, not `main`. Compare SHA256 of tokenizer.json, tokenizer_config.json, added_tokens.json when present, special_tokens_map.json and chat template with export/training artifacts. Check vocabulary size, token IDs, BOS/EOS, architecture and tensor dimensions. Render identical fictional conversation with thinking disabled using HF `apply_chat_template` and llama.cpp `/apply-template`, tokenize with HF and `/tokenize`, compare special-token placement and IDs. Save only synthetic parity evidence. A mismatch is a stop, not a reason to select a convenient template. Use b11972 server API documentation for endpoint payloads.

### Step 3: prepare isolated CPU conversion environment (10–30 minutes setup)

```powershell
$S = "$D/runtime/llama.cpp/source-b11972"
git clone --depth 1 --branch b11972 https://github.com/ggml-org/llama.cpp.git $S
git -C $S rev-parse HEAD
uv venv --python 3.12.14 "$E/convert-env"
$P = "$E/convert-env/Scripts/python.exe"
uv pip install --python $P -r "$S/requirements/requirements-convert_lora_to_gguf.txt"
uv pip install --python $P peft accelerate huggingface_hub
uv pip freeze --python $P | Set-Content "$E/conversion-packages.txt"
& $P "$S/convert_lora_to_gguf.py" --help
& $P "$S/convert_hf_to_gguf.py" --help
```

Inspect dependency resolution before accepting it; packages include torch, transformers, numpy, sentencepiece, safetensors and local gguf conversion support through pinned source. CPU Torch suffices; no CUDA training stack needed. Keep the exact package freeze/source hash with artifacts. On rerun reuse the pinned source/env rather than cloning over it. Model files are prefetched only in this networked setup stage. Disable Hub access after prefetch with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`.

### Step 4A: convert adapter, preferred first pilot (minutes, not measured)

Place exact base config/tokenizer metadata in `$Work/base-hf`; no base weight tensors are required by the adapter converter's `--base` interface. Obtain these files from the pinned HF revision using `hf download <repo> <filename> --revision <commit> --local-dir <directory>` (the installed `hf --help` is the authority for CLI syntax). Repeat per metadata file. Then:

```powershell
& $P "$S/convert_lora_to_gguf.py" --base "$Work/base-hf" --outtype f16 --outfile "$Work/adapter-f16.gguf" "$Work/adapter"
if ($LASTEXITCODE -ne 0) { throw 'Adapter conversion failed' }
Get-FileHash "$Work/adapter-f16.gguf" -Algorithm SHA256
```

Require conversion of every trained module, correct rank/alpha/scaling, no skipped weights or unsupported architecture warnings. Check DoRA, modules_to_save, resized embeddings and non-text targets explicitly. Failure routes to B; do not drop tensors to make it load. Adapter use on Q4 is an evaluation variant, not a quantized HF merge.

### Step 4B: HF merge then GGUF conversion (alternative)

Download exact base revision only if not supplied merged: roughly 8/18GB BF16 tensors plus metadata (actual tensor count governs; multimodal/full exports can be larger). Budget >=100GB free for one 9B base, merged checkpoint, F16 GGUF, both quants and cache; process one model at a time. RAM can approach multiple copies of weights; stop if host starts paging heavily. Do not load a 9B merge on the 12GB GPU. Never merge into an already Q4-quantized base or use bitsandbytes for this reference path.

```powershell
# Fill immutable repo/revision from the verified job receipt, separately per size.
& "$E/convert-env/Scripts/hf.exe" download $BaseRepo --revision $BaseRevision --local-dir "$Work/base-hf"
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
```

Save the following as `$Work/merge.py`, then execute the command below. If the export is already merged, skip merging and set `$Merged` to that verified export directory.

```python
import sys, torch
from transformers import AutoModelForImageTextToText, AutoTokenizer
from peft import PeftModel
base, adapter, output = sys.argv[1:]
model = AutoModelForImageTextToText.from_pretrained(
    base, torch_dtype=torch.bfloat16, device_map="cpu",
    low_cpu_mem_usage=True, local_files_only=True, trust_remote_code=False)
model = PeftModel.from_pretrained(model, adapter, local_files_only=True)
model.merge_and_unload(safe_merge=True).save_pretrained(
    output, safe_serialization=True, max_shard_size="4GB")
AutoTokenizer.from_pretrained(base, local_files_only=True).save_pretrained(output)
```

This loader is for the full multimodal Qwen3.5 architecture. If Together exported a text-only architecture, inspect config and use its supported AutoModelForCausalLM class instead; require a reviewed loader before executing. Preserve the **verified training tokenizer/template** in merged output; the snippet assumes it was unchanged from base. Added tokens require corresponding trained embeddings and a revised reviewed merge.

```powershell
$Merged = "$Work/merged-hf"
& $P "$Work/merge.py" "$Work/base-hf" "$Work/adapter" $Merged
if ($LASTEXITCODE -ne 0) { throw 'Merge failed' }
& $P "$S/convert_hf_to_gguf.py" $Merged --outtype f16 --outfile "$Work/merged-f16.gguf"
if ($LASTEXITCODE -ne 0) { throw 'HF conversion failed' }
& "$L/llama-quantize.exe" "$Work/merged-f16.gguf" "$Work/merged-Q4_K_M.gguf" Q4_K_M
if ($LASTEXITCODE -ne 0) { throw 'Q4 quantization failed' }
& "$L/llama-quantize.exe" "$Work/merged-f16.gguf" "$Work/merged-Q8_0.gguf" Q8_0
if ($LASTEXITCODE -ne 0) { throw 'Q8 quantization failed' }
Get-FileHash "$Work/*.gguf" -Algorithm SHA256
```

Checkpoint: no conversion warnings or missing tensors; all hashes recorded. Allow 0.5–2h CPU conversion/merge per model as a planning allowance, not a measurement. Q8 approximates the merged reference better than Q4 but does not remove all drift. If comparing A and B, distinguish deployment-path differences from training gains; compare against an unadapted base converted using the same path when provenance changed.

### Step 5: registry and server (10–20 minutes per variant)

Future executor adds entries to `bench/models.yaml`; do not overwrite base entries. Use IDs `qwen3.5-{4b,9b}-ft-a-q4`, `...-ft-b-q4`, `...-ft-b-q8` as appropriate. Copy the corresponding existing base entry, replace identity/evidence fields and remove stale verification claims. Example fields (replace placeholders before verification):

```yaml
  qwen3.5-4b-ft-a-q4:
    verified: false # set true only after receipt, server and parity checks
    adapter: openai # transport adapter, NOT the LoRA adapter
    base_url: http://127.0.0.1:18081/v1
    model: qwen3.5-4b-ft-a-q4
    key_env: ''
    input_price: 0
    output_price: 0
    license: apache-2.0 # reconcile base + Together export terms
    model_file: F:/projects/finance-models-data/models/qwen3.5-4b/Qwen3.5-4B-Q4_K_M.gguf
    sha256: REPLACE_WITH_VERIFIED_BASE_HASH
    quantization: Q4_K_M
    runtime_version: b11972
    server_pid: null # replace with actual live process PID
    output_mode: prompt
    max_input_tokens: 262144 # conservative byte guard, NOT actual context
    max_output_tokens: 8192
    ctx: 32768
    ngl: 99
    flash_attention: 'on'
    cache_type_k: q8_0
    cache_type_v: q8_0
    chat_template_kwargs: {enable_thinking: false}
    run_order_seed: 20261028
    request_timeout_s: 1200
    notes: 'REPLACE: job, base revision, adapter hash, conversion receipt hash'
    subsets:
      cat:
        file: cat-1k.json
        sha256: ddea4cca572b8a12d4e797b4b5410a5fc91ca6a15ee7edd6ae422e23d194b82a
```

For B point `model_file`/`sha256` to merged quant and set Q8_0 for Q8. Runtime flags belong in the launch command; metadata fields do not start/configure the server. Current benchmark stable identity hashes the model file, not an external LoRA automatically. For A, encode adapter hash and base revision in stable `notes`, assign a fresh ID for each adapter hash, and retain launch receipt; never resume after changing the adapter under one ID. Also record adapter hash in the external manifest. Do not invent a registry field and assume it is enforced.

```powershell
$Id = 'qwen3.5-4b-ft-a-q4'
$BaseGguf = "$D/models/qwen3.5-4b/Qwen3.5-4B-Q4_K_M.gguf"
$ServerArgs = @('-m', $BaseGguf, '--lora', "$Work/adapter-f16.gguf",
  '--alias', $Id, '-c', '32768', '-ngl', '99', '--host', '127.0.0.1',
  '--port', '18081', '--parallel', '1', '-t', '12', '--jinja',
  '--chat-template-kwargs', '{"enable_thinking":false}',
  '-fa', 'on', '-ctk', 'q8_0', '-ctv', 'q8_0')
& "$L/llama-server.exe" @ServerArgs
```

Run foreground in a dedicated terminal; use another for bench. For B remove `--lora` and its argument and set `-m` to the merged quant. Stop the old operator-owned server before switching; do not kill unrelated processes. Check `/health` and `/v1/models` with `Invoke-RestMethod`; record PID via `Get-Process llama-server`. Provision 32768 tokens, one slot: 11–19k cat input plus 8192 output and framing fits only after actual tokenizer verification. Never truncate taxonomy or reduce output allowance silently. OOM: stop, reduce GPU layers, record new ID/config and rerun matched controls; do not shrink context below required capacity.

### Step 6: one-hour pilot and full matrix

```powershell
$F = '.\.venv\Scripts\finlab.exe'
& $F bench run --help
& $F bench run --model $Id --set core300 --limit 100 --usd-cap 0
& $F bench run --model $Id --set cat --limit 100 --usd-cap 0
& $F bench score
& $F bench report
```

Repeat 4B then 9B. With measured base latency, these 400 calls total ~34 minutes plus model swaps/cold prompts; reserve ~1h, stop expanding if measured timing exceeds budget. Pilot is shuffled deterministic prefixes, partial/unranked, not stratified acceptance data. Check strict/extracted JSON, finish_reason, truncation, latency, VRAM/RSS and schema/label validity. Stop on context failure, wrong model, repeated malformed output or OOM. Resume same IDs/config after passing pilot:

```powershell
& $F bench run --model $Id --set core300 --usd-cap 0
& $F bench run --model $Id --set full --usd-cap 0
& $F bench run --model $Id --set cat --usd-cap 0
& $F bench score
& $F bench report
```

Order: 4B A-Q4 pilot, 9B A-Q4 pilot; 4B complete core/full/cat, then 9B complete core/full/cat; selected B-Q8 diagnostics last. Do not run Q8 full by default. Full includes core IDs but separate commands duplicate inference; this buys a directly matched core300 artifact. Base core300 needs a matched score: run base `--set core300` with original registry settings if no reviewed rescore exists. Do not compare FT core300 to base full or peers core300 to FT full. Reuse completed base full/cat outputs only after hashes/prompt identity checks.

| Variant | core300 | full1000 | cat-1k | measured-base total |
|---|---:|---:|---:|---:|
| 4B Q4 | 34.3 min | 1.90 h | 4.33 min | 2.55 h |
| 9B Q4 | 60.6 min | 3.37 h | 6.53 min | 4.49 h |
| Selected Q8 | required | conditional | required | remeasure; no Q4 extrapolation |

Source: report/run-derived means 6.856/12.126 seconds per extraction example and 0.260/0.392 per cat example. Metadata pins 32768 context, Q8 KV, seed and prompt policy. Full outputs averaged 859/1120 tokens; cat inputs averaged 11001 tokens. These are observed request-latency averages including retries, not guaranteed wall time. Prefix caching makes cat averages particularly optimistic after cold launch. Allow 1.5–2x schedule headroom (~11–14h for both Q4 complete matrices), separately budget extra base core rescoring (~1.6h if inferred), downloads and conversion. Re-estimate after 100 calls using elapsed wall time and output lengths; old 8192-context smoke estimates are not the scheduling basis.

### Step 7: score, intervals, decisions (15–30 minutes plus review)

`bench score` writes Tier A `scores.json`; `bench report` updates the generated report. Preserve dated copies and run/config/manifest hashes before subsequent runs. Extract table of base, FT, absolute delta and relative error reduction per identical set/split. Inspect EN/FR, format, unseen-layout and task slices, L2/L3 F1 and exact L3, not just headlines.

Scorer details: `interval()` groups by frozen row `group`, draws groups with replacement using fixed SEED, 400 replicates and sorted draw indices 10/390 for 95% bounds. Cat macro-F1 recomputes over resampled groups, 200 replicates, indices 5/195; it averages labels observed in each draw. Groups cover correlated statement derivatives/repeated merchants; rows are not independent. Missing predictions and invalid shapes score as misses. Hallucination excludes invalid JSON and can be null; pair it with validity and support counts to prevent gaming. F1 is not the macro recall reported in CATV45 notes.

**Win rule:** for higher-is-better metrics, FT lower 95% CI > comparator upper 95% CI on the identical cohort; reverse for error rates. Overlap means inconclusive, even when point targets pass. `scores.json` has per-slice metric CIs but **no headline CI**: never average CI endpoints. A future bounded analysis must resample common statement groups across both splits, recompute each split mean then their equal mean for each model, and emit marginal headline CIs plus a paired-delta CI using identical draws (400, fixed seed). Until authored/reviewed, claim headline wins only conservatively when both test and unseen-layout CIs separately separate; otherwise mark headline statistical comparison pending. Paired delta lower >0 is supplementary evidence, not a substitute for the pre-registered separation rule. Keep CI evidence and point-threshold outcomes separate.

### Step 8: separate categorizer evaluation (artifact prerequisite)

Inventory found v4.5 data/contracts/reports but no models directory there. `catv45_baselines.py` explicitly trains disposable sanity classifiers, **saves no production checkpoint**, refuses to overwrite its report, and is not a held-out inference command. `categorizer_eval.py` targets an older `categorizer-v1.joblib` schema/location; do not run it against v4.5 or silently retrain. Obtain the operator's actual checkpoint, loader, training manifest and label map before proceeding. Loading joblib/pickle executes code; only load the operator's trusted artifact. Freeze hashes and dependencies.

Prerequisite follow-up with Claude: author a bounded inference-only adapter for that checkpoint, outside this plan-only change, with explicit local checkpoint/input/output options; no training, network, tuning or test labels in features. Require this proposed CLI before execution (not an existing command):

```powershell
# FUTURE SCRIPT: must first be implemented/reviewed against the actual checkpoint.
& $P "$E/eval_categorizer_local.py" --help
& $P "$E/eval_categorizer_local.py" --checkpoint $CatCheckpoint --data-root "$D/synthetic/categorizer-v4.5" --splits test_unseen_city test_unseen_chain test_fr_qc not_in_db_control --out "$E/categorizer-heldout"
& $P "$E/eval_categorizer_local.py" --checkpoint $CatCheckpoint --bench-root "$D/bench/bench-v1" --subset bench/subsets/cat-1k.json --out "$E/categorizer-cat1k"
```

Freeze untouched test IDs/group hashes before inference; verify no train/val or parent overlap. v4.5 populations: unseen city 198628, unseen chain 10000, FR/QC 10000, not-in-db 39004. Stream batches <=2048, four CPU threads, one process, emit predictions by ID, never pass gold as input. Select any threshold using val only, then lock it. Report L2/L3 accuracy and macro-F1, hierarchy consistency, confusion counts, per-leaf support, unseen-brand/city/FR/nonmerchant/opaque slices, coverage and precision at fixed abstention threshold. Score unanswered rows as misses for unconditional metrics. Cluster CIs by frozen merchant/source parent. Start with 1000-row timing pilot; full timing is unknown until checkpoint is identified.

For fair LLM comparison use precisely the committed cat-1k IDs, identical taxonomy and permitted input fields, and score with the benchmark's metric definitions. Mark unavailable features explicitly; no source/group/location/label leakage. Full categorizer test results are a separate table, not comparable numerical wins against LLM cat-1k. v4.5 independent label-quality review was FAIL/pending in CATV45 notes; confirm subsequent acceptance evidence before treating labels as verified gold. Failure blocks acceptance, not exploratory scoring. No production accuracy target for this unidentified small model was supplied: require the same validation-selected precision/coverage policy and no significant regression from its own frozen baseline; register numeric release targets before examining its test results.

### Step 9: Tier B, strictly local operator workflow (later)

Prerequisites: user double-pass label review recorded honestly; latest six months per bank frozen with statement/account/source grouping; trained and untrained 4B/9B compared on identical content; separate offline identity and storage inaccessible to cloud agents. Keep originals, OCR, gold and predictions separate with local provenance. Neither `F:/projects/finance-models-data/private/**` nor `C:/Users/humza/Documents/Statements` may be opened by an agent, even on this PC. Disconnecting network alone does not stop a later agent reading files.

Do **not** use the Tier A `bench` CLI on private files: its guards deliberately reject private paths and its normal logs are agent-readable. First author/review a separate content-blind offline runner using fictional fixtures only. Proposed interface below is a prerequisite, not installed functionality:

```powershell
# HUMAN ONLY, under the separate private OS identity, never in agent terminal.
# Disable Wi-Fi/Ethernet in Windows Settings; verify no other outbound interface.
# Start the prefetched loopback server under that identity, no request logging.
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
python .\private_eval.py --config .\private-config.json --offline --aggregate-only
```

Runner must fail closed unless endpoint is loopback, forbid cloud fallback/telemetry, bound time/resources, sanitize exceptions, and retain all raw/intermediate/log artifacts under encrypted private storage. Firewall denies outbound for runtime/runner; loopback remains available. Operator verifies denial before introducing content. Config and manifests stay private. No cloud agent active in that identity; no screen sharing, terminal transcript or pasted errors containing content. Human runs private baseline **before** training where still possible; if already trained record that deviation, never claim a pretraining gate occurred.

Runner exports to a separate handoff directory only an allowlisted JSON summary: model artifact hashes, contract version, sufficiently large aggregate n, field/row/JSON/hallucination rates, bootstrap intervals, runtime totals and paired deltas. Exclude filenames, IDs, bank/account identities, dates, descriptors, OCR, labels, examples, group hashes, per-document rows and small bank/layout slices. Default suppress aggregates with n<20 and all per-bank slices; user inspects export locally before copying it to agent-readable storage. The script must construct this schema from numeric accumulators, not redact a raw report after generation. Agent receives only that reviewed aggregate file. Network returns only after private processes end and access boundary is verified. Do not report Windows isolation as established until operator checks it.

Tier A go only authorizes consideration of this later test. Ship 9B only if its clustered Tier B interval clearly separates above 4B under matched metrics and all safety gates hold; otherwise prefer 4B or abstain. Private failures remain local; use aggregate failure categories to plan new fictional training designs, never upload real-derived examples.

## 7. Acceptance gates

| Gate | Pass | Failure action |
|---|---|---|
| Artifact/base/template | exact revision, hashes, all tensors and token parity established | stop; obtain evidence or use correctly converted matched base |
| Frozen cohorts | manifest/subset hashes match, disjoint training groups, complete runs | stop/resume; contaminated results development-only |
| Must targets | every threshold in section 5 on matched extraction sets and cat | no-go for that model; diagnose via train/val fictional errors |
| Statistical win | CI separation on matched cohort, correct clustered estimator | call inconclusive; no ranking claim |
| Validity regression | strict JSON >=.99 and no clear adverse CI separation vs base | fix output supervision/template; do not mask with cleanup |
| Hallucination | <=.001 with non-null denominator, complete validity reporting | improve evidence/abstention supervision; investigate unsupported fields |
| Rows | both precision and recall >=.98 | revise row/continuation examples and duplicate handling |
| Layout | absolute gap <=.03 | add new training layouts; retire contaminated holdout if inspected for tuning |
| Q4/Q8 diagnostic | Q4 remains within must gates; report all deltas | if Q8 passes and Q4 fails, prefer Q8 only if deployable; no training-success claim from quant change alone |
| Categorizer | trusted checkpoint, accepted labels, frozen test, preregistered release criteria | no release claim; implement missing adapter/evidence first |
| Tier B | human-reviewed gold, offline boundary verified, aggregate-only handoff | no private run; never bypass with a cloud agent |

If 4B passes and 9B fails, continue with 4B. If both pass Tier A, defer tier choice to Tier B. If both fail, retain baselines and return to fictional train/val design, not repeated test tuning. A target point pass and a statistical win are different outcomes; report both.

## 8. Deliverables

This research deliverable is only this committed plan. Future operator artifacts: export/conversion receipts, dependency freeze, matched registry entries, immutable Tier A run metadata/predictions/resources, scores and base-vs-FT table including intervals, standalone categorizer evaluation, and (later) user-approved content-free Tier B aggregate. Never commit model weights or private artifacts. Follow-up code/registry changes require their own scoped review; this plan does not claim they exist.

Risks: exact Together output format unknown; upstream GGUF lineage may be insufficient; unsupported Qwen3.5 adapter tensor mapping; altered tokenizer/embedding/template; Q4 application vs merged quantization drift; 32k KV/9B Q8 memory pressure; cold-cache cat timing; training contamination and synthetic generator overlap; only two unseen layout families; CIs based on finite resamples; no headline CI in current scorer; categorizer artifact missing/old evaluator incompatible; unresolved v4.5 gold review; private isolation/export runner not yet implemented. No model quality or runtime success is established by source review.

---

## 9. Results (filled after execution)

Plan authoring only: source/metadata inspection and read-only Git checks. No model downloads, paid calls, private reads or long jobs. Evaluation results pending. Converter interface checked against [b11972 LoRA converter](https://github.com/ggml-org/llama.cpp/blob/b11972/convert_lora_to_gguf.py) and its [requirements](https://github.com/ggml-org/llama.cpp/blob/b11972/requirements/requirements-convert_lora_to_gguf.txt). Native binaries were inventoried, not executed by the author. No independent Claude review claimed; this research child starts no delegates.

## 10. Expected vs actual

| Metric | Expected | Actual | Verdict |
|---|---|---|---|
| Model thresholds | section 5 | not run | pending |
| Runtime | section 6 measured-base projections | not run | pending |
| Tier B | offline, reviewed, aggregate-only | not run | blocked on prerequisites |
| Plan | detailed local runbook committed alone | authored | document delivery only |

## 11. Deviations and follow-ups

Sibling Together plan was unavailable during authoring; reconcile its final base revision/export format before Step 2. No assumption that a saved v4.5 small-model checkpoint exists: operator must identify it. Headline bootstrap analysis, checkpoint-specific categorizer adapter and private aggregate runner are explicit future work, not fabricated existing commands. Fill actual metrics/times/hashes after user execution without changing pre-registered expectations.
