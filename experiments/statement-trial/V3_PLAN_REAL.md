# Dataset v3, revised plan: real-data-anchored (2026-10-24)

This revises `V3_DESIGN.md`. The mechanisms in that file still stand: the household
world, the edge-case catalogue, the covering array, seed streams and frozen splits.
What changes is that the user's real statements now anchor the recipe, the training
signal and the final test.

This file contains no real content. All real numbers stay under
`F:\projects\finance-models-data\private\real-v1\`. They are processed only by local
code and by the local model, Qwen3.5-9B Q4_K_M on llama.cpp; see
`experiments/real-extract/MODELS.md`.

## 1. What real data we have

| Source | Statements | Ledger rows | Work / holdout |
|---|---|---|---|
| Amex credit card | 26 PDF + 30 CSV (one per cycle, May 2024 – Oct 2026) | 1,497 | 1,252 / 245 |
| Tangerine credit card | 10 PDF (Dec 2025 – Oct 2026) | 781 | 436 / 345 |
| Tangerine chequing (2 accounts in one PDF) | 9 PDF (Jan – Sep 2026) | 262 | 174 / 88 |

State after steps 1–4 (`experiments/real-extract/`):
- **Extraction:** all 45 PDFs reconcile to the printed balances, with zero unassigned words.
  Month-to-month continuity passes, and the Amex CSV↔PDF match is 100%.
- **Ledgers:** one per account, with PDF and CSV rows merged.
- **Categories (provisional, taxonomy-v0):** 227 assigned by rules and 2,313 by the local
  model. 717 are low confidence, and the two prompt variants agree on 90% of categories.
- **Matches:** 32 card payment↔chequing pairs, 10 transfers and 7 refunds.
  Pre-2026 card payments are out of chequing coverage.

**Holdout:** the latest 6 Amex cycles and the latest 3 Tangerine cycles per account.
- It is never used to tune extractors, prompts, rules or the generator.
- It is never augmented, and never used to fit profiles.
- Its labels become evaluation gold only after the user has reviewed every row.

## 2. Roles of real data

Real data plays four roles. Each has its own privacy tier.

| Role | What | Who sees it | Tier |
|---|---|---|---|
| **A. Real gold** | Work-split ledgers, statement JSON, categories and matches, after user review | Local code, the local model, the user | private |
| **B. Calibration profiles** | Distributions fitted on work data only (see §3) | Local generator at runtime; cloud agents see only the profile *schema* and numbers-free summaries | private |
| **C. Layout templates** | Amex-like and Tangerine-like HTML templates rebuilt from the content-free skeletons (geometry, fonts, kept labels) | Anyone | public-safe |
| **D. Real-world test** | The holdout statements, ledgers and labels | Local scoring scripts only | private, eval-only |

There are two output datasets:
- **`v3-public`:** synthetic only. It uses roles B and C as parameters and contains no real
  rows. It can be shared if the user approves.
- **`v3-private-mix`:** `v3-public` plus real gold (A) plus real-anchored variants (§4.3).
  It is local only, never published, and used to train the user's own local models.

## 3. Calibration profiles (role B)

`profile.py` computes these locally from the work ledgers and extractions. It writes
`private/real-v1/profiles/<account>.json`; there is a fixed schema, and Sol writes the
code against a fictional profile of the same schema.

Each profile holds:
- **Statement shape:**
  - rows per statement;
  - pages per statement;
  - section structure: card-member sections and multiple accounts per PDF;
  - summary fields present;
  - cycle days and the closing day.
- **Amounts:**
  - a log-amount mixture for each category and sign;
  - the share of round amounts;
  - the FX row rate and the FX currency mix;
  - the refund rate;
  - the interest and fee rate.
- **Timing:**
  - day-of-week and day-of-month histograms;
  - the posting lag (transaction date to posted date);
  - the payment lag after the closing date.
- **Behaviour:**
  - the category mix for each account;
  - recurring merchants: count, cadence and amount jitter;
  - payment behaviour (full, partial or minimum);
  - transfer frequency between the user's accounts.
- **Descriptor grammar (shapes only):**
  - token-shape n-grams, e.g. `AAAA* AAAAA 9999 AAAAAAA AA`;
  - the length distribution;
  - casing;
  - store-number, city and province suffix patterns;
  - POS and channel prefixes.

Real merchant strings never enter `v3-public`. The merchant names there come from
public lists and grammars, and are then shaped by these patterns.

Profiles are smoothed and widened before use: every parameter gets a sampling range
around the real value. That way the generator covers the user's banks *and* neighbouring
behaviour, rather than cloning one person.

## 4. Generation

### 4.1 Synthetic households (bulk of `v3-public`)
This is the world generator from `V3_DESIGN.md` (resume TK-117), changed in three ways:
- **Calibration:** about 30% of households are parameterized from a sampled real
  profile (jittered). The other 70% use broad priors across Canadian/US banks, so the
  dataset does not overfit one user.
- **Layout families:**
  - Amex-like and Tangerine-like real-geometry templates (role C) make up about 25% of
    renders;
  - the existing 120 synthetic institution layouts and 3 renderers make up the rest;
  - the OOD split holds out whole families.
- **Real mechanics, encoded as generator rules:**
  - two accounts in one chequing PDF;
  - card-member sections;
  - CSV-only cycles;
  - posting lag;
  - payment-from-chequing links.

### 4.2 Non-statement documents
`nonstatement.py` (nonstatement-4, reviewed and clean) is unchanged.

### 4.3 Real-anchored variants (in `v3-private-mix` only)
For each **work** real statement, `variants.py` creates N variants locally. It keeps the
exact real layout and structure, then changes:
- merchants (swapped within the same category);
- amounts (redrawn from the category's distribution);
- dates (shifted by whole cycles).

It then recomputes every summary field and running balance, so each variant still
reconciles, and re-renders the variant in the real-like template.
- Variants inherit their parent's split, and they are all work.
- They teach the exact real layouts without memorizing real values.
- The pilot uses N = 5; the full build uses N = 30.

## 5. Randomization per model

All randomness comes from `sha256(master_seed, layer, id)` streams (world, render,
capture, csv, task). The covering array guarantees the listed pairs, and the edge
catalogue enforces per-split quotas.

### 5.1 Finance LLM (Qwen3.5-4B QLoRA)
Tasks: PDF/CSV extraction to JSON, Q&A over the ledger with code-computed answers,
merchant cleanup, CSV column mapping, and injection/abstention.

The extraction input varies along these axes:
- **Layout:** layout family × renderer × font.
- **Page structure:** page breaks inside tables, wrapped descriptions and multi-line rows.
- **Row content:** rows per statement from the profile range (including empty
  statements), FX rows, refunds, credits, fees and interest.
- **Sections:** card-member sections and two accounts per PDF.
- **Format and language:** EN, FR or bilingual; French amount and date formats.
- **Captures:** 30% get a scan, photo, fax or rotation capture, plus mixed native and
  image pages.
- **CSV:** 12 CSV dialects, including the real Amex header shape.
- **Non-statement and safety:** non-statement documents and prompt-injection text.

Q&A:
- Template families: totals, by-category, by-merchant, by-period, recurring, largest,
  payments, interest, FX, reconciliation and "can't answer".
- These are crossed with household × time range × language.
- Answers come from tool traces over the ledger; the model never does arithmetic itself.

Merchant cleanup:
- The input is a raw descriptor generated by the grammar, with noise: truncation, store
  numbers, city/province suffixes, POS/Interac prefixes, casing and accents.
- The target is the canonical name.

### 5.2 Categorizer
- **Labels:** taxonomy-v0 (23 categories plus refund/recurring/FX/business flags),
  mapped to the TK-113 taxonomy when it lands.
- **Class balance:** each split's mix comes from the real category mix (smoothed),
  blended with a floor so that rare classes get at least 2% each.
- **Descriptor variety:** for each category, public merchant lists × the descriptor
  grammar × noise. Amounts are conditioned on the category.
- **Hard cases:**
  - multi-category merchants (warehouse clubs, gas stations with stores, pharmacies with
    groceries);
  - refunds;
  - FX rows;
  - transfers that look like income;
  - payments that look like purchases;
  - business vs. personal.
- **Context features:** sign, account type, amount and recurring cadence.
- **Real signal:** the user-reviewed work rows go into `v3-private-mix` training, and the
  holdout rows are the real test.

### 5.3 Matcher
- **Pair types:**
  - card payment ↔ chequing debit;
  - internal transfer ↔ counterpart;
  - refund ↔ purchase;
  - CSV row ↔ PDF row;
  - receipt ↔ card row;
  - e-transfer ↔ deposit.
- **Lags:** posting lags of 0–7 days, plus weekend and holiday shifts.
- **Hard cases:**
  - exact vs. FX-converted amounts;
  - partial and split payments;
  - several payments in one cycle;
  - descriptor mismatch (a bank memo vs. the card's "PAYMENT RECEIVED").
- **Negatives:** 1 positive to 9 negatives. At least half are hard negatives: same
  amount but outside the lag window, same merchant with a different amount, or a
  same-amount purchase in the same week.
- **Real signal:** the 49 real matched pairs (after review) are training gold in
  `private-mix`, and the holdout pairs are the real test. Ambiguous real pairs are
  kept as explicit "ambiguous" examples.

## 6. Pilot first (TK-128, revised)

**Scale:**
- 24 households, about 500 synthetic statements and 72 non-statement documents;
- plus 33 work real statements × 5 variants = 165 real-anchored statements;
- about 2,000 LLM chat examples, about 60k categorizer rows and about 3k matcher pairs.

**Verification gates:** all eight must pass before the full build.

1. **Truth integrity:**
   - every synthetic statement and variant reconciles;
   - the rendered text matches the truth (judge);
   - zero unassigned words when the real extractors are run on the real-like templates.
2. **Coverage:**
   - every edge ID meets its per-split quota;
   - the pilot pairwise rule passes (see `V3_DESIGN.md`).
3. **Split hygiene:**
   - no household, real parent or layout family crosses splits;
   - no holdout file is used anywhere in generation;
   - the receipts prove it.
4. **Realism:** checked locally and reported as numbers only.
   - The KS/JS distance between pilot and real work profiles, for each §3 statistic, is
     under its threshold.
   - A real-vs-synthetic classifier on skeleton features plus row statistics scores
     AUC ≤ 0.75 on real-like families.
5. **Extractor transfer:** the real extractors run on real-like synthetic renders, and the
   synthetic extraction accuracy equals truth. This proves the templates match the real
   geometry.
6. **Model smoke:**
   - QLoRA on 200 examples for 1 epoch on the 3080 Ti;
   - the loss falls;
   - at least 99% of outputs are valid JSON or tool calls;
   - the model does no arithmetic.
7. **Usefulness on real holdout:**
   - the base model is compared with the pilot-tuned model on the real holdout:
     extraction field and row F1, categorizer macro-F1, and matcher pair F1;
   - pilot-tuned must beat base on all three, and must not regress on synthetic test/OOD.
8. **End-to-end:**
   - real holdout PDF → intake → extraction → ledger → matches;
   - every reconciliation that the extractors pass today still passes.

Outputs:
- `F:\projects\finance-models-data\synthetic\v3-pilot\` (public tier);
- `private\real-v1\v3-pilot-mix\` (private tier).

## 7. Full build

The full build happens only after every pilot gate passes. Its size is set by the
learning curve: train on 500, 1k and 2k examples and score on the real holdout. Scale
the axis that is still improving.

| Item | Ceiling |
|---|---|
| Households | 1,000 |
| Synthetic statements | about 80k truths, ≤10k PDFs rendered |
| Real-anchored variants | 33 × 30 ≈ 1k |
| LLM examples | ≤20k |
| Categorizer rows | ≤3M |
| Matcher pairs | ≤300k |

## 8. Order of work

1. **User review of the labels:**
   - `real-v1/labels/review.csv` (661 rows) and `review_holdout.csv` (678 rows);
   - then `apply_review.py`.
   - The holdout must be fully reviewed before gate 7.
2. `profile.py`, which fits the role-B profiles on work data, plus a profile-schema doc
   that Sol can use.
3. The real-like templates (role C) from the skeletons, validated by gate 5.
4. Resume the world generator (TK-117), calibrated by the profiles. Then `variants.py`.
5. Task builders: LLM tasks, categorizer rows and matcher pairs.
6. Build the pilot, then run gates 1–8.
7. If the pilot passes, run the learning curve, then the full build.

Execution: Sol and Luna T3 threads write and run all of the code. Claude orchestrates
and reviews. No cloud agent ever sees real content; it sees only skeletons, schemas and
aggregate reports.
