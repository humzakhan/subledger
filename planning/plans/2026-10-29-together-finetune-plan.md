# Together AI fine-tuning plan â€” 2026-10-29

- Status: research complete; implementation and training not started.
- Executor: Humza with Claude, step by step on Humza-Desktop.
- Related: [prior costs](../reports/2026-10-28-finetune-platform-costs.md), [targets](../reports/2026-10-29-bench-v1-baseline-targets.md), [models](../../docs/models.md), [benchmark operator guide](../../bench/README.md).
- Scope: this document only. No paid call, Together account/job, upload, training, private read or new test. Desktop tokenizer/read-only execution was expressly authorized; OVH restrictions remain in effect on OVH.

## 1. Problem and first principles

Train instruct Qwen3.5-4B and Qwen3.5-9B with LoRA SFT on fictional evidence-to-schema examples, then download and evaluate offline. Deterministic code continues to own arithmetic, dates, signs and reconciliation. A balanced output is not proof of correct extraction.

Authoritative `F:/projects/finance-models-data/synthetic/llm-v4-full/RELEASE_READY.json` says READY: 5,000 statements, 30,000 examples, zero gate violations, independent review 29 OK / 1 WRONG (omission), accepted under its declared bar. The subordinate export manifest and prior cost report still say review pending; those claims are stale. Do not alter the release. Record both metadata hashes and this discrepancy in the training manifest.

READY retains known defects: OCR U+2212 omission, capture signs 72.78% illegible, repeated card/LOC constants, continuation null padding. It does not mean every label is correct. Train has **20,004** examples, val **2,496**, test **2,496**, unseen-layout **5,004**. Never train all 30,000.

The LLM export has extraction, summary, QA, reconciliation and continuation tasks, **no explicit categorization task**. Therefore LLM category targets are at risk even if extraction improves. A separate local categorizer succeeding does not count as either LLM meeting its category target. Merchant cleaning and tool-call competence are also not established by this task inventory.

## 2. Job decisions and expected outcomes (pre-registered)

### Models, availability and fallback

Both exact instruct IDs are supported; the suffix does not contain `-Instruct`. Do not substitute `-Base`.

| Together API ID | SFT maximum sequence | LoRA packed batch min/max | Default/max rank |
|---|---:|---:|---:|
| `Qwen/Qwen3.5-4B` | 131,072 | 8/8 | 64/128 |
| `Qwen/Qwen3.5-9B` | 65,536 | 8/8 | 64/128 |

Both support full SFT too. Use text only, freeze vision, recheck model limits before spending. If availability changes, stop. Nearby supported Qwen3.5-2B/27B are alternatives requiring a new model decision, not silent substitutions. [Model catalog](https://docs.together.ai/docs/fine-tuning/supported-models).

BYOM is supported through `from_hf_model`, paired with a matching catalog training template: compatible CausalLM under 100B, safetensors, no custom remote code, Transformers <=5.10, public HF repository or read token. Pin `hf_model_revision`. This is not unrestricted arbitrary architecture upload and is unnecessary here. [BYOM](https://docs.together.ai/docs/fine-tuning/byom).

### Sequence and hyperparameters

Operator verifies existing local baselines first. Run pilot 4B, full 4B, then full 9B. This preserves the existing 4B-first tier rule. Full jobs start fresh from original instruct bases, not the pilot. One conditional retry per full model; no parameter sweep.

| Control | Pilot 4B | Full 4B and 9B | Reason |
|---|---|---|---|
| Training examples | 1,998, approximately 2k | 20,004 | Small compatibility pilot, then frozen train |
| Epochs | 1 | 3 maximum | Bounded spend |
| Validation | existing 2,496 val | same val | Statement groups stay frozen |
| `max_seq_length` | 8192 | 8192 | All measured examples fit |
| `packing` | true | true | Avoid padded billing |
| `batch_size` / `gradient_accumulation_steps` | 8 / 1 | 8 / 1 | Published limits; batch means packed windows |
| `learning_rate` | 1e-5 | 1e-5 | Conservative Together quickstart starting point |
| Rank / alpha / dropout | 32 / 64 / 0.05 | 32 / 64 / 0.05 | Moderate capacity and regularization |
| Target modules | all-linear | all-linear | Log resolved provider allowlist |
| `warmup_ratio` | .03 | .03 | Brief stabilization |
| `train_on_inputs` | auto | auto | Verify assistant-only masking in preview |
| `n_evals` | 1 | 3 | Bounded validation cost |
| `n_checkpoints` | 1 | 3 | Pilot final; full checkpoint comparison |
| `random_seed` | 20261029 | 20261029 | Auditability, not bitwise reproducibility |
| Weight decay / gradient norm | 0 / 1 | 0 / 1 | Explicit conservative defaults |

Scheduler and early-stopping patience/min_delta/warmup evaluations are available. Initially set `early_stopping_enabled=false`; three validation-loss observations do not establish domain success. Log resolved scheduler, optimizer and precision; do not describe unverified provider precision as QLoRA/BF16. [Create API](https://docs.together.ai/reference/post-fine-tunes), [LoRA settings](https://docs.together.ai/docs/fine-tuning/lora-vs-full), [quickstart](https://docs.together.ai/docs/fine-tuning/quickstart).

Pilot measurement uses 333 six-example bundles: sort train bundle ordinal `g` by SHA256 of UTF-8 `20261029:{g}`, take first 333, retain all six examples. Research reconstructed all 20,004 train messages from the five published batch examples and splits.json: exact parsed-message equality with export, 3,334 distinct statements, every six-row bundle one statement, pilot 333 distinct statements. Preflight must repeat this source binding before upload. Messages-only exports lack IDs; adjacency alone is not acceptable leakage evidence. If it fails, stop, reconstruct groups, remeasure and requote. Prefer stratified group sampling by language/format/layout after source mapping; membership changes invalidate the pilot estimate.

Pilot go: downloaded artifact loads offline, template/masking correct, zero truncation/nonfinite loss, local validation extraction improves >=.02 absolute over matched 4B baseline, row recall/precision do not regress, strict JSON >=.99 and hallucination <=.001 with available denominator. Record statement-clustered uncertainty. Pilot need not meet full targets. If uncertainty prevents a decision, inspect validation errors rather than automatically buying full jobs.

Select full checkpoint by local validation extraction macro score subject to row/JSON/hallucination gates, then validation loss, then earliest checkpoint. Checkpoints need not align exactly with epoch ends: use returned steps. Evaluate selected checkpoint once on final frozen tests; never select using final-test scores.

Final acceptance: 9B extraction >=.86, LLM category L3 >=.79; 4B extraction >=.81, LLM category >=.71. Both: row recall/precision >=.98, hallucination <=.001, strict JSON >=.99, unseen-layout gap <=.03. Missing/invalid outputs remain misses; null hallucination is unavailable, not zero. Compare matched core/full subsets with statement-clustered confidence intervals; the target report warns some baseline rescoring is pending. Synthetic Tier A is development evidence. Shipping 9B additionally requires a clear gain over 4B on operator-reviewed real holdouts evaluated independently offline.

Cancel for nonfinite loss or discovered template/masking corruption. Pilot failure stops the sequence. On target miss diagnose validation first: bad labels/sign omissions -> training-only fictional data repair and independent review; template/schema problems -> conversion/runtime fix; train good/val poor -> fewer epochs/capacity; clean labels with both poor -> consider rank64 or LR adjustment in the single retry. Do not derive fixes from final holdout errors. A test-informed holdout becomes development data and needs replacement. No third attempt. Retry budget assumes same-sized data, fresh base and three epochs; augmentation requires a new count/budget.

## 3. Data supply and precise future CLI specification

Pipeline: export -> convert -> preflight -> upload -> verify -> quote/preview -> approve launch -> monitor -> download -> verify hashes -> local evaluation. **Do not implement during this research task.**

Together conversational JSONL is one `messages` object per line, with role/content messages, e.g. system instruction, user fictional evidence, assistant JSON string. Preserve actual export messages unchanged, Unicode and money strings intact; never pre-render the template into content. Default chat loss is assistant-only; prompt tokens still enter billing. Files accept JSONL/Parquet up to 100 GB. Train is 96,882,763 bytes; val 12,064,556. [Format, masking and ingestion](https://docs.together.ai/docs/fine-tuning/data-preparation).

Implement optional `src/finlab/train/together.py`, lazy SDK import and no service framework. Wrapper commands (not currently installed):

```powershell
finlab train together prepare --source F:/projects/finance-models-data/synthetic/llm-v4-full --run-dir F:/projects/finance-models-data/training/together-20261029 --pilot-groups 333 --seed 20261029
finlab train together preflight --run-dir F:/projects/finance-models-data/training/together-20261029
finlab train together upload --run-dir F:/projects/finance-models-data/training/together-20261029 --execute-upload
finlab train together verify --run-dir F:/projects/finance-models-data/training/together-20261029
finlab train together quote --run-dir F:/projects/finance-models-data/training/together-20261029 --job pilot-4b
finlab train together launch --run-dir F:/projects/finance-models-data/training/together-20261029 --job pilot-4b --usd-cap 185
finlab train together launch --run-dir F:/projects/finance-models-data/training/together-20261029 --job pilot-4b --usd-cap 185 --approve-spend
finlab train together monitor --run-dir F:/projects/finance-models-data/training/together-20261029 --job pilot-4b --resume
finlab train together download --run-dir F:/projects/finance-models-data/training/together-20261029 --job pilot-4b --checkpoint adapter
finlab train together verify-download --run-dir F:/projects/finance-models-data/training/together-20261029 --job pilot-4b
finlab train together cancel --run-dir F:/projects/finance-models-data/training/together-20261029 --job pilot-4b --execute-cancel
```

Named jobs: pilot-4b, full-4b, full-9b, retry-4b, retry-9b. All mutations dry-run by default. Upload requires `--execute-upload` and a manifest-bound fictional-only attestation. Billable creation/deployment also requires `--approve-spend`; never automate accounts, credit purchase, W&B or HF publication. Quote/monitor/verify authenticated calls are only for later operator execution.

Preflight requirements:

- Resolve before opening, reject case-insensitive substring `private`, `C:/Users/humza/Documents/Statements`, UNC paths, junction/symlink/reparse escapes and inputs outside exact synthetic allowlist. Never discover unrelated drives. Require READY lineage and operator fictionality attestation; a path alone is insufficient. No original/private PDFs, real OCR, secrets or arbitrary linked files/URLs.
- Hash READY/export/splits/source files before conversion; stream strict UTF-8, reject duplicate JSON keys, NaN, role-order errors, missing/empty assistant or ambiguous competing format keys. Limits: 2 MB/line, 100 MB/source file for this release, 30k total rows, four tokenizer threads. A larger release needs explicit revised limits.
- Recover statement/account/parent/derivative mapping into a local sidecar before removing metadata from uploads. Check group isolation across splits and benchmark scored IDs. Shared seen-layout families are intentional; unseen layouts must remain isolated. Benchmark train few-shots are declared prompts, not scored holdouts.
- Exact canonical-chat hashes, normalized input fingerprints, conflicting-label and parent checks across splits. Cross-split collision fails. Review near-duplicate clusters and same-split duplicates; preserve legitimate repeated transaction rows. Hash checks alone do not prove absence of semantic leakage.
- Both pinned tokenizers, no generation prompt, thinking disabled, no silent truncation/drop; fail any >8192. Verify remote preview template/assistant mask. Reject quote >10% above local token projection pending investigation.
- Produce immutable converted JSONL, source-ID and pilot-membership sidecars, request configs, preflight report, `manifest.json` and `SHA256SUMS`, recording bytes/lines, code/schema/tokenizer/conversion versions. Atomic writes and OS lock. Any changed byte invalidates remote IDs/quote/approval.

Ledger: single coordinator, OS lock, SQLite `ledger.sqlite` plus append-only redacted `events.jsonl` in run-dir. Tables: runs(manifest hash, versions, cap), files(hash/bytes/lines/remote ID/status), jobs(unique config hash, intent ID, remote ID/state/reserved/actual charge/checkpoints), events(UTC/action/response hash), artifacts(type/step/hash/bytes/base identity). Store USD Decimal strings or integer microdollars. Campaign ceiling **$185 pre-tax**, pilot reservation $5, each full/retry reservation $41, eval <=$11, unknown storage/download reserve $5, all subject to aggregate ceiling. Reserve complete quoted cost plus 10% before submission. Do not reset budget on resume.

Persist intent before POST. Unknown create response -> list/retrieve and reconcile unique suffix/config; ambiguity blocks retry. Never blindly repeat create. Resume monitor/download creates no job. `from_checkpoint` is a new billed continuation requiring new approval. Log all four adapter settings; changed LoRA settings can trigger merging rather than adapter continuation.

Files flow: `client.files.upload(file=..., purpose="fine-tune")`, then retrieve returned ID until `processing_status=COMPLETED`, `validation_report.valid=true`; INVALID_FORMAT/FAILED abort. Verify metadata bytes and validation `nlines` against manifest and bind remote ID to hash. If remote metadata cannot establish identity, retrieve contents and compare SHA256. HTTP200 alone is insufficient. [Files workflow](https://docs.together.ai/docs/fine-tuning/quickstart).

Use Python SDK v2 (`together>=2`, pin exact selected version in optional dependency and uv.lock). Current CLI is `tg` from `together[cli]`, >=3 for deployment. Verify installed schemas: create/estimate use `training_method={"method":"sft","train_on_inputs":"auto"}` and `training_type={"type":"Lora","lora_r":32,"lora_alpha":64,"lora_dropout":0.05,"lora_trainable_modules":"all-linear"}` plus table controls. Never silently omit rejected parameters. Useful commands: `tg fine-tuning model-limits`, `create`, `retrieve`, `list-events`, `list-checkpoints`, `download`.

Key specification: operator creates `C:/Users/humza/.finlab-secrets/together.key` by local secret prompt, same pattern as openrouter.key; never read existing key contents. Remove ACL inheritance, grant only current Windows user SID FullControl, verify no broad ACEs. Never put key in chat, command literal, logs, Git or permanent environment. Wrapper reads one trimmed UTF-8 line directly into `Together(api_key=...)`, scrubs headers/signed URLs and never logs credential path/content. Keep API wrapper native Windows; WSL does not automatically preserve NTFS ACL protection. No key file created/read in this task.

Lifecycle: pending/queued/running/compressing/uploading/completed, or cancel_requested/cancelled/error. Poll retrieve/events every 60s with bounded HTTP timeout/retries and 48h monitor deadline. Deadline/terminal disconnect does not cancel remote work: explicit cancel, then confirm terminal state. Cancelled/early-stopped jobs bill completed steps; failed jobs are documented fully refunded, but retain reservation until settled. Conservatively retain $4 minimum exposure for cancellation. [Job billing](https://docs.together.ai/docs/fine-tuning/pricing).

Official MCP exists for **docs lookup**, `https://docs.together.ai/mcp`; optional command `claude mcp add --transport http TogetherAIDocs https://docs.together.ai/mcp`. No official job-management MCP or fine-tuning completion webhook contract verified; use polling/events. [Agent setup](https://docs.together.ai/docs/agent-skills), [monitoring](https://docs.together.ai/docs/fine-tuning/monitoring).

Download adapter and selected merged weights: `client.fine_tuning.content(ft_id=..., checkpoint="adapter" or "merged").write_to_file(...)`. `checkpoint_step` overrides type; verify actual returned artifact. Archive is `.tar.zst`, HF-style weights/config/tokenizer; docs illustrate `pytorch_model.bin`, so safetensors-only output is not guaranteed. Adapter needs exact base; merged is self-contained. No GGUF promise. Bound download/extraction to 40 GiB/model, reserve 80 GiB disk; reject absolute/traversal/link entries and custom code/pickle execution. Hash archive and extracted files, record base/tokenizer/module identity, compare provider checksum if available; otherwise disclose local hashes verify post-receipt integrity, not independent authenticity. Offline load and fictional smoke before deletion. Local merge/quantization/runtime conversion is separately reviewed, important for 12 GB VRAM. [Downloads](https://docs.together.ai/docs/fine-tuning/deployment), [download API](https://docs.together.ai/reference/get-finetune-download).

## 4. Exact measurements and cost estimates

Measured 2026-10-29 with Python3.12.14, transformers5.21.0, tokenizers0.23.3, huggingface-hub2.3.0, Jinja2 3.1.6 in TEMP/finlab-together-research/venv. Download allowlist: tokenizer*, chat_template*, special_tokens_map.json, added_tokens.json; no model weights. Both downloaded templates/tokenizer assets are byte-identical. Revisions: 4B `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`; 9B `c202236235762e1c871ad0ccb60c8ee5ba337b9a`.

| Split (both models) | Examples | Tokens/epoch | p95 nearest-rank | Maximum | >8192 | >model SFT maximum |
|---|---:|---:|---:|---:|---:|---:|
| train | 20,004 | 31,944,149 | 3,137 | 4,909 | 0 | 0 |
| val | 2,496 | 3,980,419 | 3,132 | 4,824 | 0 | 0 |
| measured pilot | 1,998 | 3,281,901 | 3,204 | 4,845 | 0 | 0 |

Three train epochs=95,832,447 tokens, versus prior approximate80,347,566 (+19.27%). Three full validation passes add11,941,257; total107,773,704. Prior $27.32/model omitted actual tokenizer/template and validation. Train-only new cost=$32.58303198; validation=$4.06002738.

Source train SHA256 `640e0394f929a2626a7470ab3b236f7dbca3d75b76994b06e10e38b192ff594f`; val `1ec5c1c5860aed0f806e474f6411a4bbf63c1d7b99acfbf819bdeb70785a1c98`. Tokenizer.json SHA256 `5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42`; chat_template.jinja `a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715`; tokenizer_config.json `316230d6a809701f4db5ea8f8fc862bc3a6f3229c937c174e674ff3ca0a64ac8`.

Reproduce in an isolated TEMP environment with those versions, snapshot_download the pinned HF revisions with the allowlist above, then AutoTokenizer.from_pretrained(local_dir, local_files_only=True). For every parsed row use:
```python
encoded = tok.apply_chat_template(row["messages"], tokenize=True,
    add_generation_prompt=False, enable_thinking=False)
ids = encoded["input_ids"] if isinstance(encoded, dict) or hasattr(encoded, "keys") else encoded
length = len(ids)
```
Sum lengths; p95 is sorted_lengths[ceil(.95*n)-1]. Pilot zero-based selected row indices are flattened in hash-ranked bundle order, with each bundle's six indices ascending. SHA256 of compact JSON list is `2ec5d49a74bda72e907dac5c90108d6b32632ec82b9a253990b2f98b59ae95c2`. Measurements do not include test/holdout tokenization; those files are never training inputs. HF tokenizer sources: [4B](https://huggingface.co/Qwen/Qwen3.5-4B/tree/851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a), [9B](https://huggingface.co/Qwen/Qwen3.5-9B/tree/c202236235762e1c871ad0ccb60c8ee5ba337b9a).


### Rate card and billing assumptions

Official pages checked 2026-10-29. Current canonical pricing is **per model**, not universal size tiers. Qwen4B/9B SFT LoRA=$0.34/M, full=$0.38/M; $4 minimum/job. Larger representative models: Qwen27B=$1.05/$1.16, Llama70B=$2.03/$2.24 (LoRA/full). Cached old generic tiers (<=16B .48/.54, 17â€“69B1.50/1.65,70â€“100B2.90/3.20) conflict with today's page; do not use them. Full tuning is not selected. [Live pricing](https://www.together.ai/pricing).

Formula `max(4, rate*(epochs*T+n_evals*V)/1e6)`, whole templated conversations including masked prompts. Packing=true. With packing=false training billing uses rows*max_seq_length. Provider tokenization may differ by EOS/thinking/base revision; **these are exact local counts and arithmetic, not a guaranteed invoice**. Remote quote/preview mandatory. [Token accounting](https://docs.together.ai/docs/fine-tuning/pricing), [billing explanation](https://support.together.ai/articles/7922061943-fine-tuning-pricing).

| Job/item | Exact inputs | USD usage estimate |
|---|---|---:|
| Pilot4B | max(4,.34*(3,281,901+3,980,419)/1M) | **4.00000000** |
| Full9B | .34*(3*31,944,149+3*3,980,419)/1M | **36.64305936** |
| Full4B | same | **36.64305936** |
| One retry9B | same-size3epochs/3evals | **36.64305936** |
| One retry4B | same | **36.64305936** |
| Optional dedicated eval | 2*1ready-hour*$5.49 | **10.98000000** |
| Files/storage/download | no verified separate tariff; contingency | **0 expected / 5 reserve** |
| Local categorizer/classifier | no cloud calls | **0 USD**, CAD electricity below |

Minimum cash/usage scenario: stop after pilot, usage$4, initial credits purchase at least$5; unspent$1 is not a fee. Successful no-retry campaign with one epoch/full job and one eval each would be$28.42870624, but is only a sensitivity scenario, not the selected recipe.

**Expected selected campaign (pilot+two full jobs, local eval): USD77.28611872 ($77.29).**
**Retry scenario (pilot+both full jobs+one retry each): USD150.57223744.**
**Bounded worst planning envelope: USD181.609461184 ($181.61)** =1.10*150.57223744 +10.98 optional dedicated eval +5 storage/download contingency. This assumes every token-billed job at most10% over projection, same-sized retry files, and endpoint shutdown on schedule. **Approve campaign ceiling$185 pre-tax**; anything larger requires a new explicit budget. Not an unconditional worst invoice: taxes, unknown tariffs, endpoint failure to stop, larger datasets or unauthorized extra jobs are outside the assumptions. No credits purchased or charges incurred here.


Separate file/checkpoint storage and fine-tune download tariff: not verified in published docs. $0 expected, **$5 contingency, not a guarantee of free service**; operator confirms before launch. Managed shared filesystem is a different product at$0.16/GiB-month;100GiB=$16/month and is unnecessary. Do not provision it or apply its zero-egress claim to fine-tune downloads. [Managed storage](https://www.together.ai/managed-storage).

Serverless LoRA/Multi-LoRA is discontinued. Optional fictional adapter eval uses local inference or dedicated hardware: H100=$5.49/ready replica-hour; B200=$8.99. One H100 ready-hour/model=$10.98 total;30min/model=$5.49. Check compatible profiles and quota first; one replica, independent shutdown guard, max one ready-hour/model. Confirm STOPPED/zero replicas; shutdown delay means this is a scenario, not an unconditional bill ceiling. Unmodified Qwen9B serverless is$.17 input/$.25 output perM:2M input+.5M output=$.465, but does not evaluate our adapter. [LoRA serving](https://docs.together.ai/docs/fine-tuning/lora-vs-full), [DMI rates](https://docs.together.ai/docs/dedicated-endpoints/pricing).

Credits: minimum purchase$5, prepaid, no free trial, sufficient balance needed. Disable auto-recharge. Credit purchases are cash prepayment, not additional consumed usage. Taxes/FX/card fees remain account-specific and unverified; no specific applicable percentage/processing fee was found on checked public pricing/terms. Totals exclude them; inspect checkout before purchase, never assume exemption. [Credit packs](https://support.together.ai/articles/6180701933-what-are-credit-packs), [billing](https://support.together.ai/articles/1862638756-changes-to-free-tier-and-billing-july-2025), [terms](https://www.together.ai/terms-of-service).

### Local categorizer and classifier costs

Categorizer-v4.5 READY supersedes CATV45_NOTES.md's pending review:1,226,396 total rows; source notes863,505 train/105,259val, remainder holdouts/control. READY review WRONG1.3%,MINOR9.3%, relaxed10% minor bar disclosed. Do not train all1.23M or substitute later v4.6/v4.7.

Prior design: train-only lookup, char3â€“5 TF-IDF20k features, liblinear one-vs-rest, four native threads; baseline120k train/10k evaluation per split, no saved production model. `experiments/real-extract/categorize.py` orchestrates localmodel.classify; it is not evidence of a trained neural categorizer. User now requests a separate small local model. Preserve lookup/confidence/ask-user behavior: character patterns cannot establish unseen brand semantics.

Full linear CPU fit estimate0.5â€“4h, expected2h. Conditional small multilingual encoder on3080Ti:863,505*3=2,590,515 row-passes, batch32, <=128tokens, mixed precision. Assumed100/250/600rows/s plus20% eval/save ->8.635/3.454/1.439h. Reserve2/4/10h min/expected/worst including setup, plus linear=.5/2/4h ->2.5/6/14h total. **Unmeasured**, not hardware benchmarks. First measure10k TRAIN-only rows, RSS/VRAM/throughput and extrapolate; encoder architecture/fit requires separate selection. Windows/WSL CUDA setup/download time not established.

Hydro-QuÃ©bec RateD effective April1,2026: CAD.07065/kWh first40kWh/day, CAD.11142 thereafter. At assumed400W, categorizer electricity minimum2.5h*.4*.07065=CAD.070650; expected6h*.4*.11142=CAD.267408; worst14h*.4*.11142=CAD.623952. Fixed46.154cents/day already payable excluded; taxes/depreciation excluded. Actual household marginal tier unknown. [Official RateD](https://www.hydroquebec.com/residential/customer-space/rates/rate-d-billing.html).

A separate **classifier exists: transfer/card-payment/duplicate matcher**, not document type. docs/models.md reports v3.1 F1.997 historically, not remeasured. `experiments/statement-trial/smoke_train_match.py` implements LightGBM160trees, LR.05,15leaves, depth6,twoCPUthreads, DictVectorizer and inference-visible pair features; writes matcher-v6.joblib. Verify artifact/hash/contract locally before reuse. Do not run legacy script blindly: it embeds Linux/root assumptions. No new document-type neural model justified: deterministic PDF/CSV/capture routing plus unknown/abstain is minimum. Incremental cloud/model training expense$0 if reuse. Optional rebuild.25â€“1h, expected.5h CPU, electricity CAD.007065/.022284/.044568.

Combined local electricity min/expected/worst CAD.077715/.289692/.668520. Cloud totals are USD: do not numerically add CAD and USD. All-in expression is cloudUSD + localCAD + applicable taxes/FX. Local LLM eval electricity extra=`.4*hours*tariff`CAD; no measured duration available.

## 5. Runbook â€” command, expected result, approval

Future wrapper commands require Step 1; they are not claimed to exist. Existing benchmark commands require verified local servers/registry entries. Execute none as part of this research task.

1. **Implement wrapper, no spend.** Ask Claude to implement section 3 exactly, optional dependencies, no new tests, no paid calls. Run `finlab train together --help`. Expected documented subcommands/safe defaults. Review concrete diff, guards and SDK schema before network mutation.
2. **Freeze data, no spend.** Run prepare/preflight commands above. Expected READY/hash matches,20004train/2496val/1998pilot, source-ID sidecar, no leakage/length violations. Inspect ten fictional conversions; failure blocks upload.
3. **Baseline locally.** Operator verifies baseline hashes/matched subsets; private baseline handled independently outside this task. Fictional example: `finlab bench run --model qwen3.5-4b-instruct --set core300 --usd-cap 0`, then `finlab bench score` and `finlab bench report`. Expected verified loopback runtime and scores. No private output enters chat/repo.
4. **SPEND: operator account/credits.** Create account manually, buy first approved >=$5 tranche, disable recharge, secure together.key through local prompt; verify ACL using Get-Acl locally. Expected key protected, no secret logs. Buying credits launches no job.
5. **Upload fictional pilot/val.** Run upload --execute-upload, then verify. Expected bound remote IDs, exact bytes/nlines, COMPLETED/valid. No tests uploaded.
6. **Quote/preview, no job.** Run quote --job pilot-4b; `tg fine-tuning model-limits Qwen/Qwen3.5-4B`. Use SDK estimate_price and tokenized preview with exact config. Expected <=$5 reservation, correct masking/template. Approve concrete config hash.
7. **SPEND: pilot.** Launch dry-run first, then --approve-spend. Expected exactly one ft-ID/reservation. Timeout -> reconcile, never blindly resubmit.
8. **Monitor/download.** Run monitor --resume; diagnostic `tg fine-tuning retrieve <JOB_ID>`, list-events/list-checkpoints. Download adapter and merged type, verify-download. Expected completed, hashes and safe archive. Ctrl-C does not cancel remote job.
9. **Local pilot gate.** Prepare reviewed local merge/quantization and distinct pilot-4b registry identity. Score a separate validation set with bench scorer/prompt contract; core300 only declared development smoke. Expected section 2 gates; failure stops here. Record charge, never call download success model-quality success.
10. **SPEND: full 4B.** Upload/verify full train, retain valID, quote --job full-4b, dry-run then approve. Expected <=$41 reservation and aggregate cap. Download checkpoints and select on val.
11. **SPEND: full 9B.** Repeat model-limits/preview/quote/dry-run/approve for full-9b, fresh original base. No automatic chained submission. Same checkpoint selection policy.
12. **Frozen fictional eval locally.** Register distinct ft-4b/ft-9b identities. `finlab bench run --model ft-4b --set full --usd-cap 0`, repeat ft-9b; cat uses the existing checksum-pinned 1k subset configuration from bench guide, not silently all rows. Score/report target/gate table, denominators, clustered CIs and incomplete flags. Operator alone handles private TierB offline.
13. **Local categorizer.** Ask Claude to implement bounded train-only linear fit plus optional encoder trainer described above, hashes/calibration on val, metrics per unseen-city/chain/FR-QC/control. Run its help/dry-run first; no invented current trainer command promised. Expected local saved model and throughput/energy receipt, confidence and coverage disclosed.
14. **SPEND: conditional retry, once/model.** Review validation diagnosis, revised fictional train labels/config; remeasure/requote. Launch retry-4b/retry-9b only with fresh approval and remaining$185 cap. Larger dataset/new model requires revised plan.
15. **Optional SPEND: dedicated fictional eval.** Prefer local. Check `tg models configs <BASE_MODEL>`, quote one H100 replica, cap 1 ready-hour/model, independent shutdown guard. Delete with `tg endpoints rm <ENDPOINT_ID> --force`; confirm zero billable replicas. No private data.
16. **Close.** Verify local artifacts/offline load, reconcile charges/refunds, stop endpoints, delete uploaded files/jobs only after retention decision, revoke key if desired. Append training results below without editing pre-registered goals. Commit only separately authorized documents, no datasets/secrets.

## 6. Open questions, risks and acceptance gates

- Provider base/template revision and thinking markers require preview confirmation. Exact local counts are not an invoice.
- Pilot grouping was reconstructed successfully; sampling is hash-uniform over whole statements, not explicitly stratified. Preflight must report stratum coverage and remeasure any resampled pilot.
- LLM category/task coverage is insufficiently targeted. Do not buy retries merely because unrelated category accuracy misses.
- Synthetic TierA overstates private generalization; READY is not universal human gold or bank support.
- Local encoder choice/12GB fit, linear RAM/convergence, eval duration and conversion compatibility unmeasured; stop rather than unlimited swapping.
- Files/download tariff, quota, tax/FX and queue timing require operator confirmation. Ledger is not a provider-enforced account cap.
- No official fine-tuning webhook/job MCP verified; asynchronous cancellation and endpoint shutdown remain operator responsibilities.
- This is a research sub-agent document for Claude's subsequent review. Trailer is not independent review evidence; no implementation review claimed.

Deliverable acceptance: one pushed plan with reproducible counts, arithmetic, official sources, guards, runbook and explicit unknowns. No trainer, dataset release, private review or quality result delivered.

## 7. Results of research

Permitted fictional train/val tokenized on Desktop with tokenizer files only under TEMP, no weights. Initial measurement wrapper counted a mapping's keys; that output was rejected, then corrected to count input_ids and rerun both models. Only corrected results above are used. No paid calls/account/job/upload/training/private reads, test suite or independent model-quality validation occurred.

## 8. Expected versus actual

| Item | Expected | Research actual | Verdict |
|---|---|---|---|
| Both instruct bases eligible | LoRA SFT | Both documented | Verified docs |
| Review status | READY | READY inspected | Stale pending claim corrected |
| Replace approximate token count | Actual Qwen templates | Both tokenizers measured | Local measurement only |
| Pilot/full quality | Section2 thresholds | Training unrun | Pending |
| Downloads/offline compatibility | Artifacts load | No trained artifact exists | Pending |
| Research cloud spend | Zero | No paid call | $0 |

## 9. Deviations and follow-ups

Template headings adapted to requested job/data/cost/runbook structure. Only this plan is committed; sibling reports/journal/model-strategy left untouched under explicit scope. Later operator appends actual training results and expected-vs-actual comparison; research is not runtime validation. No new tests or full-project validation performed.
