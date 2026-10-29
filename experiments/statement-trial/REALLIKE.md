# Real-like layout trial (Dataset v3, step 3)

Completed locally on Humza-Desktop / WSL Ubuntu, 2026-10-24. No commits.
This is fictional development data and extractor-transfer evidence, not reviewed
real gold, a released dataset, or a claim of visual identity with bank documents.

## Results

All 30 fictional PDFs pass gate 5. The unchanged `real-extract/extract.py` and
`validate.py` run against a synthetic-only root. Their console output is captured;
the trial prints pass/fail and counts. Every applicable validation check passes.

| Template | Statements exact / rendered | Rows | Pages | Exact field/inventory checks | Unassigned words | Wrapped rows | FX rows | Statements with a table section spanning pages |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| `amex_cc` | 10 / 10 | 508 | 58 | 12,086 / 12,086 (100%) | 0 | 254 | 42 | 6 |
| `tangerine_cc` | 10 / 10 | 508 | 26 | 11,810 / 11,810 (100%) | 0 | 254 | 42 | 4 |
| `tangerine_chq` | 10 / 10 | 675 | 29 | 13,618 / 13,618 (100%) | 0 | 112 | 58 | 6 |

Each family has transaction-count cases 0, 1, 5, 12, 25, 40, 65, 90, 120 and
150. Chequing's second account has floor(first-account count / 3) rows: all ten
PDFs contain exactly two account sections (20 sections total). The card cases
have two fictional card members; Amex groups activity under their headings.
Payments, refunds, rewards, fees, interest, explicit posting lags, FX lines and
wrapped descriptions occur in the nonempty cohort. The empty case retains its
printed zero components and balance/section structure.

Reconciliation, coverage, row sanity, table-row recovery and field integrity pass
10/10 for each family. Component checks pass 10/10 for each card family and are
not applicable to chequing. Continuity and CSV crosschecks are not applicable:
these are independent cycles with deliberate gaps and no CSV counterpart.

The field denominator includes scalar comparisons and array-length checks.
Expected results are built from fictional truth and the physical page plan
**before** rendering. Comparisons cover statement metadata, all printed summary
labels/raw values/values/units/dates/pages, rates and points, every transaction's
dates/raw dates/description/line text/raw and signed amount/currency/sign rule/
kind/section/page/index, FX fields, card reward fields, running balances, and
chequing account-section metadata. Extra/missing transactions, summaries and
account sections fail. Decimal values compare exactly without floating point;
raw strings compare verbatim. PDF evidence coordinates, word IDs, font names,
parser bookkeeping and residual prose are not fictional financial truth fields;
the unchanged validator checks the evidence inventory and description assembly.

## Geometry (shape statistics only)

References are the 20 Amex, seven Tangerine card and six Tangerine chequing
work-split skeletons. No holdout skeleton or real source PDF was used.

| Template | Table-anchor position MAE (pt) | Occupied column-edge MAE (pt) |
| --- | ---: | ---: |
| `amex_cc` | 0.0000 | 5.4853 |
| `tangerine_cc` | 0.0103 | 1.3807 |
| `tangerine_chq` | 0.0008 | 1.3100 |

`reallike_geometry.py` calls the same `read_words`, `account_tokens`,
`normalize_token`, `common_words` and `render_document` functions and the same
80% document-frequency rule as `skeleton.py` on synthetic PDFs. It writes 30
synthetic content-free skeletons plus their vocabularies. The real side reads
only the already-authorized skeleton JSON files. Reports contain shape statistics.

Anchor MAE is the mean absolute x/y centroid difference for table-header labels,
separately for first and continued tables. A new account's table header is
distinguished from a bare continuation and compared relative to its section
heading. Shape-masked synthetic header labels are matched only at their known
x-band. All six Amex, 12 card and eight chequing reference anchor groups match.
These numbers measure table anchors, not every legal/marketing word on a page.

Column MAE is the average of absolute differences of **mean occupied left/right
word edges** for each column in dated, shape-detected rows. It includes natural
fictional descriptor/amount-length differences and font substitution effects;
it is not a claim that text fills an entire column. Per-column deltas, sample
sizes and row-step medians are in `geometry-report.json`. The fixed parser bands
are preserved, without changing the parser:

| Template | Transaction date | Posting date | Description | Amount | Additional columns |
| --- | --- | --- | --- | --- | --- |
| Amex | x < 55 | 55–94 | 94–460 | x > 460 | member sections |
| Tangerine card | 38–88 | 88–138 | 138–258 | 282–333 | category 258–282; reward 333–375 |
| Tangerine chequing | x < 150 | — | 200–425 | 425–500 | running balance x ≥ 510 |

Single-line row steps are 15.6 pt, 15.3 pt and 14.1 pt respectively. Amex
continuations add 10.2 pt. Card two-line descriptions use ±4.2 pt around the
date/amount baseline and an 18.7 pt row step. Chequing uses ±5.4 pt and a 24.9 pt
step. A wrapped first row on a continuation page gets 5.4 pt additional clearance.
Manual pagination keeps rows together and repeats headers. This trial spans
tables across pages; it does not split one description between two pages.

## Fonts and page boxes

| Skeleton font | Allowlisted local substitute | Usage |
| --- | --- | --- |
| BentonSans-Book | OpenSans-Regular.ttf | Amex regular text |
| BentonSans-Bold | OpenSans-Bold.ttf | Amex headings |
| Helvetica | NimbusSans-Regular.otf | Tangerine regular text |
| Helvetica-Bold | NimbusSans-Bold.otf | Tangerine headings |

Observed font sizes are retained for the modeled sections (Amex body 10 pt,
continuations 8 pt, table headings 6 pt; card rows 7 pt/headings 6 pt;
chequing body 9 pt/headings 12 pt). CSS line-box offsets are calibrated to
pdfplumber's glyph-top coordinates. Font files remain in
`/home/humza/statement-trial/fonts`, and each receipt records their SHA-256 hashes.
Helvetica-Oblique legal text and tiny special/unknown logo fonts are omitted.

Page boxes are **inferred**, since skeleton-v1 stores words but no MediaBox or
CropBox: Amex 558 × 756 pt, Tangerine card legal 612 × 1008 pt, chequing letter
612 × 792 pt. CSS page margins are zero; content uses the skeleton's absolute
insets (Amex approximately 14.4–18 pt left, card 36–42 pt, chequing 43.2 pt).
Exact source page boxes and physical margin widths remain unverified under the
current read boundary. Rectangles, strokes and fills are inferred from text
positions because skeleton-v1 has no graphics geometry.

## Truth adapter and rendering

`reallike_render.render(family, truth, out_pdf)` accepts a bounded
`statement-truth-2` subset with `fictional: true`, `language: en`, `currency: CAD`.
It validates exact amounts, cycle bounds, directions, balances and FX arithmetic
before rendering. It writes the PDF and `<stem>.truth.json` containing the input
truth, independently planned expected extraction, renderer/WeasyPrint version,
template/code/font hashes, truth hash and PDF hash. There are no real-file reads
in the renderer. The Jinja entry points use a shared positioned-page template and
CSS; the typed Python layout planner owns the geometry and bounded pagination.

- Common fields: `schema`, `fictional`, `product`, `language`, `currency`,
  `period_start`, `period_end`. Statement date equals period end.
- Cards: `product: credit_card`, `account_number`, `previous`, `new_balance`,
  `minimum`, `due_date`, `credit_limit`, `available`, `cash_limit`,
  `available_cash`, `cards: [{holder, last4}]`, `rows`.
  Optional `apr_purchase`/`apr_cash` default to `19.99`, and
  `points_previous`/`points_earned` default to 1000/100.
- Rows: `trans_date`, `post_date`, `description`, nonnegative `amount`,
  `direction: credit|debit`, `kind`, optional `fx: {currency, amount, rate}`.
  `card` indexes the member array, defaulting to zero. Card kinds are `purchase`,
  `payment`, `refund`, `reward`, `interest`, `fee`; descriptions must use the
  extractor's corresponding operational prefixes. Tangerine card rows can also
  have printed `reward` and `reward_category`; defaults are `$0.00` and `–`.
- Chequing extension: top-level `accounts` holds exactly two
  `{account_number, opening, closing, rows}` records; top-level rows are unused.
  Each row adds `balance`, and uses kind `deposit`, `withdrawal` or `interest`
  with an extractor-recognized prefix. Rates are illustrative fixed 0.10%; YTD
  interest is this fictional cycle's interest, assuming no prior-year activity.
- Money is a two-decimal string. Card debits increase debt; credits reduce debt.
  Deposit credits increase the running balance; debits reduce it. Summary
  components come from rows, including Amex purchase-section refunds and reward
  redemptions in other credits. Posted FX amounts equal original amount × rate,
  rounded half-up to cents. USD/EUR are supported on Amex continuations;
  Tangerine also supports GBP. Only USD is exercised by this 30-case trial.
- Descriptions may include explicit newlines. Font-measured word wrapping keeps
  text within the band; two-line card/chequing limits and overlong tokens fail
  explicitly. FX occupies a description continuation, so these families allow
  at most one merchant line plus its FX line. Limits: 1000 total rows, 100 pages,
  200 description characters and 2 MiB CLI truth input. Execution is sequential.
- Extra household/generator fields are retained in the input truth sidecar but
  are outside this printed-field adapter. This is not a drop-in renderer for
  every gen2 product, language, description dialect or row kind.

Autoescape, StrictUndefined and the restricted local-only URL fetcher are reused
from `render.py`, unchanged. There is no network, external asset fetch, model,
OCR, authenticated banking or real-PDF processing. Generated PDFs visibly say
`FICTIONAL SAMPLE · NOT BANK ISSUED`. Fixed operational labels come from kept
vocabulary and the public extractor contract; masked source text is never
decoded or reconstructed. All variable names, accounts, addresses, merchants,
amounts and dates are independently fictional.

## Run locally

```sh
PY=/home/humza/statement-trial/.venv/bin/python
CODE=/mnt/f/projects/finance-models-lab/experiments/statement-trial
"$PY" -I "$CODE/reallike_trial.py"
"$PY" -I "$CODE/reallike_geometry.py"
# Render a caller-authored fictional truth:
"$PY" -I "$CODE/reallike_render.py" amex_cc fictional.json fictional.pdf
```

The trial runs the unmodified extractor and validator entry functions through
`runpy` with the synthetic root, equivalent to each script's `--root ... --split
work` command. It never invokes their default private root. Original source hashes:

- extract.py: `ed119dad595fed7c3e9991805d4f41ac4d5fe20b0efca272ed64a2b8ba04fa52`
- validate.py: `935c1b61e17d24d0eaa3697cdc11978c2b4b1a274508ad41cc2693f9d78cf39f`

The trial verifies both remain unchanged during its run. No unit tests were added.
Three Python sources received syntax authoring checks. Synthetic PDFium previews
were inspected for covers, continued tables, Amex rates/points and the second
chequing account. This is local runtime evidence; no OVH workload was used.
All 30 final PDF hashes and their recorded renderer/template source hashes were
also checked against the receipts after the last render.

## Known gaps and files

Logos, trademarks, dense legal text and marketing paragraphs are not reproduced;
their masked text cannot be reconstructed from skeletons. No pixel-level likeness,
original page-box measurement, FR template, OCR/capture transfer, GBP/EUR transfer
cohort, final-holdout result or full gate-1 judge result is claimed. Amex mixed
rate lines retain the extractor's existing `field: interest_rate` representation
for `rate_type: interest_charged`; its amount unit/raw value are checked separately.
Rates and points use an illustrative fictional product contract rather than real
bank terms. Generic labels needed for the extractor are synthetic operational
text; none is a recovered masked identity, description or financial value.
Synthetic chequing explicitly prints `Canadian dollars` in a free header band so
its declared CAD truth has evidence; this is an added fictional label rather than
an assertion about the currency evidence in the real statements.

New repository files:

- `reallike_render.py`, `reallike_trial.py`, `reallike_geometry.py`, `REALLIKE.md`.
- `templates/reallike/amex_cc.html.j2`, `tangerine_cc.html.j2`,
  `tangerine_chq.html.j2`, `_pages.html.j2`, `shared.css.j2`.

All generated artifacts are under
`F:\projects\finance-models-data\synthetic\reallike-trial\`:

- `raw/<bank>/<account>/`: 30 PDFs with 30 adjacent `.truth.json` receipts.
- `manifest.jsonl`: synthetic-only manifest with input hashes.
- `extracted/`: 30 JSON and 30 transaction CSV files from the unchanged extractor.
- `validation/`: per-statement checks and aggregate reports.
- `skeletons/`: 30 synthetic skeletons and three vocabularies.
- `gate5-report.json`, `geometry-report.json`, `REPORT.md` (this report).
- `previews/`: synthetic-only PNG previews/contact sheets.

No real PDF, extracted JSON, ledger, label or profile was opened. The only
real-derived reads were authorized skeletons/vocabularies and manifest metadata.
Unrelated existing changes were preserved. Independent orchestrator review and
publication remain outside this implementation sub-agent handoff.
