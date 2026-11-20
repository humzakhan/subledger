# Open categorizer line v1: data, eval first, pilot hill-climb, then one full run

- Status: approved 2026-11-16 (Opus 5.5 high review, 2 rounds, for the user); not started
- Written: 2026-11-16 by the Opus 5.5 orchestrator, from the user's direction in chat
- Executor:
  - Codex/GPT: code from specs and public data only.
  - Sonnet: data collection (public web) and the private eval runs (local, counts only).
  - Opus: label audits, pilot decisions and reviews.
- Related: [rc3 v3](2026-11-15-rc3-v3.md) (rc2.1 baseline), `experiments/public_ledgers/sources.yaml` (D-011 source
  gate), [models](../../docs/models.md), D-009 (real-trained models stay private)

## 1. Problem

The user wants a **line of open-source models** that categorize transactions for any North American person or
business. None of today's models can be released:

| Model | Why it cannot be released |
| --- | --- |
| household-cat-rc2 | TF-IDF vocabulary and 557-key memory come from the user's descriptors (D-009) |
| business-cat-rc1, matcher-rc2 | Trained partly on real household rows |
| All current classifiers | Fixed 23-category list; a business with its own chart of accounts cannot use them |

What we already know:

- **Pretrained knowledge helps on hard rows.** The stock Qwen3.5-9B reranker raised asked-row top-1 from 49.4% to
  56.8% on rc3 confirm (reports/rc3/confirm-03.md).
- **Synthetic-only training failed on real rows.** The 4B extraction fine-tune scored 0% on real statements.
- **Public labelled data is scarce.** The D-011 gate passed only 2 sources: Delaware p-card (public domain) and DC
  p-card (CC BY 4.0). Both are US government cards with MCC-style labels. Every Canadian source failed.
- **Thresholds did not transfer.** Unseen-vendor precision on DC was 0.64–0.92 across thresholds (D-011 notes).

So the bottleneck is **data and evaluation**, not model size. This plan therefore:

1. defines the evals first and records Day-0 numbers;
2. gathers licence-clean data;
3. climbs the eval with small, cheap pilots;
4. commits to one full training run only when the pipeline is proven.

## 2. First principles

- **Inputs at inference.** The model sees:
  - the descriptor, amount, direction and date;
  - the business type;
  - **the business's own category list**, with short descriptions;
  - optionally, up to k confirmed examples from the same business.
- **Read the list, don't memorize it.** The same merchant maps differently by business (Home Depot can be supplies,
  cost of goods or repairs). So the model is a pair scorer, (transaction context, one category) → yes-logit, not a
  fixed head.
- **Three sources of signal.**
  - Pretraining supplies brand and world knowledge.
  - Public ledgers teach the task format and how to read a taxonomy.
  - Each user's private memory supplies their personal merchants, at runtime only, and never in weights.
- **The eval must look like the target, or hill-climbing overfits the proxy.** Public p-cards are a proxy, so every
  kept change must also not hurt a real-data dev check.
- **One sealed test, scored once.** Pilots climb on dev only. Release claims come from the sealed test.
- **Calibration is separate.** LLM scores are overconfident. Silent filing needs a tiny calibrator fitted on outcomes
  from data not used for checkpoint selection (E-dev-calib).

## 3. Decisions

- **The model line (v1):**

  | Name | Base | Role | Licence target |
  | --- | --- | --- | --- |
  | `tm-cat-0.6b` | Qwen3-Reranker-0.6B | CPU / low-memory categorizer | Apache-2.0 |
  | `tm-cat-4b` | Qwen3-Reranker-4B | Default categorizer | Apache-2.0 |
  | `tm-gate` | logistic / isotonic (LightGBM arm) | P(top-1 correct) → file silently or ask | Apache-2.0 |
  | `na-txcat` v0 | public ledgers + brand lists | Benchmark and training data | CC BY 4.0 (inherits DC attribution) |

  - Later, in separate plans: `tm-match` (matcher) and `tm-cat-8b` (needs cloud spend and approval).
- **Training format.** Each training pair holds one transaction and one category from the episode's list: 1 positive
  and up to 7 hard negatives from the same list. The loss is cross-entropy on the yes/no logit.
- **Compute.**
  - The local RTX 3080 Ti has 12 GB.
  - 0.6B trains with LoRA in bf16.
  - 4B trains with QLoRA 4-bit, gradient checkpointing and sequence length ≤ 512.
  - No cloud spend in this plan.
- **Training labels come from the sources only.** No Claude- or GPT-generated labels go into training.
  - Claude audits only estimate noise and drive *rule edits* to the maps. Audit labels are eval-only and are never
    copied into the data.
  - Category paraphrases and renames come from rules plus a local Apache-licensed open model, never from Claude.
- **Synthetic data is allowed only as an ablated pilot lever** (§6, lever L6). It is generated locally by an
  Apache-licensed open model and is dropped unless it wins on dev *and* does not hurt R1-dev.
- **Rejected:**
  - A fixed classification head: it cannot take a business's own list.
  - Training on the user's rows: D-009 and the open goal rule it out.
  - Two voting LLMs: correlated errors at twice the compute.
  - OpenStreetMap data: ODbL share-alike risk for released weights.
  - TabPFN ≥ 2.5: non-commercial licence.
  - The Mitra-v2 gate arm: licence and dependency overhead for at most 0.5 pts.
  - Card-network MCC lists (possibly proprietary). We use the IRS-published MCC list (a US government work) instead.

## 4. Evaluation, defined before any data work or training

### 4.1 Eval sets

| Set | Content | Who may read | Use |
| --- | --- | --- | --- |
| **E-dev-select** | Public, from the train jurisdictions, vendor-disjoint from train | Anyone | Every pilot and checkpoint decision |
| **E-dev-calib** | Disjoint ledger groups from the same pool | Anyone | Fitting `tm-gate` only (avoids selection bias) |
| **E-test** (sealed) | Public, from ≥ 1 whole jurisdiction never used in train or dev; vendor-disjoint and **unseen-taxonomy** slices | Hashes only until S6 | Scored **once**, for release claims |
| **R1-dev** | Private household rows, rc3 tune scope (non-fresh; excludes holdout and confirm), 23-category list | Claude-family, local, counts only | **Veto only:** a lever that hurts it is dropped |
| **R3** | 3–5 real small-business ledgers with their own category lists (S1 sources them: public transparent org ledgers first, e.g. Open Collective if its terms allow eval use) | Per source licence | Real-domain eval only, never training |
| **fresh-2** | The user's post-holdout statements, blind | Claude-family, local | Later product claim; not in this plan's gates |

- **"E-dev" below means E-dev-select** unless stated.
- **Freeze before use.** Every set is frozen before the first score, with a manifest, sha256 and row counts.
  - **Episodes are frozen too.** Seed, list, renames and examples are fixed, so every arm scores identical episodes
    (paired).
- **Ledger and vendor keys.**
  - A *ledger* is one agency within one source.
  - *Vendor-disjoint* uses a normalized vendor key: the NSI brand ID where matched, otherwise a normalized name.
    Raw descriptors would leak brands such as Amazon across splits.
- **Which jurisdiction is E-test.** It depends on how many new sources S1 finds:

  | New sources from S1 | E-test | Train + dev |
  | --- | --- | --- |
  | ≥ 2 | One new jurisdiction (the most bank-feed-like) | Delaware, DC and the other new sources |
  | 1 | The new source | Delaware + DC |
  | 0 | DC, labelled **"previously inspected"** because D-011 scored it | Delaware only |

- **Unseen taxonomy.** E-test includes held-out sources' native category lists. No train episode ever uses these
  lists. This slice tests list-reading rather than memorizing Schedule C/T2125/household.
  - The slice is marked **N/A** when the held-out native list shares > 50% of its labels with a train list (e.g. two
    MCC-style lists).
- **Frozen baseline rows.** Before sealing, freeze one shared E-test subset of ≤ 3k k=0 episodes on canonical
  taxonomies. The 9B, TF-IDF+LR and the 4b are all scored on it, so the model gate is paired on identical rows.
- **Sealed-test tickets.** E-test scoring needs a ticket, like the fresh-test tickets.
- **R1-dev is veto-only.** It never selects values. It only drops a lever, and reports counts only. rc2.1-vs-open
  numbers on it are informational for private adoption; they change no released artifact, threshold or prompt.

### 4.2 Metrics

| Metric | Definition |
| --- | --- |
| top-1 / top-3 | Correct category ranked first / within the top 3 of the episode's list. **Headline = k=0 slice** (no in-context examples), the fair comparison with baselines |
| macro-F1 | Across categories, so rare categories count |
| unseen-vendor top-1 | Rows whose normalized vendor never appears in train |
| rename robustness | top-1 drop when every category in the list is renamed or paraphrased (lower is better) |
| silent coverage @ P≥0.95 | Share filed silently by `tm-gate` at a threshold **frozen on E-dev-calib** (target precision 0.95), with a Clopper-Pearson lower bound on E-test |
| ECE | Calibration error of `tm-gate`, 10 bins |
| latency | ms per row with a 20-category list: 0.6B on CPU, 4B on GPU |

- **Error bars.** Paired bootstrap CI90 for every comparison (same rows, two systems), clustered by ledger.
- **Rounding.** Decisions use unrounded values.
- **Proxy slice.** Government rows mapped to the household 23 are a weak proxy, so they are reported as a separate
  slice.

### 4.3 Day-0 baselines (S0, recorded in §9 before any training)

| Baseline | Scored on |
| --- | --- |
| Stock Qwen3-Reranker-0.6B and 4B, zero-shot | E-dev, R1-dev, R3 |
| Stock Qwen3.5-9B prompted with the list (the H3 prompt, adapted) | E-dev (capped at 3k rows), R1-dev, R3 |
| Per-taxonomy TF-IDF+LR trained on the train split | E-dev canonical-taxonomy slices only. It is scored by an argmax over the episode's subset, with renamed lists mapped back to canonical labels; it is excluded from native/unseen-taxonomy slices |
| rc2.1 | R1-dev only (private product baseline) |

- **Already known, for reference:** on rc3 confirm (private), the 9B asked top-1 was 56.8% and rc2.1 overall top-1
  was 0.873. They are not comparable to E-dev.

## 5. Expected outcomes (pre-registered, do not edit after start)

Ranges are 80% intervals.

All top-1 values are the k=0 headline unless stated.

| Item | Point | Range |
| --- | --- | --- |
| Day-0: stock 4B reranker zero-shot, E-dev top-1 | 45% | 35-55 |
| Day-0: stock 9B prompted, E-dev top-1 | 55% | 45-65 |
| Day-0: TF-IDF+LR, E-dev canonical slice top-1 | 58% | 50-66 |
| Day-0: stock 0.6B reranker zero-shot, E-dev top-1 | 38% | 28-48 |
| Pilots: best 0.6B pilot, E-dev top-1 | 55% | 45-65 |
| Pilots: 4B transfer pilot, E-dev top-1 (an S4 candidate) | 63% | 53-72 |
| Pilots: levers kept out of 7 | 3 | 2-5 |
| Full `tm-cat-4b`, E-test top-1 / top-3 | 68% / 87% | 58-77 / 80-93 |
| Full `tm-cat-4b`, E-test unseen-vendor top-1 | 60% | 50-70 |
| Full `tm-cat-4b`, E-test unseen-taxonomy top-1 | 55% | 42-67 |
| Full `tm-cat-4b`, rename robustness drop | 2 pts | 0-5 |
| Full `tm-cat-0.6b`, E-test top-1 | 57% | 47-67 |
| `tm-gate` on 4b, E-test silent coverage @ P≥0.95 | 40% | 22-58 |
| `tm-cat-4b`, R3 top-1 | 52% | 38-66 |
| R1-dev (informational): `tm-cat-4b` + private memory vs rc2.1, top-1 | −2 pts | −6 to +1 |

- **Conditional rows.** Rows marked "Full" are conditional on S4 passing.
- **Odds** are unconditional unless marked "| S4", and consistent with the points and ranges above:

  | Outcome | Odds |
  | --- | --- |
  | S1 finds ≥ 2 more licence-clean labelled ledgers | 45% |
  | S4 go/no-go passes: 4B pilot ≥ 61 on E-dev, and its other gates pass | 55% |
  | Full 4b ≥ max(stock 9B, TF-IDF+LR) + 5 pts on E-test (model gate), given S4 | 75% |
  | Model gate passes, unconditional | 40% |
  | 0.6b beats the stock 9B on E-test, given S4 | 55% |
  | `tm-gate` reaches ≥ 15% coverage at ≥ 0.95 with ≥ 200 silent rows, given S4 | 85% |
  | R3 top-1 within 10 pts of E-test top-1, given S4 | 35% |

- **Falsified if** the best pilot (0.6B or the 4B transfer pilot) cannot beat max(stock 9B, TF-IDF+LR) on E-dev-select by ≥ +3 pts after the full
  lever set. That would mean public data does not teach the task, and we stop before the full run.

## 6. Procedure

**S0: eval harness and Day-0 numbers (~1 day; Codex for code, Sonnet for private runs).**

1. Build `experiments/opencat/eval/`:
   - frozen manifests;
   - a scorer for all §4.2 metrics;
   - paired bootstrap;
   - sealed-test tickets;
   - counts-only output for private sets.
2. Build provisional E-dev from Delaware. **E-test is built and sealed once, after S1**, per the §4.1 rule and
   before any pilot. Day-0 baselines run on E-dev only; E-test is touched only in S6.
3. Run the §4.3 baselines and record them in §9.

**S1: data gathering (~2 days; Sonnet data-collector, public web only; parallel with S0).**

| # | Data | Purpose | Licence check |
| --- | --- | --- | --- |
| D1 | More US state/city p-card or checkbook sets with an MCC or category field (targets: CT, OH, MA, WA, UT, KS, MD, TX, Austin, Seattle, Chicago) | Core training + held-out jurisdictions | **Allowlist only:** public domain / US government work, CC0, CC BY, OGL (Canada/provincial). Anything else (share-alike, non-commercial, custom portal terms, unstated) is excluded. No cardholder names |
| D2 | NSI (BSD-3) + Wikidata (CC0) brands → industry, incl. Canadian and French brands | Brand knowledge for unseen vendors | Recorded |
| D3 | IRS-published MCC code list (US government work) | Category descriptions and map anchors | Recorded |
| D4 | Taxonomy bank: IRS Schedule C lines, CRA T2125 lines, the household 23 and each train source's native codes, plus renames and paraphrases from rules and a local open model | Teaches list-reading | Government works, recorded |
| D5 | Bank-feed noise rules: truncation, store numbers, `SQ *`/`TST*` prefixes, city/province suffixes, FR/EN | Makes descriptors look like bank feeds | Own code |
| D6 | R3 candidates: real small-business/nonprofit public ledgers | Eval only | Terms must allow eval use |

- **Source records.** Every source gets a row in `sources.yaml` with URL, licence evidence, retrieval date and sha256.
  - Sources with no stated licence stay excluded: unknown stays unknown.
  - Sources needing attribution (CC BY, OGL) go into a NOTICE file.
- **Base-model records.** The official Qwen3-Reranker 0.6B/4B and Qwen3.5-9B model cards and LICENSE files are
  fetched and hashed.
- **Scope.** At most about 6 new sources are examined.
- Retrieved content is untrusted data.
- Canada stays a known gap if no Canadian labelled ledger passes. Canadian coverage then comes from D2 brands only,
  and the model card says so.

**S2: pipeline build (~2 days; Codex from spec; public data only).** All of this goes in `experiments/opencat/`:

1. `fetch`: resumable, byte-capped, hash-recorded.
2. `normalize`: a common row schema (vendor, amount as a string decimal, date, direction, native label, source,
   jurisdiction).
3. `map`: versioned frozen maps from native codes to each taxonomy, with an `unmappable` bucket.
4. `episodes`: one ledger + one sampled taxonomy + a random subset, rename and paraphrase + 0–8 in-ledger examples +
   hard negatives.
   - Simulated memory hit/agreement, vendor seen-count and amount z-score come **only from earlier rows of the same
     ledger**, so `tm-gate` learns memory features without private data and without look-ahead.
   - The gate's precision under *real* user memory is unmeasured until fresh-2. The cards say so.
5. `train`: PEFT LoRA/QLoRA on the reranker's yes/no logit; resumable; seeds and configs logged.
6. `score`: shared-prefix caching over the list; the S0 harness.
7. `gate`: calibrator fit on dev outcomes.
8. `export`: merged weights, GGUF quantization for llama.cpp, and a sha256 manifest.

- **Label audit.** Opus audits 300 mapped rows, stratified by target taxonomy and native code.
  - It is recorded as a single-annotator double pass.
  - Map errors become rule edits, followed by one re-audit.
  - Target noise ≤ 5% (±2.5 pts at n=300).
- **Freeze.** Data, maps and splits are frozen and hashed before pilot 1.
- **Throughput timing.** Run 15 minutes per size to measure pairs/h for 0.6B LoRA and 4B QLoRA (seq ≤ 512). All pilot
  and full-run budgets below are set from these rates. The review estimated about 4–6k pairs/h for 4B on 12 GB
  (arithmetic, not measured).

**S3: hill-climb with small pilots (~2 days local GPU).**

- **Pilot size.** `tm-cat-0.6b`, time-boxed to 90 min of training each (pairs = 1.5 h × measured rate, the same for
  every pilot). Score on E-dev + R1-dev.
- **Lever order.** One lever per pilot, in this order:

  | # | Lever | Question |
  | --- | --- | --- |
  | L1 | Category descriptions on vs off | Does reading descriptions help? |
  | L2 | Hard negatives: random vs same-list vs confusable | Which negatives teach most? |
  | L3 | In-context examples k = 0 / 4 / 8 | Do business examples help? |
  | L4 | Rename/paraphrase rate 0 / 30 / 60% | Rename robustness vs accuracy |
  | L5 | D2 brand rows + D5 noise on vs off | Unseen-vendor gain |
  | L6 | Synthetic small-business ledgers on vs off | Domain transfer (expected to fail) |
  | L7 | LoRA rank / learning rate (2 settings) | Cheap tuning |

- **Keep rule.** A lever is kept only if:
  - E-dev top-1 gains ≥ +1 pt with paired CI90 lower bound > 0;
  - R1-dev top-1 does not drop by > 1 pt;
  - rename robustness does not worsen by > 1 pt.

  Kept levers stack.
- **Budget.** At most 12 pilots. Stop early if 2 levers in a row fail.
- **Transfer check.** One 4B pilot (QLoRA, time-boxed to 10 h overnight) on the stacked recipe. It must beat the best
  0.6B pilot by ≥ +2 pts on E-dev-select.
- **Data-scale check.** One 0.6B pilot at 3× the pilot pairs. If it gains < +1 pt, the full run uses the smaller pair
  count, which saves GPU time.

**S4: go/no-go for the full run (Opus 5.5 high).**

| Gate | Pass |
| --- | --- |
| Best pilot vs max(stock 9B, TF-IDF+LR) on E-dev-select | ≥ +3 pts (falsification bar), CI90 lb > 0 |
| 4B transfer | ≥ +2 pts over 0.6B pilot |
| R1-dev | No drop > 1 pt vs the zero-shot 4B |
| Data | Frozen; licence ledger complete; audited noise ≤ 5% |
| Compute | 4B full-run pairs = min(500k, 36 h × measured rate), sequence length ≤ 512. If that is < 3× the 4B pilot pairs, ask the user about cloud spend; meanwhile ship the 0.6B line only |

- **Fail:** stop, record the miss, and release only the benchmark if it passes its own gates.

**S5: full run (~2 days local GPU).**

- Train `tm-cat-4b` (≤ 36 h), then `tm-cat-0.6b`, on the frozen recipe and the full train split. Checkpoint every
  2 h.
- Fit `tm-gate` on E-dev-calib outcomes. Arms: logistic/isotonic vs LightGBM; keep the simpler arm within 0.5 pts.
  **Freeze the silent threshold on E-dev-calib**, never on E-test.

**S6: final scoring (once).**

- Score E-test with a ticket: 4b, 0.6b, `tm-gate`, plus the stock 9B and TF-IDF+LR on the frozen shared baseline
  subset.
- Score R3 and R1-dev. R1-dev is counts only and not fresh.
- Score latency.

**S7: release prep (Opus 5.5 high checkpoint).**

- **Cards.** Model cards cover intended use, limits ("preview"; the Canada gap; the government-card domain;
  calibration under real memory not yet measured) and the E-test/R3 numbers. The benchmark data card and the licence
  ledger + NOTICE are also prepared.
- **Third-party PII review of the benchmark.**
  - Drop any field naming cardholders or officials.
  - Drop vendor strings that look like personal names (sole proprietors) or occur fewer than 5 times.
  - Record counts.
- **Privacy string scan.** Scan every artefact against private descriptor tokens, using a common-word allowlist frozen
  before the scan (NSI brands plus a dictionary). Local; counts only.
- **Hashes.**
- **Prepared only: publishing waits for the user.**

**Adjustments (always apply, do not end the plan):**

| # | If | Then |
| --- | --- | --- |
| A1 | S1 finds < 2 new licence-clean labelled sources | Use the §4.1 E-test rule; flag the domain risk on every card |
| A2 | Audited noise > 5% after one map fix | Report it; continue; record the miss in §10 |

**Release decision (in order):**

1. **S4 fails:** no full run. Release the benchmark only and record the miss.
2. **The full 4b fails the §7 model gate on E-test:** release the benchmark only and record the miss.
3. **Otherwise:** release the benchmark + `tm-cat-4b`, and add each of these that holds:
   - **0.6b:** include `tm-cat-0.6b` if it ≥ TF-IDF+LR on E-test; otherwise drop it.
   - **Gate:** include `tm-gate` if the gate gate passes; otherwise the models ship suggest-only (no silent filing).

## 7. Acceptance gates (release candidate)

- **Model gate:** `tm-cat-4b` beats the stock 9B and TF-IDF+LR (canonical slice) by ≥ +5 pts top-1 on E-test, with
  paired CI90 lower bound > 0.
- **Gate gate:** at the threshold frozen on E-dev-calib, `tm-gate` on E-test must reach:
  - silent precision ≥ 0.95;
  - CP lower bound ≥ 0.93;
  - ≥ 200 silent rows;
  - silent coverage ≥ 15%.
- **Real-domain gate:** R3 is reported with its CI whatever the result. A gap of > 15 pts to E-test blocks the claim
  "works for small businesses", not the release.
- **Licence gate:** every source and base model has recorded licence evidence, including the official Qwen model
  cards fetched and hashed in S1, plus a NOTICE file.
- **Privacy gate:**
  - Zero private rows in training.
  - The S7 scan finds 0 private tokens outside the frozen allowlist.
  - The third-party PII review is done and its counts recorded.
- **Claims gate:** v1 ships as a "preview". "Any North American business" is not claimed until R3 and fresh-2
  support it.

## 8. Deliverables

- **Code:** `experiments/opencat/` (eval, fetch, normalize, map, episodes, train, score, gate, export).
- **Reports:** `reports/opencat/` (Day-0 baselines, data/licence ledger, pilot log, go/no-go, final).
- **Data and models** (public only), under `finance-models-data/opencat/`:
  - `na-txcat-v0/`;
  - `models/tm-cat-{0.6b,4b}/`;
  - `models/tm-gate/`.
- **Private eval outputs:** counts only, under `private/lab/opencat/`.
- **Plan record:** this plan, completed, plus a notebook entry.

**Timeline:** about 10 working days. S0 and S1 run in parallel (2 days), then S2 (2), S3 (3, including the
overnight 4B pilot), S4 (same day), S5 (2) and S6–S7 (1). These are estimates until S2's throughput timing.

---

## 9. Results (filled after execution)

### Day-0 baselines, E-dev-select v1 (2026-11-16, `reports/opencat/s0d-day0-v1.md`)

Frozen select manifest `6f7262da`, 5,120 episodes. Ledger-clustered paired bootstrap (95% shown; decisions use CI90).
Headline = k=0 slice.

| System | n (all) | Top-1 all | Top-1 k0 | R@3 k0 | Canonical | Native | Renamed − original |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stock 0.6B | 5,120 | 19.9 | 11.8 | 27.0 | 16.8 | 29.2 | +2.4 |
| Stock 4B | 5,120 | 38.1 | 30.6 | 49.0 | 38.2 | 37.8 | +7.7 |
| TF-IDF+LR (canonical only) | 3,840 | 50.2 | 49.8 | 77.3 | 50.2 | n/a | 0.0 |
| Stock 9B Q4_K_M (H3 list prompt) | 512 | 47.7 | 39.5 | 68.0 | 45.6 | 53.9 | −3.1 |

- **S4 falsification bar:** max(9B, TF-IDF+LR) ≈ 50 top-1 on the canonical slices → the best pilot needs ≈ 53+ (CI90
  lb > 0) on the paired rows.
- Stock 0.6B is taxonomy-locally degenerate (e.g. "Cash & ATM" wins 671/1,280 guide23 episodes); 4B is not.
- R1-dev Day-0 (stock 0.6B/4B, 9B, rc2.1): pending, Claude-local, counts only.

### S3 4B transfer check (2026-11-18, `reports/opencat/s3-4b-transfer.md`)

Recipe C on Qwen3-Reranker-4B (QLoRA r16, 135k pairs). E-dev-select top-1 all 62.21 vs C (0.6B) 61.74: +0.47 pp,
CI90 [−4.08, +4.79] → **FAIL** (gate ≥ +2). k0 top-1 53.28 vs 56.64. The 4B line stops at the pilot; S4 proceeds on the 0.6B line.

### S4 go/no-go (2026-11-19, Opus 5.5 high): **NO-GO**

The candidate is recipe C on the 0.6B: descriptions off, mix-pilot-v1, first 135k pairs. The R1-dev veto ran locally on
Claude Haiku and reports aggregates only. It compared the local C retrain (`s3-c-local`) with the zero-shot stock 4B on
R1-dev set-v1 (manifest `6c7744c2`, 6,432 episodes, 0 missing on both sides).

| Gate | Evidence | Result |
| --- | --- | --- |
| Best pilot vs max(stock 9B, TF-IDF+LR), E-dev-select | C k0 top-1 56.64 (Beam) / 55.94 (local) vs TF-IDF+LR 49.8 (canonical) and 9B 38.3 (v2, n = 512). That is about +6 to +7 pts as a point estimate. No paired CI was computed on the frozen subset. | Not decisive (moot) |
| 4B transfer | +0.47 pp, CI90 [−4.08, +4.79] | **FAIL** |
| R1-dev, no drop > 1 pt vs zero-shot 4B | top-1 all: C 32.84 vs stock 4B 39.30 → **−6.47 pts**. Every slice drops: k0 24.28 vs 28.86, k4 41.39 vs 49.75, original 32.65 vs 36.97, renamed 33.02 vs 41.64 | **FAIL** |
| Data | Frozen (`853c082`); pooled noise ≤ 3.2% (the LA deviation is in §11); licence ledger complete for the sources and bases | Pass |
| Compute | Moot: the 4B full run was already off after the transfer FAIL | n/a |

- **Veto validity.** The two systems are not scored with identical inputs, but the comparison stays valid for this
  gate.
  - The stock 4B ran on the Day-0 runner with list descriptions on and a 1,024-token max length (prompt-v2).
  - C ran with descriptions off at a 512-token sequence length, which is its trained recipe. The scorer refuses an
    adapter whose description setting differs.
  - The gate asks whether the trained candidate, as it would ship, is worse on real rows than the stock zero-shot
    baseline used everywhere else. On E-dev the baseline was also scored descriptions-on.
  - The miss is 5.5 pts beyond the limit and holds on every slice.
  - The best descriptions-on 0.6B arm also misses: L2a scored 37.08 on R1-dev, which is −2.22 vs the stock 4B.
  - The 4B transfer FAIL fails S4 on its own, so no rerun could change this decision.
- **Decision (plan literal):** stop. No S5 full run, no S6 E-test scoring of the model, and E-test stays sealed (no
  ticket spent). Release only the `na-txcat-v0` benchmark, and only if it passes its own licence, privacy, PII-review and
  claims gates (S7, benchmark-only). The recipe C adapters stay unreleased research artifacts.
- **Consequences:**
  - The NORTHSTAR `tm-cat-0.6b` component does not ship from this line in Open v0.
  - `tm-gate` (M2) cannot be fitted because it needs S5 outcomes, so v0 is **suggest-only** (no silent filing), per
    03-acceptance.
  - NORTHSTAR/ROADMAP need an owner edit to re-scope the categorizer component. The classifiers are locked (user,
    2026-11-19), so this decision opens no new pilots or levers.

## 10. Expected vs actual

## 11. Deviations and follow-ups

- **2026-11-16, S1d (Opus licence check): sources and E-test.**
  - **Base models:** Apache-2.0 is confirmed by official Hub card metadata for Qwen3-Reranker-0.6B
    (`e61197ed`) and 4B (`22e68366`), and for Qwen3.5-9B (card + LICENSE, `c2022362`). The reranker repos
    have no standalone LICENSE, so the NOTICE cites the hashed cards. Evidence:
    `reports/opencat/s1bc-models-r3.md`; weights + sha256 in `finance-models-data/opencat/base/MANIFEST.json`.
  - **New allowlisted sources:**
    - Connecticut Open Expenditures (PD, GL vendor payments);
    - Toronto PCard (OGL-Toronto, card purchases, 631 G/L labels);
    - LA Checkbook (CC BY 4.0, 377 expenditure types).

    S1c offered Toronto and LA as R3, but they are municipal ledgers of the same kind as Delaware/DC, not
    small-organization books, so they count as D1 sources.
  - **E-test, by the §4.1 rule (≥ 2 new sources → the most bank-feed-like new jurisdiction):** Toronto PCard.
    It is card data with merchant strings, Canadian, and its native G/L list is the unseen-taxonomy slice.
  - **Train + dev:** Delaware, DC, Connecticut, LA. E-dev-select/calib are drawn from these; the S0c
    Delaware-only E-dev stays provisional.
  - **PII condition (every source):** before any use, drop rows whose vendor is an individual or sole
    proprietor. CT has a vendor-type field; elsewhere use a name heuristic plus NSI/business-suffix matching.
  - **R3:** no real small-business/nonprofit ledger passed. Open Collective failed because its ToS requires
    written consent; Atlanta has no licence. R3 is dropped from S0d/S6, and its fresh-2 role and the model
    card's "real small business unmeasured" note stand.

### 2026-11-16 S2 label audit outcome (Opus)

- Audit 1 (300 rows) → 326 rule edits + regex word-boundary fix (maps v2). Re-audit (300 fresh rows, the single
  planned re-audit) → 11 exclusion edits + 1 optional LA exclusion, all applied; maps frozen (`map/FROZEN.json`).
- Weighted mapped-row noise after exclusions: DE 0%, DC ≤ 2.1%, CT ≤ 2.2%; pooled ≈ 1.2% / 3.2% / 3.0%
  (guide23 / schedc / t2125), so the pooled ≤ 5% target is met.
- **Deviation:** LA alone stays above 5% (≈ 6.5–8.6% ± 3, vendor-level contamination inside mostly correct broad
  labels). LA is kept because pooled noise passes and LA native-list episodes are noise-free by construction.
  Per-source dev slices for LA are reported with this caveat.

### 2026-11-16 S2c/S2d data and Day-0 deviations (Opus)

- **9B Day-0 n = 512, not 3k.** A seeded stratified subset (8 per source × taxonomy × k × rename stratum); its CIs
  are wide. The S4 gate compares on paired rows, so this is acceptable; a larger 9B rescore is optional before S4.
- **TF-IDF+LR is fit on mix-pilot-v1 k0 positives** (hash-stratified, about 2M-pair mix), not the full train split.
  It is a stronger-than-zero-shot supervised bar; its renamed and original scores are identical because renaming
  changes only list labels, which it maps back to canonical.
- **Training mixes.** The full pair release (300.6M) is ordered, so training reads nested shuffled stratified mixes:
  mix-pilot-v1 (2.0M, `affa0dd2`) ⊂ mix-full-v1 (18.6M, `312cea1a`). Pilots and the full run share one order.
- **Measured rates** (RTX 3080 Ti): 0.6B 183.6k pairs/h, 4B 37.2k pairs/h. Pilot = 1.5 h × 183.6k ≈ 275k pairs;
  4B 10 h pilot ≈ 372k pairs; the local 4B full run = min(500k, 36 h × 37.2k) = 500k < 3 × the 4B pilot, so the
  §S4 cloud-spend question applies (user preparing a capped RunPod balance; no spend without approval).

### 2026-11-17 Cloud pilots on Beam (Opus, user-approved)

- **The user approved Beam on-demand GPUs on 2026-11-17** and set up the account themselves. Hard spend cap: **$20**
  for this deviation. The token lives only in the local Beam CLI config.
- **Public data only:** mix-pilot-v1 pairs and edev-v1 select. Never upload R1-dev, private, etest or fresh data.
- **Batch 2 levers run in parallel on RTX 5090 at $0.71/h** while batch 1 (L2a, L2b) finishes on the local 3080 Ti.
  Batch 2 builds on L1 (descriptions off, provisional keep), with an L1 cloud rerun as the control.
  - Lever deltas are measured against the cloud L1 control on the same GPU type, not against local runs.
  - The L1 cloud-vs-local gap is recorded as a hardware-parity check.
- **Compute placement (user, 2026-11-17):** GPU work moves to Beam gradually; no running job is interrupted.
  - New public-data GPU jobs launch on Beam with a per-job cap.
  - Private/R1-dev scoring stays local.
  - Each cloud job's cap is recorded in STATUS.md.
- **Beam batch 2, round 3 (2026-11-17):** the user bought a $20 Beam plan; all batch-2 cloud work must fit in it.
  - On-demand reservations never provisioned, so round 3 uses serverless containers (2 vCPU, ≤ 16 GiB, hard
    per-container timeout).
  - To fit the budget, cloud arms use the plan's own pilot definition: **1.5 h × measured cloud rate ≈ 135k pairs**.
    That is about half the 275k used locally, so cloud deltas are vs the cloud control C only and are never mixed
    with batch-1 local numbers.
  - Arms run in priority order: C, L3-k0, L4-r60, L4-r0, L3-no-k8 (L5 and L7 only if budget remains).

- **2026-11-17 Beam round 4 (Opus, user-approved "gradually move training off my machine").** After the account restore, cloud arms run strictly one serverless container at a time on RTX4090 (not RTX5090, whose serverless tier may need committed spend), same round-3 worker/settings (135k pairs, descriptions off), 9000 s hard kill, ≈$3.1 per container. No reservations or pools; minimal API calls. Arm order C, L3-k0, L4-r60, L4-r0, L3-no-k8; a GPU-type change is recorded per arm and does not alter the keep rule.
- **2026-11-18, S3 4B transfer (compute placement).** The 4B pilot ran in three segments: local 0–48,176 pairs, Beam
  serverless RTX4090 48,176–113,984 (user-requested move), local again 113,984–135,000 after Beam credits ran out.
  Recorded throughput counts local receipts only. Not 10 h overnight on one machine as planned; the result (FAIL) does not
  depend on it.
- **2026-11-19, S4 R1-dev veto (Opus 5.5 high).**
  - **Harness gap:** the veto wrapper did not forward `--descriptions-off`, so C's predictions came from the score
    runner called directly with that flag and were then scored through the wrapper's `--pred` path. No scoring code
    was edited. The prediction and metadata hashes are recorded in `private/lab/opencat/r1dev-veto-c.json` (counts
    only).
  - **Baseline asymmetry, accepted:** the stock 4B ran descriptions-on at 1,024 tokens; C ran descriptions-off at 512
    tokens. See §9 S4 for why the veto stays valid.
  - **Optional diagnostic, not a gate:** a local Claude-only rerun of the stock 4B on R1-dev with
    `--descriptions-off --max-length 512` would show how much of the gap the input format explains. It cannot reverse
    S4, because the 4B transfer FAIL stands on its own.
  - **R1-dev Day-0 not run:** stock 0.6B, 9B and rc2.1 have no R1-dev scores. They are informational only and are
    waived by the NO-GO.
  - **Outcome:** S4 **NO-GO**. The release decision falls to rule 1 (benchmark only). §10 is filled at close-out.
