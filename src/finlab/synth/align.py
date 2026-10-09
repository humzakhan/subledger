"""Align fictional truth to words from the *actual* rendered PDF's intake evidence.

Boxes and token IDs are only ever copied from evidence words. Matching uses the
table header geometry of each page, row order and several columns per row, never a
global search for a value, so repeated amounts cannot attach to the wrong row.
Anything clipped, missing, or ambiguous stays unresolved with a reason. The result
is a `fixture_reference` record: it is never human-approved gold.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

from finlab.contracts import (
    AccountRecord,
    BBox,
    EvidenceDocument,
    EvidencePage,
    EvidenceRef,
    EvidenceWord,
    FieldValue,
    StatementRecord,
    Transaction,
)
from finlab.synth import layouts
from finlab.synth.layouts import PrintedStatement
from finlab.synth.truth import SyntheticTruth

ALIGN_RULE = "synthetic-alignment-1"
ADAPTER = "synthetic-alignment-v1"
GAP_POINTS = 7.0  # column gaps are >= 16pt in the templates; intra-text gaps are < 5pt
ANCHOR_TOLERANCE = 6.0
MAX_TABLE_ROWS = 400
_TX_FIELD = {"date": "transaction_date", "posting": "posting_date", "description": "description",
             "debit": "debit", "credit": "credit", "signed": "amount",
             "balance": "running_balance"}
_RIGHT = {"debit", "credit", "signed", "balance"}


def _n(text: str) -> str:
    """Whitespace-insensitive comparison (ordinary, U+00A0, and U+202F spaces)."""
    return "".join(unicodedata.normalize("NFC", text).split())


@dataclass
class _Chunk:
    words: list[tuple[int, EvidenceWord]]

    @property
    def text(self) -> str:
        return " ".join(w.text for _, w in self.words)

    @property
    def x0(self) -> float:
        return min(w.bbox[0] for _, w in self.words)

    @property
    def x1(self) -> float:
        return max(w.bbox[2] for _, w in self.words)


@dataclass
class _VisualRow:
    page: int
    chunks: list[_Chunk]
    top: float

    @property
    def text(self) -> str:
        return " ".join(c.text for c in self.chunks)


@dataclass
class _Logical:
    page: int
    cells: dict[str, list[tuple[int, EvidenceWord]]] = field(default_factory=dict)

    def text(self, key: str) -> str:
        words = sorted(self.cells.get(key, []), key=lambda p: (round(p[1].bbox[1]), p[1].bbox[0]))
        return " ".join(w.text for _, w in words)


def _visual_rows(page: EvidencePage) -> list[_VisualRow]:
    # Body zone only: running footer/page numbers live in the page margin.
    body = [w for w in page.words
            if w.bbox[1] >= layouts.MARGIN_TOP - 2 and w.bbox[3] <= page.height - layouts.MARGIN_BOTTOM + 2]
    groups: list[list[EvidenceWord]] = []
    centers: list[float] = []
    for word in sorted(body, key=lambda w: (w.bbox[1] + w.bbox[3]) / 2):
        cy = (word.bbox[1] + word.bbox[3]) / 2
        tolerance = max(1.5, 0.45 * (word.bbox[3] - word.bbox[1]))
        if groups and abs(cy - centers[-1]) <= tolerance:
            groups[-1].append(word)
            centers[-1] = sum((w.bbox[1] + w.bbox[3]) / 2 for w in groups[-1]) / len(groups[-1])
        else:
            groups.append([word])
            centers.append(cy)
    rows = []
    for group in groups:
        chunks: list[_Chunk] = []
        for word in sorted(group, key=lambda w: w.bbox[0]):
            if chunks and word.bbox[0] - chunks[-1].x1 <= GAP_POINTS:
                chunks[-1].words.append((page.page_index, word))
            else:
                chunks.append(_Chunk([(page.page_index, word)]))
        rows.append(_VisualRow(page.page_index, chunks, min(w.bbox[1] for w in group)))
    return rows


def _ref(artifact_id: str, words: list[tuple[int, EvidenceWord]], path: str) -> list[EvidenceRef]:
    refs = []
    for page in sorted({p for p, _ in words}):
        picked = [w for p, w in words if p == page]
        box: BBox = (min(w.bbox[0] for w in picked), min(w.bbox[1] for w in picked),
                     max(w.bbox[2] for w in picked), max(w.bbox[3] for w in picked))
        refs.append(EvidenceRef(artifact_id=artifact_id, page_index=page,
                                token_ids=[w.word_id for w in picked], bbox=box, field_path=path))
    return refs


def _judge(expected_raw: str, value: str, words: list[tuple[int, EvidenceWord]], text: str,
           artifact_id: str, path: str) -> FieldValue:
    """Compare visible text with the printed lexeme; keep every disagreement explicit."""
    if expected_raw == "":
        if words:
            return FieldValue(raw=text, status="ambiguous", reason="unexpected visible text",
                              evidence=_ref(artifact_id, words, path), rule_version=ALIGN_RULE)
        return FieldValue(status="absent", reason="blank in the printed cell", rule_version=ALIGN_RULE)
    if not words:
        return FieldValue(status="absent", reason="not visible in evidence", rule_version=ALIGN_RULE)
    seen, want = _n(text), _n(expected_raw)
    refs = _ref(artifact_id, words, path)
    if seen == want:
        return FieldValue(raw=text, value=value, status="resolved", evidence=refs,
                          rule_version=ALIGN_RULE)
    clipped = bool(seen) and want.find(seen) != -1
    return FieldValue(raw=text, status="unreadable" if clipped else "ambiguous",
                      reason="visible text is a fragment of the printed value" if clipped
                      else "visible text differs from the printed value",
                      evidence=refs, rule_version=ALIGN_RULE)


def _truth_values(truth: SyntheticTruth) -> list[dict[str, str]]:
    out = []
    for row in truth.rows:
        out.append({
            "date": row.transaction_date, "posting": row.posting_date,
            "description": row.description, "debit": row.debit or "", "credit": row.credit or "",
            "signed": row.credit if row.credit else f"-{row.debit}", "balance": row.balance,
        })
    return out


def _find_headers(rows: list[_VisualRow], printed: PrintedStatement) -> int | None:
    want = {_n(c.header).casefold() for c in printed.columns}
    for index, row in enumerate(rows):
        if want <= {_n(c.text).casefold() for c in row.chunks}:
            return index
    return None


def _logical_rows(pages: list[tuple[EvidencePage, list[_VisualRow]]], printed: PrintedStatement,
                  issues: list[str]) -> tuple[list[_Logical], list[_VisualRow]]:
    """Return table rows in reading order plus the pre-table rows of the first page."""
    logical: list[_Logical] = []
    preamble: list[_VisualRow] = []
    for position, (page, rows) in enumerate(pages):
        head = _find_headers(rows, printed)
        if head is None:
            issues.append(f"page {page.page_index}: table header not found")
            if position == 0:
                preamble = rows
            continue
        if position == 0:
            preamble = rows[:head]
        anchors = {}
        for chunk in rows[head].chunks:
            for column in printed.columns:
                if _n(chunk.text).casefold() == _n(column.header).casefold():
                    anchors[column.key] = chunk
        current: _Logical | None = None
        for row in rows[head + 1:][:MAX_TABLE_ROWS]:
            cells: dict[str, list[tuple[int, EvidenceWord]]] = {}
            for chunk in row.chunks:
                best, distance = None, ANCHOR_TOLERANCE + 1
                for key, anchor in anchors.items():
                    gap = abs(chunk.x1 - anchor.x1) if key in _RIGHT else abs(chunk.x0 - anchor.x0)
                    if gap < distance:
                        best, distance = key, gap
                if best is None:
                    issues.append(f"page {page.page_index}: text outside every column")
                else:
                    cells.setdefault(best, []).extend(chunk.words)
            starts = "date" in cells
            if starts:
                current = _Logical(page.page_index, cells)
                logical.append(current)
            elif current is not None and current.page == page.page_index and set(cells) <= {"description"}:
                current.cells.setdefault("description", []).extend(cells.get("description", []))
            elif cells:
                issues.append(f"page {page.page_index}: unattached text row")
    return logical, preamble


def _match(expected: list[dict[str, str]], keys: list[str], rows: list[_Logical]
           ) -> list[tuple[int | None, bool]]:
    """In-order matching. Returns (visible row index or None, ambiguous?) per truth row."""
    result: list[tuple[int | None, bool]] = []
    cursor = 0
    threshold = min(3, len(keys))
    for want in expected:
        scored = []
        for j in range(cursor, len(rows)):
            score = sum(1 for k in keys if _n(rows[j].text(k)) == _n(want[k]) and
                        (want[k] != "" or not rows[j].cells.get(k)))
            scored.append((score, j))
        best = max((s for s, _ in scored), default=0)
        if best < threshold:
            result.append((None, False))
            continue
        tied = [j for s, j in scored if s == best]
        texts = {tuple(_n(rows[j].text(k)) for k in keys) for j in tied}
        if len(texts) > 1:
            result.append((None, True))
            continue
        result.append((tied[0], False))
        cursor = tied[0] + 1
    return result


def _fact(preamble: list[_VisualRow], label: str, parts: tuple[str, ...], artifact_id: str,
          path: str) -> tuple[list[FieldValue], str | None]:
    """One FieldValue per printed part (two dates give two). Label must lead its row."""
    hits = [r for r in preamble if r.chunks and _n(r.chunks[0].text).casefold() == _n(label).casefold()]
    if len(hits) != 1:
        reason = "label not found in evidence" if not hits else "label appears more than once"
        status = "absent" if not hits else "ambiguous"
        return [FieldValue(status=status, reason=reason, rule_version=ALIGN_RULE) for _ in parts], reason
    row = hits[0]
    words = [w for chunk in row.chunks[1:] for w in chunk.words]
    if len(parts) == 1:
        return [_judge(parts[0], parts[0], words, " ".join(w.text for _, w in words),
                       artifact_id, path)], None
    fields = []
    chunks = row.chunks[1:]
    for index, part in enumerate(parts):
        piece = chunks[index].words if index < len(chunks) else []
        fields.append(_judge(part, part, piece, " ".join(w.text for _, w in piece),
                             artifact_id, f"{path}/{index}"))
    return fields, None


def _fields(record: StatementRecord) -> Iterator[FieldValue]:
    yield record.institution
    yield record.period_start
    yield record.period_end
    for account in record.accounts:
        yield account.account_label
        yield account.currency
        yield account.opening_balance
        yield account.closing_balance
        for row in account.rows:
            for name in _TX_FIELD.values():
                yield getattr(row, name)


def alignment_summary(record: StatementRecord) -> dict[str, Any]:
    """Counts for loss accounting. Blank-by-design cells count as `absent` with that reason."""
    by_status: dict[str, int] = {}
    reasons: dict[str, int] = {}
    for item in _fields(record):
        if item.status == "absent" and item.reason == "blank in the printed cell":
            continue
        if item.rule_version is None:
            continue  # field is not printed by this layout
        by_status[item.status] = by_status.get(item.status, 0) + 1
        if item.status != "resolved" and item.reason:
            reasons[item.reason] = reasons.get(item.reason, 0) + 1
    rows = [r for a in record.accounts for r in a.rows]
    return {"fields": by_status, "reasons": reasons, "rows": len(rows),
            "rows_resolved": sum(1 for r in rows if r.row_status == "resolved")}


def align_truth(truth: dict[str, Any] | SyntheticTruth, evidence: EvidenceDocument,
                evidence_artifact_id: str, *, layout_name: str | None = None) -> StatementRecord:
    model = truth if isinstance(truth, SyntheticTruth) else SyntheticTruth.model_validate(truth)
    printed = (layouts.print_statement(model) if layout_name is None
               else layouts.print_statement(model, layout_name=layout_name))
    issues: list[str] = []
    if evidence.status in ("failed", "needs_ocr"):
        return StatementRecord(
            document_id=evidence.document_id, original_sha256=evidence.original_sha256,
            evidence_artifact_id=evidence_artifact_id, state="fixture_reference",
            status=evidence.status, language=model.language, adapter=ADAPTER,
            issues=[f"evidence status {evidence.status}; nothing aligned"])
    if evidence.status != "complete":
        issues.append("evidence is partial; unresolved fields are expected")
    pages = [(page, _visual_rows(page)) for page in sorted(evidence.pages, key=lambda p: p.page_index)]
    for page, _ in pages:
        issues.extend(f"page {page.page_index}: {item}" for item in page.issues)
    if not pages:
        issues.append("evidence has no pages")
        pages = []

    logical, preamble = _logical_rows(pages, printed, issues) if pages else ([], [])
    keys = [c.key for c in printed.columns]
    expected = _truth_values(model)
    # Match the actual printed representation (grouping and decimal separators),
    # then use exact lexeme agreement below to attach canonical truth values.
    matches = _match([row.cells for row in printed.rows], keys, logical)

    transactions = []
    for index, (truth_row, (found, ambiguous)) in enumerate(zip(model.rows, matches, strict=True)):
        row_id = truth_row.row_id
        values = expected[index]
        tx: dict[str, Any] = {"row_id": row_id, "account_id": "acct-1", "section_id": "sec-1"}
        if "signed" in keys:
            tx["sign_convention"] = "printed_signed_amount"
        if found is None:
            reason = ("several visible rows fit equally well" if ambiguous
                      else "row not found in evidence")
            status = "ambiguous" if ambiguous else "absent"
            for key in keys:
                tx[_TX_FIELD[key]] = FieldValue(status=status, reason=reason, rule_version=ALIGN_RULE)
            tx.update(row_status="ambiguous" if ambiguous else "partial", issues=[reason])
        else:
            visible = logical[found]
            fields = {}
            for key in keys:
                words = visible.cells.get(key, [])
                fields[_TX_FIELD[key]] = _judge(
                    printed.rows[index].cells[key], values[key], words, visible.text(key),
                    evidence_artifact_id, f"rows/{row_id}/{_TX_FIELD[key]}")
            tx.update(fields)
            good = all(f.status == "resolved" or f.reason == "blank in the printed cell"
                       for f in fields.values())
            tx["row_status"] = "resolved" if good else "partial"
            if not good:
                tx["issues"] = ["fixture_visible_field_unresolved"]
        transactions.append(Transaction(**tx))

    claimed = {m for m, _ in matches if m is not None}
    extra = len(logical) - len(claimed)
    if extra:
        issues.append(f"{extra} visible table rows were not matched to truth rows")

    by_key: dict[str, list[FieldValue]] = {}
    for fact in printed.facts:
        fields, _ = _fact(preamble, fact.label, fact.parts, evidence_artifact_id, f"facts/{fact.key}")
        by_key[fact.key] = fields

    def single(key: str) -> FieldValue:
        return by_key[key][0] if key in by_key else FieldValue(
            status="absent", reason="not printed by this layout")

    start = by_key["period"][0] if "period" in by_key else single("period_start")
    end = by_key["period"][1] if "period" in by_key else single("period_end")

    title = [r for r in preamble if _n(r.text) == _n(printed.institution)]
    institution = (_judge(printed.institution, printed.institution,
                          [w for c in title[0].chunks for w in c.words], title[0].text,
                          evidence_artifact_id, "facts/institution")
                   if len(title) == 1 else
                   FieldValue(status="absent" if not title else "ambiguous",
                              reason="institution line not uniquely found", rule_version=ALIGN_RULE))

    account = single("account")
    if account.status == "resolved":
        account = account.model_copy(update={"value": f"{model.account_title} {model.account_number}"})
    opening = single("opening").model_copy(update={"value": model.opening_balance}) \
        if single("opening").status == "resolved" else single("opening")
    closing = single("closing").model_copy(update={"value": model.closing_balance}) \
        if single("closing").status == "resolved" else single("closing")

    record = StatementRecord(
        document_id=evidence.document_id, original_sha256=evidence.original_sha256,
        evidence_artifact_id=evidence_artifact_id, state="fixture_reference", status="partial",
        language=model.language, institution=institution, period_start=start, period_end=end,
        accounts=[AccountRecord(
            account_id="acct-1", section_id="sec-1", product=("credit_card" if model.product ==
            "credit_card" else "deposit"), account_label=account, currency=single("currency"),
            opening_balance=opening, closing_balance=closing, rows=transactions)],
        adapter=ADAPTER, issues=issues)
    summary = alignment_summary(record)
    complete = (evidence.status == "complete" and not issues and
                set(summary["fields"]) <= {"resolved"} and summary["rows"] == len(model.rows))
    return record.model_copy(update={"status": "complete" if complete else "partial"})
