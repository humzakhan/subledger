# Native evidence and conservative financial drafts

The authored APIs are `intake.extract_native`, `extract.extract_draft`,
`normalize.load_currency_snapshot`, and `normalize.normalize_record`, with the
signatures in `planning/implementation-workstream.md`. They author separate native
evidence, raw extraction drafts, and normalized records. They never approve gold.
**NO EXECUTION PERFORMED.** No PDFs, fixtures, tests, validation workloads, OCR,
rendering, or application commands were run for this implementation.

## Native intake boundary

`extract_native(path, *, document_id, original_sha256, limits)` imports pdfplumber
only when called. The caller must supply a verified immutable regular input and
run decoding inside the confined worker. This function does not establish OS
isolation, network denial, memory limits, or deadlines. There is no unconfined
fallback, repair process, password workflow, OCR, rasterization, or download.

The file descriptor is hashed with a byte bound before parsing, compared to the
supplied SHA-256, and checked for ordinary file mutation after parsing. POSIX
`O_NOFOLLOW` and `O_NONBLOCK` prevent final-component symlink following and FIFO
blocking; parent path/storage guards remain the caller's responsibility. These
flags are not a portable Windows security boundary.

Evidence has zero-based pages and points in the rotated displayed media page,
translated so its top-left is `(0, 0)`. Canonical media bounds are implicitly
`(0, 0, width, height)`. pdfplumber has already inverted PDF's bottom-left axis and
applied page rotation. The adapter subtracts the backend media-box left/top from
word, line, cell and crop boxes. It does not apply a second rotation or origin
flip. Rotation and the translated cropbox are retained. `backend_mediabox` retains
the actual backend displayed MediaBox and `backend_to_canonical_offset` is the
translation vector `(-backend_left, -backend_top)` added to backend coordinates.
These fields require the coordinator's approved shared-contract additions.

All word boxes come from native character geometry, all line boxes are unions of
actual word boxes, and all cell boxes come from native ruled-table detection.
Word IDs, line IDs and cell IDs are local to the immutable evidence artifact.
Fields reference the artifact hash and those actual IDs. Word tokens can include
printed spaces: pdfplumber's `keep_blank_chars=True` retains U+00A0 and U+202F
rather than silently replacing their raw characters. Reconstructed separators
between tokens/lines are spaces/newlines, not claims of byte-exact PDF typography.
No Unicode normalization is applied to stored native text.

The adapter iterates pdfminer page descriptors instead of `PDF.pages`, which
creates every page eagerly. It closes each page's layout/text-map caches and
flushes PDF caches while the file context closes the stream. It deliberately
avoids `PDF.close`, whose implementation enumerates pages after flushing its
cache. This behavior was inspected in installed pdfplumber source, not exercised.

Limits cover input bytes, pages, encountered words/cells, per-page characters,
embedded-image pixel metadata and serialized evidence bytes. Per-page character
limit is the smaller of output-byte limit and `128 * max_words_per_page`. Ruled
cell discovery is skipped above 1,000 native edges with `table_edge_limit`, to
bound intersection work separately from cell count. Backend layout and table
algorithms still materialize internal objects: the worker must enforce native RSS,
CPU and wall-time limits and terminate the process. No performance is claimed.

Out-of-page words/cells are excluded with explicit issues, never silently accepted
as complete evidence. Non-horizontal text, nondefault crop boxes and clipping are
flagged. Native text with any embedded image is conservatively `mixed`; even an
image logo can make the document `needs_ocr`. Blank/no-native-text pages also need
review/OCR. Mixed, image-only, encrypted, malformed and partial-decoding results
never establish full extraction coverage. Limit failures fail the attempt rather
than publish truncated evidence. Backend error messages and metadata are excluded
from errors returned to callers.

## Generic visible extraction

`extract_draft(evidence, evidence_artifact_id, *, adapter="generic-v1")` accepts
only that adapter. The caller verifies the immutable artifact bytes. Extraction
also checks page/token uniqueness, page bounds and word references. Native text
alone is insufficient: there must be a compatible visible transaction header.

The adapter prefers actual ruled cells, then uses ordinary native word-column
geometry where a compatible header is visible. Supported aliases include:

| Meaning | Visible examples |
| --- | --- |
| Account | `Account`, `Account number`, `Compte`, `Numéro de compte` |
| Institution | Explicit `Institution`, `Bank`, `Banque` labels; no known-bank title lookup |
| Product | `Chequing`, `Checking`, `Savings`, `Compte chèques`, `Épargne`, `Credit card`, `Carte de crédit` |
| Account currency | `Currency`, `Account currency`, `Devise`, `Devise du compte` |
| Period | `Statement period`, `Période du relevé`, with two `YYYY-MM-DD` dates |
| Separate period boundaries | `Period start` / `Period end`, `Début de période` / `Fin de période` |
| Transaction date | `Date`, `Transaction date`, `Date de transaction`, `Date d'opération` |
| Posting/value dates | `Posting date`, `Date de comptabilisation`, `Value date`, `Date de valeur` |
| Description | `Description`, `Details`, `Détails`, `Libellé` |
| Debit/credit | `Debit`, `Credit`, `Withdrawals`, `Deposits`, `Débit`, `Crédit`, `Retraits`, `Dépôts` |
| Card debit/credit | `Purchases`, `Charges`, `Payments`, `Refunds`, `Achats`, `Paiements` |
| Amount | `Amount`, `Montant`; explicit signed presentation: `Signed amount`, `Montant signé`, `Balance change`, `Variation du solde` |
| Running balance | `Balance`, `Running balance`, `Solde` |
| Original FX pair | `Original amount`, `Original currency`, `Montant original`, `Devise originale` |
| Posted currency | `Posted currency`, `Devise comptabilisée`, `Currency`, `Devise` |
| Unsupported printed extras | `Fee`, `Fees`, `Frais`, `Exchange rate`, `FX rate`, `Taux de change` |
| Balances | `Opening balance`, `Closing balance`, `Solde initial`, `Solde final` |

Labels can use a colon or whitespace before the printed value. Product titles and
`Product:` / `Produit:` context are accepted separately from identifiers. Currency
annotations such as `Amount (CAD)` or `Original amount (USD)` remain header evidence.
Account context before an explicit identifier is refined without losing product,
currency or balances. Later explicit account boundaries create distinct local
account/section IDs. Repeated account labels are not merged speculatively; this
is a limitation for continued accounts and a review issue. A missing account
context is explicitly recorded rather than inferred from the institution.

Headers require description, a transaction or posting date, and debit/credit or
amount. Duplicate meanings, unknown populated header columns, overlapping tables
and incompatible structures cause abstention/issues. Multi-line header inference,
bank-specific adapters and hidden synthetic-family switches are absent. Native
line fallback uses midpoints between header boxes for column boundaries; words
crossing them are ambiguous. Some narrow/right-aligned/wide-description layouts
will remain partial. No universal bank or layout support is claimed.

Rows keep printed order and occurrence IDs, including genuine repeated values.
Repeated headers are skipped as headers. A directly adjacent description-only
continuation can join the preceding row within the same table/section, up to eight
continuation lines; its actual evidence and newline are preserved. Orphan or
uncertain row candidates remain explicit partial/ambiguous rows. Printed opening,
closing and summary totals are excluded from transaction arithmetic. Unknown or
clipped structures remain review issues. Generic drafts always remain `partial`
(or preserve `needs_ocr` / `failed`), regardless of later balance equality.

## Strict currency snapshot JSON

`load_currency_snapshot(path) -> dict` reads UTF-8 JSON up to 1 MiB. Required keys
are exact; unknown or duplicate JSON keys fail. This fixture schema records metadata
and provenance; it does not authenticate the source or grant financial coverage.

| Object | Required fields |
| --- | --- |
| Root | `contract_version: "currency-snapshot-v1"`, `snapshot_id` (nonblank string, max 100), `published_at` (`YYYY-MM-DD`), `source`, `currencies` (1–500 entries) |
| `source` | `title` and `license` (nonblank strings, max 1,000), `url` (HTTPS string, max 2,048) |
| Each currency | `code` (three uppercase ASCII letters), `minor_units` (integer 0–6, booleans rejected), `valid_from`, `valid_to` (valid `YYYY-MM-DD` or explicit `null`) |

Validity intervals are inclusive and cannot overlap for the same code. `null`
means an unbounded boundary, not proof of historical authority. A date-bounded
entry resolves only when a printed/normalized transaction date or the complete
statement period lies inside exactly one interval. Missing date context stays
ambiguous. Codes absent from the snapshot are unsupported.

Integration supplies an honestly labeled locally authored fictional subset for
CAD/USD/EUR (2 minor units) and JPY (0), with unbounded validity and publication
date `2026-10-08`. It is **not authoritative historical or all-currency metadata**.
The loader accepts other declared metadata entries under the same schema, but
that is structural acceptance rather than demonstrated monetary code support.
The coordinator must hash the exact snapshot bytes/content into the stage/cache
identity and retain the metadata artifact. The statement contract has no dedicated
snapshot-hash or minor-unit field; those identities live in stage provenance.

## Deterministic normalization

`normalize_record(record, *, currency_snapshot)` creates a new record, retaining
input raw text, evidence and state. It does not promote drafts to gold. Monetary
`Decimal` instances are constructed from strings only. Output is decimal strings,
with printed fractional precision retained and no rounding/quantization. Explicit
zero remains zero; absent/blank values remain absent. The snapshot's minor units
do not silently coerce printed precision.

| Printed case | Result |
| --- | --- |
| `1,234.00` / `1.234,00` | Distinct decimal/group marks, grouping verified, exact `1234.00` |
| `1 234,00` with ordinary/U+00A0/U+202F spaces | Verified grouping and comma decimal; raw Unicode retained |
| `1,234` / `1.234` | Ambiguous grouping versus three decimal places |
| `0,00` versus blank | Resolved `0.00` versus absent |
| Parentheses / leading Unicode or ASCII minus | Explicit sign retained; contradictory sign/suffix markers abstain |
| `CR` / `DR` / `DB` / `DT` on posted amounts | Credit/debit direction under the known product rule |
| Suffix on balance/original FX amount | Ambiguous presentation semantics; no guessed rule |
| `$` with no explicit account context | Ambiguous currency; no country shortcut |
| Explicit account code and matching `$` | Resolve only supported dollar context (`CAD`/`USD`) |
| Posted/original pairs | Separate amounts and currencies; no conversion or invented rate |
| Conflicting amount token and currency field | Ambiguous; no arithmetic under guessed currency |
| Two populated debit/credit/amount fields | Ambiguous even when one is explicit zero; no subtraction |
| Unknown product | No signed-amount or reconciliation rule |

Deposit signed amount is the change to account balance: debit decreases, credit
increases. Card signed amount is the change to outstanding liability: debit/charges
increases, credit/payments decreases. Negative debit/credit magnitudes conflict
with those column meanings. Amount-only unsigned fields need a visibly signed
header; a generic `Amount` does not establish direction. Explicit sign or CR/DR
provides sign evidence under the known product convention. Product context itself
must have token evidence. Derived signed amounts have `raw=None` and cited source
context, so arithmetic is not falsely presented as printed text.

Full ISO dates and unambiguous named English/French months can resolve. A printed
four-digit year is required without period context. Numeric day/month alternatives
remain ambiguous when both are valid; statement language is not a date-order rule.
Missing-year dates are enumerated only across a resolved printed period of at most
370 days. Exactly one valid candidate inside that period resolves the date,
including year rollover; otherwise it stays ambiguous. Period evidence is added
to the inferred date's references. Two-digit years are unsupported by this rule.
Distinct transaction, posting and value dates stay separate. Out-of-period dates
remain ambiguous instead of being adjusted.

Reconciliation requires resolved product/currency, opening/closing balances and
all posted signed amounts in that account currency. It uses exact arithmetic,
with context precision covering maximum integer and fractional scales plus sum
carry digits, and a zero tolerance. Printed running balances are checked when
resolved. Equation mismatch is `fail`; absent prerequisites are
`insufficient_evidence`; unknown products are `not_applicable`. Values are never
changed to force a match. Equality does not prove row coverage or label accuracy.

Whole-record status preserves `needs_ocr` and `failed`, and never upgrades an input
`partial` to `complete`. An input `complete` becomes partial unless required period,
account/product/currency context and all rows resolve, optional printed balances
remain supported, and no account/record issue or reconciliation failure remains.

Normalization rejects broken account/section relationships, repeated row IDs
within a section and references to a different evidence artifact. The caller
must still resolve token IDs against that immutable artifact; this function has
no evidence-document argument and cannot authenticate the token contents.

Normalization is bounded to 256 accounts, 20,000 rows and 128 MiB input/output
JSON; individual monetary/date parsing is capped at 256/128 characters. Extraction
has the same account/row/output bounds and an evidence limit of 1,000 pages and
2,000,000 word/cell tokens and 128 tables per page. Caller byte/RSS limits are still required before
materializing model/JSON inputs.

## Material limits and next action

No private statement, bank adapter, observed benchmark, resource measurement or
runtime pass exists from this work. Explicit fee and exchange-rate cells are
preserved in the coordinator's approved typed fields with unsupported semantics;
they are excluded from arithmetic and keep rows partial. Existing extension
fields are retained without invented semantics. Other unknown table columns
abstain instead of silently fabricating or omitting that information. Scan/image and unsupported layout handling requires
review or a separately authorized later OCR implementation.

Next: review the concrete owned diff, then integrate it on the coordinator branch.
Execution remains for the user's authorized isolated/local machine; this document
is an authoring handoff, not validation evidence.
