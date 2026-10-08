# Review workflow and document CSV export

This page describes blind local annotation, evidence binding, approval, and
per-document JSON/CSV companions. It covers `finlab.review` and `finlab.csv_export`.

No application code or tests were executed. The worker disclosed one incidental
syntax-only `py_compile` invocation and removed its cache files; see
[the build record](pilot-build-record.md). Nothing here claims a runtime pass.

## Flow at a glance

1. **Prepare**: `prepare_packet` builds a blind packet for one exact evidence artifact.
2. **Annotate**: a person fills `fields.csv` and `rows.csv` using a local PDF viewer.
3. **Bind**: `bind_annotation` binds values to actual evidence words and normalizes them.
4. **Compare (optional)**: `compare_with_draft` reports disagreements with an extraction draft.
5. **Approve**: `approve_revision` records an immutable `ReviewRevision` and an attestation.
6. **Export**: `export_document` writes `record.json`, `transactions.csv` and a manifest.

## Public API

`finlab.review`:

- `prepare_packet(session, document_id, *, evidence_artifact_id=None, include_original=True) -> ReviewPacket`
- `write_packet(packet, target: Path) -> PacketWrite(path, created, files)`
- `bind_annotation(session, packet_id, *, fields_csv: bytes, rows_csv: bytes, publish=True) -> BindResult`
- `compare_with_draft(session, candidate_id, draft_artifact_id) -> dict`
- `approve_revision(session, candidate_id, *, method, annotator_id, reviewer_id,
  critical_fields_checked, all_rows_checked, second_pass_completed=False,
  parent_revision_id=None, issues=()) -> Approval`

`finlab.csv_export`:

- `HEADER` (the 37 `transactions-v1` columns) and `CSV_CONTRACT = "transactions-v1"`
- `transactions_csv(record, *, record_state) -> bytes`
- `export_document(session, document_id, *, state, draft_artifact_id=None,
  revision_artifact_id=None, alignment_manifest_artifact_id=None) -> DocumentExport`

Every operation requires `access=permitted` for the document. Unknown training
or redistribution permission does not block review or the private companions.
Dataset gates apply separately in `finlab.release`.

## Store names

| Namespace | Name | Artifact |
| --- | --- | --- |
| `review_packets` | packet ID | Packet manifest (blind; no draft or truth references) |
| `review_candidates` | candidate ID | Candidate envelope: packet, sheet hashes, record, report |
| `review_attestations` | revision ID | Operator-declared review claims for one revision |
| `review_revisions` | revision ID | Exact `ReviewRevision` contract JSON |

All names are immutable. The packet ID and candidate ID are content-derived, so
repeating the same inputs is idempotent. Revision IDs are random. Every approval
is a new revision, and there is no mutable "latest gold".

## The packet

`prepare_packet` selects the single completed evidence artifact unless one is
named explicitly; several candidates require an explicit choice. `write_packet`
creates a new `0700` directory with `0600` files and never overwrites.

- If the target already holds the identical `packet.json`, the call returns `created=False`. Annotator edits are left untouched.
- A different or incomplete packet at the target fails with a typed error.

Packet files:

- `original.pdf`, `rubric.txt`, `README.txt`, `packet.json`
- `fields.csv`: header plus blank rows for statement-level field names only
- `rows.csv`: header only
- `evidence-pages.csv`, `evidence-lines.csv`, `evidence-words.csv`, `evidence-cells.csv`

Blindness hides drafts, truth, and inferred answers, not the document. The
evidence index is the actual PDF text with boxes (top-left origin, PDF points).

## Filling the sheets

Use short opaque IDs you invent (`a1`, `s1`, `r0001`), never account numbers.
Pages are the **one-based** numbers a viewer shows; the binder converts them to
zero-based indices. Copy printed text exactly, including signs, suffixes,
currency symbols, accents and French spaces.

### `fields.csv`

Columns: `account_id,section_id,field,raw_value,status,page,line_ids,word_refs,note`.

- Statement fields (account/section blank): `institution`, `period_start`,
  `period_end`, `language`, `record_completeness`, `ext:<name>`.
- Account fields: `product`, `account_label`, `currency`, `opening_balance`,
  `closing_balance`, `ext:<name>`.
- `status` is always required: `present`, `absent`, `ambiguous`, `unreadable`,
  or `unsupported`. A blank status is a missing review decision.
- `language`, `record_completeness` and `product` are decisions, not printed
  text. They use `status=present` and one of the allowed values.
- `word_refs` for a field is `value=<id> <id>` when the value is not unique.

Fictional example:

```csv
account_id,section_id,field,raw_value,status,page,line_ids,word_refs,note
,,institution,Banque Fictive du Nord,present,1,p0:l0,,
,,period_start,1 janv. 2026,present,1,p0:l3,,
,,period_end,31 janv. 2026,present,1,p0:l3,,
,,language,fr,present,,,,
,,record_completeness,complete,present,,,,
a1,s1,product,deposit,present,,,,
a1,s1,account_label,Compte chèques,present,1,p0:l5,,
a1,s1,currency,CAD,present,1,p0:l5,,
a1,s1,opening_balance,"1 234,56",present,1,p0:l7,,
a1,s1,closing_balance,"1 199,06",present,2,p1:l20,,
```

### `rows.csv`

Columns: `account_id, section_id, row_id, page, line_ids`, then 13 value columns,
then `field_status, word_refs, row_decision, note`. The value columns are
`transaction_date`, `posting_date`, `value_date`, `description`, `debit`,
`credit`, `amount`, `running_balance`, `posted_currency`, `original_amount`,
`original_currency`, `exchange_rate`, and `fee`.

- An empty value cell means "not printed for this row" (`absent`).
- `field_status` marks uncertainty, for example `debit=ambiguous;fee=unreadable`.
  A declared status keeps the printed text, but normalization never resolves it.
- `word_refs` names exact word or cell IDs, for example
  `debit=p0:w41;description=p0:w30 p0:w31 p0:w38`. Use it only when the
  binder reports `value_matches_several_places`, or for rows spanning pages.
- `row_decision` is required: `complete` or `partial`.

Fictional example (a wrapped description spans two lines):

```csv
account_id,section_id,row_id,page,line_ids,transaction_date,posting_date,value_date,description,debit,credit,amount,running_balance,posted_currency,original_amount,original_currency,exchange_rate,fee,field_status,word_refs,row_decision,note
a1,s1,r0001,1,p0:l9 p0:l10,03 janv.,,,"Épicerie Fictive
Montréal QC","45,50",,,"1 189,06",,,,,,,,complete,
a1,s1,r0002,1,p0:l11,05 janv.,,,Virement reçu,,"10,00",,"1 199,06",,,,,,,,complete,
```

Spreadsheet programs can silently convert dates and numbers. Edit the sheets
as text, or make sure every column is set to text before typing.

## Binding rules

- A value binds only to **whole words** on the stated page and lines, in the
  stated line order. Comparison ignores whitespace and uses Unicode NFC.
  Such matches are reported under `transforms`.
- A unique exact value inside one word may bind at whitespace/colon boundaries,
  for inline labels such as `Opening balance: 1,234.56`. The actual substring is
  preserved; evidence cites the whole word and its real box, with transform
  `inline_value_whole_word_box`. This is coarse geometry, not a fabricated
  character box. Multiple occurrences remain a binding error; partial numeric
  prefixes do not match. Several non-shareable values inside one word may still
  require a finer future evidence adapter.
- The stored `raw` is the evidence text: words joined by a space within a line
  and by a newline between lines. Token IDs and the union box are preserved.
- Zero matches give `value_not_found_on_lines`. Several matches give
  `value_matches_several_places`. There is no global search or fuzzy accept.
- Explicit `word_refs` must spell the typed value, or the typed value must be blank.
- A word may support only one non-currency, non-period field, so the same token
  cannot become both a debit and a balance.
- Errors block publication of a candidate. Uncertain declared fields that fail
  to bind produce warnings and stay unresolved.
- Candidates use `state=draft`, `adapter=human-annotation-v1`, and are normalized
  by `finlab.normalize.normalize_record` with an immutable copy of the configured
  currency snapshot. Its artifact hash is recorded in the candidate envelope.
  Code owns dates, signs and arithmetic; the annotator records visible text.
- Record status is `complete` only when the evidence is complete, the annotator
  declared `record_completeness=complete`, no row is partial, and normalization
  agrees. Otherwise it is `partial`.

Old evidence IDs are never transferred. A new evidence artifact needs a new
packet and a fresh binding.

## Approval and honesty

`approve_revision` accepts `independent_review` (annotator and reviewer differ)
or `single_annotator_two_pass` (same person, second pass declared complete).
Both `critical_fields_checked` and `all_rows_checked` must be explicitly `True`.

- The attestation records these as `claim_source: operator_declared` with
  `tool_verified_human_attention: false`. The tool cannot prove anyone read the PDF.
- Unresolved fields are not filled. Their count and a partial status are added
  to `ReviewRevision.issues`.
- The reviewed record is a new artifact with `state=reviewed`. Working sheets
  never mutate an approved revision.
- `fixture_authored` is refused here. Synthetic fixtures use alignment manifests.

## Document export

```text
exports/drafts/<doc-id>/<draft-sha256>/
exports/reviewed/<doc-id>/<revision-id>/
exports/fixtures/documents/<doc-id>/<alignment-manifest-sha256>/
  record.json            exact selected record bytes
  transactions.csv       transactions-v1
  document-manifest.json IDs, hashes, states, counts; no financial values
```

- **Draft**: the draft hash must be a completed stage artifact of the document.
- **Reviewed**: the revision artifact must be a registered `ReviewRevision`
  (not `fixture_authored`) with an attestation.
- **Fixture**: an exact synthetic `AlignmentManifest` hash. The record stays
  `fixture_reference` and never enters `reviewed/`.

### `transactions-v1`

The 37-column header is pinned in `csv_export.HEADER`, in the order given in
plan section 10. The CSV uses UTF-8 without BOM, commas, `QUOTE_MINIMAL` with
doubled quotes, and LF line endings.

- Null values are empty cells; the matching `*_status` column says why.
- Normalized dates and amounts appear only when `resolved`. Raw lexemes are always kept.
- `description` is the verbatim printed text, including newlines and accents.
- `evidence_refs` is canonical JSON: `[{field, artifact_id, page_index, token_ids}]`.
- FX rate, fee and extensions are not CSV columns. They remain in `record.json`.
- There is no formula escaping. This is a machine file, not a spreadsheet display export.

## Known limitations

- Rows have no extension columns. Row-level `ext:` fields need a later sheet version.
- `compare_with_draft` matches rows by date/description/amount keys. It is a
  disagreement hint, not a scoring method.
- Draft-export selection trusts the stage table and does not reread its evidence.
- Nothing in this page has been executed or tested.
