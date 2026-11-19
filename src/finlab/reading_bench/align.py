"""Conservative visibility alignment against the actual backend text."""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

from .legacy import norm

ROW_FIELDS = ("account_id", "transaction_date", "posting_date", "description", "amount", "currency",
              "original_amount", "original_currency", "raw_date", "raw_posting_date", "raw_amount",
              "raw_currency", "raw_sign", "raw_original_amount", "raw_original_currency")
ACCOUNT_FIELDS = ("account_id", "product", "currency", "opening", "closing", "raw_opening", "raw_closing")

# Reviewed OCR word breaks immediately after the letters of a ligature.
# Keep the allowlist to observed words and require horizontal whitespace.
_LIGATURE_SPLITS = {"film": ("fi", "lm"), "fil": ("fi", "l"), "office": ("offi", "ce")}
_LIGATURE_PATTERNS = {
    word: r"[^\S\r\n]+".join(map(re.escape, parts)) for word, parts in _LIGATURE_SPLITS.items()
}


def normalize_description(text: str) -> str:
    """Normalize a description for reading-v1 field comparison and row identity."""
    text = unicodedata.normalize("NFKC", text).casefold()
    for word, pattern in _LIGATURE_PATTERNS.items():
        text = re.sub(rf"\b{pattern}\b", word, text)
    return norm(text)


def _place(expected: list[str], observed: list[str]) -> list[int | None]:
    """One-to-one monotonic line alignment. Fuzzy matching only localizes spans."""
    a, b = [norm(x) for x in expected], [norm(x) for x in observed]
    m, n = len(a), len(b)
    matrix = [[0.0] * (n + 1) for _ in range(m + 1)]
    selected = [[False] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            similarity = (SequenceMatcher(None, a[i - 1], b[j - 1], autojunk=False).ratio()
                          if abs(len(a[i - 1]) - len(b[j - 1])) < max(12, len(a[i - 1]) / 2) else 0)
            skip = max(matrix[i - 1][j], matrix[i][j - 1])
            matched = matrix[i - 1][j - 1] + similarity - 0.59
            selected[i][j] = similarity >= 0.73 and matched > skip
            matrix[i][j] = matched if selected[i][j] else skip
    out: list[int | None] = [None] * m
    i, j = m, n
    while i and j:
        if selected[i][j]:
            out[i - 1] = j - 1
            i -= 1
            j -= 1
        elif matrix[i][j - 1] >= matrix[i - 1][j]:
            j -= 1
        else:
            i -= 1
    return out


def _line_ranges(text: str) -> list[tuple[int, str]]:
    result = []
    offset = 0
    for line in text.split("\n"):
        result.append((offset, line))
        offset += len(line) + 1
    return result


def _find(page: int, lines: list[tuple[int, str]], expected: str | None,
          *, token: bool = True, ligature_splits: bool = False) -> tuple[str | None, list[dict]]:
    if expected is None or not lines:
        return None, []
    alternatives = [expected]
    if "ﬁ" in expected:
        alternatives.append(expected.replace("ﬁ", "fi"))
    if "\n" in expected:
        choices = expected.split("\n")
        if len(lines) == len(choices):
            values = [_find(page, [line], part, ligature_splits=ligature_splits)
                      for line, part in zip(lines, choices, strict=True)]
            if all(value for value, _ in values):
                return "\n".join(value for value, _ in values), [s for _, spans in values for s in spans]
        return None, []
    for value in alternatives:
        pattern = r"[^\S\r\n]+".join(re.escape(part) for part in re.split(r"\s+", value))
        if token:
            pattern = r"(?<![\w.,/])" + pattern + r"(?![\w.,/])"
        if re.match(r"^-?\d", value) and ("." in value or "," in value):
            pattern = r"(?<![-+−(])" + pattern + r"(?![-+−)]|\s*CR\b)"
        matches = []
        for offset, line in lines:
            matches.extend((m.group(), {"page": page, "start": offset + m.start(), "end": offset + m.end()})
                           for m in re.finditer(pattern, line))
        if len(matches) == 1:
            raw, span = matches[0]
            return raw, [span]
    if ligature_splits:
        return _find_split_description(page, lines, expected)
    return None, []


def _find_split_description(page: int, lines: list[tuple[int, str]],
                            expected: str) -> tuple[str | None, list[dict]]:
    expanded = expected.replace("ﬁ", "fi")
    words = re.split(r"\s+", expanded)
    if not any(word.casefold() in _LIGATURE_PATTERNS for word in words):
        return None, []
    pattern = r"[^\S\r\n]+".join(
        rf"(?:{re.escape(word)}|(?i:{_LIGATURE_PATTERNS[word.casefold()]}))"
        if word.casefold() in _LIGATURE_PATTERNS else re.escape(word)
        for word in words
    )
    matches = [(offset, m) for offset, line in lines
               for m in re.finditer(rf"(?<![\w.,/]){pattern}(?![\w.,/])", line)]
    if len(matches) != 1:
        return None, []
    offset, match = matches[0]
    # The canonical value uses the joined spelling. Evidence addresses the original OCR text.
    return expanded, [{"page": page, "start": offset + match.start(), "end": offset + match.end()}]


def _empty(fields: tuple[str, ...]) -> dict:
    return dict.fromkeys(fields) | {"evidence": {}, "unknown": {}}


def _put(out: dict, name: str, value: str | None, spans: list[dict], reason: str = "illegible") -> None:
    out[name] = value if spans else None
    if out[name] is None:
        out["unknown"][name] = reason
    else:
        out["evidence"][name] = spans
        out["unknown"].pop(name, None)


def targets(document: dict, mapping: list[list[dict]], truth: dict) -> tuple[dict, dict]:
    rows = []
    accounts = {item["account_id"]: _empty(ACCOUNT_FIELDS) for item in truth["accounts"]}
    coverage = {"constructed": set(), "visible": set()}
    for page, plan in zip(document["pages"], mapping, strict=True):
        page_no = page["page"]
        actual = _line_ranges(page["text"])
        expected = [line for entry in plan for line in entry["lines"]]
        locations = _place(expected, [line for _, line in actual])
        cursor = 0
        heading = columns = period = None
        for item in plan:
            size = len(item["lines"])
            pos = locations[cursor:cursor + size]
            cursor += size
            lines = [actual[i] if i is not None else None for i in pos]
            first = lines[:1] if lines[0] is not None else []
            kind = item["kind"]
            if kind == "period":
                period = _find(page_no, first, truth["period_from"])[1]
            elif kind == "columns":
                columns = first
                if item["repeated_header"]:
                    coverage["constructed"].add("repeated_header")
                    if first and norm(first[0][1]) == norm(item["lines"][0]):
                        coverage["visible"].add("repeated_header")
            elif kind == "account":
                heading = {name: _find(page_no, first, raw)[1] for name, raw in
                           (("account_id", item["account_id"]), ("product", item["product_label"]),
                            ("currency", item["currency"]))}
                account = accounts[item["account_id"]]
                for name, spans in heading.items():
                    if spans or account[name] is None:
                        _put(account, name, item[name], spans)
            elif kind in {"opening", "closing"}:
                raw, spans = _find(page_no, first, item["raw"])
                account = accounts[item["account_id"]]
                _put(account, "raw_" + kind, raw, spans)
                _put(account, kind, item[kind], spans)
            elif kind == "row":
                row = _empty(ROW_FIELDS)
                described = lines[:2] if "\n" in item["description"] else lines[:1]
                fx = lines[-1:] if item["original_currency"] else []
                raw_fields = {
                    "raw_date": first, "raw_posting_date": first,
                    "raw_amount": first, "raw_original_currency": fx, "raw_original_amount": fx,
                    "description": described,
                }
                for name, region in raw_fields.items():
                    expected_value = item[name]
                    raw, spans = _find(page_no, [line for line in region if line is not None], expected_value,
                                       ligature_splits=name == "description" and document.get("backend") == "rapidocr")
                    if name in {"raw_date", "raw_amount", "raw_posting_date"} and first:
                        # A damaged OCR line requires two independent row anchors for a numeric attribution.
                        current = norm(first[0][1])
                        anchors = [norm(item["description"].split("\n")[0]),
                                   norm(item["raw_date"]), norm(item["raw_amount"])]
                        if sum(anchor in current for anchor in anchors) < 2:
                            raw, spans = None, []
                    if (name == "raw_date" and item["raw_posting_date"] == item["raw_date"] and not spans
                            and first and norm(first[0][1]) == norm(item["lines"][0])):
                        # Dual columns with identical text use known left-to-right column ordering.
                        hits = list(re.finditer(re.escape(str(expected_value)), first[0][1]))
                        if len(hits) == 2:
                            hit = hits[0]
                            raw = hit.group()
                            spans = [{"page": page_no, "start": first[0][0] + hit.start(),
                                      "end": first[0][0] + hit.end()}]
                    _put(row, name, raw, spans, "not_printed" if expected_value is None else "illegible")
                assert heading is not None
                for name in ("account_id", "currency"):
                    _put(row, name, item[name], heading[name])
                _put(row, "raw_currency", item["currency"], heading["currency"])
                raw_sign = item["raw_sign"]
                amount_spans = row["evidence"].get("raw_amount", [])
                sign_text, sign_spans = (None, [])
                if raw_sign and amount_spans:
                    if columns and raw_sign in {"Debit", "Credit", "Débit", "Crédit"}:
                        # Require visible column labels and the empty-side marker.
                        empty = norm(item["phenomena"]["interleaved_columns"])
                        amount = norm(row["raw_amount"])
                        pair = f"{empty} {amount}" if raw_sign in {"Credit", "Crédit"} else f"{amount} {empty}"
                        if pair in norm(first[0][1]):
                            sign_text, sign_spans = _find(page_no, columns, raw_sign)
                    elif raw_sign in row["raw_amount"]:
                        span = amount_spans[0].copy()
                        span["start"] += row["raw_amount"].index(raw_sign)
                        span["end"] = span["start"] + len(raw_sign)
                        sign_text, sign_spans = raw_sign, [span]
                _put(row, "raw_sign", sign_text, sign_spans, "not_printed" if raw_sign is None else "illegible")
                date_spans = row["evidence"].get("raw_date", [])
                if item["omit_year"]:
                    date_spans = date_spans + period if date_spans and period else []
                _put(row, "transaction_date", item["transaction_date"], date_spans,
                     "missing_context" if row["raw_date"] else "illegible")
                for name, source in (("posting_date", "raw_posting_date"), ("amount", "raw_amount"),
                                     ("original_amount", "raw_original_amount"),
                                     ("original_currency", "raw_original_currency")):
                    spans = row["evidence"].get(source, [])
                    if name == "amount" and raw_sign:
                        spans = spans + sign_spans if spans and sign_spans else []
                    _put(row, name, item[name], spans, "not_printed" if item[name] is None else "illegible")
                if row["description"] and "\n" in row["description"]:
                    row["description"] = row["description"].replace("\n", "")
                rows.append(row)
                probes = item["phenomena"]
                coverage["constructed"].update(probes)
                amount_text = row["raw_amount"] or ""
                for name, fragment in probes.items():
                    checks = {
                        "credit_suffix": row["raw_sign"] == "CR",
                        "trailing_minus": amount_text.endswith("-"),
                        "nbsp": "\u00a0" in amount_text,
                        "thin_space": "\u202f" in amount_text,
                        "missing_year": row["raw_date"] == fragment,
                        "interleaved_columns": bool(sign_spans),
                        "ligature": "ﬁ" in (row["description"] or ""),
                        "split_token": len(row["evidence"].get("description", [])) > 1,
                        "wrapped": len(row["evidence"].get("description", [])) > 1,
                        "repeat": row["description"] == fragment,
                        "refund": fragment in (row["description"] or ""),
                        "fee": row["description"] == fragment,
                        "fx": bool(row["original_currency"] and row["original_amount"] and row["amount"]),
                    }
                    if checks[name]:
                        coverage["visible"].add(name)
    for account in accounts.values():
        for field in ACCOUNT_FIELDS:
            if account[field] is None:
                account["unknown"].setdefault(field, "illegible")
    return {"version": "rows-v1", "accounts": list(accounts.values()), "rows": rows}, {
        name: sorted(values) for name, values in coverage.items()
    }
