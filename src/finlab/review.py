"""Blind local annotation packets, contextual evidence binding, and approvals.

Flow (see docs/review-workflow.md):

1. `prepare_packet` builds a private packet for one exact evidence artifact:
   blank `fields.csv`/`rows.csv`, a page/line/word/cell index of the actual PDF
   evidence, rubric, instructions and the original PDF. It is blind: no draft,
   truth or inferred financial answer is included or referenced.
2. `bind_annotation` converts the annotator's sheets into a candidate
   `StatementRecord`. Values bind only to whole evidence words on the stated
   page and lines (or explicit word/cell references). Several matches are
   ambiguous and must be resolved by the annotator; there is no global fuzzy
   search. Code-owned normalization (`finlab.normalize`) derives values.
3. `compare_with_draft` is an optional later pass that reveals disagreements.
4. `approve_revision` records an immutable `ReviewRevision` plus a separate
   attestation of the operator's own review claims. The tool cannot prove a
   person read the PDF; it records what the operator declares, honestly.

Packets, sheets, reviewer IDs and records are private runtime data. Reports
returned here contain codes, sheet line numbers, field names and IDs only.
"""

from __future__ import annotations

import csv
import hashlib
import io
import os
import re
import unicodedata
import uuid
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from pydantic import ValidationError

from finlab.contracts import (
    AccountRecord,
    ArtifactRef,
    BBox,
    EvidenceCell,
    EvidenceDocument,
    EvidenceRef,
    EvidenceWord,
    FieldValue,
    ReviewRevision,
    StatementRecord,
    Transaction,
)
from finlab.errors import FinlabError
from finlab.util import canonical_json, identity, inline_value_spans, utc_now

PACKET_VERSION = "review-packet-v1"
CANDIDATE_VERSION = "review-candidate-v1"
ATTESTATION_VERSION = "review-attestation-v1"
BINDER_VERSION = "review-binder-v1"
RUBRIC_VERSION = "1"
ANNOTATION_ADAPTER = "human-annotation-v1"
NS_PACKETS = "review_packets"
NS_CANDIDATES = "review_candidates"
NS_REVISIONS = "review_revisions"
NS_ATTESTATIONS = "review_attestations"
_JSON = "application/json"

MAX_SHEET_BYTES = 32 * 1024 * 1024
MAX_SHEET_ROWS = 20_000
MAX_CELL_CHARS = 8192
MAX_REPORT_ITEMS = 2000
MAX_ISSUES = 100
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_EXT = re.compile(r"^ext:[a-z0-9_]{1,64}$")
_FILE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")

FIELDS_HEADER: tuple[str, ...] = (
    "account_id", "section_id", "field", "raw_value", "status",
    "page", "line_ids", "word_refs", "note",
)
ROW_VALUE_COLUMNS: tuple[str, ...] = (
    "transaction_date", "posting_date", "value_date", "description", "debit", "credit",
    "amount", "running_balance", "posted_currency", "original_amount", "original_currency",
    "exchange_rate", "fee",
)
ROWS_HEADER: tuple[str, ...] = (
    "account_id", "section_id", "row_id", "page", "line_ids", *ROW_VALUE_COLUMNS,
    "field_status", "word_refs", "row_decision", "note",
)
STATEMENT_FIELDS = ("institution", "period_start", "period_end", "language", "record_completeness")
ACCOUNT_FIELDS = ("product", "account_label", "currency", "opening_balance", "closing_balance")
# Choice fields are operator decisions, not printed lexemes; they carry no evidence.
_CHOICES = {
    "language": ("en", "fr", "unknown"),
    "record_completeness": ("complete", "partial"),
    "product": ("deposit", "credit_card", "unknown"),
}
_FIELD_STATUSES = ("present", "absent", "ambiguous", "unreadable", "unsupported")
_DECLARED = ("ambiguous", "unreadable", "unsupported")
# The same printed currency/period token can legitimately support many fields.
_SHAREABLE = {"currency", "posted_currency", "original_currency", "period_start", "period_end",
              "institution", "account_label"}

Method = Literal["independent_review", "single_annotator_two_pass"]


# --------------------------------------------------------------------------- results


@dataclass(frozen=True)
class ReviewPacket:
    packet_id: str
    manifest_ref: ArtifactRef
    manifest: dict[str, Any]
    files: dict[str, bytes]


@dataclass(frozen=True)
class PacketWrite:
    path: Path
    created: bool  # False: an identical packet already existed and was left untouched
    files: tuple[str, ...]


@dataclass(frozen=True)
class BindResult:
    record: StatementRecord
    report: dict[str, Any]
    candidate_id: str | None
    candidate_ref: ArtifactRef | None
    record_ref: ArtifactRef | None


@dataclass(frozen=True)
class Approval:
    revision: ReviewRevision
    revision_ref: ArtifactRef
    record_ref: ArtifactRef
    attestation_ref: ArtifactRef


@dataclass
class _Report:
    errors: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[dict[str, Any]] = field(default_factory=list)
    transforms: list[dict[str, Any]] = field(default_factory=list)

    def add(self, kind: Literal["errors", "warnings", "transforms"], code: str, **where: Any) -> None:
        items = getattr(self, kind)
        if len(items) < MAX_REPORT_ITEMS:
            items.append({"code": code, **where})
        elif len(items) == MAX_REPORT_ITEMS:
            items.append({"code": "report_truncated"})


# --------------------------------------------------------------------------- shared helpers


def _csv_bytes(rows: Iterable[Sequence[Any]]) -> bytes:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, quoting=csv.QUOTE_MINIMAL, doublequote=True, lineterminator="\n")
    for row in rows:
        writer.writerow(["" if value is None else value for value in row])
    return buffer.getvalue().encode("utf-8")


def _squash(text: str) -> str:
    """NFC and whitespace-insensitive form used only for matching, never stored."""
    return "".join(unicodedata.normalize("NFC", text).split())


def _check_id(value: str, what: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise FinlabError("invalid_identifier", f"Invalid {what} identifier.", exit_code=2)
    return value


def _require_access(session: Any, document_id: str) -> dict[str, Any]:
    document: dict[str, Any] = session.document(document_id)
    if session.effective_permission(document_id, "access") != "permitted":
        raise FinlabError("permission_required", "Review requires access=permitted.", exit_code=6)
    return document


def _load_evidence(session: Any, document: dict[str, Any], evidence_artifact_id: str) -> EvidenceDocument:
    try:
        evidence = EvidenceDocument.model_validate(session.read_json(evidence_artifact_id))
    except ValidationError as exc:
        raise FinlabError("invalid_artifact", "Selected artifact is not document evidence.") from exc
    if (evidence.document_id != document["document_id"]
            or evidence.original_sha256 != document["original_sha256"]):
        raise FinlabError("integrity_failure", "Evidence names another document or original.")
    return evidence


def _select_evidence(session: Any, document_id: str, requested: str | None) -> str:
    known = sorted({stage.artifacts["evidence"].sha256 for stage in session.stages(document_id)
                    if "evidence" in stage.artifacts and stage.status in ("succeeded", "partial")})
    if requested is not None:
        if requested not in known:
            raise FinlabError("unknown_selection", "Evidence is not a completed stage of this document.", exit_code=2)
        return requested
    if not known:
        raise FinlabError("no_evidence", "Document has no completed evidence stage.", exit_code=2)
    if len(known) > 1:
        raise FinlabError("ambiguous_evidence", "Several evidence artifacts exist; select one explicitly.", exit_code=2)
    return known[0]


def _publish_json(session: Any, value: Any) -> ArtifactRef:
    ref: ArtifactRef = session.publish_bytes(canonical_json(value), _JSON)
    return ref


# --------------------------------------------------------------------------- packet


_RUBRIC = """\
Finance Models Lab review rubric v1 (fictional and private statements alike)

Record what is PRINTED. Do not compute, convert, or guess.
1. Visible fields: copy the printed text exactly (accents, signs, separators,
   currency symbols, CR/DR suffixes). Blank on the page means status=absent.
2. Every transaction row in every account section, including legitimate
   duplicates. Printed totals, fees summaries and headers are not rows.
3. When you cannot decide (unclear column, unclear row boundary, two candidate
   values), use ambiguous; illegible text is unreadable; a printed field this
   contract cannot represent is unsupported. Never resolve by arithmetic.
4. Critical fields (period, currency, opening/closing balance, every row's
   date/description/amount) must be checked against the PDF itself. Matching
   totals do not prove row completeness or label correctness.
5. record_completeness=complete only when all accounts and rows are recorded.
"""

_README = """\
Private review packet. Do not share, upload, or paste its contents anywhere.

Files
- original.pdf        The exact original (open it in a local PDF viewer).
- fields.csv          Statement/account fields. Fill raw_value and status.
- rows.csv            One line per transaction row (header only to start).
- evidence-pages.csv  Page numbers (1-based) and page sizes in PDF points.
- evidence-lines.csv  Line IDs with their text and word IDs per page.
- evidence-words.csv  Word IDs, boxes (top-left origin, points) and text.
- evidence-cells.csv  Table cell IDs where the parser found tables.
- rubric.txt          What to record and how to mark uncertainty.

fields.csv
- account_id/section_id blank for statement fields; required for account fields.
  Use short opaque IDs you invent (a1, s1, r0001), never account numbers.
- field: institution, period_start, period_end, language (en|fr|unknown),
  record_completeness (complete|partial), product (deposit|credit_card|unknown),
  account_label, currency, opening_balance, closing_balance, or ext:<name>.
- status: present, absent, ambiguous, unreadable, unsupported (always required).
- page: the 1-based page number shown by the viewer; line_ids: space-separated
  IDs from evidence-lines.csv containing the value.

rows.csv
- page/line_ids: the page and the line IDs the row occupies (in reading order).
- Value columns: printed text; an empty cell means not printed for that row.
- field_status: e.g. "debit=ambiguous;fee=unreadable" for uncertain cells.
- word_refs: only when a value matches more than once on the stated lines,
  e.g. "debit=p0:w41;description=p0:w30 p0:w31" (word or cell IDs).
- row_decision: complete or partial (required for every row).

Run the bind step after editing; it reports unmatched or ambiguous values by
sheet line. Editing these files never changes any approved revision.
"""


def _box(bbox: BBox) -> list[str]:
    return [repr(round(value, 3)) for value in bbox]


def _evidence_files(evidence: EvidenceDocument) -> dict[str, bytes]:
    pages = [("page", "page_index", "width", "height", "rotation", "classification",
              "word_count", "line_count", "cell_count", "issues")]
    lines = [("page", "line_id", "x0", "top", "x1", "bottom", "word_ids", "text")]
    words = [("page", "word_id", "line_id", "order", "x0", "top", "x1", "bottom", "origin", "text")]
    cells = [("page", "cell_id", "table_id", "row", "column", "x0", "top", "x1", "bottom",
              "word_ids", "text")]
    for page in evidence.pages:
        number = page.page_index + 1
        pages.append((number, page.page_index, page.width, page.height, page.rotation,
                      page.classification, len(page.words), len(page.lines), len(page.cells),
                      " ".join(page.issues)))
        lines.extend((number, line.line_id, *_box(line.bbox), " ".join(line.word_ids), line.text)
                     for line in page.lines)
        words.extend((number, word.word_id, word.line_id, word.order, *_box(word.bbox),
                      word.origin, word.text) for word in page.words)
        cells.extend((number, cell.cell_id, cell.table_id, cell.row, cell.column, *_box(cell.bbox),
                      " ".join(cell.word_ids), cell.text) for cell in page.cells)
    return {"evidence-pages.csv": _csv_bytes(pages), "evidence-lines.csv": _csv_bytes(lines),
            "evidence-words.csv": _csv_bytes(words), "evidence-cells.csv": _csv_bytes(cells)}


def _blank_sheets() -> dict[str, bytes]:
    # Field names only; every value/status/reference starts empty (blind first pass).
    fields = [FIELDS_HEADER, *(("", "", name, "", "", "", "", "", "") for name in STATEMENT_FIELDS)]
    return {"fields.csv": _csv_bytes(fields), "rows.csv": _csv_bytes([ROWS_HEADER])}


def prepare_packet(session: Any, document_id: str, *, evidence_artifact_id: str | None = None,
                   include_original: bool = True) -> ReviewPacket:
    """Build and register a blind packet; deterministic for the same inputs."""
    document = _require_access(session, document_id)
    evidence_id = _select_evidence(session, document_id, evidence_artifact_id)
    evidence = _load_evidence(session, document, evidence_id)
    files = {**_blank_sheets(), **_evidence_files(evidence),
             "rubric.txt": _RUBRIC.encode("utf-8"), "README.txt": _README.encode("utf-8")}
    if include_original:
        files["original.pdf"] = session.read_bytes(document["original_sha256"],
                                                   max_bytes=session.config.limits.max_pdf_bytes)
    if sum(len(data) for data in files.values()) > session.config.limits.max_worker_output_bytes:
        raise FinlabError("size_limit", "Review packet exceeds the output byte limit.", exit_code=5)
    body = {
        "contract_version": PACKET_VERSION,
        "document_id": document_id,
        "original_sha256": document["original_sha256"],
        "evidence_artifact_id": evidence_id,
        "evidence_backend": evidence.backend,
        "evidence_backend_version": evidence.backend_version,
        "evidence_status": evidence.status,
        "page_count": len(evidence.pages),
        "rubric_version": RUBRIC_VERSION,
        "binder_version": BINDER_VERSION,
        "fields_header": list(FIELDS_HEADER),
        "rows_header": list(ROWS_HEADER),
        "blind": {"draft_included": False, "truth_included": False, "prefilled_values": False},
        "files": {name: _file_identity(data) for name, data in sorted(files.items())},
    }
    packet_id = identity(body)[:32]
    manifest = {"packet_id": packet_id, **body}
    ref = _publish_json(session, manifest)
    session.put_named(NS_PACKETS, packet_id, ref)
    files["packet.json"] = canonical_json(manifest)
    return ReviewPacket(packet_id=packet_id, manifest_ref=ref, manifest=manifest, files=files)


def _file_identity(data: bytes) -> dict[str, Any]:
    return {"sha256": hashlib.sha256(data).hexdigest(), "size_bytes": len(data)}


def write_packet(packet: ReviewPacket, target: Path) -> PacketWrite:
    """Create a private working directory; never overwrite annotator work.

    If `target` already holds this exact packet (same packet.json), it is left
    untouched and `created=False` is returned. Any other existing target fails.
    The parent must already exist and must not be a symlink.
    """
    for name in packet.files:
        if not _FILE.match(name):
            raise FinlabError("invalid_packet", "Packet file name is invalid.")
    parent = target.parent
    if parent.is_symlink() or not parent.is_dir():
        raise FinlabError("invalid_target", "Packet parent must be an existing real directory.", exit_code=2)
    try:
        os.mkdir(target, 0o700)
    except FileExistsError:
        return _existing_packet(packet, target)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
    directory = os.open(target, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        # packet.json is written last; its presence marks a complete packet.
        for name in sorted(packet.files, key=lambda item: item == "packet.json"):
            fd = os.open(name, flags, 0o600, dir_fd=directory)
            try:
                view = memoryview(packet.files[name])
                while view:
                    view = view[os.write(fd, view):]
                os.fsync(fd)
            finally:
                os.close(fd)
        os.fsync(directory)
    finally:
        os.close(directory)
    return PacketWrite(path=target, created=True, files=tuple(sorted(packet.files)))


def _existing_packet(packet: ReviewPacket, target: Path) -> PacketWrite:
    if target.is_symlink() or not target.is_dir():
        raise FinlabError("packet_target_conflict", "Packet target exists and is not a packet.", exit_code=2)
    directory = os.open(target, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        try:
            fd = os.open("packet.json", os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=directory)
        except FileNotFoundError:
            raise FinlabError("packet_incomplete", "Packet target exists without packet.json; "
                              "inspect it before choosing a new target.", exit_code=2) from None
        try:
            expected = packet.files["packet.json"]
            existing = b""
            while chunk := os.read(fd, len(expected) + 1 - len(existing)):
                existing += chunk
                if len(existing) > len(expected):
                    break
        finally:
            os.close(fd)
    finally:
        os.close(directory)
    if existing != expected:
        raise FinlabError("packet_target_conflict", "Packet target holds a different packet.", exit_code=2)
    return PacketWrite(path=target, created=False, files=tuple(sorted(packet.files)))


# --------------------------------------------------------------------------- evidence index


class _Index:
    """Lookup over one evidence artifact; IDs are only meaningful inside it."""

    def __init__(self, evidence: EvidenceDocument, artifact_id: str) -> None:
        self.artifact_id = artifact_id
        self.pages = {page.page_index: page for page in evidence.pages}
        self.lines: dict[tuple[int, str], list[EvidenceWord]] = {}
        self.words: dict[str, list[tuple[int, EvidenceWord]]] = {}
        self.cells: dict[str, list[tuple[int, EvidenceCell]]] = {}
        for page in evidence.pages:
            by_id = {word.word_id: word for word in page.words}
            for word in page.words:
                self.words.setdefault(word.word_id, []).append((page.page_index, word))
            for line in page.lines:
                self.lines[(page.page_index, line.line_id)] = [by_id[w] for w in line.word_ids if w in by_id]
            for cell in page.cells:
                self.cells.setdefault(cell.cell_id, []).append((page.page_index, cell))

    def bbox_ok(self, page_index: int, bbox: BBox) -> bool:
        page = self.pages[page_index]
        x0, top, x1, bottom = bbox
        return 0 <= x0 <= x1 <= page.width + 0.01 and 0 <= top <= bottom <= page.height + 0.01


@dataclass
class _Bound:
    raw: str | None
    evidence: list[EvidenceRef]
    tokens: set[tuple[int, str]]
    error: str | None = None
    transform: str | None = None


def _union(boxes: list[BBox]) -> BBox:
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def _refs(index: _Index, picked: list[tuple[int, str, BBox, str | None]], path: str) -> list[EvidenceRef]:
    """Group (page, token, box, line) picks into one EvidenceRef per page."""
    refs: list[EvidenceRef] = []
    for page_index in sorted({item[0] for item in picked}):
        items = [item for item in picked if item[0] == page_index]
        refs.append(EvidenceRef(artifact_id=index.artifact_id, page_index=page_index,
                                token_ids=[item[1] for item in items],
                                bbox=_union([item[2] for item in items]), field_path=path))
    return refs


def _printed(words: list[tuple[int, str, BBox, str | None, str]]) -> str:
    """Evidence text: words joined by a space within a line, newline between lines."""
    parts: list[str] = []
    previous: tuple[int, str | None] | None = None
    for page_index, _, _, line_id, text in words:
        if previous is not None:
            parts.append(" " if previous == (page_index, line_id) else "\n")
        parts.append(text)
        previous = (page_index, line_id)
    return "".join(parts)


def _resolve_refs(index: _Index, tokens: list[str]) -> list[tuple[int, str, BBox, str | None, str]] | str:
    picked: list[tuple[int, str, BBox, str | None, str]] = []
    for token in tokens:
        words, cells = index.words.get(token, []), index.cells.get(token, [])
        if len(words) + len(cells) != 1:
            return "evidence_id_unknown_or_not_unique"
        if words:
            page_index, word = words[0]
            picked.append((page_index, word.word_id, word.bbox, word.line_id, word.text))
            continue
        page_index, cell = cells[0]
        if cell.word_ids:
            for word_id in cell.word_ids:
                matches = [item for item in index.words.get(word_id, []) if item[0] == page_index]
                if len(matches) != 1:
                    return "cell_word_unresolved"
                word = matches[0][1]
                picked.append((page_index, word.word_id, word.bbox, word.line_id, word.text))
        elif cell.text:
            picked.append((page_index, cell.cell_id, cell.bbox, cell.cell_id, cell.text))
        else:
            return "empty_cell_reference"
    return picked


def _bind_value(index: _Index, raw: str, page_index: int | None, line_ids: list[str],
                explicit: list[str] | None, path: str) -> _Bound:
    """Bind one printed value to unique evidence in its stated context."""
    target = _squash(raw)
    inline_match = False
    if explicit is not None:
        resolved = _resolve_refs(index, explicit)
        if isinstance(resolved, str):
            return _Bound(raw, [], set(), resolved)
        printed = _printed(resolved)
        if target and _squash(printed) != target:
            spans = inline_value_spans(resolved[0][4], raw) if len(resolved) == 1 else []
            if len(spans) != 1:
                return _Bound(raw, [], set(), "word_refs_text_mismatch")
            start, end = spans[0]
            resolved = [(*resolved[0][:4], resolved[0][4][start:end])]
            inline_match = True
        candidates = [resolved]
    else:
        if not target:
            return _Bound(raw, [], set(), "empty_value")
        if page_index is None or not line_ids:
            return _Bound(raw, [], set(), "page_and_lines_required")
        sequence: list[tuple[int, str, BBox, str | None, str]] = []
        for line_id in line_ids:
            words = index.lines.get((page_index, line_id))
            if words is None:
                return _Bound(raw, [], set(), "unknown_line")
            sequence.extend((page_index, w.word_id, w.bbox, w.line_id, w.text) for w in words)
        candidates = []
        inline_candidates = []
        for item in sequence:
            if _squash(item[4]) != target:
                for start, end in inline_value_spans(item[4], raw):
                    inline_candidates.append([(*item[:4], item[4][start:end])])
        for start in range(len(sequence)):
            accumulated = ""
            for end in range(start, len(sequence)):
                accumulated += _squash(sequence[end][4])
                if accumulated == target:
                    candidates.append(sequence[start:end + 1])
                    break
                if not target.startswith(accumulated):
                    break
        candidates.extend(inline_candidates)
        if not candidates:
            return _Bound(raw, [], set(), "value_not_found_on_lines")
        if len(candidates) > 1:
            return _Bound(raw, [], set(), "value_matches_several_places")
        inline_match = bool(inline_candidates)
    chosen = candidates[0]
    for page, _, bbox, _, _ in chosen:
        if not index.bbox_ok(page, bbox):
            return _Bound(raw, [], set(), "evidence_geometry_invalid")
    printed = _printed(chosen)
    transform = ("inline_value_whole_word_box" if inline_match else
                 None if printed == raw or not raw else "nfc_whitespace_insensitive_match")
    return _Bound(printed, _refs(index, [item[:4] for item in chosen], path),
                  {(item[0], item[1]) for item in chosen}, None, transform)


# --------------------------------------------------------------------------- sheet parsing


def _read_sheet(data: bytes, header: tuple[str, ...], name: str) -> list[tuple[int, dict[str, str]]]:
    if len(data) > MAX_SHEET_BYTES:
        raise FinlabError("size_limit", "Annotation sheet exceeds the byte limit.", exit_code=5)
    if data.startswith(b"\xef\xbb\xbf"):  # tolerate a spreadsheet BOM on input only
        data = data[3:]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise FinlabError("invalid_sheet", f"{name} is not UTF-8.", exit_code=2) from exc
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        first = next(reader, None)
        if first is None or tuple(first) != header:
            raise FinlabError("invalid_sheet", f"{name} header differs from the packet.", exit_code=2)
        rows: list[tuple[int, dict[str, str]]] = []
        for values in reader:
            if not any(value.strip() for value in values):
                continue
            if len(values) != len(header):
                raise FinlabError("invalid_sheet", f"{name} line {reader.line_num} has the wrong column count.",
                                  exit_code=2)
            if any(len(value) > MAX_CELL_CHARS for value in values):
                raise FinlabError("invalid_sheet", f"{name} line {reader.line_num} has an oversized cell.",
                                  exit_code=2)
            rows.append((reader.line_num, dict(zip(header, values, strict=True))))
            if len(rows) > MAX_SHEET_ROWS:
                raise FinlabError("size_limit", f"{name} exceeds the row limit.", exit_code=5)
    except csv.Error as exc:
        raise FinlabError("invalid_sheet", f"{name} is not valid CSV.", exit_code=2) from exc
    return rows


def _page(value: str, index: _Index) -> int | None | str:
    """One-based displayed page number -> zero-based canonical page index."""
    if not value.strip():
        return None
    if not value.strip().isdigit():
        return "invalid_page"
    page_index = int(value.strip()) - 1
    return page_index if page_index in index.pages else "page_out_of_range"


def _pairs(value: str) -> dict[str, str] | None:
    """Parse `name=value;name=value`; None on syntax error or repeated names."""
    result: dict[str, str] = {}
    for part in value.split(";"):
        if not part.strip():
            continue
        name, sep, item = part.partition("=")
        name = name.strip()
        if not sep or not name or name in result:
            return None
        result[name] = item.strip()
    return result


# --------------------------------------------------------------------------- binding


@dataclass
class _Build:
    index: _Index
    report: _Report
    claims: dict[tuple[int, str], str] = field(default_factory=dict)
    declared_raw: dict[str, str] = field(default_factory=dict)  # path -> raw kept outside normalization

    def bind_field(self, *, path: str, sheet: str, line: int, name: str, raw: str, status: str,
              page_index: int | None, line_ids: list[str], explicit: list[str] | None) -> FieldValue:
        where = {"sheet": sheet, "line": line, "field": name}
        if status == "absent":
            if raw or explicit:
                self.report.add("errors", "absent_field_has_value", **where)
            return FieldValue(status="absent", reason="annotator_absent")
        if status == "present" and not raw and explicit is None:
            self.report.add("errors", "present_field_without_value", **where)
            return FieldValue(status="absent")
        bound: _Bound | None = None
        if raw or explicit is not None:
            bound = _bind_value(self.index, raw, page_index, line_ids, explicit, path)
            if bound.error:
                kind: Literal["errors", "warnings"] = "errors" if status == "present" else "warnings"
                self.report.add(kind, bound.error, **where)
            if bound.transform:
                self.report.add("transforms", bound.transform, **where)
            if not bound.error and name not in _SHAREABLE:
                for token in bound.tokens:
                    owner = self.claims.setdefault(token, path)
                    if owner != path:
                        self.report.add("errors", "evidence_token_claimed_twice", **where)
                        break
        evidence = bound.evidence if bound and not bound.error else []
        if status == "present":
            return FieldValue(raw=bound.raw if bound else raw, status="resolved", evidence=evidence)
        # Declared uncertainty: normalization sees no lexeme, so it cannot resolve
        # it; the printed/typed raw is restored afterwards for review.
        kept = (bound.raw if bound and not bound.error else raw) or None
        if kept is not None:
            self.declared_raw[path] = kept
        return FieldValue(raw=None, status=status, evidence=evidence,  # type: ignore[arg-type]
                          reason=f"annotator_declared_{status}")


def _context(build: _Build, values: dict[str, str], sheet: str, line: int) -> tuple[int | None, list[str]]:
    page = _page(values["page"], build.index)
    if isinstance(page, str):
        build.report.add("errors", page, sheet=sheet, line=line)
        page = None
    return page, values["line_ids"].split()


def _parse_fields(build: _Build, rows: list[tuple[int, dict[str, str]]]
                  ) -> tuple[dict[str, Any], dict[tuple[str, str], dict[str, Any]]]:
    statement: dict[str, Any] = {"extensions": {}}
    accounts: dict[tuple[str, str], dict[str, Any]] = {}
    seen: set[tuple[str, str, str]] = set()
    for line, values in rows:
        name, status = values["field"].strip(), values["status"].strip()
        account_id, section_id = values["account_id"].strip(), values["section_id"].strip()
        where = {"sheet": "fields.csv", "line": line, "field": name}
        key = (account_id, section_id, name)
        if key in seen:
            build.report.add("errors", "duplicate_field", **where)
            continue
        seen.add(key)
        is_statement = not account_id and not section_id
        allowed = STATEMENT_FIELDS if is_statement else ACCOUNT_FIELDS
        if name not in allowed and not _EXT.match(name):
            build.report.add("errors", "unknown_field_for_scope", **where)
            continue
        if not is_statement and not (_ID.match(account_id) and _ID.match(section_id)):
            build.report.add("errors", "invalid_account_or_section_id", **where)
            continue
        if not status:
            build.report.add("errors", "missing_review_decision", **where)
            continue
        if status not in _FIELD_STATUSES:
            build.report.add("errors", "invalid_status", **where)
            continue
        target = statement if is_statement else accounts.setdefault(
            (account_id, section_id), {"extensions": {}, "line": line})
        raw = values["raw_value"]
        if name in _CHOICES:
            if status != "present" or raw.strip() not in _CHOICES[name]:
                build.report.add("errors", "invalid_choice", **where)
                continue
            target[name] = raw.strip()
            continue
        refs = _pairs(values["word_refs"]) if values["word_refs"].strip() else {}
        explicit_text = None if refs is None else refs.get("value")
        if refs is None or set(refs) - {"value"}:
            build.report.add("errors", "invalid_word_refs", **where)
            continue
        page, line_ids = _context(build, values, "fields.csv", line)
        scope = "statement" if is_statement else f"accounts/{account_id}/{section_id}"
        value = build.bind_field(path=f"{scope}/{name}", sheet="fields.csv", line=line, name=name,
                            raw=raw, status=status, page_index=page, line_ids=line_ids,
                            explicit=None if explicit_text is None else explicit_text.split())
        if name.startswith("ext:"):
            target["extensions"][name[4:]] = value
        else:
            target[name] = value
    for name in STATEMENT_FIELDS:
        if name not in statement:
            build.report.add("errors", "missing_review_decision", sheet="fields.csv", field=name)
    for (account_id, section_id), account in accounts.items():
        for name in ACCOUNT_FIELDS:
            if name not in account:
                build.report.add("errors", "missing_review_decision", sheet="fields.csv",
                                 line=account["line"], field=name)
    return statement, accounts


def _parse_rows(build: _Build, rows: list[tuple[int, dict[str, str]]],
                accounts: dict[tuple[str, str], dict[str, Any]]) -> dict[tuple[str, str], list[Transaction]]:
    result: dict[tuple[str, str], list[Transaction]] = {key: [] for key in accounts}
    row_ids: set[str] = set()
    for line, values in rows:
        account_key = (values["account_id"].strip(), values["section_id"].strip())
        row_id = values["row_id"].strip()
        where = {"sheet": "rows.csv", "line": line}
        if account_key not in accounts:
            build.report.add("errors", "row_account_not_defined_in_fields", **where)
            continue
        if not _ID.match(row_id) or row_id in row_ids:
            build.report.add("errors", "invalid_or_duplicate_row_id", **where)
            continue
        row_ids.add(row_id)
        decision = values["row_decision"].strip()
        if decision not in ("complete", "partial"):
            build.report.add("errors", "missing_review_decision", field="row_decision", **where)
            continue
        statuses = _pairs(values["field_status"])
        refs = _pairs(values["word_refs"])
        if (statuses is None or refs is None or set(statuses) - set(ROW_VALUE_COLUMNS)
                or set(refs) - set(ROW_VALUE_COLUMNS)
                or any(item not in _FIELD_STATUSES for item in statuses.values())):
            build.report.add("errors", "invalid_field_status_or_word_refs", **where)
            continue
        page, line_ids = _context(build, values, "rows.csv", line)
        if page is None and not refs:
            build.report.add("errors", "page_and_lines_required", **where)
        prefix = f"accounts/{account_key[0]}/{account_key[1]}/rows/{row_id}"
        fields: dict[str, FieldValue] = {}
        for name in ROW_VALUE_COLUMNS:
            raw = values[name]
            status = statuses.get(name) or ("present" if raw or name in refs else "absent")
            explicit = refs[name].split() if name in refs else None
            fields[name] = build.bind_field(path=f"{prefix}/{name}", sheet="rows.csv", line=line, name=name,
                                       raw=raw, status=status, page_index=page, line_ids=line_ids,
                                       explicit=explicit)
        issues = ["annotator_row_partial"] if decision == "partial" else []
        result[account_key].append(Transaction(row_id=row_id, account_id=account_key[0],
                                               section_id=account_key[1], issues=issues, **fields))
    return result


def _assemble(evidence: EvidenceDocument, evidence_id: str, statement: dict[str, Any],
              accounts: dict[tuple[str, str], dict[str, Any]],
              rows: dict[tuple[str, str], list[Transaction]]) -> StatementRecord:
    records = [AccountRecord(
        account_id=key[0], section_id=key[1], product=values.get("product", "unknown"),
        **{name: values[name] for name in ACCOUNT_FIELDS[1:] if isinstance(values.get(name), FieldValue)},
        rows=rows.get(key, []), extensions=values["extensions"],
    ) for key, values in accounts.items()]
    complete = (evidence.status == "complete" and statement.get("record_completeness") == "complete"
                and not any("annotator_row_partial" in row.issues for items in rows.values() for row in items))
    return StatementRecord(
        document_id=evidence.document_id, original_sha256=evidence.original_sha256,
        evidence_artifact_id=evidence_id, state="draft",
        status="complete" if complete else "partial",
        language=statement.get("language", "unknown"),
        **{name: statement[name] for name in ("institution", "period_start", "period_end")
           if isinstance(statement.get(name), FieldValue)},
        accounts=records, extensions=statement["extensions"], adapter=ANNOTATION_ADAPTER,
        issues=[] if statement.get("record_completeness") == "complete" else ["annotator_record_partial"],
    )


def _restore_declared(record: StatementRecord, declared: dict[str, str]) -> StatementRecord:
    """Put typed/printed lexemes back on fields the annotator declared uncertain."""
    if not declared:
        return record

    def restore(value: FieldValue, path: str) -> FieldValue:
        raw = declared.get(path)
        if raw is None or value.status not in _DECLARED:
            return value
        return value.model_copy(update={"raw": raw, "value": None})

    def fields(model: Any, prefix: str) -> dict[str, Any]:
        updates: dict[str, Any] = {}
        for name in type(model).model_fields:
            item = getattr(model, name)
            if isinstance(item, FieldValue):
                updates[name] = restore(item, f"{prefix}/{name}")
        if getattr(model, "extensions", None):
            updates["extensions"] = {key: restore(item, f"{prefix}/ext:{key}")
                                     for key, item in model.extensions.items()}
        return updates

    accounts = []
    for account in record.accounts:
        prefix = f"accounts/{account.account_id}/{account.section_id}"
        rows = [row.model_copy(update=fields(row, f"{prefix}/rows/{row.row_id}")) for row in account.rows]
        accounts.append(account.model_copy(update={**fields(account, prefix), "rows": rows}))
    return record.model_copy(update={**fields(record, "statement"), "accounts": accounts})


def _unresolved(record: StatementRecord) -> Counter[str]:
    counts: Counter[str] = Counter()

    def visit(model: Any) -> None:
        for name in type(model).model_fields:
            item = getattr(model, name)
            if isinstance(item, FieldValue) and item.status in _DECLARED:
                counts[item.reason or item.status] += 1
        for item in getattr(model, "extensions", {}).values():
            if item.status in _DECLARED:
                counts[item.reason or item.status] += 1

    visit(record)
    for account in record.accounts:
        visit(account)
        for row in account.rows:
            visit(row)
    return counts


def bind_annotation(session: Any, packet_id: str, *, fields_csv: bytes, rows_csv: bytes,
                    publish: bool = True) -> BindResult:
    """Validate and bind sheets; publish a candidate only when no errors remain."""
    from finlab import normalize  # deterministic code-owned rules; imported lazily

    packet_ref = session.get_named(NS_PACKETS, _check_id(packet_id, "packet"))
    if packet_ref is None:
        raise FinlabError("unknown_packet", "Review packet is not registered.", exit_code=2)
    packet = session.read_json(packet_ref.sha256)
    if packet.get("contract_version") != PACKET_VERSION:
        raise FinlabError("invalid_packet", "Unsupported review packet version.")
    document = _require_access(session, packet["document_id"])
    if document["original_sha256"] != packet["original_sha256"]:
        raise FinlabError("integrity_failure", "Packet original differs from the catalog.")
    evidence_id = packet["evidence_artifact_id"]
    evidence = _load_evidence(session, document, evidence_id)
    build = _Build(index=_Index(evidence, evidence_id), report=_Report())
    statement, accounts = _parse_fields(build, _read_sheet(fields_csv, FIELDS_HEADER, "fields.csv"))
    rows = _parse_rows(build, _read_sheet(rows_csv, ROWS_HEADER, "rows.csv"), accounts)
    if not accounts:
        build.report.add("warnings", "no_accounts_recorded", sheet="fields.csv")
    try:
        draft = _assemble(evidence, evidence_id, statement, accounts, rows)
    except ValidationError as exc:
        raise FinlabError("invalid_annotation", "Annotation cannot form a statement record.", exit_code=2) from exc
    snapshot_ref = session.publish_file(session.config.normalization.currency_snapshot,
                                        _JSON, max_bytes=1_048_576)
    snapshot = normalize.load_currency_snapshot(session.object_path(snapshot_ref.sha256))
    record = _restore_declared(normalize.normalize_record(draft, currency_snapshot=snapshot),
                               build.declared_raw)
    report: dict[str, Any] = {
        "binder_version": BINDER_VERSION,
        "packet_id": packet_id,
        "errors": build.report.errors,
        "warnings": build.report.warnings,
        "transforms": build.report.transforms,
        "summary": {
            "accounts": len(record.accounts),
            "rows": sum(len(account.rows) for account in record.accounts),
            "record_status": record.status,
            "unresolved_by_reason": dict(sorted(_unresolved(record).items())),
            "reconciliation": {f"{a.account_id}/{a.section_id}": a.reconciliation for a in record.accounts},
            "partial_rows": sum(1 for a in record.accounts for r in a.rows if r.row_status != "resolved"),
        },
    }
    if build.report.errors or not publish:
        return BindResult(record, report, None, None, None)
    record_ref = _publish_json(session, record)
    envelope = {
        "contract_version": CANDIDATE_VERSION,
        "packet_id": packet_id,
        "packet_artifact_id": packet_ref.sha256,
        "document_id": record.document_id,
        "original_sha256": record.original_sha256,
        "evidence_artifact_id": evidence_id,
        "record_artifact_id": record_ref.sha256,
        "fields_sha256": _file_identity(fields_csv)["sha256"],
        "rows_sha256": _file_identity(rows_csv)["sha256"],
        "binder_version": BINDER_VERSION,
        "normalization_ruleset": getattr(normalize, "RULESET_VERSION", record.ruleset_version),
        "currency_snapshot_artifact_id": snapshot_ref.sha256,
        "rubric_version": packet["rubric_version"],
        "report": report,
    }
    candidate_id = identity(envelope)[:32]
    candidate_ref = _publish_json(session, {"candidate_id": candidate_id, **envelope})
    session.put_named(NS_CANDIDATES, candidate_id, candidate_ref)
    return BindResult(record, report, candidate_id, candidate_ref, record_ref)


def _candidate(session: Any, candidate_id: str) -> tuple[dict[str, Any], StatementRecord]:
    ref = session.get_named(NS_CANDIDATES, _check_id(candidate_id, "candidate"))
    if ref is None:
        raise FinlabError("unknown_candidate", "Review candidate is not registered.", exit_code=2)
    envelope = session.read_json(ref.sha256)
    if envelope.get("contract_version") != CANDIDATE_VERSION:
        raise FinlabError("invalid_candidate", "Unsupported review candidate version.")
    try:
        record = StatementRecord.model_validate(session.read_json(envelope["record_artifact_id"]))
    except (ValidationError, KeyError) as exc:
        raise FinlabError("invalid_candidate", "Candidate record is invalid.") from exc
    if (record.document_id != envelope["document_id"]
            or record.evidence_artifact_id != envelope["evidence_artifact_id"]
            or record.original_sha256 != envelope["original_sha256"]):
        raise FinlabError("integrity_failure", "Candidate provenance differs from its record.")
    return {"candidate_artifact_id": ref.sha256, **envelope}, record


# --------------------------------------------------------------------------- comparison


def _row_key(row: Transaction) -> tuple[str, str, str]:
    date = row.transaction_date.value or _squash(row.transaction_date.raw or "")
    amount = row.signed_amount.value or "|".join(
        _squash(getattr(row, name).raw or "") for name in ("debit", "credit", "amount"))
    return date, _squash(row.description.raw or "").casefold(), amount


def compare_with_draft(session: Any, candidate_id: str, draft_artifact_id: str) -> dict[str, Any]:
    """Second-pass disagreement report (IDs and counts only; no values)."""
    envelope, candidate = _candidate(session, candidate_id)
    try:
        draft = StatementRecord.model_validate(session.read_json(draft_artifact_id))
    except ValidationError as exc:
        raise FinlabError("invalid_artifact", "Selected draft is not a statement record.") from exc
    if draft.document_id != candidate.document_id or draft.state != "draft":
        raise FinlabError("unknown_selection", "Draft belongs to another document or state.", exit_code=2)
    statement_diffs = [name for name in ("institution", "period_start", "period_end")
                       if (getattr(candidate, name).status, getattr(candidate, name).value)
                       != (getattr(draft, name).status, getattr(draft, name).value)]
    candidate_rows = Counter(_row_key(r) for a in candidate.accounts for r in a.rows)
    draft_rows = Counter(_row_key(r) for a in draft.accounts for r in a.rows)
    only_candidate = candidate_rows - draft_rows
    return {
        "candidate_id": candidate_id,
        "draft_artifact_id": draft_artifact_id,
        "same_evidence": draft.evidence_artifact_id == envelope["evidence_artifact_id"],
        "account_counts": {"candidate": len(candidate.accounts), "draft": len(draft.accounts)},
        "row_counts": {"candidate": sum(candidate_rows.values()), "draft": sum(draft_rows.values())},
        "statement_fields_differing": statement_diffs,
        "candidate_rows_missing_from_draft": sorted(
            r.row_id for a in candidate.accounts for r in a.rows if only_candidate[_row_key(r)] > 0),
        "draft_rows_not_in_candidate": sum((draft_rows - candidate_rows).values()),
        "note": "Agreement with a draft is not evidence of correctness; check the PDF.",
    }


# --------------------------------------------------------------------------- approval


def approve_revision(session: Any, candidate_id: str, *, method: Method, annotator_id: str,
                     reviewer_id: str, critical_fields_checked: bool, all_rows_checked: bool,
                     second_pass_completed: bool = False, parent_revision_id: str | None = None,
                     issues: Sequence[str] = ()) -> Approval:
    """Create an immutable reviewed record, ReviewRevision and claim attestation.

    Claims are what the operator declares; they are recorded as such. Unresolved
    fields stay unresolved and are counted in `issues`; approval never fills them.
    """
    if method not in ("independent_review", "single_annotator_two_pass"):
        raise FinlabError("invalid_review_method", "Approval requires a genuine human review method.", exit_code=2)
    _check_id(annotator_id, "annotator")
    _check_id(reviewer_id, "reviewer")
    if critical_fields_checked is not True or all_rows_checked is not True:
        raise FinlabError("review_claims_incomplete",
                          "Approval requires critical fields and all rows checked against the PDF.", exit_code=2)
    if method == "independent_review" and annotator_id == reviewer_id:
        raise FinlabError("review_method_mismatch", "Independent review needs a different reviewer.", exit_code=2)
    if method == "single_annotator_two_pass" and (annotator_id != reviewer_id or second_pass_completed is not True):
        raise FinlabError("review_method_mismatch",
                          "Two-pass review needs the same person and a completed second pass.", exit_code=2)
    if len(issues) > MAX_ISSUES or any(not isinstance(i, str) or not i or len(i) > 200 for i in issues):
        raise FinlabError("invalid_issues", "Review issues must be short non-empty strings.", exit_code=2)
    envelope, candidate = _candidate(session, candidate_id)
    document = _require_access(session, candidate.document_id)
    if document["original_sha256"] != candidate.original_sha256:
        raise FinlabError("integrity_failure", "Candidate original differs from the catalog.")
    if envelope["report"].get("errors"):
        raise FinlabError("invalid_candidate", "Candidate has unresolved binding errors.", exit_code=2)
    recorded_issues = list(dict.fromkeys(issues))
    if parent_revision_id is not None:
        parent_ref = session.get_named(NS_REVISIONS, _check_id(parent_revision_id, "revision"))
        if parent_ref is None:
            raise FinlabError("unknown_revision", "Parent revision is not registered.", exit_code=2)
        parent = ReviewRevision.model_validate(session.read_json(parent_ref.sha256))
        if parent.document_id != candidate.document_id:
            raise FinlabError("unknown_revision", "Parent revision belongs to another document.", exit_code=2)
        if parent.evidence_artifact_id != candidate.evidence_artifact_id:
            recorded_issues.append("parent_evidence_differs_rebound_on_new_evidence")
    unresolved = sum(_unresolved(candidate).values())
    if unresolved:
        recorded_issues.append(f"unresolved_fields:{unresolved}")
    if candidate.status != "complete":
        recorded_issues.append(f"record_status:{candidate.status}")

    record_ref = _publish_json(session, candidate.model_copy(update={"state": "reviewed"}))
    revision = ReviewRevision(
        revision_id=uuid.uuid4().hex, document_id=candidate.document_id,
        original_sha256=candidate.original_sha256, evidence_artifact_id=candidate.evidence_artifact_id,
        record_artifact_id=record_ref.sha256, method=method, reviewer_id=reviewer_id,
        created_at=utc_now(), rubric_version=envelope.get("rubric_version", RUBRIC_VERSION),
        parent_revision_id=parent_revision_id, issues=recorded_issues,
    )
    revision_ref = _publish_json(session, revision)
    attestation = {
        "contract_version": ATTESTATION_VERSION,
        "revision_id": revision.revision_id,
        "revision_artifact_id": revision_ref.sha256,
        "candidate_id": candidate_id,
        "candidate_artifact_id": envelope["candidate_artifact_id"],
        "packet_id": envelope["packet_id"],
        "annotator_id": annotator_id,
        "reviewer_id": reviewer_id,
        "method": method,
        "claims": {"critical_fields_checked": True, "all_rows_checked": True,
                   "second_pass_completed": bool(second_pass_completed)},
        "claim_source": "operator_declared",
        "tool_verified_human_attention": False,
        "unresolved_field_count": unresolved,
        "created_at": revision.created_at,
    }
    attestation_ref = _publish_json(session, attestation)
    # Attestation first: a registered revision always has its claims recorded.
    session.put_named(NS_ATTESTATIONS, revision.revision_id, attestation_ref)
    session.put_named(NS_REVISIONS, revision.revision_id, revision_ref)
    return Approval(revision, revision_ref, record_ref, attestation_ref)
