"""Exact evidence-preserving rules for deposit/card drafts, without inference APIs.

Printed monetary precision is preserved; no quantization, FX conversion, locale
shortcut, country-based currency guess, or reconciliation-based repair is used.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, ValidationError

from finlab.contracts import (
    AccountRecord, ContractModel, EvidenceRef, FieldValue, StatementRecord, Transaction,
)
from finlab.errors import FinlabError
from finlab.util import canonical_json, identity

RULESET_VERSION = "1"
MAX_SNAPSHOT_BYTES = 1_048_576
MAX_ACCOUNTS = 256
MAX_ROWS = 20_000
MAX_RECORD_BYTES = 134_217_728
ISO_DATE = r"\d{4}-\d{2}-\d{2}"


class _Currency(ContractModel):
    code: str = Field(pattern=r"^[A-Z]{3}$", strict=True)
    minor_units: int = Field(ge=0, le=6, strict=True)
    valid_from: str | None = Field(pattern=rf"^{ISO_DATE}$")
    valid_to: str | None = Field(pattern=rf"^{ISO_DATE}$")


class _Source(ContractModel):
    title: str = Field(min_length=1, max_length=1000, strict=True)
    url: str = Field(pattern=r"^https://\S+$", max_length=2048, strict=True)
    license: str = Field(min_length=1, max_length=1000, strict=True)


class _Snapshot(ContractModel):
    contract_version: Literal["currency-snapshot-v1"]
    snapshot_id: str = Field(min_length=1, max_length=100, strict=True)
    published_at: str = Field(pattern=rf"^{ISO_DATE}$", strict=True)
    source: _Source
    currencies: list[_Currency] = Field(min_length=1, max_length=500)


def _snapshot(value: dict[str, Any]) -> _Snapshot:
    try:
        parsed = _Snapshot.model_validate(value)
        if any(not text.strip() for text in (parsed.snapshot_id, parsed.source.title,
                                            parsed.source.license)):
            raise ValueError
        date.fromisoformat(parsed.published_at)
        by_code: dict[str, list[tuple[date, date]]] = {}
        for entry in parsed.currencies:
            start = date.fromisoformat(entry.valid_from) if entry.valid_from else date.min
            end = date.fromisoformat(entry.valid_to) if entry.valid_to else date.max
            if start > end:
                raise ValueError
            intervals = by_code.setdefault(entry.code, [])
            if any(start <= previous_end and previous_start <= end
                   for previous_start, previous_end in intervals):
                raise ValueError
            intervals.append((start, end))
        return parsed
    except (ValidationError, ValueError, TypeError):
        raise FinlabError("invalid_currency_snapshot", "Currency snapshot is invalid.",
                          exit_code=2) from None


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def load_currency_snapshot(path: Path) -> dict:
    """Read strict currency-snapshot-v1 JSON; metadata is not an authority claim.

    Exact required keys and inclusive validity intervals are documented in
    docs/native-extraction.md. Reject duplicate keys, overlaps, and unknown keys.
    """
    try:
        with path.open("rb") as stream:
            payload = stream.read(MAX_SNAPSHOT_BYTES + 1)
        if len(payload) > MAX_SNAPSHOT_BYTES:
            raise ValueError
        value = json.loads(payload.decode("utf-8"), object_pairs_hook=_unique_object)
        if not isinstance(value, dict):
            raise ValueError
        _snapshot(value)
        return value
    except (OSError, UnicodeError, ValueError, RecursionError):
        raise FinlabError("invalid_currency_snapshot", "Cannot read a valid currency snapshot.",
                          exit_code=2) from None


def _refs(*fields: FieldValue) -> list[EvidenceRef]:
    result: list[EvidenceRef] = []
    seen: set[str] = set()
    for field in fields:
        for ref in field.evidence:
            key = identity(ref)
            if key not in seen:
                seen.add(key)
                result.append(ref)
    return result


def _result(field: FieldValue, *, value: str | None = None,
            status: str = "resolved", reason: str | None = None,
            evidence: list[EvidenceRef] | None = None) -> FieldValue:
    return field.model_copy(update={"value": value, "status": status,
                                    "reason": reason, "rule_version": RULESET_VERSION,
                                    "evidence": field.evidence if evidence is None else evidence})


def _blocked(field: FieldValue) -> FieldValue | None:
    if field.status in ("unreadable", "unsupported") or (
        field.status == "ambiguous" and field.raw is None
    ):
        return _result(field, status=field.status, reason=field.reason)
    if field.raw is None or not field.raw.strip():
        return _result(field, status="absent", reason="not_printed")
    if field.reason in ("conflicting_visible_values", "uncertain_column_assignment",
                        "uncertain_row_boundary"):
        return _result(field, status="ambiguous", reason=field.reason)
    if not field.evidence or not all(ref.token_ids for ref in field.evidence):
        return _result(field, status="ambiguous", reason="missing_token_evidence")
    return None


def _fold(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


_MONTHS = {
    "jan": 1, "january": 1, "janvier": 1, "janv": 1,
    "feb": 2, "february": 2, "février": 2, "fevrier": 2, "févr": 2, "fevr": 2,
    "mar": 3, "march": 3, "mars": 3,
    "apr": 4, "april": 4, "avril": 4, "avr": 4,
    "may": 5, "mai": 5, "jun": 6, "june": 6, "juin": 6,
    "jul": 7, "july": 7, "juillet": 7, "juil": 7,
    "aug": 8, "august": 8, "août": 8, "aout": 8,
    "sep": 9, "sept": 9, "september": 9, "septembre": 9,
    "oct": 10, "october": 10, "octobre": 10,
    "nov": 11, "november": 11, "novembre": 11,
    "dec": 12, "december": 12, "décembre": 12, "decembre": 12, "déc": 12,
}


def _date_candidates(raw: str, years: list[int]) -> tuple[set[date], bool]:
    text = _fold(raw).replace(".", "")
    candidates: set[date] = set()
    possibilities: list[tuple[int, int, int]] = []
    missing_year = False
    iso = re.fullmatch(r"(\d{4})[-/](\d{2})[-/](\d{2})", text)
    numeric = re.fullmatch(r"(\d{1,2})[-/](\d{1,2})(?:[-/](\d{4}))?", text)
    named = re.fullmatch(r"(\d{1,2})\s+([^\d\s]+)(?:\s+(\d{4}))?", text)
    month_first = re.fullmatch(r"([^\d\s]+)\s+(\d{1,2})(?:,?\s+(\d{4}))?", text)
    if iso:
        year_text, month_text, day_text = iso.groups()
        possibilities.append((int(year_text), int(month_text), int(day_text)))
    elif numeric:
        first, second, year_text = numeric.groups()
        missing_year = year_text is None
        selected_years = years if missing_year else [int(year_text)]
        for year in selected_years:
            possibilities.extend([(year, int(first), int(second)),
                                  (year, int(second), int(first))])
    elif named or month_first:
        match = named or month_first
        assert match is not None
        first, second, year_text = match.groups()
        month_name, day_text = (second, first) if named else (first, second)
        if month_name not in _MONTHS:
            return set(), year_text is None
        missing_year = year_text is None
        for year in years if missing_year else [int(year_text)]:
            possibilities.append((year, _MONTHS[month_name], int(day_text)))
    for year, month, day in possibilities:
        try:
            candidates.add(date(year, month, day))
        except ValueError:
            continue
    return candidates, missing_year


def _date(field: FieldValue, period: tuple[date, date] | None = None,
          period_fields: tuple[FieldValue, FieldValue] | None = None) -> FieldValue:
    if blocked := _blocked(field):
        return blocked
    assert field.raw is not None
    if len(field.raw) > 128:
        return _result(field, status="unsupported", reason="date_lexeme_limit")
    years = list(range(period[0].year, period[1].year + 1)) if period else []
    candidates, missing_year = _date_candidates(field.raw, years)
    if missing_year and period is None:
        return _result(field, status="ambiguous", reason="year_requires_statement_period")
    if missing_year and period:
        candidates = {candidate for candidate in candidates if period[0] <= candidate <= period[1]}
    if len(candidates) != 1:
        return _result(field, status="ambiguous", reason="ambiguous_or_invalid_date")
    candidate = next(iter(candidates))
    if period and not period[0] <= candidate <= period[1]:
        return _result(field, status="ambiguous", reason="date_outside_statement_period")
    evidence = _refs(field, *period_fields) if missing_year and period_fields else field.evidence
    return _result(field, value=candidate.isoformat(), evidence=evidence,
                   reason="unique_date_in_statement_period" if missing_year else "printed_full_date")


def _currency(field: FieldValue, snapshot: _Snapshot,
              span: tuple[date, date] | None,
              context: FieldValue | None = None) -> FieldValue:
    if field.raw is None and field.status in ("ambiguous", "unreadable", "unsupported"):
        return _result(field, status=field.status, reason=field.reason)
    if field.raw is None or not field.raw.strip():
        if context and context.status == "resolved" and context.value:
            return _result(field, value=context.value, evidence=_refs(field, context),
                           reason="account_currency_context")
        return _result(field, status="absent", reason="not_printed")
    if blocked := _blocked(field):
        return blocked
    text = field.raw.strip()
    aliases = {"CA$": "CAD", "C$": "CAD", "CAD$": "CAD", "$CA": "CAD", "$CAD": "CAD",
               "US$": "USD", "USD$": "USD", "$US": "USD", "$USD": "USD", "€": "EUR"}
    code = aliases.get(text, text)
    if code == "$":
        if context and context.status == "resolved" and context.value in ("CAD", "USD"):
            return _result(field, value=context.value, evidence=_refs(field, context),
                           reason="dollar_symbol_with_account_currency")
        return _result(field, status="ambiguous", reason="dollar_currency_unknown")
    entries = [entry for entry in snapshot.currencies if entry.code == code]
    if not entries:
        return _result(field, status="unsupported", reason="currency_outside_snapshot")
    matches = [entry for entry in entries
               if (entry.valid_from is None and entry.valid_to is None)
               or (span is not None
                   and (entry.valid_from is None or date.fromisoformat(entry.valid_from) <= span[0])
                   and (entry.valid_to is None or span[1] <= date.fromisoformat(entry.valid_to)))]
    if len(matches) != 1:
        return _result(field, status="ambiguous", reason="currency_effective_date_unresolved")
    return _result(field, value=code, reason="explicit_currency_in_snapshot")


@dataclass(frozen=True)
class _Money:
    field: FieldValue
    explicit_sign: bool = False
    direction: str | None = None


def _money(field: FieldValue) -> _Money:
    if blocked := _blocked(field):
        return _Money(blocked)
    assert field.raw is not None
    text = field.raw.strip().replace("\u2212", "-")
    if len(text) > 256:
        return _Money(_result(field, status="unsupported", reason="money_lexeme_limit"))
    direction = None
    suffix = re.search(r"\s*(CR|DR|DB|DT)\.?$", text, flags=re.IGNORECASE)
    if suffix:
        direction = "credit" if suffix.group(1).upper() == "CR" else "debit"
        text = text[:suffix.start()].strip()
    # Tokens can be outside or inside parentheses/a leading sign. Each token
    # remains in raw; only this temporary parsing copy is stripped.
    currency_token = r"(?:CAD\$|USD\$|[A-Z]{3}|CA\$|US\$|C\$|\$CAD|\$USD|\$CA|\$US|[$€])(?![A-Z])"
    text = re.sub(r"^" + currency_token + r"\s*", "", text)
    text = re.sub(r"\s*(?<![A-Z])" + currency_token + r"$", "", text)
    negative = text.startswith("(") and text.endswith(")")
    if negative:
        text = text[1:-1].strip()
    explicit_sign = negative or text.startswith(("-", "+"))
    if text.startswith(("-", "+")):
        if negative:
            return _Money(_result(field, status="ambiguous", reason="conflicting_sign_markers"))
        negative = text[0] == "-"
        text = text[1:].strip()
    if direction and explicit_sign:
        return _Money(_result(field, status="ambiguous", reason="conflicting_sign_markers"))
    text = re.sub(r"^" + currency_token + r"\s*", "", text)
    text = re.sub(r"\s*(?<![A-Z])" + currency_token + r"$", "", text)
    # Ordinary and French no-break grouping spaces are equivalent for parsing.
    text = text.replace("\u00a0", " ").replace("\u202f", " ")
    if not re.fullmatch(r"[0-9][0-9., ]*", text):
        return _Money(_result(field, status="ambiguous", reason="unsupported_money_syntax"))
    decimal_mark: str | None = None
    grouping_mark: str | None = None
    if "." in text and "," in text:
        decimal_mark = "." if text.rfind(".") > text.rfind(",") else ","
        grouping_mark = "," if decimal_mark == "." else "."
    elif "." in text or "," in text:
        mark = "." if "." in text else ","
        pieces = text.split(mark)
        if len(pieces) > 2:
            grouping_mark = mark
        elif len(pieces[-1]) == 3 and " " not in text:
            return _Money(_result(field, status="ambiguous", reason="ambiguous_three_digit_separator"))
        else:
            decimal_mark = mark
    if decimal_mark:
        if text.count(decimal_mark) != 1:
            return _Money(_result(field, status="ambiguous", reason="invalid_decimal_separator"))
        integer, fraction = text.split(decimal_mark)
        if not fraction.isascii() or not fraction.isdigit():
            return _Money(_result(field, status="ambiguous", reason="invalid_fraction"))
    else:
        integer, fraction = text, None
    if " " in integer:
        if grouping_mark:
            return _Money(_result(field, status="ambiguous", reason="mixed_grouping_marks"))
        grouping_mark = " "
    if grouping_mark:
        groups = integer.split(grouping_mark)
        if (not 1 <= len(groups[0]) <= 3 or not all(part.isdigit() for part in groups)
                or any(len(part) != 3 for part in groups[1:])):
            return _Money(_result(field, status="ambiguous", reason="invalid_digit_grouping"))
        integer = "".join(groups)
    if not integer.isascii() or not integer.isdigit():
        return _Money(_result(field, status="ambiguous", reason="invalid_integer"))
    lexeme = ("-" if negative else "") + integer + ("." + fraction if fraction is not None else "")
    try:
        with localcontext() as context:
            context.prec = 256
            value = format(Decimal(lexeme), "f")
    except InvalidOperation:
        return _Money(_result(field, status="ambiguous", reason="invalid_decimal"))
    reason = ("printed_signed_amount" if field.reason == "printed_signed_amount"
              else "printed_decimal_precision_preserved")
    return _Money(_result(field, value=value, reason=reason),
                  explicit_sign=explicit_sign, direction=direction)


def _printed_currency(amount: FieldValue) -> FieldValue:
    if amount.raw:
        matches = re.findall(r"(?<![A-Z])(?:CAD\$|USD\$|[A-Z]{3}|CA\$|US\$|C\$|\$CAD|\$USD|\$CA|\$US|[$€])(?![A-Z])",
                             amount.raw)
        if len(set(matches)) > 1:
            return FieldValue(raw="\n".join(matches), status="ambiguous", evidence=amount.evidence,
                              rule_version=RULESET_VERSION, reason="conflicting_visible_values")
        if matches:
            return FieldValue(raw=matches[0], status="resolved", evidence=amount.evidence,
                              rule_version=RULESET_VERSION, reason="currency_token_in_amount")
    return FieldValue()


def _signed(row: Transaction, account: AccountRecord,
            parsed: dict[str, _Money], posted: FieldValue) -> tuple[FieldValue, str | None]:
    convention = {"deposit": "deposit_balance_change-v1",
                  "credit_card": "card_liability_change-v1"}.get(account.product)
    sources = _refs(account.account_label, posted, parsed["debit"].field,
                    parsed["credit"].field, parsed["amount"].field)
    derived = FieldValue(raw=None, evidence=sources)
    if not convention:
        return _result(derived, status="unsupported", reason="unknown_product_sign_semantics"), None
    if not account.account_label.evidence or not all(ref.token_ids for ref in account.account_label.evidence):
        return _result(derived, status="ambiguous", reason="product_context_evidence_missing"), convention
    if posted.status != "resolved" or not posted.value:
        return _result(derived, status="ambiguous", reason="posted_currency_unresolved"), convention
    populated = [name for name in ("debit", "credit", "amount")
                 if parsed[name].field.status != "absent"]
    if len(populated) > 1:
        return _result(derived, status="ambiguous", reason="multiple_posted_amount_cells"), convention
    if not populated:
        return _result(derived, status="absent", reason="posted_amount_not_printed"), convention
    selected = parsed[populated[0]]
    if selected.field.status != "resolved" or selected.field.value is None:
        return _result(derived, status="ambiguous", reason="posted_amount_unresolved"), convention
    with localcontext() as context:
        context.prec = 256
        number = Decimal(selected.field.value)
        if populated[0] in ("debit", "credit"):
            direction = populated[0]
            if number < 0 or (selected.direction and selected.direction != direction):
                return _result(derived, status="ambiguous", reason="column_sign_conflict"), convention
            factor = -1 if direction == "debit" else 1
            if account.product == "credit_card":
                factor = -factor
            number *= Decimal(str(factor))
        elif selected.direction:
            factor = -1 if selected.direction == "debit" else 1
            if account.product == "credit_card":
                factor = -factor
            number *= Decimal(str(factor))
        elif (not selected.explicit_sign and row.sign_convention != "printed_signed_amount"
              and selected.field.reason != "printed_signed_amount"):
            return _result(derived, status="ambiguous", reason="unsigned_amount_direction_unknown"), convention
        return _result(derived, value=format(number, "f"), reason=convention), convention


def _row(row: Transaction, account: AccountRecord, snapshot: _Snapshot,
         period: tuple[date, date] | None,
         period_fields: tuple[FieldValue, FieldValue]) -> Transaction:
    updates: dict[str, Any] = {}
    for name in ("exchange_rate", "fee"):
        field = getattr(row, name)
        updates[name] = (_blocked(field) or _result(field, status="unsupported",
                          reason="printed_extra_field_semantics_unsupported"))
    for name in ("transaction_date", "posting_date", "value_date"):
        updates[name] = _date(getattr(row, name), period, period_fields)
    span = period
    transaction_date = updates["transaction_date"]
    if transaction_date.status == "resolved" and transaction_date.value:
        day = date.fromisoformat(transaction_date.value)
        span = day, day
    posted_raw = row.posted_currency
    if posted_raw.raw is None:
        currencies = [_printed_currency(getattr(row, name)) for name in ("amount", "debit", "credit")]
        printed = [field for field in currencies if field.raw is not None]
        if len({field.raw for field in printed}) > 1:
            posted_raw = FieldValue(raw=" ".join(field.raw or "" for field in printed),
                                    status="ambiguous", evidence=_refs(*printed),
                                    reason="conflicting_visible_values")
        elif printed:
            posted_raw = printed[0]
    updates["posted_currency"] = _currency(posted_raw, snapshot, span, account.currency)
    amount_currencies = [_printed_currency(getattr(row, name)) for name in ("amount", "debit", "credit")]
    explicit_currencies = [_currency(field, snapshot, span, account.currency)
                           for field in amount_currencies if field.raw is not None]
    resolved_codes = {field.value for field in [updates["posted_currency"], *explicit_currencies]
                      if field.status == "resolved"}
    if len(resolved_codes) > 1 or any(field.status in ("ambiguous", "unsupported", "unreadable")
                                     for field in explicit_currencies):
        updates["posted_currency"] = _result(updates["posted_currency"], status="ambiguous",
            reason="conflicting_or_unresolved_amount_currency",
            evidence=_refs(updates["posted_currency"], *explicit_currencies))
    original_raw = row.original_currency
    if original_raw.raw is None:
        original_raw = _printed_currency(row.original_amount)
    updates["original_currency"] = _currency(original_raw, snapshot, span)
    printed_original = _printed_currency(row.original_amount)
    if printed_original.raw is not None:
        printed_code = _currency(printed_original, snapshot, span)
        if (printed_code.status != "resolved" or updates["original_currency"].status != "resolved"
                or printed_code.value != updates["original_currency"].value):
            updates["original_currency"] = _result(updates["original_currency"], status="ambiguous",
                reason="original_fx_currency_conflict",
                evidence=_refs(updates["original_currency"], printed_code))
    parsed = {name: _money(getattr(row, name)) for name in
              ("debit", "credit", "amount", "original_amount", "running_balance")}
    for name in ("original_amount", "running_balance"):
        money = parsed[name]
        if money.direction and money.field.status == "resolved":
            parsed[name] = _Money(_result(money.field, status="ambiguous",
                                         reason="balance_or_fx_suffix_semantics_unknown"),
                                  money.explicit_sign, money.direction)
    if row.sign_convention == "printed_signed_amount" and parsed["amount"].field.status == "resolved":
        amount = parsed["amount"]
        parsed["amount"] = _Money(amount.field.model_copy(update={"reason": "printed_signed_amount"}),
                                   amount.explicit_sign, amount.direction)
    updates.update({name: result.field for name, result in parsed.items()})
    signed, convention = _signed(row, account, parsed, updates["posted_currency"])
    updates["signed_amount"], updates["sign_convention"] = signed, convention
    description = row.description
    if blocked := _blocked(description):
        updates["description"] = blocked
    else:
        updates["description"] = _result(description, value=description.raw, reason="verbatim_description")
    issues = list(row.issues)
    if updates["original_amount"].status != "absent" and updates["original_currency"].status != "resolved":
        issues.append("original_fx_currency_unresolved")
    if updates["original_currency"].status != "absent" and updates["original_amount"].status == "absent":
        issues.append("original_fx_amount_absent")
    required = [updates[name] for name in
                ("transaction_date", "description", "signed_amount", "posted_currency")]
    unresolved = [field for field in updates.values()
                  if isinstance(field, FieldValue) and field.status in ("ambiguous", "unreadable", "unsupported")]
    unresolved.extend(field for field in row.extensions.values()
                      if field.status not in ("resolved", "absent"))
    updates["row_status"] = ("resolved" if all(field.status == "resolved" for field in required)
                             and not unresolved and not issues else "partial")
    updates["issues"] = list(dict.fromkeys(issues))
    return row.model_copy(update=updates)


def _reconcile(account: AccountRecord) -> AccountRecord:
    if account.product == "unknown":
        return account.model_copy(update={"reconciliation": "not_applicable"})
    required = [account.currency, account.opening_balance, account.closing_balance]
    if (not account.rows or any(field.status != "resolved" or field.value is None for field in required)
            or any(row.signed_amount.status != "resolved" or row.signed_amount.value is None
                   or row.posted_currency.value != account.currency.value for row in account.rows)):
        return account.model_copy(update={"reconciliation": "insufficient_evidence"})
    with localcontext() as context:
        # Precision must cover the widest integer AND fractional scales across
        # operands. A fixed context can round even individually bounded values.
        values = [account.opening_balance.value, account.closing_balance.value,
                  *(row.signed_amount.value for row in account.rows),
                  *(row.running_balance.value for row in account.rows
                    if row.running_balance.status == "resolved")]
        operands = [Decimal(value) for value in values if value is not None]
        integer_digits = max(max(1, len(value.as_tuple().digits) + int(value.as_tuple().exponent))
                             for value in operands)
        fractional_digits = max(max(0, -int(value.as_tuple().exponent)) for value in operands)
        context.prec = integer_digits + fractional_digits + len(str(len(account.rows))) + 2
        assert account.opening_balance.value is not None and account.closing_balance.value is not None
        running = Decimal(account.opening_balance.value)
        mismatch = False
        rows: list[Transaction] = []
        for row in account.rows:
            assert row.signed_amount.value is not None
            running += Decimal(row.signed_amount.value)
            if row.running_balance.status == "resolved" and row.running_balance.value is not None:
                if running != Decimal(row.running_balance.value):
                    mismatch = True
                    row = row.model_copy(update={"issues": list(dict.fromkeys(
                        [*row.issues, "running_balance_mismatch"])), "row_status": "partial"})
            rows.append(row)
        passed = running == Decimal(account.closing_balance.value) and not mismatch
    return account.model_copy(update={"rows": rows, "reconciliation": "pass" if passed else "fail"})


def _check_record_links(record: StatementRecord) -> None:
    """Structural provenance/relationship guards; caller resolves token contents."""
    fields = [record.institution, record.period_start, record.period_end,
              *record.extensions.values()]
    sections: set[tuple[str, str]] = set()
    for account in record.accounts:
        key = account.account_id, account.section_id
        if key in sections:
            raise FinlabError("invalid_account_relationship", "Account/section pairs must be unique.")
        sections.add(key)
        fields.extend([account.account_label, account.currency, account.opening_balance,
                       account.closing_balance, *account.extensions.values()])
        row_ids: set[str] = set()
        for row in account.rows:
            if (row.account_id, row.section_id) != key or row.row_id in row_ids:
                raise FinlabError("invalid_account_relationship", "Row account/section relationship is invalid.")
            row_ids.add(row.row_id)
            fields.extend([getattr(row, name) for name in (
                "transaction_date", "posting_date", "value_date", "description", "debit", "credit",
                "amount", "signed_amount", "posted_currency", "original_amount", "original_currency",
                "running_balance", "exchange_rate", "fee",
            )])
            fields.extend(row.extensions.values())
    if any(ref.artifact_id != record.evidence_artifact_id for field in fields for ref in field.evidence):
        raise FinlabError("invalid_evidence_reference", "Statement references another evidence artifact.")


def normalize_record(record: StatementRecord, *, currency_snapshot: dict) -> StatementRecord:
    """Return a separate deterministic record; retain raw Unicode and input state.

    Numeric date order is never guessed from language. Missing years resolve only
    to exactly one valid date inside a printed <=370-day period. A matching balance
    is a diagnostic equation, never evidence of completeness or reviewed gold.
    """
    snapshot = _snapshot(currency_snapshot)
    if len(record.accounts) > MAX_ACCOUNTS or sum(len(account.rows) for account in record.accounts) > MAX_ROWS:
        raise FinlabError("record_limit", "Statement exceeds normalization record limits.")
    if len(canonical_json(record)) > MAX_RECORD_BYTES:
        raise FinlabError("output_limit", "Statement exceeds normalization byte limit.")
    _check_record_links(record)
    start, end = _date(record.period_start), _date(record.period_end)
    period = None
    issues = list(record.issues)
    if start.status == end.status == "resolved" and start.value and end.value:
        start_day, end_day = date.fromisoformat(start.value), date.fromisoformat(end.value)
        if 0 <= (end_day - start_day).days <= 370:
            period = start_day, end_day
        else:
            start = _result(start, status="ambiguous", reason="unsupported_statement_period")
            end = _result(end, status="ambiguous", reason="unsupported_statement_period")
            issues.append("unsupported_statement_period")
    accounts: list[AccountRecord] = []
    for account in record.accounts:
        currency_raw = account.currency
        if currency_raw.raw is None and currency_raw.status == "absent":
            balance_currencies = [_printed_currency(getattr(account, name))
                                  for name in ("opening_balance", "closing_balance")]
            printed = [field for field in balance_currencies if field.raw is not None]
            if len({field.raw for field in printed}) == 1:
                currency_raw = printed[0]
            elif printed:
                currency_raw = FieldValue(raw="\n".join(field.raw or "" for field in printed),
                                          status="ambiguous", evidence=_refs(*printed),
                                          reason="conflicting_visible_values")
        currency = _currency(currency_raw, snapshot, period)
        account_updates: dict[str, Any] = {"currency": currency}
        for name in ("opening_balance", "closing_balance"):
            money = _money(getattr(account, name))
            field = money.field
            if money.direction and field.status == "resolved":
                # Balance DR/CR meanings vary between products/presentations.
                field = _result(field, status="ambiguous", reason="balance_suffix_semantics_unknown")
            printed_currency = _printed_currency(getattr(account, name))
            if printed_currency.raw is not None:
                printed_code = _currency(printed_currency, snapshot, period, currency)
                if (printed_code.status != "resolved" or currency.status != "resolved"
                        or printed_code.value != currency.value):
                    field = _result(field, status="ambiguous", reason="balance_currency_unresolved",
                                    evidence=_refs(field, printed_code, currency))
            account_updates[name] = field
        current = account.model_copy(update=account_updates)
        rows = [_row(row, current, snapshot, period, (start, end)) for row in current.rows]
        accounts.append(_reconcile(current.model_copy(update={"rows": rows})))
    status = record.status
    if status not in ("needs_ocr", "failed"):
        required_resolved = (start.status == end.status == "resolved" and bool(accounts)
            and all(account.product != "unknown" and account.account_label.status == "resolved"
                    and account.currency.status == "resolved" and bool(account.rows)
                    and not account.issues and account.reconciliation != "fail"
                    and all(field.status in ("resolved", "absent") for field in account.extensions.values())
                    and all(field.status in ("resolved", "absent") for field in
                            (account.opening_balance, account.closing_balance))
                    and all(row.row_status == "resolved" for row in account.rows)
                    for account in accounts))
        extensions_resolved = all(field.status in ("resolved", "absent") for field in record.extensions.values())
        status = ("complete" if record.status == "complete" and required_resolved
                  and extensions_resolved and not issues else "partial")
    result = record.model_copy(update={"period_start": start, "period_end": end,
                                      "accounts": accounts, "ruleset_version": RULESET_VERSION,
                                      "status": status,
                                      "issues": list(dict.fromkeys(issues))})
    if len(canonical_json(result)) > MAX_RECORD_BYTES:
        raise FinlabError("output_limit", "Normalized statement exceeds byte limit.")
    return result
