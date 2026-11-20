# Open categorizer line v1: status tracker

- **Plan:** [2026-11-16-open-cat-line.md](../../planning/plans/2026-11-16-open-cat-line.md). Numbers go in plan §9;
  this file tracks progress only.
- **Compute placement (user, 2026-11-17):** move GPU work from the local 3080 Ti to Beam gradually, never interrupting
  a running job.
  - Running local jobs (S3 batch 1: L2a, then L2b) finish locally.
  - Every new public-data GPU job (pilots, 4B pilot, S4/S5 training, public scoring) launches on Beam (RTX 5090,
    $0.71/h), with a per-job $ cap and spend logged here.
  - Private/R1-dev scoring stays local, because private data never goes to the cloud.
  - If the Beam balance is low or capacity is unavailable, fall back to local.
- **Update rule:** the orchestrator updates this file after every step change and commits it.
- **Columns:**
  - State: todo / running / done / blocked / failed.
  - Owner: who does the work.
  - Task: the T3 task ID or commit.

| Step | What | State | Owner | Task | Done when |
| --- | --- | --- | --- | --- | --- |
| S1a | Licence check: ≤ 6 new US ledgers (allowlist only), NSI, Wikidata, IRS MCC list | done (1 pass: CT) | GPT Luna (high) | delegate `…3e10454f`; `s1a-sources.md` | `sources.yaml` rows with licence evidence + sha256 |
| S1b | Official Qwen3-Reranker 0.6B/4B + Qwen3.5-9B cards and LICENSE fetched and hashed | done | GPT Luna (high) | delegate `…84607ed2` | Hashes in licence ledger |
| S1c | R3 candidates (real small-business/nonprofit public ledgers; terms allow eval) | done (none small-business; Toronto + LA → D1) | GPT Luna (high) | delegate `…84607ed2` | 3–5 candidates or "none found" |
| S1d | Opus check of the licence table | done | Opus | plan §11 | Approved table |
| S0a | Eval harness `experiments/opencat/eval/` (manifests, metrics, ledger-clustered paired bootstrap, tickets, counts-only private mode) | done | GPT Sol (medium) | built `…99fc91b4`; fixes `…78a490ea` | Code reviewed by Opus |
| S0b | Base models downloaded locally (0.6B, 4B reranker) | done | GPT Luna (high) | delegate `…84607ed2` | Weights + sha256 under finance-models-data/opencat/base/ |
| S0c | Provisional E-dev from Delaware, frozen | done (edev-v0) | GPT Sol (medium) | delegate `…dfea8ee6`; select `bb018747`, calib `1bcd8f3c` | Manifest + hash |
| S0d | Day-0 baselines on E-dev, R1-dev, R3 → plan §9 | done (partial): E-dev v1/v2 all four systems; R1-dev stock 4B only (top-1 all 39.30, scored with the S4 veto); R1-dev stock 0.6B/9B/rc2.1 not run (informational, waived by S4 NO-GO); R3 dropped (S1d) | GPT Sol (public sets); Claude Opus/Haiku local for R1-dev (counts only) | delegate `…55eac175`; v1 `…8dca590a`; veto `r1dev-veto-c.json` | Day-0 table filled |
| S2 | Pipeline build + label audit + throughput timing | running (data frozen `853c082`; S2d: shuffled stratified train mixes) | GPT Sol / Opus | S2a `…a29a4d63`; S2b `…04133d58`; fix `…87c73cc94f5a`; S2c `…3d38b55f`; r3 `…03f09e7c`; S2d `…8dca590a` | Data frozen, rates measured |
| S3 | Pilot hill-climb (≤ 12 × 0.6B, 1 × 4B overnight) | pilots stopped (stop rule: ≥ 2 levers failed in a row); recipe = C; **4B transfer FAIL** (+0.47 pp < +2); **data-scale: use 135k** (3× = −0.88 pp); S3 done. Local C retrain done (59.49 all / 55.94 k0, within noise of Beam C); **R1-dev veto C vs stock 4B: FAIL** (−6.47 pts; Claude Haiku, local, counts only) | GPT Sol runs, Opus decides | b1 `…fbff1587` (OOM); r2 `…56523184` (cancelled); r3 `…ebe5a41f` | Pilot log in `pilots.md` |
| S4 | Go/no-go | **done: NO-GO** (4B transfer FAIL; R1-dev veto FAIL −6.47 pts vs limit −1.0). Stop; benchmark-only release if it passes its own gates | Opus 5.5 high | plan §9 S4 + §11 | Decision recorded in plan |
| S5 | Full run + `tm-gate` | cancelled (S4 NO-GO); `tm-gate` not fitted → v0 suggest-only | — | | — |
| S6 | Final scoring (once, ticketed) | cancelled for models (S4 NO-GO); E-test stays sealed, no ticket spent | — | | — |
| S7 | Release prep (cards, NOTICE, PII review, privacy scan) | todo, **benchmark only** (`na-txcat-v0`); parked behind the 9B reader focus (user, 2026-11-19) | Opus checkpoint | | Prepared, not published |

## Log

- 2026-11-16: plan approved (`124dfca`); tracker created.
- 2026-11-16: user rule: no Sonnet; scouting on GPT Luna, harness on GPT Sol (serviceTier default). GPT
  workers get public data and fictional fixtures only; private/real runs go to Claude Opus or Haiku.
  Launched S1a, S1b+S1c+S0b, S0a. Hourly report via cron.
- 2026-11-16: S0a built (smoke OK on fixtures). Opus review: logic accepted; HIGH: the bootstrap is
  too slow at real sizes (needs vectorized per-ledger sums); MEDIUM: the private report is positional
  and unreadable; LOW: traceback leak, report bloat. Fix round 1 sent to Sol.
- 2026-11-16: S0c launched (Delaware only; agency + vendor hash split; reserved.json excludes dev agencies and vendors from S2 train).
- 2026-11-16: S1a done. 15 checked, 1 pass: Connecticut Open Expenditures (Public Domain, 6.3M rows,
  GL `expense_category`). NSI is BSD-3, Wikidata CC0 (P452), IRS Rev. Proc. 2004-43 MCC table. Opus decision per
  §4.1 rule (1 new source): **E-test = Connecticut** (native GL list = the unseen-taxonomy slice); train + dev =
  Delaware + DC. Conditions: drop sole-proprietor/individual vendor types before any use (PII); CT is
  vendor-payment, not card, data, and the card says so. MA failed (individual payees); Canada stays a gap.
- 2026-11-16: S0a done. Fix round 1 accepted by Opus: vectorized paired cluster bootstrap (20k episodes, 3 systems: 14.3 s; point estimates identical), allowlisted private keys, no traceback leak, replicates opt-in.
- 2026-11-16: S1b/S1c/S0b done; S1d done (plan §11). Apache-2.0 confirmed for all 3 bases; 0.6B + 4B weights
  hashed. Toronto PCard + LA Checkbook pass and count as D1 → 3 new sources → **E-test = Toronto PCard**
  (supersedes the CT note above). Train/dev = Delaware, DC, CT, LA. R3: none found.
- 2026-11-16: launched S2a (fetch + normalize CT, LA, Toronto-sealed; PII filter) and S0d-prep (stock reranker, TF-IDF and 9B runners; Day-0 on edev-v0 when frozen).
- 2026-11-16: S0c done. edev-v0 select 14,339 episodes (5,548 rows, 114 ledgers), calib 12,978; reserved 94
  agencies + 11,293 vendor keys. Skew: Shopping 35%, Dining 18%; Personal care and Government < 30 rows.
  Opus decision: edev-v0 is a pipeline shakedown. **edev-v1** (Delaware + DC + CT + LA, NSI-or-name vendor
  keys, same contract) is built in S2 before any pilot, and Day-0 is re-run on v1. The plan §9 Day-0 row = v1.
- 2026-11-16: S0d runners built (stock rerank 0.6B/4B bf16, TF-IDF on the train pool, 9B via llama.cpp Q4_K_M).
  Full Day-0 on edev-v0 is running in the background → finance-models-data/opencat/day0. When it finishes, score
  each system on its eligible subset (TF-IDF canonical only; 9B on the 3k cap) and compare on shared IDs.
- 2026-11-16: S2a done. Normalized after PII drops: CT 2.23M (231k sole-proprietor drops), LA 2.17M,
  Delaware 575k, DC 107k, Toronto 866k (sealed, counts only). Currency for US sources comes from accounting
  context (USD); single-member LLCs are kept. The name heuristic is imperfect; the S7 PII review re-checks it.
- 2026-11-16: launched S2b (taxonomy bank guide23/schedc/t2125 + native lists; maps with a U bucket; Toronto map
  from its label list only; NSI vendor keys; 300-row audit sample). Opus label audit follows; then S2c (edev-v1).
- 2026-11-16: S2b drafts done (`c4241c9`). Row coverage guide23/schedc: Delaware 82/33%, DC 75/26%, CT 38/43%,
  LA 11/11% (LA is 72% "supplies & other services" → U). NSI match 4–12% of rows. Maps look over-conservative;
  the Opus audit checks the top labels for U defaults that should map. Toronto NSI rate is deferred to the S2c
  sealed builder (counts only). The CRA page timed out, so the T2125 lines still need checking against the source.
- 2026-11-16: Opus label audit (300 rows, single-annotator double pass, 9/900 cells disagreed). Errors (stratified, not
  unbiased): guide23 DE 4%, DC 1%, CT 19%, LA 36%; schedc/t2125 17–28%, mostly U labels that should map. 326 rule
  edits; an author.py utilities regex lacked word boundaries. Expected schedc coverage after edits: DE 54%, DC 50%,
  CT 64%. LA needs keying on its second label. DE/DC guide23 (public-map-1) passes as is. Launched in parallel:
  Sol applies the edits → maps v2 + a 300-row re-audit sample; Sol writes the S2c code (episodes, edev-v1, sealed
  E-test builder, pairs, train/score/gate/export). Data builds wait for the maps freeze.
- 2026-11-16: maps v2 done (`b127913`). All 326 edits applied; word boundaries on all 19 authoring regexes; LA keyed
  on its second label. Schedule C coverage v1 → v2: DE 33 → 54%, DC 26 → 50%, CT 43 → 64%, LA 11 → 27%. The CRA T2125
  check passed (22/22 lines match the publisher form). The single Opus re-audit (300 new rows) is running; its
  freeze table decides the maps freeze.
- 2026-11-16: S2c code done (`0dfabf4`; CPU dry-runs only). Opus decisions: accept the NSI vendor-key migration;
  edev-v1 = about 5k select + 5k calib, native lists subset to ≤ 30 candidates; add disk-backed per-ledger sharding
  and periodic checkpoints. Stopped the Day-0 edev-v0 run during the 4B pass (433/14,339 episodes; it was about 6 h
  from done, and v0 is only a shakedown) to free the GPU. Launched S2c r2: fixes, GPU smokes, 15-min throughput per
  size, and the v0 shakedown scoring (0.6B full, TF-IDF, 4B partial).
- 2026-11-16: Opus re-audit → 12 exclusions (the optional LA office cut taken); maps v2 frozen (`FROZEN.json`
  a3be6d49). Weighted noise DE 0%, DC ≤ 2.1%, CT ≤ 2.2%, LA ≈ 6.5–8.6% (deviation, plan §11); pooled ≤ 3.2%.
  Final schedc coverage: DE 53%, DC 47%, CT 64%, LA 14%. The S0d-prep task restarted Day-0 v0 on its own; it was
  stopped again to keep the GPU free.
- 2026-11-16: S2c r2 done (`10f2874`). GPU smokes pass (train, resume, score, merge, GGUF). Throughput at batch 1:
  0.6B 9.7k pairs/h, 4B 6.4k pairs/h (GPU mostly idle; VRAM 1.2/4.0 GiB) → batching is needed before pilots.
  edev-v0 shakedown top-1: TF-IDF 75% (canonical), stock 4B 49% (n = 448), stock 0.6B 12% (suspected prompt or
  scoring bug). CT peak RSS 2.8 GiB. Launched r3: 0.6B parity diagnosis, batched training + listwise-loss option,
  then the final edev-v1 / etest-v1 / train-pairs build.
- 2026-11-16: S2c r3 in progress: parity matrix and batched 0.6B/4B throughput runs written; the final train-pairs build
  (pairs-v1) is running. Cloud: GPU-rental scout done (`10f51b2`, RunPod Secure recommended, about $10/4B run modeled);
  Together/Fireworks managed fine-tune scout running (Luna). No spend without the user's approval.
- 2026-11-16: S2c r3 done (`853c082`). No 0.6B scoring bug: the official format reproduces 11.9% on edev-v0 (0/300 on the
  guide23 k0 prefix vs 4B 44%); orientation A frozen. Batched throughput: 0.6B 183.6k pairs/h (19x), 4B 37.2k pairs/h (5.9x).
  Frozen v1: edev select 5,120 / calib 5,100 episodes; etest 3,200 sealed (+600 baseline subset); train 42.0M episodes →
  300.6M pairs (12.6 GB), reserved v1 violations 0. Defect: the pair stream is ordered, so a pairs-budget run trains on a
  skewed prefix. Launched S2d (Sol): nested shuffled stratified mixes (2M pilot ⊂ 20M full) + Day-0 on edev-v1 select +
  0.6B degeneracy diagnostic. Together/Fireworks scout (`502e9a2`): raw GPU is the better fit (custom loss, base model).
- 2026-11-16: S2d done (`dc7ea4f`): nested mixes (pilot 2.0M ⊂ full 18.6M); Day-0 edev-v1 top-1 k0: 0.6B 11.8, 4B 30.6,
  TF-IDF 49.8, 9B 39.5 (n = 512) → plan §9 + §11. R1-dev freeze launched (Claude Opus, CPU, counts only).
- 2026-11-16: S3 batch 1 blocked: P0 CUDA OOM at 384 pairs (the throughput settings were measured on short k0 prompts).
  Decision: token-budget microbatches + accumulation to 16 pairs/step, checkpointing on for every pilot, a 10-min
  calibration, 275k pairs per pilot. Relaunched as r2. User decision: train locally (cloud only if the 2M run is worth it).
- 2026-11-16: R1-dev frozen (Claude Opus, counts only; code `540b5f8`): 6,432 episodes (1,608 tune rows × k0/k4 ×
  original/renamed), 4 ledgers, guide23 22/23 categories, 0 exclusions; manifest 6c7744c2. rc2.1 is scoreable but
  informational only (warm memory, tune-flattered). Found a bug: episodes/build.py marks negative amounts (spending,
  about 97% of rows) as "money in". Cancelled S3 r2; r3 adds prompt-v2 (direction corrected at render/load, frozen
  data unchanged), rescores Day-0, then runs the batch-1 pilots.
- 2026-11-17: prompt-v2 verified (edev select money out 4,998 = negatives 4,998; 1,000/1,000 mix pairs identical to
  re-render, 1 swap each). Day-0 v2 top-1 k0: 0.6B 10.4, 4B 33.3 (+2.7), 9B 38.3, TF-IDF 49.8 (unchanged). P0 is
  training at about 44k pairs/h on the real mix (long k4/k8 prompts + checkpointing; 4,096-token microbatches) →
  about 6.5 h per 275k-pair pilot; batch 1 (4 pilots) ≈ 26 h in total.
- 2026-11-17: Beam connected; S3 batch 2 launched on Beam (Sol, task `…97f8855d5f5c`), $20 cap. Policy: new GPU work → Beam; local finishes L2a/L2b.
- 2026-11-17: Beam round 1 smoke ok (RTX5090 90.3k pairs/h, about 2x local) but batch 2 blocked on multi-GPU capacity (`9dc029b`). Round 2 (Sol `…b9da9b81f21544624`) uses single-GPU on-demand machines, $20 cap.
- 2026-11-17: Beam round 2 stopped before any arm ran. Reservations were accepted but no machine came online; all were released. Reservation commitments total up to $13.51 (unverified; the CLI has no billing view). Beam on-demand is unusable today; serverless works but costs about $1.2-1.6/h all-in. Batch 2 waits for a spend decision; it runs locally after L2b by default.
- 2026-11-17 21:05 UTC: Beam round 3 had 5 serverless arms running (C 33.6k/135k pairs; others 17.6k-36.8k), then auth failed and **the user reports Beam disabled the account**. No arm finished. Metered spend so far is about $2.33 (round 3); round-2 reservation commitments of up to $13.51 are unverified. Cloud paused; batch 2 falls back to local after L2b.
- 2026-11-17 ~20:05 Toronto: Beam restored; token reconfigured (1 verify call, 0 containers). User: gradually move training off the local GPU. Round 4 = **one container at a time**: arm C on serverless RTX4090 (2 vCPU, 8 GiB, 9000 s hard kill, ≈$3.1 cap), resumes round-3 snapshots if present. No reservations; ≤1 Beam API call per check, checks ≥10 min apart. Next arm only after C finishes. Local L2b continues (96.8k/275k).
- 2026-11-17 late: Beam round 4 arm **C done** (RTX4090, 135k pairs, resumed from round-3 snapshot; train 4,242 s; ≈$1.8 incl. score-only rerun). Scoring first failed (edev-v1/select missing on volume) → uploaded the public select set, worker now restores the adapter for score-only runs. E-dev select: C top-1 all 0.6174, k0 0.5664, R@3 k0 0.8398, rename −0.0027 (L1: 0.5971/0.4887/0.7988/−0.0043; C−L1 +2.03 pp, CI90 [−2.26, +7.01]). C is the batch-2 comparator. Next single container: L3-k0.
- 2026-11-18: Beam round 4 **L3-k0 done → drop** (k0-only pairs; RTX4090, train 1,957 s). Top-1 all 0.5566, k0 0.5305, R@3 k0 0.7891; vs C −6.07 pp, CI90 [−8.52, −3.39]; rename Δ +0.04 pp. Training on k0 only hurts even k0. Next single container: L4-r60.
- 2026-11-18: Beam round 4 **L4-r60 done → drop** (60% renamed; RTX4090, train 4,636 s). Top-1 all 0.5916, k0 0.5496, R@3 k0 0.7801; vs C −2.58 pp, CI90 [−5.51, +0.70]; rename Δ +0.08 pp. Next single container: L4-r0.
- 2026-11-18: Local batch 1: **L2a provisional keep** (top-1 all 0.6133, k0 0.5184; vs P0 +13.28 pp, CI90 [+6.61, +18.71]). L2b trained 275k pairs locally and is being scored (Sol r3). Beam: L4-r0 running (single container).
- 2026-11-18: **S3 batch 1 complete** (local, 275k pairs each). vs P0 (48.05/46.88): L1 +11.66 keep, L2a +13.28 [6.61, 18.71] keep, **L2b +6.66 [−3.38, 13.58] drop** (confusable negatives). Day-0 v2 all top-1: 0.6B 18.20, 4B 39.39, 9B 46.68. R1-dev veto pending. Local GPU now idle; all new training goes to Beam.
- 2026-11-18: Beam round 4 **L4-r0 done → drop** (no renamed pairs; train 4,667 s). Top-1 all 0.5311, k0 0.4801; vs C −8.63 pp, CI90 [−17.42, −2.07]; rename robustness worse by +2.11 pp. Renamed pairs matter at ~1/3 (C's mix). Next single container: L3-no-k8 (last batch-2 arm). R1-dev veto P0/L1/L2a running locally (Claude Haiku, counts only).
- 2026-11-18: Beam round 4 **L3-no-k8 done → drop** (neutral: top-1 all 0.6145, k0 0.5680; vs C −0.29 pp, CI90 [−1.94, +1.22]). **Batch 2 complete: no lever kept**; C (L1 + mix as-is) stays the reference. Round-4 Beam spend ≈ $8 metered (5 arms + 1 score rerun, one container at a time, no incidents). Next: R1-dev veto (running locally), then L1 + L2a stack pilot on Beam.
- 2026-11-18: **R1-dev veto batch 1: L1 and L2a PASS** (Claude Haiku, local, aggregates only; 6,432/6,432 episodes): top-1 all P0 7.29, L1 28.92 (+21.63), L2a 37.08 (+29.79). Caveat: P0 R1-dev is below stock-0.6B Day-0 on E-dev. Launched the **L1 + L2a stack** on Beam (L2a random-negative pairs, descriptions off, first 135k pairs; compare vs C), single RTX4090 container.
- 2026-11-18: Beam **L1+L2a stack done → drop** (top-1 all 0.6021, k0 0.5133; vs C −1.52 pp, CI90 [−7.18, +2.71]). L2a's batch-1 gain does not add on top of C's mix. **C stays the S3 recipe.** Launched **L7-r32** (C data, LoRA r32/α64) as the single Beam container; L7-r8 next only if r32 is not a clear win. Budget: ≈ $12 metered so far on the $20 plan (round-2 reservation charges still unverified).
- 2026-11-18: Beam **L7-r32 done → drop (collapsed)**: top-1 all 0.0498; scores ≈ 0.13 for every label (label-blind). Config confirms r32/α64; training finished 135k pairs. **Lever pilots stopped** under the plan's stop rule (≥ 2 levers failed in a row); L7-r8 and L5 skipped. Recipe = **C** (descriptions off, mix-pilot-v1 as-is), E-dev top-1 61.74. Next: 4B transfer check (QLoRA, ≤ 10 h, **local** while Beam billing is unverified), then data-scale check (0.6B, 3× pairs).
- 2026-11-18: **4B transfer check moved to Beam** (user request). Local QLoRA run (recipe C, `s3-4b-transfer-c`) stopped at 48,176 pairs (5.2 h, ~9.2k pairs/h); its public-data checkpoint was uploaded and resumed as `s3b-4b-c` on one serverless RTX4090 (16 GiB RAM), ≈ 19k pairs/h. ≈ 87k pairs left → 2 containers of 135 min, then score. Est. ≈ $6–7.
- 2026-11-18: 4B on Beam: container 1 done at **91,440 / 135,000 pairs** (19.2k pairs/h). Container 2 launched with a 150-min train cap / 220-min pod cap so it finishes training and scores in one container.
- 2026-11-18: **Beam out of credits.** 4B container 2 died silently at ≈ 115k pairs (21:23 UTC); relaunch refused with `insufficient_credits`. No further Beam calls. Latest volume snapshot (113,984 pairs) downloaded and resumed **locally** (`s3-4b-transfer-c`, Sol's chain, deadline extended 4 h); ≈ 21k pairs ≈ 2.3 h + scoring. Beam work needs the user to add credits.
- 2026-11-18: **4B transfer check FAIL** (recipe C, 135k pairs; local + Beam segment 48k–114k). E-dev select top-1 all 0.6221 vs C 0.6174: **+0.47 pp, CI90 [−4.08, +4.79]** (gate ≥ +2); k0 0.5328 (C 0.5664), R@3 k0 0.8461, rename −0.0004. Per the S4 compute/transfer rows, the 4B full run is off; the line continues as **0.6B only**. R1-dev veto for 4B skipped (moot). Next: data-scale check (0.6B, 3× = 405k pairs, local, Sol), then S4 (Opus high).
- 2026-11-19: **Data-scale check → USE 135k** (C at 405k pairs, local 3080 Ti, 10.5 h): top-1 all 0.6086 vs C 0.6174, **−0.88 pp, CI90 [−3.44, +1.48]**; k0 0.5734 (+0.70), R@3 k0 0.7914 (−4.84). More pairs do not help. **S3 complete.** Blocker for S4: C's adapter lives only on the Beam volume (out of credits), so the R1-dev veto cannot run on it. Fix: retrain recipe C locally (135k, ≈ 3.5 h; also checks Beam↔local reproducibility), then R1-dev veto (Claude Haiku, local, counts only) vs zero-shot 4B, then S4 (Opus high).
- 2026-11-19: **Local C retrain done** (3.48 h, 3080 Ti): top-1 all 59.49 vs Beam C 61.74 (−2.25 pp, CI90 [−10.73, +4.09]); k0 55.94 (−0.70); R@3 k0 84.10 (+0.12). Reproducible within noise; adapter `runs/s3-c-local/checkpoint` is the veto candidate. R1-dev veto (C-local vs zero-shot 4B; no stock-4B R1-dev score existed, so both are scored) launched on Claude Haiku, local, counts only. Repo north star set: [NORTHSTAR.md](../../NORTHSTAR.md) (`1681e94`); this line is ROADMAP M1.
- 2026-11-19: **S4 NO-GO** (Opus 5.5 high). Two gates fail: 4B transfer (+0.47 pp < +2) and R1-dev veto: local C top-1 all 32.84 vs zero-shot stock 4B 39.30 = **−6.47 pts** (limit −1.0), with every slice lower (k0, k4, original, renamed). The veto is valid: C was scored descriptions-off as trained, the stock 4B descriptions-on as at Day-0, and the best descriptions-on arm (L2a, 37.08) also misses. Per plan: no S5/S6, E-test stays sealed, `tm-gate` is not fitted (v0 suggest-only), recipe C stays unreleased. Remaining M1 work is benchmark-only S7, parked while focus moves to the 9B reader. Optional diagnostic only: a local stock-4B R1-dev rerun with descriptions off.
