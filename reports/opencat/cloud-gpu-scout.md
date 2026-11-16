# Cloud GPU scout: QLoRA training

**Research read date: 2026-11-16.** Prices are USD, before tax, as displayed on official provider pages. Dynamic “from” rates are not guaranteed quotes. “—” means no exact public rate found. No accounts, payments, API keys, signups or deployments were attempted.

## Recommendation at a glance

- **Best overall with spend boundary: RunPod Secure.** Secure A100 80GB $2.09/h or H100 PCIe $2.89/h, API/CLI/SSH, per-second billing, and prepaid $10 minimum. Secure Cloud offers better predictability than community hosts.
- **Best published fixed VM rate: Thunder Compute A100 80GB at $1.09/h.** Minute billing, not preempted, first 100GB disk/GPU included, egress free, CLI/API/SSH. No public wallet minimum or hard spend cap found, so set an external automatic stop/deadline.
- **Lowest raw market offers: Vast.ai.** A100 80GB median $0.84/h and H100 from $1.73/h in the current pricing snapshot; $5 prepaid start and strong API/CLI. Use verified data-center hosts and account for host-specific storage/bandwidth and reliability.

## Estimated cost for one 4B QLoRA run

No measured run time was provided. Model a reference run as **10 L40S GPU-hours**. Apply user assumptions: H100 80GB is 3× L40S (3⅓ h), A100 80GB is 2× L40S (5 h). Multiply provider rate by modeled hours; compute only, before storage/CPU/RAM, tax, idle time and downloads. Scale estimates by 0.5–4 for the specified 5–40 L40S-hour range. This is not a Qwen throughput benchmark. No relative-speed assumption was supplied for RTX 4090/5090, so I do not estimate their run totals.

| Offer | $/GPU-h | Modeled hours | Cost/run |
|---|---:|---:|---:|
| Vast A100 80GB market median | $0.84 | 5 | **$4.20** |
| TensorDock A100 80GB starting | $0.85 | 5 | **$4.25** |
| Thunder Compute A100 80GB | $1.09 | 5 | **$5.45** |
| Vast H100 SXM from-price | $1.73 | 3⅓ | **$5.77** |
| TensorDock L40S | $0.50 | 10 | **$5.00** |
| RunPod Secure A100 PCIe | $2.09 | 5 | **$10.45** |
| RunPod Secure H100 PCIe | $2.89 | 3⅓ | **$9.63** |
| Thunder Compute H100 SXM | $3.20 | 3⅓ | **$10.67** |
| Hyperbolic H100 SXM | $3.19 | 3⅓ | **$10.63** |
| Lambda H100 PCIe | $3.29 | 3⅓ | **$10.97** |
| Jarvislabs A100 / H100 | $1.49 / $3.49 | 5 / 3⅓ | $7.45 / $11.63 |
| Modal L40S / A100 / H100 | $1.9512 / $2.4984 / $3.9492 | 10 / 5 / 3⅓ | $19.51 / $12.49 / $13.16 |
| DigitalOcean L40S / H100 | $1.57 / $4.41 | 10 / 3⅓ | $15.70 / $14.70 |
| Lightning AI A100 / H100 | $2.67 / $5.82 | 5 / 3⅓ | $13.35 / $19.40 |

Vast’s November 13 snapshot shows A100 SXM4 at $0.33 “from” / $0.84 median and H100 SXM at $1.73 “from.” Use the median for its A100 estimate; the H100 estimate uses the cheapest live offer and is more availability-sensitive. TensorDock’s advertised H100 offer says 8-GPU minimum, so it is not counted as a confirmed single-GPU rate.

## On-demand prices by GPU

Rates are per GPU-hour; on-demand except where “from/median” or a priority tier is stated. Thunder offers L40 (not L40S). Modal GPU rates are converted from its published per-second price. Paperspace A100 tile does not specify VRAM.

| Provider | L40S 48GB | A100 80GB | H100 80GB | RTX 4090 / 5090 | RTX 6000 Ada / Pro |
|---|---:|---:|---:|---:|---:|
| RunPod Secure | $1.09 | $2.09 PCIe / $2.19 SXM | $2.89 PCIe / $4.39 SXM | $0.89 / $1.39 | $1.09 Ada; Pro $2.69 (96GB) |
| Vast.ai marketplace | — | $0.33 from / $0.84 median SXM4 | $1.73 from SXM | $0.27 from, $0.49 median / $0.39 from, $0.67 median | Exact Ada unavailable; RTX PRO 6000 Server $1.07 from (different model) |
| Lambda | — | No 80GB rate; 40GB $1.99 | $3.29 PCIe / $4.29 SXM | — / — | — |
| Modal | $1.9512 | $2.4984 | $3.9492 SXM5 | — / — | RTX PRO 6000 96GB $3.0312 |
| TensorDock | $0.50 starting | $0.85 starting | $2.25 starting; offer says 8-GPU minimum | $0.30 / — | $0.70 Ada / — |
| Hyperbolic | — | — | $3.19 starting SXM | — / — | — |
| Thunder Compute | L40: $0.79 | $1.09 | $3.20 SXM | — / — | RTX A6000 $0.35 (not Ada) / — |
| SaladCloud | — | — | — | 4090: $0.440 high/$0.347 medium/$0.253 low/$0.160 lowest; 5090: $0.600/$0.483/$0.367/$0.250 | — |
| DigitalOcean GPU Droplets | $1.57 | — | $4.41 | — / — | RTX 6000 Ada $1.57 |
| Paperspace | — | A100 $1,994/mo (~$2.73/h at 730h; VRAM unspecified) | H100 shown; rate unclear | — / — | A6000 shown; exact Ada/Pro rate unclear |
| Jarvislabs | — | $1.49 | $3.49 SXM | — / — | RTX Pro 6000 96GB $2.19 |
| Lightning AI | $3.54 (AWS-backed) | $2.67 (80GB GCP-backed) | $5.82 (80GB Nebius-backed) | — / — | RTXP 6000 96GB $4.63 |
| Google Colab Pro reference | No fixed GPU-hour rate | No fixed rate | No fixed rate | No fixed rate | No fixed rate |

### Spot / interruptible

RunPod’s Community “from” rates: H100 PCIe $1.99/SXM $2.69; A100 PCIe $1.19/SXM $1.39. Its Pods page does not publish a general spot tier. Vast offers interruptible/preemptible offers at host-specific rates. TensorDock spot is beta and bid-based; host minimum bid is typically around half on-demand, with storage billed separately. Salad medium/low may be preempted; lowest is most interruptible, while high resists workload preemption but not node disconnects. Lightning lists interruptible L40S $1.78–$2.14 and RTXP 6000 $2.36–$2.83; A100/H100 spot prices not found. DigitalOcean does not publish H100/L40S spot prices on the pricing docs. Thunder persistent instances are not preempted; separate sandbox rates are A100 $1.95 and H100 $2.95/h, per-second. Others: no official spot rate verified.

## Billing, budget, control and reliability

| Provider | Billing, storage/egress | Prepaid/cap, minimum, free credit | API/CLI and reliability |
|---|---|---|---|
| RunPod | Per-second. Container disk $0.10/GB-mo; volume $0.10 running/$0.20 idle; network $0.07/GB-mo under 1TB, $0.05 above; high-performance $0.14. General egress rate not found. | Prepaid balance, $10 minimum deposit. Disable auto-top-up for a fixed balance ceiling. No unconditional new-user credit verified. | runpodctl, REST/GraphQL API, SSH. Secure Cloud for predictable data-center hardware; Community is host-contributed. Stopped Pods can lose GPU slot; use network volume/checkpoints. |
| Vast.ai | Per-second. Live total includes compute/storage/transfer; bandwidth/storage vary by host. | Prepaid; $5 start. Instances stop at zero; disable autobilling to keep a hard balance limit. No free credit verified. | CLI, Python SDK, REST API, SSH. Marketplace host reliability varies; choose verified data-center offers and inspect reliability, duration and bandwidth. |
| Lambda | Hourly; local SSD shown in instance listing (H100 PCIe 1TiB, SXM 2.75TiB). Separate egress/storage tariff not found. | No public cap, deposit minimum or free-credit terms verified. | Cloud API/SSH; dedicated GPU instances and preinstalled ML stack. No spot rate found. |
| Modal | Per-second GPU/CPU/RAM; volumes $0.09/GiB-mo with up to 1TiB/mo included; egress $0.04/GiB. | Workspace/environment budget limits; Starter includes $30 monthly compute; no deposit minimum. | Python containers, SDK/CLI/API. Managed container execution, not a raw VM/SSH offer; works if container jobs suffice. |
| TensorDock | Per-second; dashboard sample has 100GB local storage; host storage separate; public egress unclear. Spot storage billed separately. | Pre-funded balance; homepage says start at $5. No free credit verified. | Public VM API, KVM/root/Docker/SSH. Host variability; top hosts described as data-center class. Spot beta. |
| Hyperbolic | Usage-based hourly; standard storage/egress fee not found. | Card/Stripe noted; wallet, cap, minimum and free credit not verified. | GPU environment for user training. Public pages don’t clearly establish CLI/API/SSH details. Supplier-network rates refresh weekly; reserved clusters avoid preemption. |
| Thunder Compute | Persistent instances per minute; first 100GB/GPU included while running; extra disk $0.219/GB-mo; snapshots $0.05/GB-mo; egress free. | No public prepaid minimum, hard cap or free credit found. | tnr CLI, REST API, SSH. Persistent instances run until stopped; not preempted. |
| SaladCloud | Per-second while running; CPU/RAM included; allocation, image download and cold start free. Public storage/egress rates not found. | Pay-as-you-go; no prepaid/cap verified; no free trial. | Container API. Community home/small-business hardware; high priority still subject to node disconnection. |
| DigitalOcean GPU | Per-second, 60-second min. L40S: 500GB boot, 10TB transfer; H100: 720GB boot + 5TiB scratch, 15TB transfer. Powered-off GPUs still bill; destroy to stop. | No GPU prepaid wallet, hard cap, deposit or free GPU credit verified. | doctl/API/SSH. Data-center VMs; 99% SLA advertised. |
| Paperspace | VM products with boot SSD; separate storage/egress unclear. | No GPU wallet/cap/deposit/free credit verified. | API/CLI/SSH; arbitrary VM use. Exact A100/H100 variants/rates unclear on public price page. |
| Jarvislabs | Per-second; paused GPU billed for storage only. Storage $0.00014/GB-hour; egress not found. | Wallet required; FAQ says as little as $5, elsewhere $25 international minimum. No free credits. Wallet exhaustion releases resources. | jl CLI, Python SDK, root/Docker/SSH. Docs say India tier-3/4 data centers, no shared consumer-grade centers. |
| Lightning AI | Per-second; 10GB free storage; persistent limit 200GB Free/Pro, 2TB Teams; additional storage pay-as-you-go; egress unclear. | Up to 30 free credits (5 registration +25 after card per FAQ). Teams includes spending limits; no deposit minimum. | SDK/workflow automation, SSH/local IDE. Free A100/H100 sessions limited to 4h; paid tiers remove limit. Rates depend on AWS/GCP/Nebius/Lambda partner. |
| Colab Pro | Compute-unit consumption rather than stable GPU-hour; no VM-style storage/egress price. | Eligible Google AI plans list 50/200/1,000/2,000 Colab units/month. Bounded allowance, not conventional VM spending cap. | Notebook UI is not reliable unattended VM provisioning/SSH/sync-and-stop. Reference only. |

## Top-three ranking

1. **RunPod Secure Cloud — A100 80GB or H100 PCIe.** Best balance of secure hardware, agent control and prepaid spend boundary. $10 minimum, CLI/API/SSH, per-second; pricier than marketplace lows.
2. **Thunder Compute — A100 80GB.** Best published non-preemptible VM economics: $1.09/h, 100GB included, no egress, minute billing. No account cap/prepayment published, so enforce a run timeout externally.
3. **Vast.ai — verified data-center A100 80GB.** Cheapest market pricing, $5 prepaid threshold and strong automation. Host variability and metered bandwidth/storage keep it below the first two.

TensorDock is a close alternate: $5 starting balance and low L40S/A100 rates, but host-specific supply and its advertised H100 has an 8-GPU minimum.

## Official sources read 2026-11-16

- [RunPod pricing](https://www.runpod.io/pricing); [funding/$10 minimum](https://www.runpod.io/blog/manage-runpod-account-funding); [Pod CLI/API reference](https://docs.runpod.io/runpodctl/reference/runpodctl-remove-pods).
- [Vast live pricing](https://vast.ai/pricing); [November 13 live pricing snapshot](https://vast.ai/article/how-much-does-it-cost-to-rent-a-gpu-in-the-cloud-live-pricing-guide); [homepage/$5 start](https://vast.ai/); [billing guide](https://github.com/vast-ai/docs/blob/main/guides/reference/billing.mdx); [CLI/SDK](https://cloud.vast.ai/cli/).
- [Lambda instances](https://lambda.ai/instances) (redirected to lambda.com during review).
- [Modal pricing](https://modal.com/pricing); [GPU docs](https://modal.com/docs/guide/gpu); [budgets](https://modal.com/docs/guide/budgets).
- [TensorDock public GPU dashboard](https://dashboard.dev.tensordock.com/) (catalog; no deployment attempted); [H100 pricing](https://www.tensordock.com/gpu-h100.html); [spot docs](https://docs.tensordock.com/virtual-machines/spot-instances); [homepage/$5 start](https://www.tensordock.com/); [API/balance docs](https://docs.tensordock.com/whitelabel/customization-overview).
- [Hyperbolic marketplace](https://www.hyperbolic.ai/marketplace); [on-demand announcement](https://www.hyperbolic.ai/blog/introducing-hyperbolic-on-demand-cloud).
- [Thunder pricing](https://www.thundercompute.com/pricing) (page says list-price check Nov 16, 2026; comparison section also references Sep 30); [developer docs/API](https://docs.thundercompute.com/).
- [SaladCloud pricing](https://salad.com/pricing/).
- [DigitalOcean GPU pricing](https://docs.digitalocean.com/products/droplets/details/pricing/); [GPU features](https://docs.digitalocean.com/products/droplets/details/features/); [Paperspace pricing](https://www.paperspace.com/pricing).
- [Jarvislabs pricing](https://jarvislabs.ai/); [docs](https://docs.jarvislabs.ai/); [FAQ](https://docs.jarvislabs.ai/faqs).
- [Lightning AI pricing](https://lightning.ai/pricing); [plans](https://platform.lightning.ai/pricing).
- [Google AI plans/Colab units](https://one.google.com/intl/en/about/google-ai-plans/?gl=US&hl=en); [Colab FAQ](https://research.google.com/colaboratory/intl/en-GB/faq.html).

## Limits

No account was created, payment made, API key generated or GPU provisioned. Publicly undisclosed rates, deposit rules, spending caps and credits remain unknown. This is a pricing/terms scout, not an uptime or Qwen training benchmark.

