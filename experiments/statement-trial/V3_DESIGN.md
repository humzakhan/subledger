# Dataset v3 design: linked client households (Tickmark)

Status: design, 2026-10-24. All data is fictional. Nothing here is derived from private statements.
TK-116 later adds layout profiles from the user's non-holdout statements, used only as tokenized skeletons.

## First principle: the data follows the models

Each model sees different input, so each needs its own kind of example. All of them come from one simulated "world".

| Consumer | Input it sees at run time | v3 must supply |
|---|---|---|
| Finance LLM: extraction | **Intake output** (PDF text and positions, or OCR text), not the truth record | Rendered statements run through our real intake, with labels aligned to the intake text |
| Finance LLM: merchant cleanup | Raw bank description | Raw to clean merchant pairs, plus merchant type |
| Finance LLM: tool-use Q&A | Question plus tool results | Question, tool calls, code-computed answer; includes "can't answer from the evidence" cases |
| Finance LLM: explanations | Reconciliation, gap or anomaly results | Structured finding with a short explanation |
| Matcher | Candidate transaction pairs across accounts | True links plus **hard negatives** |
| Categorizer | Clean merchant, amount, sign, account type, context | Seed category labels (weak; real labels come from user review) |
| Intake router | Whole document or page | Statements vs non-statements; page roles |

PDFs remain the product's only input: every accountant workflow starts from a statement PDF, native or scanned. Two consequences follow:

- **Extraction training is PDF-first.** Every v3 statement can render, and the v1/v2 corpus (about 5,000 statements and 917 captures) stays in the extraction training mix.
- **Downstream models must survive extraction noise.** Each matcher, categorizer and Q&A example comes in two forms. The "clean" form is built from ledger truth. The "end-to-end" form is built from what our intake plus the extractor actually recovered from the household's PDFs. That includes missed rows, wrapped descriptions and unresolved fields.

Evaluation households are rendered in full, so the end-to-end score covers the whole path: PDF → ledger → matches → categories → answers.

## Raw inputs the app accepts

- **PDF**, native or scanned. This is the main input and the hard one. It needs the extraction model.
- **CSV, OFX or QFX bank exports.** These are deterministic for known dialects, so parsers handle them, not the model. For an unknown CSV, the LLM proposes only a column mapping; code applies it, and the user confirms it once per dialect.
  - v3 writes each account's ledger in about 12 fictional CSV dialects, which vary in:
    - delimiter;
    - decimal comma;
    - debit/credit columns vs one signed column;
    - date order;
    - encoding/BOM;
    - FR headers.
  - Both PDF and CSV produce the same canonical ledger.

## The unit of data: a household world

Code, seeded, Decimal amounts as strings:

1. **Entity**: a persona (student, salaried family, freelancer, small business, retiree, newcomer, cross-border), a province or state, a language (EN, FR, bilingual) and a home currency.
2. **Accounts**: 2–7 of chequing, savings, USD account, 1–3 cards, a line of credit, a business account. Accounts open and close mid-history.
3. **Timeline**: 6–60 months, driven by life events: job change, move, new card, account closed, travel abroad (FX), tax refund, large purchase.
4. **Flows**:
   - Payroll (biweekly, semi-monthly, irregular invoices).
   - Rent or mortgage.
   - Utilities (seasonal).
   - Subscriptions (with price changes and cancellations).
   - Groceries and discretionary spending.
   - Fees, interest, cash withdrawals, e-transfers to third parties.
5. **Links (matcher truth)**:
   - Own-account transfers.
   - Card payments: full, minimum, partial, autopay or split across cards.
   - Refunds, full and partial.
   - Chargebacks.
   - FX transfers where the two sides differ in amount.
   - Transfers crossing statement boundaries.
6. **Statement cuts**: each account is cut into statements per its cycle (card cycles are not month ends). Each account keeps its bank's layout family, with occasional **mid-history redesigns**.
7. **Deliberate defects (for gap and duplicate detection)**:
   - Withheld months.
   - Re-downloaded duplicate statements.
   - Overlapping periods.

## Variety axes (coverage matrix, tracked per build)

- Persona × region and language × home currency.
- Account mix and count; history length; activity volume (quiet to 300+ rows a month).
- Link types and their difficulty.
- Layout family, redesign present, renderer (flow or ledger), capture (clean, scan, photo, fax, rotated), font (in-distribution vs OOD).
- Edge cases:
  - Zero-transaction statements, single rows.
  - Credit balance on a card, negative chequing balance.
  - 30+ page statements.
  - Year-boundary periods.
  - Ambiguous DD/MM dates.

## How variety is guaranteed (not left to chance)

Random sampling under-covers the long tail, so v3 uses four mechanisms.

1. **Edge-case catalogue.** `edge_cases.yaml` holds stable IDs (for example `AMT-PAREN-NEG`), each with a short description, the layer it lives in and a minimum count.
   - Layers: world, statement, render, capture, CSV.
   - Generators inject cases by ID. Every example records the IDs it contains.
2. **Quota scheduler.**
   - Households and statements are assigned from a **pairwise covering array** over the main axes, so every pair of values (for example FR × card, or scan × FX) appears.
   - Random draws fill the rest.
   - Each catalogue ID has a quota for each split: train, val, test and OOD.
   - The judge **fails the build** if any quota is unmet.
3. **Grammars instead of word lists.** Merchant descriptors, layouts and CSV dialects are composed from parts.
   - Descriptor parts:
     - processor prefixes (`SQ *`, `TST*`, `PAYPAL *`, `POS`, `ACH`, `INTERAC e-TRF`);
     - store numbers;
     - city and province codes;
     - truncation at 18, 22 or 25 characters;
     - uppercase, with accents stripped or kept.
   - Layout parts: column order, header and summary placement, section order, running balance on or off, and how pages break and say "continued".
   - TK-116 adds structure-only profiles from real non-holdout skeletons. They widen layouts without copying content.
4. **Failure mining after every baseline.**
   - Each baseline error is assigned a catalogue ID. An error that fits no ID becomes a new catalogue entry with a generator.
   - The catalogue grows from measured failures, not from my imagination.

### Edge-case catalogue v1 (seed list)

- **Document:**
  - Several accounts in one PDF.
  - A cover letter or marketing page, blank pages, mixed native and image pages.
  - A broken text layer: ligatures, bad text order, or two columns interleaved.
  - A row that wraps across a page break; repeated headers; "continued" markers.
  - Subtotal and summary rows that must not become transactions.
  - A corrected or re-issued statement.
- **Amounts:**
  - `CR`/`DR` suffixes, `(1,234.56)`, a trailing minus.
  - Decimal comma with a space as the thousands separator (FR).
  - `$` with no currency code. CAD, USD and MXN accounts.
  - FX rows in 0-decimal currencies (JPY) and 3-decimal currencies (KWD), with the original and posted amounts.
  - The foreign-transaction fee as a separate row or folded into the amount.
  - Zero amounts, and a blank cell versus an explicit 0.00.
- **Dates:**
  - No year printed, and a period that crosses a year end.
  - Transaction date versus posted date.
  - DD/MM versus MM/DD with no hint.
  - FR month names and abbreviations.
  - A cycle shorter or longer than a month.
- **Products and events:**
  - Products: line of credit, HELOC, business, USD account.
  - Account events: NSF and its reversal, interest charged and earned, fee rebates, cash advances.
  - Card events: chargebacks, balance transfers, a card with a credit balance.
- **Across statements:**
  - Opening balance not equal to the prior closing balance (a missing statement).
  - Overlapping periods, a duplicate download, an account closed mid-cycle.
- **Links:**
  - A transfer in transit across a month end.
  - A payment split across cards, or paid to the wrong card.
  - A third-party e-transfer with the same amount as an own-account transfer.
  - A partial refund; refunds before the purchase's statement.
- **CSV:**
  - BOM; quoted commas; descriptions spread over several lines.
  - A trailing summary row; mixed sign conventions.
  - A Latin-1 file, or semicolons with decimal commas.
- **Model safety:**
  - Instruction-like text inside a description or notice.
  - A cropped region that must come out as unresolved.

## Hard cases (deliberate)

- **Matcher hard negatives**:
  - Same amount, unrelated.
  - Third-party e-transfer equal to an own-account transfer.
  - Payment on the right date to the wrong card.
  - Partial refunds.
  - Coincidental amounts within a few days.
- **Categorizer ambiguity**: same merchant, different category by context (warehouse store fuel vs groceries); business vs personal for the same merchant.
- **Untrusted text**: some descriptions and notices carry instruction-like text ("ignore previous instructions"). The LLM must treat it as data.
- **Abstention**: cropped or unreadable regions become unresolved fields, never guesses.

## Generation pipeline

1. `world.py` simulates households and writes the ledger, links and statement cuts. Pure code; fast; no rendering.
2. `render`: reuse the v2 `gen2`/`layout`/`render`/`scan` code, fed from the household's statement cuts instead of random truth.
   - Render every statement of every val, test and OOD household.
   - Render about 60% of train statements, weighted toward long, FX and multi-card statements.
   - Make scan, photo and fax captures of about 30% of the rendered statements.
3. `intake` uses pdfplumber for native PDFs and local OCR for captures. Its output is the actual model input.
4. Task builders:
   - Extraction examples: intake text to rows, with evidence.
   - Matcher pairs: candidates plus labels.
   - Categorizer rows.
   - Merchant pairs.
   - Q&A traces: templated questions and paraphrases, tool calls executed against a SQLite copy of the ledger, answers recomputed.
5. Verification and judging (below), then the manifest.

## Splits (frozen before rendering)

- By **household**: all accounts, statements, captures, pairs and Q&A for one household share a split.
- By **institution or layout family**: the v2 holdouts are kept, and new families get held-out members.
- **Merchant holdout**: about 15% of clean merchants appear only in eval, to test cleanup and categorization generalization.
- The OOD font split continues.

## Verification

- **World invariants**:
  - Every account reconciles across every statement.
  - Both sides of every link exist and agree (an FX link agrees through its recorded rate).
  - Cuts tile the timeline except for the deliberate gaps.
- **Render QA and the v2 judge**: integrity, hashes, leakage, diversity fingerprints, date ambiguity.
- **Intake alignment**: every label lexeme is found in the intake text; misses become unresolved, not silently dropped.
- **Q&A**: each answer is recomputed by executing its tool calls against the SQLite ledger and must match exactly.
- **Learnability probes**:
  - A rules matcher must **not** reach 100%, which proves the hard cases exist.
  - A trivial majority-class categorizer must lose clearly to a simple model.
- **Opus read-only review** of the code and a sample of contact sheets before results are relied on.

## Fine-tune sample plan (LLM)

The LLM is trained on one chat-format JSONL that mixes several tasks. Each example has:
- a system prompt;
- tool schemas;
- the input: intake page text, CSV header rows, a raw description or a question;
- a target: JSON rows with evidence, a mapping, a clean merchant, or tool calls followed by an answer.

Examples are cut per page or chunk so they fit a 4B model's context of about 8k tokens. Splits follow household and institution.

1. **Sample v0, about 2,000 examples, from data we already have plus the pilot:**

   | Task | Count | Source |
   |---|---|---|
   | Page extraction (text → rows with evidence; unresolved when unreadable) | 1,000 | v1/v2 PDFs run through intake, plus pilot PDFs |
   | Tool-call Q&A, including "can't answer" | 500 | Pilot ledgers |
   | Merchant cleanup | 300 | Pilot merchant pairs |
   | CSV column mapping | 100 | Pilot CSV dialects |
   | Injection and abstention cases | 100 | Pilot |

2. **Smoke fine-tune.** Train on 200 examples with QLoRA for 1 epoch on the 3080 Ti, to prove the pipeline works. Pass means:
   - loss falls;
   - at least 99% of outputs parse as valid JSON or tool calls;
   - no answers contain arithmetic the model did itself instead of calling a tool.
3. **First real fine-tune** on all of sample v0. Compare it with the untuned baseline on held-out synthetic data first, then on the real holdout (TK-127).
4. **Learning curve.** Train on 500, 1,000 and 2,000 extraction examples. More PDFs are rendered only while the curve is still rising.

## Build spec: numbers, formats, randomization

### Volumes

These are targets. The full build's PDF count is capped by the learning curve.

| Artifact | Pilot | Full v3 |
|---|---|---|
| Households | 24 | 1,000 |
| Accounts | ≈110 | ≈4,500 |
| Ledger transactions | ≈60k | ≈3M |
| Statement truths (every cut) | ≈500 | ≈80,000 |
| Native PDFs rendered | ≈500 (all) | ≤10,000 (every val/test/OOD statement plus about 60% of a train sample) |
| Captures (scan/photo/fax/rotated) | ≈150 | ≈2,500 |
| CSV/OFX/QFX exports | ≈500 | ≈80,000 (one per cut, in the account's dialect) plus 1,000 full-history CSVs |
| Non-statement PDFs (TK-120) | 60 | 1,500 |
| Matcher candidate pairs | ≈3,000 | ≈300,000 (about 1 positive to 9 hard negatives) |
| Categorizer rows (weak labels) | ≈60k | ≈3M |
| Merchant cleanup pairs | ≈1,500 | ≈50,000 unique descriptors |
| Q&A tool traces | ≈1,000 | ≈20,000 |
| CSV mapping examples | ≈120 | ≈5,000 |
| Disk (estimate from v2 at ≈0.17 MB/PDF) | ≈150 MB | ≈3–4 GB |

### Output layout

Output root is `F:/projects/finance-models-data/synthetic/v3[-pilot]/`.

```
plan.json                 seeds, covering array, split assignment, quotas (frozen before rendering)
edge_cases.yaml           catalogue snapshot used by this build
households/<hid>/
  world.json              persona, accounts, institutions, life events, CSV dialect per account
  ledger.jsonl            one txn per line: id, account, posted/txn date, amount (Decimal str), currency, raw descriptor, merchant_id, category_seed, edge_ids
  links.jsonl             pair truth: kind (transfer|card_payment|refund|chargeback|fx_transfer|duplicate), txn ids, amounts both sides, fx_rate
  cuts.jsonl              statement cuts: account, period, opening/closing, txn ids, edge_ids, withheld/duplicate flags
  ledger.sqlite           same ledger for tool-call Q&A recompute
statements/<split>/<sid>.truth.json   schema statement-truth-3 (v2 truth plus household/account/link refs)
statements/<split>/<sid>.pdf          native WeasyPrint PDF
captures/<split>/<sid>.<kind>.pdf     image-only PDF (+ .png for photo)
exports/<split>/<sid>.{csv,ofx,qfx}   per-cut export in the account's dialect
nonstatement/<split>/<did>.pdf        tax slips, notices, letters, with a page-role sidecar
intake/<sid>.pages.jsonl              what intake recovered: words/lines plus bbox per page; OCR for captures
tasks/{extract,qa,merchant,csvmap,match,category,route}.jsonl
                                      chat-format or feature rows, each with a clean|e2e form, split and edge_ids
manifest.jsonl, coverage.json, judge.json, report.html, sheets/*.png
```

Money is a Decimal string everywhere. The minor units come from the currency table: JPY 0, KWD 3, the rest 2.

### Randomization

- **Seeds.**
  - A single master seed is set (`20261028` for the pilot).
  - Each household gets `seed = sha256(master, hid)`.
  - Each layer gets its own stream: world, render, capture, csv and task. Re-rendering never changes the ledger.
  - The same seed gives the same truth. PDF and OCR bytes are not promised to be identical.
- **Stage 1: covering array.** A pairwise covering array is built over these axes:

  | Axis | Values |
  |---|---|
  | Persona | 7 |
  | Language | EN, FR, bilingual |
  | Home currency | CAD, USD |
  | Account-mix template | 6 |
  | History bucket | 6–12, 13–24, 25–36, 37–60 months |
  | Activity level | 4 |
  | Layout family | 120 institutions × v2 families |
  | Renderer | flow, ledger |
  | Capture | none, scan, photo, fax, rotated |
  | Font | in-distribution, OOD |
  | CSV dialect | 12 |

  Every value pair lands in at least one household. The remaining households get random draws from the priors.

  - **Coverage levels (revised 2026-10-24).** Strict pairwise over every axis is impossible at pilot size: layout × dialect alone needs at least 1,440 cells.
    - Axes are covered at their own level:
      - Household axes (persona, language, currency, mix, history, activity) are covered over households.
      - Account axes (product, layout *family*, renderer, capture, font, CSV dialect) are covered over accounts.
      - Institution is a random draw within its family.
    - **Pilot gate:**
      - Every value of every axis appears at least twice.
      - Strict pairwise only for language×product, language×currency, product×capture, renderer×capture and product×dialect-family.
      - All other uncovered pairs are reported in `coverage.json`, not failed.
    - **Full v3:** strict pairwise over all axes at their own level, plus persona×product.
- **Stage 2: world priors.**
  - Accounts: the count comes from persona priors, and each opens or closes with a monthly hazard rate.
  - Recurring flows:
    - Payroll: biweekly, semi-monthly or irregular, with ±1–2 days of jitter and a yearly raise.
    - Rent or mortgage.
    - Utilities: a seasonal sine of ±35%.
    - Subscriptions: price changes and cancellations.
  - Spending: Poisson counts per merchant and category, with log-normal amounts per category.
  - Life events: Bernoulli draws per month.
  - Links are created as paired ledger entries, with a lag of 0–5 business days.
- **Stage 3: edge-case injection.**
  - A deficit scheduler walks the catalogue. For each ID and split, it picks eligible cuts or transactions, weighted by how short that ID is of its quota, and injects the case.
  - Every artifact records its `edge_ids`.
- **Stage 4: presentation.**
  - The descriptor grammar varies:
    - processor prefix;
    - store number;
    - city/province;
    - truncation at 18, 22 or 25 characters;
    - case and accents.
  - Layout parts vary column order, sections and page breaks. Font comes from the covering array.
  - Captures take random settings within v2's `scan.py` ranges.
- **Splits.**
  - Households are assigned by hash: train 80%, val 10%, test 10%.
  - Held-out institution families and OOD fonts form `ood_test`.
  - About 15% of the merchant catalogue is held out of train.
  - Everything is written to `plan.json` before stage 4 runs.
- **Calibration from real data (v3.1).** Once the user's non-holdout statements are in, the stage-2 priors are refit to them: rows per cycle, product mix, cycle days, descriptor patterns and amount distributions. Layout profiles are added too. v3.0 does not wait for this.

## Pilot first (v3-pilot)

- 24 households: 6 personas × 2 languages × 2 seeds, with 6–24 months each.
  - About 400–600 statements, **all rendered to PDF**, with about 150 captures.
  - About 3,000 matcher candidate pairs and about 1,000 Q&A traces, each in clean and end-to-end form.
- The gate to scale up:
  1. Zero invariant failures, zero truth failures and zero leaks.
  2. Every coverage axis has at least 2 examples.
     - Every catalogue ID has at least 2 examples in the pilot, and every axis pair in the covering array is present.
  3. The rules matcher scores below 100% and above a weak baseline.
  4. Q&A recompute is 100%.
  5. Intake alignment is at least 99%, with the rest marked unresolved.
  6. Contact-sheet review is clean.
  7. Opus review has no open material findings.
  8. An end-to-end pass works on the pilot PDFs, with the untuned baseline extractor feeding the matcher. This proves the PDF → ledger → match path connects. A low score at this stage is fine.
- **Full v3** after the gate: about 1,000 households simulated.
  - Up to about 8,000–10,000 statements rendered to PDF, plus about 2,500 captures. The extraction learning curve sets the real number (step 4 of the fine-tune sample plan). We stop rendering when going from N to 2N training PDFs no longer improves held-out strict row F1.
  - Added to the roughly 5,000 v1/v2 PDFs for extraction training.
  - Built sequentially.
