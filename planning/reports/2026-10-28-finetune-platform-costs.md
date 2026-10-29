# Qwen3.5 fine-tuning platform costs

Checked **2026-10-28**, USD before taxes, FX, operator time and deployment. Research only: no uploads, accounts, sign-ins, installations or jobs. Only fictional metadata and read-only hardware inventory were inspected; no private statements. Left uncommitted.

## Executive summary

- Train the **1,226,396-row categorizer locally** as a small classifier. The PC has a **12 GB RTX 3080 Ti**, Ryzen 9 5900X and approximately **64 GB RAM**.
- The LLM export has **40,165,750 tokens across 30,000 examples including holdouts**. Train only 20,004 training examples: proportional estimate **26.78M tokens/epoch**, **80.35M over three epochs**. Exact train-only Qwen counts are missing.
- Lowest marginal-cash plan: categorizer locally, **4B QLoRA pilot locally**, **9B on RunPod L40S**. Local 8k training fit is unverified; never silently shorten context.
- Together is the strongest verified managed candidate: both models, long context, downloadable artifacts; nominal three-epoch LoRA **$27.32/model** before validation/tokenizer differences. Rental cost ranges overlap this.
- Reserve **$45–110 cloud cash plus electricity** for the split plan, or **$80–130** for managed training of both. These are planning estimates, not measured training results.

## Token math

Input: `F:/projects/finance-models-data/synthetic/llm-v4-full/export/manifest.json`. Tokenizer `cl100k_base`; train 20,004, validation 2,496, test 2,496, unseen-layout test 5,004. Status `partial_export_ready_review_pending`; independent review pending despite `training_export_ready: true`.

| Scope | Tokens/epoch | Two epochs | Three epochs |
| --- | ---: | ---: | ---: |
| Entire export, exact manifest arithmetic; includes holdouts | 40,165,750 | 80,331,500 | 120,497,250 |
| Train split, proportional estimate only | 26,782,522.1 | 53,565,044.2 | 80,347,566.3 |

Train estimate = `40,165,750 × 20,004 / 30,000`. Overall mean 1,338.86; median 959; p95 2,803; maximum 4,076 tokens/example. Split lengths can differ. JSONL records were not retokenized. Preserve frozen holdouts; do not train the whole export.

| Rate/M | Train estimate: 2 / 3 epochs per model | Whole-export arithmetic: 2 / 3 epochs |
| --- | --- | --- |
| $0.34 | $18.21 / $27.32 | $27.31 / $40.97 |
| $0.50 | $26.78 / $40.17 | $40.17 / $60.25 |

Qwen tokenization, chat controls, reasoning rendering, padding and validation can alter bills. Use **0.8–1.3×** token sensitivity, explicitly not a measured conversion. Together bills validation too: proportional estimate 3.342M tokens/pass, ~$1.14/pass at $0.34/M. Exact train tokens require subsequent local tokenization with the pinned Qwen template.

## Ranked comparison

Practical ranking for equivalent quality **within the same training method**. Overlapping ranges prevent a strict dollar ordering. GPU costs use train-only 80.35M tokens plus 20% runtime overhead. All prices checked on the report date; unknowns are **unverified**.

| Rank | Platform/hardware | Current public price | 4B three epochs: hours / compute cost | 9B three epochs: hours / compute cost | Offline artifacts |
| --- | --- | --- | --- | --- | --- |
| 1 conditional | Local 3080 Ti QLoRA | No rental; electricity tariff unverified | 67–179 / electricity; 8k fit unverified | Reliable 8k fit/time unverified | Own adapter/merged files |
| 2 | RunPod Pod L40S 48 GB | $1.09/GPU-h | 11.9–29.8 / **$13–32** | 22.3–55.8 / **$24–61** | Yes, own trainer files |
| 3 | Together LoRA | $0.34/M; $4 minimum/job | **$27.32**; 4–24 h allowance, unverified | **$27.32**; 8–48 h allowance, unverified | Yes, adapter/merged download |
| 4 | Modal L40S | $0.000542/s = $1.9512/h plus CPU/RAM | 11.9–29.8 / **$23–58** GPU only | 22.3–55.8 / **$44–109** GPU only | Yes, persist/download |
| 5 | HF Jobs A100 80 GB | $2.50/h, minute billing | 8.9–22.3 / **$22–56** | 16.7–38.3 / **$42–96** | Yes, save outside ephemeral disk |
| 6 | Lambda single A100 40 GB | $1.99/h, minute billing | 8.9–22.3 / **$18–44** | 16.7–38.3 / **$33–76** | Yes, own files |
| 7 | RunPod Serverless L40-class | $1.75/h equivalent, per second | 11.9–29.8 / **$21–52** | 22.3–55.8 / **$39–98** | Yes with persistence/export code |
| Conditional | Fireworks managed LoRA | Generic ≤16B $0.50/M | Conditional **$40.17**, time unverified | Conditional **$40.17**, time unverified | General export yes; exact eligibility unverified |
| Unranked | Vast.ai | Exact usable quote **unverified** | L40S 11.9–29.8 h × quote | L40S 22.3–55.8 h × quote | Yes, own files |
| Unranked | Colab Pro/PAYG | Subscription and GPU CU rates **unverified** | A100 scenario 8.9–22.3 h; cost unverified | A100 scenario 16.7–38.3 h; cost unverified | Yes, save before expiry |
| Excluded | OpenPipe; Predibase | Current offer **unverified** | Support/cost/time unverified | Support/cost/time unverified | Hard fail pending verified export/support |

HF ranks above Lambda for 80 GB memory margin, not lower price; 40 GB can force smaller batches. Together can beat RunPod for slower 9B runs. Modal credits may reverse first-run cash order. Vast might be cheapest, but no verified offer supports ranking it first.

## Throughput assumptions

**Estimates, not measured Qwen3.5 benchmarks.** Single GPU; text-only, frozen vision tower; four-bit NF4 QLoRA, rank 32; checkpointing; microbatch 1–2 plus accumulation; safe packing; maximum 8,192, typical examples ~1.3k tokens. Effective nonpadding training tokens include prompt and completion; inference decode rates are irrelevant.

| GPU | 4B tokens/s assumed | 9B tokens/s assumed | Three-epoch hours, 4B / 9B, with overhead |
| --- | ---: | ---: | --- |
| RTX 4090 24 GB | 600–1,500 | 250–700 | 17.9–44.6 / 38.3–107.1 |
| L40S 48 GB | 900–2,250 | 480–1,200 | 11.9–29.8 / 22.3–55.8 |
| A100 40/80 GB | 1,200–3,000 | 700–1,600 | 8.9–22.3 / 16.7–38.3 |
| H100 SXM 80 GB | 2,000–5,000 | 1,200–3,000 | 5.4–13.4 / 8.9–22.3 |
| Local 3080 Ti | 150–400 conditional | Unverified at 8k | 67–179 / unverified |

Formula `80,347,566 / tokens_per_second / 3600 × 1.20`. Two epochs use two thirds of training time, with fixed setup still due. Queueing, failures, unoptimized recurrent kernels, padding/offloading can exceed these envelopes. Managed times are speculative allowances, not SLAs.

Benchmark context: [Unsloth Mistral benchmark](https://unsloth.ai/blog/mistral-benchmark) covers A100 on another architecture; [LoRA performance exploration](https://lca.ece.utexas.edu/pubs/icpe25_Bagus.pdf) studies H100/A100/L40. Neither establishes these Qwen3.5 rates. [Unsloth Qwen3.5 guide](https://unsloth.ai/docs/models/qwen3.5/fine-tune) supplies relative improvements, not a matching absolute benchmark. No directly comparable 4B/9B 8k QLoRA benchmark across these four GPUs was verified.

## Per-platform evidence and terms

All links checked **2026-10-28**. List rates do not guarantee inventory/account access.

### Together AI

Exact IDs **`Qwen/Qwen3.5-4B`**, **`Qwen/Qwen3.5-9B`**. [Model table](https://docs.together.ai/docs/fine-tuning/supported-models): LoRA/full; rank default/max 64/128; SFT context 131,072 / 65,536 respectively. Epoch, sequence and evaluation controls exist. [Pricing](https://www.together.ai/pricing): LoRA $0.34/M, full $0.38/M, $4/job minimum; full three-epoch estimate $30.53/model. No subscription needed; credit purchase floor unverified.

[Overview](https://docs.together.ai/docs/fine-tuning/overview) and [guide](https://www.together.ai/blog/how-to-fine-tune-llms) document adapter/merged download. Base training precision/quantization unverified: confirm before BF16 comparisons. [Privacy](https://www.together.ai/privacy): no customer-data training without opt-in; training-file deletion and ZDR controls. Exact training/backups deletion SLA unverified. Batch retention does not establish fine-tuning retention. Validation costs extra.

### Fireworks AI

[Managed SFT](https://docs.fireworks.ai/fine-tuning/fine-tuning-models) supports LoRA/full and configurable training. [Pricing](https://fireworks.ai/pricing): ≤16B LoRA $0.50/M, full $1/M (conditional full cost $80.35/model). [Current matrix](https://docs.fireworks.ai/fine-tuning/models) did not expose exact requested-model eligibility in fetched content. Intended bases are the exact Qwen IDs above; current training API IDs **unverified**. Inference availability or Supports LoRA does not prove Tunable status.

[Product](https://fireworks.ai/product/training) documents downloading adapter/base weights for outside serving. Exact-model eligibility, ≥8k, rank limits, precision, minimum payment and time remain **unverified**: exclude until confirmed. [Security](https://docs.fireworks.ai/guides/security_compliance/data_security) distinguishes persistent training artifacts from inference ZDR; training ZDR can reject uploads/jobs. Exact deletion SLA unverified.

### OpenPipe and Predibase

[OpenPipe pricing](https://openpipe.ai/pricing) returned no extractable rate card. [Legacy docs](https://docs.openpipe.ai/features/fine-tuning/webapp) describe training/evaluation but do not verify current Qwen3.5 availability. Current IDs, LoRA/full, ≥8k, rank, export, retention, price/M, subscription/minimum and time: **unverified**. Do not reuse historical 8B rates.

[Predibase pricing](https://predibase.com/pricing) redirects to Rubrik Agent Cloud, an agent operations product. No current Qwen3.5 training offer verified. Both IDs, method, context/evaluation controls, export, retention, price, subscription/minimum and time: **unverified**. Both fail the offline shortlist pending documented model support and downloadable artifacts.

### Common rental support contract

Modal, RunPod Pods, Lambda, Vast and HF Jobs offer compute for our trainer, not managed catalog guarantees. Use **`Qwen/Qwen3.5-4B` / `Qwen/Qwen3.5-9B`**, pinned revisions. [Unsloth](https://unsloth.ai/docs/models/qwen3.5/fine-tune) and [Axolotl](https://docs.axolotl.ai/docs/models/qwen3.5.html) document family support. Rank/epochs/validation/template are user-controlled; ≥8k depends on memory. QLoRA **quantizes the frozen base during training**. BF16 LoRA/full are possible software choices but need separate cost/memory budgets. Save/download adapters or merged files before teardown.

### RunPod

[Prices](https://www.runpod.io/pricing): Pods 4090 $0.89/h, L40S $1.09/h, A100 80 GB $1.79/h, H100 SXM $3.99/h, PCIe $2.89/h. Serverless equivalents: 4090 $1.10/h, L40-class $1.75/h, A100 $2.72/h, H100 $4.79/h. Storage extra. No subscription; top-up floor unverified. Prefer Pods for sustained training; Serverless needs timeouts/checkpoint/resume/persistence engineering. [DPA](https://www.runpod.io/legal/data-processing-agreement) provides requested return/deletion subject to law; [privacy](https://www.runpod.io/legal/privacy-policy) gives no precise training-disk purge SLA. Delete volumes/logs after export; host tier matters.

### Modal

[Prices](https://modal.com/pricing), per second: L40S $1.9512/h, A100 80 GB $2.4984/h, 40 GB $2.0988/h, H100 SXM $3.9492/h. Starter $0/month plus usage advertises $30 monthly credits; remaining/eligible balance unverified. CPU $0.04716/core-h, RAM $0.007992/GiB-h: two physical cores + 32 GiB add ~$0.445/h, or ~$5–13 / $10–25 to 4B / 9B costs. [Security](https://modal.com/docs/guide/security): function I/O up to seven days; logs Starter one day/Team 30 days; volumes/images persist until deleted. Persist checkpoints and download them.

### Lambda

[Single-GPU prices](https://lambda.ai/instances): A100 40 GB $1.99/h, H100 PCIe $3.29/h, SXM $4.29/h; minute billing; no egress fees advertised. Do not use eight-GPU discounts as single-GPU quotes. No subscription shown; initial spend floor unverified. [Terms](https://lambda.ai/legal/terms-of-service) put backups on customer and permit deletion on cancellation, with copies under policy. [Privacy](https://lambda.ai/legal/privacy-policy) gives no exact training-content purge deadline. Download before termination; remove retained filesystems.

### Vast.ai

[Pricing](https://vast.ai/pricing) is market-driven and per-second. Exact usable 4090/L40S/A100/H100 offers **unverified**; multiply selected quote by hours table. No long contract; deposit floor unverified. [Privacy](https://vast.ai/privacy) and [DPA](https://vast.ai/data-processing-agreement) apply; independent hosts are part of trust boundary. Exact training-disk/log retention unverified. Download/delete disks; interruptions can erase savings.

### Hugging Face Jobs / AutoTrain

[Jobs pricing](https://huggingface.co/docs/hub/jobs-pricing): A100 80 GB $2.50/h, minute billing; positive credits required, current docs do not require Pro. Initial credit floor unverified. [Jobs](https://huggingface.co/docs/hub/en/jobs) runs our pinned trainer on ephemeral disk: persist privately and download. AutoTrain's current turnkey 4B/9B support, 8k controls and separate pricing **unverified**; do not equate it with Jobs. [Privacy](https://huggingface.co/privacy) gives no precise training-log/backups purge period; repositories persist until removed. Never publish automatically.

### Google Colab Pro / PAYG

[Paid signup](https://colab.research.google.com/signup) exposed sign-in only: current regional subscription, CU bundles, GPU CU/hour and minimum spend **unverified**. Historical $9.99 is not a verified 2026 price. [FAQ](https://research.google.com/colaboratory/faq.html) describes variable resources/limits. Compatible notebooks can load both Qwen IDs, configure LoRA/QLoRA, ≥8k, validation/template and save adapters; actual GPU/long sessions not guaranteed. Use A100 time estimates only when allocated one. Session disk temporary, Drive copies persistent. Exact training retention beyond [Google privacy](https://policies.google.com/privacy) unverified. Poor fit for uninterrupted full training.

## Local feasibility and quality

Read-only `nvidia-smi`, `systeminfo` and CIM: Windows 11 Pro; RTX 3080 Ti **12,288 MiB**, ~1,926 MiB occupied; Ryzen 9 5900X 12 cores/24 threads; RAM 68,662,087,680 bytes (~63.95 GiB), ~31 GB available. No account/hardware identifiers reproduced.

Categorizer `RELEASE_READY.json` reports **1,226,396 rows including holdouts/control shards**, not all training rows. Start streamed character-ngram hashing/linear classification on CPU; try a small multilingual encoder on GPU only if validation requires it. Bounded features fit RAM; short-row encoders suit 12 GB. Provisional times: linear minutes to hours; encoder hours to a day, **unverified**. Class count, split totals and text lengths not profiled. Preserve parent/French/Quebec/unseen-city/chain splits. READY metadata is not measured model quality.

4B QLoRA is sensible locally: four-bit frozen base, batch 1, checkpointing, explicit 8,192 context. Display use leaves ~10.1 GiB free. Unsloth's advertised 10 GB BF16 LoRA figure is configuration-dependent and does **not** prove 8k fit. Plan pinned WSL2/Linux CUDA; none installed. Rent 24–48 GB if 8k fails.

9B BF16 weights alone roughly 18 GB exceed VRAM. Four-bit storage is smaller, but adapters/8k activations/kernels make a 12 GB promise unsafe. Short-context experiments may fit; required 8k is **unverified**. Prefer L40S/A100 full training.

Local electricity = `hours × measured wall_kW × tariff`; tariff unverified. Illustration: 0.45 kW × 67–179 h = 30–81 kWh for 4B. No rental expense is not zero total ownership cost. No training upload needed; local artifacts directly available.

Same base revision, data, loss masking, precision and hyperparameters should yield equivalent expected quality across platforms within stochastic/numerical variation. GPU price alone does not improve quality. **QLoRA versus BF16 LoRA changes the recipe**; full tuning changes it again. Compare on validation rather than assuming equivalence across methods.

Start rank 32, fixed modules/alpha/dropout, effective batch, optimizer/schedule, 2–3 epochs chosen by validation. Preserve Qwen tokenizer/chat template, EOS, assistant-only loss and thinking/nonthinking convention in training and offline inference. Inspect rendered examples; avoid double templating. No verified eligible route showed a hard cap below 8k; excluded candidates have unverified limits. A 2k notebook default is not a platform cap. Setting 8k does not teach long-context skills when current cl100k maximum is 4,076.

## Recommended pilot and budget

1. Resolve pending LLM review; freeze holdouts. Train categorizer locally when separately authorized.
2. Select **2,000 training examples**, stratified by task/language/format/length. Expect 2.678M tokens/epoch, 8.033M for three by proportional estimate; retokenize with pinned Qwen template before upload.
3. Pilot 4B locally for one epoch plus a fictional 8k memory case. Measure VRAM, effective tokens/s, held-out quality and offline adapter loading. Short-example success does not prove 8k.
4. Pilot cloud 9B on L40S: three pilot epochs estimate **2.2–5.6 h / $2.4–6.1 compute**; reserve **$10–15** with setup/storage. Together equivalent pilot meets **$4/job minimum**, plus validation beyond floor.
5. If local 4B fits, complete locally and run 9B cloud: **$24–61** full compute + **$10–15** pilot + **$10–30** contingency/storage = rounded **$45–110**, plus electricity. Token sensitivity alone extends full 9B compute ~$19–79. Replace estimates with pilot measurements before purchase.
6. If local 4B fails fit or is too slow, Together both: nominal **$54.64** combined three-epoch LoRA; **$43.71–71.03** token sensitivity, plus validation, $8 combined pilot minima and contingency: **$80–130** reserve. Confirm precision and exported-artifact compatibility first.

## Open risks

- No training, 8k fit, throughput, artifact-load or quality result measured in this task.
- Exact train-only Qwen counts missing; proportional token allocation may misprice work.
- Pending synthetic review and synthetic-only evaluation do not prove private-statement performance or supported banks.
- Support/export entitlement/minimum deposits/precision can be account-specific; unknown support excluded.
- Personal-data policies and inference ZDR do not establish training-artifact deletion guarantees.
- Queues, interruptions, validation, storage, repeats and operator time are extra. Budget covers one final planned run/model, not open-ended searches.
- Offline use needs exact base/tokenizer revisions, licenses, adapter compatibility and conversion support. Download alone does not prove the target runtime can load it.
