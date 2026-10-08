"""Conservative visible-header extraction; actual evidence is the only input.

The generic adapter has no bank names, family IDs, synthetic truth access, or
hidden template switches. Ruled cells are preferred, with bounded word-column
fallback. A draft never becomes reviewed gold or claims row completeness.
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field

from finlab.contracts import (
    AccountRecord, BBox, EvidenceCell, EvidenceDocument, EvidenceLine, EvidencePage,
    EvidenceRef, EvidenceWord, FieldValue, StatementRecord, Transaction,
)
from finlab.errors import FinlabError
from finlab.util import canonical_json

MAX_ACCOUNTS = 256
MAX_ROWS = 20_000
MAX_EVIDENCE_PAGES = 1000
MAX_EVIDENCE_TOKENS = 2_000_000
MAX_OUTPUT_BYTES = 134_217_728
MAX_WRAP_LINES = 8
MAX_TABLES_PER_PAGE = 128

_ALIASES: dict[str, tuple[str, ...]] = {
    "transaction_date": ("date", "transaction date", "date de transaction", "date transaction",
                         "date d'opération", "date opération"),
    "posting_date": ("posting date", "posted date", "date comptabilisation",
                     "date de comptabilisation", "date d'inscription"),
    "value_date": ("value date", "date valeur", "date de valeur"),
    "description": ("description", "details", "détails", "libellé", "libelle", "opération"),
    "debit": ("debit", "debits", "débit", "débits", "withdrawal", "withdrawals",
              "retrait", "retraits", "charges", "purchases", "achats"),
    "credit": ("credit", "credits", "crédit", "crédits", "deposit", "deposits",
               "dépôt", "dépôts", "payments", "paiements", "refunds", "remboursements"),
    "amount": ("amount", "montant", "signed amount", "montant signé", "balance change",
               "variation du solde"),
    "running_balance": ("balance", "running balance", "solde"),
    "posted_currency": ("currency", "devise", "posted currency", "devise comptabilisée"),
    "original_amount": ("original amount", "foreign amount", "montant original", "montant d'origine"),
    "original_currency": ("original currency", "foreign currency", "devise originale", "devise d'origine"),
    "exchange_rate": ("exchange rate", "fx rate", "taux de change"),
    "fee": ("fee", "fees", "frais"),
}
_ALIAS_TO_NAME = {alias: name for name, aliases in _ALIASES.items() for alias in aliases}
_SIGNED_HEADERS = {"signed amount", "montant signé", "balance change", "variation du solde"}
_PRODUCT_ALIASES = {
    "deposit": ("chequing", "checking", "savings", "deposit account", "current account",
                "compte chèques", "compte cheques", "compte courant", "épargne", "epargne"),
    "credit_card": ("credit card", "carte de crédit", "carte de credit"),
}
_ACCOUNT_LABELS = ("account", "account number", "compte", "numéro de compte", "numero de compte")
_CURRENCY_LABELS = ("currency", "account currency", "devise", "devise du compte")
_INSTITUTION_LABELS = ("institution", "bank", "banque")
_OPENING_LABELS = ("opening balance", "beginning balance", "previous balance", "solde initial",
                   "solde d'ouverture", "solde précédent", "solde precedent")
_CLOSING_LABELS = ("closing balance", "ending balance", "new balance", "solde final",
                   "solde de clôture", "solde de cloture", "nouveau solde")
_PERIOD_LABELS = ("statement period", "period", "période du relevé", "periode du releve", "période")
_START_LABELS = ("period start", "début de période", "debut de periode")
_END_LABELS = ("period end", "fin de période", "fin de periode")
_SUMMARY_LABELS = (*_OPENING_LABELS, *_CLOSING_LABELS, "total", "totals", "totaux",
                   "total debits", "total credits", "total des débits", "total des crédits",
                   "minimum payment", "paiement minimum", "amount due", "montant dû")


def _fold(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).casefold().replace("’", "'").split())


def _union(boxes: list[BBox]) -> BBox:
    return (min(box[0] for box in boxes), min(box[1] for box in boxes),
            max(box[2] for box in boxes), max(box[3] for box in boxes))


@dataclass(frozen=True)
class _Fragment:
    raw: str | None
    ref: EvidenceRef


def _fragment(raw: str | None, artifact: str, page: int,
              tokens: list[str], box: BBox) -> _Fragment:
    return _Fragment(raw, EvidenceRef(artifact_id=artifact, page_index=page,
                                     token_ids=list(dict.fromkeys(tokens)), bbox=box))


def _value(fragment: _Fragment | None, *, value: str | None = None,
           reason: str | None = None) -> FieldValue:
    if fragment is None:
        return FieldValue()
    return FieldValue(raw=fragment.raw, value=value,
                      status="resolved" if fragment.raw and fragment.raw.strip() else "absent",
                      evidence=[fragment.ref], reason=reason)


def _word_fragment(words: list[EvidenceWord], artifact: str, page: int) -> _Fragment | None:
    if not words:
        return None
    return _fragment(" ".join(word.text for word in words), artifact, page,
                     [word.word_id for word in words], _union([word.bbox for word in words]))


def _cell_fragment(cell: EvidenceCell, artifact: str, page: int) -> _Fragment:
    return _fragment(cell.text, artifact, page, [cell.cell_id, *cell.word_ids], cell.bbox)


def _header_name(raw: str | None) -> tuple[str, bool] | None:
    if not raw:
        return None
    text = _fold(raw)
    # Currency annotations remain visible evidence; the base header is ordinary.
    text = re.sub(r"\s*\([a-z]{3}\)\s*$", "", text)
    if name := _ALIAS_TO_NAME.get(text):
        return name, text in _SIGNED_HEADERS
    return None


@dataclass(frozen=True)
class _Header:
    columns: dict[int, str]
    signed: bool = False
    currency: FieldValue = field(default_factory=FieldValue)
    original_currency: FieldValue = field(default_factory=FieldValue)


def _header(fragments: dict[int, _Fragment]) -> _Header | None:
    columns: dict[int, str] = {}
    signed = False
    currencies: list[FieldValue] = []
    original_currencies: list[FieldValue] = []
    for column, fragment in fragments.items():
        if not fragment.raw or not fragment.raw.strip():
            continue
        candidate = _header_name(fragment.raw)
        if candidate is None or candidate[0] in columns.values():
            return None
        columns[column] = candidate[0]
        signed |= candidate[1]
        if candidate[0] in ("amount", "debit", "credit", "running_balance"):
            if match := re.search(r"\(([A-Z]{3})\)\s*$", fragment.raw):
                currencies.append(_value(_Fragment(match.group(1), fragment.ref)))
        if candidate[0] == "original_amount":
            if match := re.search(r"\(([A-Z]{3})\)\s*$", fragment.raw):
                original_currencies.append(_value(_Fragment(match.group(1), fragment.ref)))
    if ("description" not in columns.values()
            or not {"transaction_date", "posting_date"}.intersection(columns.values())
            or not {"amount", "debit", "credit"}.intersection(columns.values())):
        return None
    currency = FieldValue()
    if currencies:
        if len({item.raw for item in currencies}) == 1:
            currency = currencies[0].model_copy(update={"evidence": [ref for item in currencies for ref in item.evidence]})
        else:
            currency = FieldValue(raw=" ".join(item.raw or "" for item in currencies),
                                  status="ambiguous", evidence=[ref for item in currencies for ref in item.evidence],
                                  reason="conflicting_visible_values")
    return _Header(columns, signed, currency,
                   original_currencies[0] if original_currencies else FieldValue())


def _line_header(words: list[EvidenceWord], artifact: str, page: int) -> tuple[_Header, list[BBox]] | None:
    fragments: dict[int, _Fragment] = {}
    boxes: list[BBox] = []
    offset = 0
    while offset < len(words):
        match = None
        for length in range(min(5, len(words) - offset), 0, -1):
            candidate = _word_fragment(words[offset:offset + length], artifact, page)
            assert candidate is not None
            if _header_name(candidate.raw):
                match = candidate, length
                break
        if match is None:
            return None
        fragment, length = match
        fragments[len(fragments)] = fragment
        assert fragment.ref.bbox is not None
        boxes.append(fragment.ref.bbox)
        offset += length
    candidate_header = _header(fragments)
    if candidate_header is None or any(left[2] >= right[0] for left, right in zip(boxes, boxes[1:])):
        return None
    return candidate_header, boxes


def _line_columns(words: list[EvidenceWord], boxes: list[BBox], artifact: str,
                  page: int) -> tuple[dict[int, _Fragment], bool]:
    boundaries = [(left[2] + right[0]) / 2 for left, right in zip(boxes, boxes[1:])]
    groups: dict[int, list[EvidenceWord]] = defaultdict(list)
    ambiguous = False
    for word in words:
        center = (word.bbox[0] + word.bbox[2]) / 2
        column = sum(center >= boundary for boundary in boundaries)
        if any(word.bbox[0] < boundary < word.bbox[2] for boundary in boundaries):
            ambiguous = True
        groups[column].append(word)
    fragments: dict[int, _Fragment] = {}
    for column, group in groups.items():
        fragment = _word_fragment(group, artifact, page)
        assert fragment is not None
        fragments[column] = fragment
    return fragments, ambiguous


@dataclass
class _Account:
    account_id: str
    section_id: str
    product: str = "unknown"
    label: FieldValue = field(default_factory=FieldValue)
    currency: FieldValue = field(default_factory=FieldValue)
    opening: FieldValue = field(default_factory=FieldValue)
    closing: FieldValue = field(default_factory=FieldValue)
    rows: list[Transaction] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    explicit_label: bool = False


@dataclass
class _State:
    document: EvidenceDocument
    artifact: str
    accounts: list[_Account] = field(default_factory=list)
    current: _Account | None = None
    period_start: FieldValue = field(default_factory=FieldValue)
    period_end: FieldValue = field(default_factory=FieldValue)
    institution: FieldValue = field(default_factory=FieldValue)
    language: str = "unknown"
    languages: set[str] = field(default_factory=set)
    issues: list[str] = field(default_factory=list)
    row_count: int = 0
    previous_group: str | None = None
    previous_bottom: float | None = None
    wraps: int = 0

    def account(self) -> _Account:
        if self.current is None:
            return self.new_account(FieldValue(), "unknown")
        return self.current

    def new_account(self, label: FieldValue, product: str) -> _Account:
        if len(self.accounts) >= MAX_ACCOUNTS:
            raise FinlabError("account_limit", "Extraction exceeds account limit.")
        index = len(self.accounts)
        current = _Account(f"a{index}", f"s{index}", product=product, label=label)
        if label.raw and any(account.label.raw == label.raw for account in self.accounts):
            current.issues.append("repeated_account_label_not_merged")
        if label.status == "absent":
            current.issues.append("account_context_missing")
        self.accounts.append(current)
        self.current = current
        self.previous_group = None
        return current


def _note_language(state: _State, text: str) -> None:
    folded = _fold(text)
    if re.search(r"\b(?:compte|devise|solde|relevé|débit|crédit|libellé|période|achats|paiements)\b", folded):
        state.languages.add("fr")
    if re.search(r"\b(?:account|currency|statement|chequing|checking|withdrawals|purchases|payments)\b", folded):
        state.languages.add("en")
    state.language = next(iter(state.languages)) if len(state.languages) == 1 else "unknown"


def _merge_visible(old: FieldValue, new: FieldValue) -> FieldValue:
    if old.raw is None:
        return new
    if old.raw == new.raw:
        return old.model_copy(update={"evidence": [*old.evidence, *new.evidence]})
    return FieldValue(raw=f"{old.raw}\n{new.raw}", status="ambiguous",
                      evidence=[*old.evidence, *new.evidence], reason="conflicting_visible_values")


def _label_value(words: list[EvidenceWord], labels: tuple[str, ...],
                 artifact: str, page: int) -> _Fragment | None:
    fragment = _word_fragment(words, artifact, page)
    if fragment is None or fragment.raw is None:
        return None
    # Backend words may include printed spaces (including no-break spaces).
    # Capture a substring, but cite the actual full-line tokens/box rather than
    # manufacture a smaller box for a string slice.
    for label in sorted(labels, key=len, reverse=True):
        pattern = re.escape(label).replace(r"\ ", r"\s+").replace("'", "['’]")
        match = re.fullmatch(r"\s*" + pattern + r"(?:\s*:\s*|\s+)(.+?)\s*",
                             fragment.raw, flags=re.IGNORECASE)
        if match:
            return _Fragment(match.group(1), fragment.ref)
    return None


def _product(text: str) -> str:
    folded = _fold(text)
    matches = [product for product, aliases in _PRODUCT_ALIASES.items()
               if any(re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", folded) for alias in aliases)]
    return matches[0] if len(matches) == 1 else "unknown"


def _context(state: _State, page: EvidencePage, line: EvidenceLine,
             words: list[EvidenceWord]) -> bool:
    if not words:
        return False
    text = _fold(line.text)
    fragment = _word_fragment(words, state.artifact, page.page_index)
    assert fragment is not None
    # Label recognition uses a comparison copy only; financial raw text is intact.
    if printed := _label_value(words, _INSTITUTION_LABELS, state.artifact, page.page_index):
        state.institution = _merge_visible(state.institution, _value(printed, value=printed.raw))
        state.previous_group = None
        return True
    for labels, attribute in ((_START_LABELS, "period_start"), (_END_LABELS, "period_end")):
        if printed := _label_value(words, labels, state.artifact, page.page_index):
            setattr(state, attribute, _merge_visible(getattr(state, attribute), _value(printed)))
            state.previous_group = None
            return True
    if any(text.startswith(label + ":") or text.startswith(label + " ") for label in _PERIOD_LABELS):
        matches = list(re.finditer(r"\b\d{4}-\d{2}-\d{2}\b", line.text))
        if len(matches) == 2:
            for attribute, match in zip(("period_start", "period_end"), matches):
                # Full line evidence includes label and both printed dates.
                value = _value(_Fragment(match.group(), fragment.ref))
                setattr(state, attribute, _merge_visible(getattr(state, attribute), value))
        else:
            state.issues.append("statement_period_unrecognized")
        state.previous_group = None
        return True
    if printed := _label_value(words, _ACCOUNT_LABELS, state.artifact, page.page_index):
        product = _product(printed.raw or "")
        if state.current and not state.current.explicit_label and not state.current.rows:
            state.current.label = _value(printed, value=printed.raw).model_copy(update={
                "evidence": [*state.current.label.evidence, printed.ref],
                "reason": "visible_account_and_product_context",
            })
            if product != "unknown":
                state.current.product = product
        else:
            state.new_account(_value(printed, value=printed.raw), product)
        assert state.current is not None
        state.current.explicit_label = True
        if "account_context_missing" in state.current.issues:
            state.current.issues.remove("account_context_missing")
        state.previous_group = None
        return True
    if any(text.startswith(prefix) for prefix in ("product:", "type de compte:", "produit:")):
        current = state.account()
        product = _product(line.text)
        if current.product != "unknown" and current.product != product:
            current.product = "unknown"
            current.issues.append("conflicting_product_context")
        else:
            current.product = product
        current.label = current.label.model_copy(update={"evidence": [*current.label.evidence, fragment.ref]})
        state.previous_group = None
        return True
    # A product title is context only when the entire line is a title rather than
    # a row, column label, or merchant description with a date/amount.
    product = _product(line.text)
    if product != "unknown" and len(words) <= 12 and not re.search(r"\d+[.,]\d+|\d+[-/]\d+", line.text):
        if state.current and not state.current.rows and state.current.product == "unknown":
            state.current.product = product
            if state.current.label.raw:
                state.current.label = state.current.label.model_copy(update={
                    "evidence": [*state.current.label.evidence, fragment.ref],
                    "reason": "visible_account_and_product_context",
                })
            else:
                state.current.label = _value(fragment, value=fragment.raw)
        else:
            state.new_account(_value(fragment, value=fragment.raw), product)
        state.previous_group = None
        return True
    if printed := _label_value(words, _CURRENCY_LABELS, state.artifact, page.page_index):
        current = state.account()
        current.currency = _merge_visible(current.currency, _value(printed))
        state.previous_group = None
        return True
    for labels, attribute in ((_OPENING_LABELS, "opening"), (_CLOSING_LABELS, "closing")):
        if printed := _label_value(words, labels, state.artifact, page.page_index):
            current = state.account()
            setattr(current, attribute, _merge_visible(getattr(current, attribute), _value(printed)))
            state.previous_group = None
            return True
    return False


def _summary(fragments: dict[int, _Fragment]) -> bool:
    texts = [_fold(fragment.raw).rstrip(":") for fragment in fragments.values() if fragment.raw]
    # A merchant such as "Total Energies" is not a summary prefix match.
    return any(text in _SUMMARY_LABELS for text in texts)


def _row(state: _State, header: _Header, fragments: dict[int, _Fragment], *,
         group: str, box: BBox, uncertain: bool = False) -> None:
    if not any(fragment.raw and fragment.raw.strip() for fragment in fragments.values()):
        state.previous_group = None
        return
    values = {name: _value(fragments.get(column)) for column, name in header.columns.items()}
    dated = any(value.raw and re.search(r"\d", value.raw)
                for name, value in values.items() if name.endswith("_date"))
    if _summary(fragments) and not dated:
        label = _fold(" ".join(fragment.raw or "" for fragment in fragments.values()))
        for labels, attribute in ((_OPENING_LABELS, "opening"), (_CLOSING_LABELS, "closing")):
            if any(label.startswith(item) for item in labels):
                candidates = [values[name] for name in ("running_balance", "amount", "debit", "credit")
                              if name in values and values[name].raw]
                if len(candidates) == 1:
                    account = state.account()
                    setattr(account, attribute, _merge_visible(getattr(account, attribute), candidates[0]))
                else:
                    state.issues.append("summary_balance_column_unresolved")
        state.previous_group = None
        return
    if not any(value.raw for value in values.values()):
        return
    account = state.account()
    if header.currency.raw:
        account.currency = _merge_visible(account.currency, header.currency)
    if header.original_currency.raw and values.get("original_amount", FieldValue()).raw:
        if values.get("original_currency", FieldValue()).raw is None:
            values["original_currency"] = header.original_currency
    for name in ("exchange_rate", "fee"):
        if name in values and values[name].raw:
            values[name] = values[name].model_copy(update={"status": "unsupported", "value": None,
                "reason": "printed_extra_field_semantics_unsupported"})
    unknown = [fragment for column, fragment in fragments.items()
               if column not in header.columns and fragment.raw and fragment.raw.strip()]
    uncertain |= bool(unknown)
    description = values.get("description", FieldValue())
    populated = {name for name, value in values.items() if value.raw and value.raw.strip()}
    if populated == {"description"}:
        if (account.rows and state.previous_group == group and state.previous_bottom is not None
                and 0 <= box[1] - state.previous_bottom <= max(3.0, box[3] - box[1]) * 1.5
                and state.wraps < MAX_WRAP_LINES and not uncertain):
            previous = account.rows[-1]
            merged = previous.description.model_copy(update={
                "raw": (previous.description.raw or "") + "\n" + (description.raw or ""),
                "value": None, "evidence": [*previous.description.evidence, *description.evidence],
                "reason": "adjacent_description_continuation",
            })
            account.rows[-1] = previous.model_copy(update={"description": merged})
            state.previous_bottom = box[3]
            state.wraps += 1
            return
        uncertain = True
    # Preserve possible rows with missing fields instead of concealing coverage.
    if state.row_count >= MAX_ROWS:
        raise FinlabError("row_limit", "Extraction exceeds row limit.")
    issues = ["uncertain_row_boundary"] if populated == {"description"} else []
    if unknown:
        issues.append("populated_unrecognized_column")
    if uncertain:
        issues.append("uncertain_column_assignment")
        values = {name: value.model_copy(update={"status": "ambiguous", "reason": "uncertain_column_assignment"})
                  if value.raw else value for name, value in values.items()}
    if header.signed and "amount" in values and values["amount"].raw:
        if not uncertain:
            values["amount"] = values["amount"].model_copy(update={"reason": "printed_signed_amount"})
    row = Transaction(row_id=f"r{state.row_count}", account_id=account.account_id,
                      section_id=account.section_id, **values,
                      sign_convention="printed_signed_amount" if header.signed else None,
                      row_status="ambiguous" if uncertain else "partial", issues=issues)
    account.rows.append(row)
    state.row_count += 1
    state.previous_group = group
    state.previous_bottom = box[3]
    state.wraps = 0


@dataclass(frozen=True)
class _Table:
    table_id: str
    header: _Header
    rows: list[dict[int, _Fragment]]
    box: BBox


def _tables(page: EvidencePage, artifact: str) -> tuple[list[_Table], list[str]]:
    grouped: dict[str, dict[int, dict[int, EvidenceCell]]] = defaultdict(lambda: defaultdict(dict))
    for cell in page.cells:
        if cell.table_id not in grouped and len(grouped) >= MAX_TABLES_PER_PAGE:
            raise FinlabError("table_limit", "Evidence page exceeds extraction table limit.")
        row = grouped[cell.table_id][cell.row]
        if cell.column in row:
            raise FinlabError("invalid_evidence", "Duplicate table cell coordinates.")
        row[cell.column] = cell
    tables: list[_Table] = []
    issues: list[str] = []
    for table_id, rows in grouped.items():
        ordered = [rows[index] for index in sorted(rows)]
        fragments = [{column: _cell_fragment(cell, artifact, page.page_index)
                      for column, cell in row.items()} for row in ordered]
        selected = None
        for index, candidate in enumerate(fragments[:5]):
            if header := _header(candidate):
                selected = index, header
                break
        if selected is None:
            issues.append("incompatible_or_nontransaction_table")
            continue
        index, header = selected
        kept = fragments[index:]
        boxes = [fragment.ref.bbox for row in kept for fragment in row.values()]
        tables.append(_Table(table_id, header, kept, _union([box for box in boxes if box is not None])))
    tables.sort(key=lambda table: (table.box[1], table.box[0]))
    return tables, issues


def _page(state: _State, page: EvidencePage) -> None:
    if "non_horizontal_text" in page.issues or "native_text_outside_crop_box" in page.issues:
        state.issues.append("page_geometry_requires_review")
        state.previous_group = None
        return
    word_map = {word.word_id: word for word in page.words}
    tables, issues = _tables(page, state.artifact)
    state.issues.extend(issues)
    # Overlapping recognized tables create uncertain row attribution. Abstain.
    if any(left.box[0] < right.box[2] and right.box[0] < left.box[2]
           and left.box[1] < right.box[3] and right.box[1] < left.box[3]
           for index, left in enumerate(tables) for right in tables[index + 1:]):
        state.issues.append("overlapping_transaction_tables")
        return
    events: list[tuple[float, float, EvidenceLine | _Table]] = []
    events.extend((table.box[1], table.box[0], table) for table in tables)
    table_ids = {table.table_id for table in tables}
    consumed_words = {word_id for cell in page.cells if cell.table_id in table_ids
                      for word_id in cell.word_ids}
    for line in page.lines:
        shared = consumed_words.intersection(line.word_ids)
        if shared:
            if len(shared) != len(line.word_ids):
                state.issues.append("line_spans_table_boundary")
            continue
        events.append((line.bbox[1], line.bbox[0], line))
    events.sort(key=lambda event: (event[0], event[1]))
    line_header: tuple[_Header, list[BBox]] | None = None
    group = f"p{page.page_index}:columns"
    for _, _, event in events:
        if isinstance(event, _Table):
            state.previous_group = None
            line_header = None
            current_header = event.header
            for fragments in event.rows:
                if repeated := _header(fragments):
                    _note_language(state, " ".join(fragment.raw or "" for fragment in fragments.values()))
                    if repeated.columns != current_header.columns:
                        state.issues.append("table_header_changed")
                        break
                    current_header = repeated
                    state.previous_group = None
                    continue
                boxes = [fragment.ref.bbox for fragment in fragments.values() if fragment.ref.bbox]
                _row(state, current_header, fragments, group=event.table_id, box=_union(boxes))
            continue
        words = [word_map[word_id] for word_id in event.word_ids]
        if _context(state, page, event, words):
            _note_language(state, event.text)
            line_header = None
            continue
        if candidate := _line_header(words, state.artifact, page.page_index):
            _note_language(state, event.text)
            line_header = candidate
            state.previous_group = None
            continue
        if line_header:
            header, boxes = line_header
            fragments, uncertain = _line_columns(words, boxes, state.artifact, page.page_index)
            _row(state, header, fragments, group=group, box=event.bbox, uncertain=uncertain)
    state.previous_group = None


def _check_evidence(evidence: EvidenceDocument) -> None:
    if (len(evidence.pages) > MAX_EVIDENCE_PAGES
            or sum(len(page.words) + len(page.cells) for page in evidence.pages) > MAX_EVIDENCE_TOKENS
            or len(canonical_json(evidence)) > MAX_OUTPUT_BYTES):
        raise FinlabError("evidence_limit", "Evidence exceeds extraction limits.")
    pages: set[int] = set()
    tokens: set[str] = set()
    for page in evidence.pages:
        if page.page_index in pages:
            raise FinlabError("invalid_evidence", "Evidence page IDs must be unique.")
        pages.add(page.page_index)
        word_ids = {word.word_id for word in page.words}
        word_map = {word.word_id: word for word in page.words}
        line_map = {line.line_id: line for line in page.lines}
        for item in [*page.words, *page.lines, *page.cells]:
            token = item.word_id if isinstance(item, EvidenceWord) else (
                item.line_id if isinstance(item, EvidenceLine) else item.cell_id)
            if token in tokens:
                raise FinlabError("invalid_evidence", "Evidence token IDs must be unique.")
            tokens.add(token)
            x0, top, x1, bottom = item.bbox
            if not (0 <= x0 <= x1 <= page.width and 0 <= top <= bottom <= page.height):
                raise FinlabError("invalid_evidence", "Evidence geometry is outside page bounds.")
            if not isinstance(item, EvidenceWord) and not set(item.word_ids) <= word_ids:
                raise FinlabError("invalid_evidence", "Evidence contains unresolved word references.")
        for word in page.words:
            if word.line_id not in line_map or word.word_id not in line_map[word.line_id].word_ids:
                raise FinlabError("invalid_evidence", "Evidence contains unresolved line references.")
        for line in page.lines:
            if (len(set(line.word_ids)) != len(line.word_ids)
                    or any(word_map[word_id].line_id != line.line_id for word_id in line.word_ids)
                    or line.text != " ".join(word_map[word_id].text for word_id in line.word_ids)):
                raise FinlabError("invalid_evidence", "Evidence line text does not match its words.")
        for cell in page.cells:
            by_line: dict[str, list[EvidenceWord]] = defaultdict(list)
            for word_id in cell.word_ids:
                word = word_map[word_id]
                by_line[word.line_id].append(word)
            expected = "\n".join(" ".join(word.text for word in group) for group in by_line.values()) or None
            if len(set(cell.word_ids)) != len(cell.word_ids) or expected != cell.text:
                raise FinlabError("invalid_evidence", "Evidence cell text does not match its words.")


def extract_draft(evidence: EvidenceDocument, evidence_artifact_id: str,
                  *, adapter: str = "generic-v1") -> StatementRecord:
    """Extract raw draft candidates from compatible visible tables, preserving order.

    The caller verifies immutable artifact bytes. Rows are never deduplicated by
    content. Every field cites actual word/cell IDs scoped by that artifact.
    Generic drafts remain partial, even when arithmetic later balances.
    """
    if adapter != "generic-v1":
        raise FinlabError("unsupported_adapter", "Extraction adapter is unsupported.", exit_code=2)
    base = StatementRecord(document_id=evidence.document_id, original_sha256=evidence.original_sha256,
                           evidence_artifact_id=evidence_artifact_id, adapter=adapter,
                           status="needs_ocr" if evidence.status == "needs_ocr" else "partial")
    _check_evidence(evidence)
    state = _State(evidence, evidence_artifact_id, issues=[*evidence.issues, "generic_draft_requires_review"])
    for page in sorted(evidence.pages, key=lambda item: item.page_index):
        _page(state, page)
    accounts = [AccountRecord(account_id=account.account_id, section_id=account.section_id,
                              product=account.product, account_label=account.label,
                              currency=account.currency, opening_balance=account.opening,
                              closing_balance=account.closing, rows=account.rows,
                              issues=list(dict.fromkeys(account.issues))) for account in state.accounts]
    if not any(account.rows for account in accounts):
        state.issues.append("no_compatible_transaction_rows")
    if evidence.status == "failed":
        status = "failed"
    else:
        status = base.status
    result = base.model_copy(update={"status": status, "accounts": accounts,
                                     "period_start": state.period_start, "period_end": state.period_end,
                                     "institution": state.institution,
                                     "language": state.language,
                                     "issues": list(dict.fromkeys(state.issues))})
    if len(canonical_json(result)) > MAX_OUTPUT_BYTES:
        raise FinlabError("output_limit", "Extraction draft exceeds output byte limit.")
    return result
