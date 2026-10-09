"""Explicit-selection scoring with bounded, one-to-one, order-preserving rows.

No predictions are generated. Counts retain missed/spurious/repeated rows and
unresolved gold. Financial values are parsed directly from strings as Decimal.
The plan's critical-value alignment cost has a documented alignment tradeoff.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from pydantic import Field

from finlab.contracts import (
    ArtifactRef, ContractModel, EvidenceDocument, EvidenceWord, FieldValue, StatementRecord, Transaction,
)
from finlab.errors import FinlabError
from finlab.release import (
    MAX_SELECTION_BYTES, MAX_SELECTIONS, SHA, ReleaseSelection, ReleaseTask,
    _evidence_structure, _frozen, _identifier, _load_model, _record_fields, _validate,
    box_iou, evidence_components, field_supported, normalized_field_supported, selected_gold,
    visible_field_is_printed, visible_field_supported, whitespace,
)
from finlab.util import canonical_json, identity, load_json, source_fingerprint, utc_now

if TYPE_CHECKING:
    from finlab.store import StoreSession

GAP_COST = 300
CRITICAL_COST = 200
MAX_ACCOUNTS = 256
_NUMERIC = {"debit", "credit", "amount", "signed_amount", "original_amount",
            "running_balance", "exchange_rate", "fee", "opening_balance", "closing_balance"}
_ROW_FIELDS = ("transaction_date", "posting_date", "value_date", "description", "debit", "credit",
               "amount", "signed_amount", "posted_currency", "original_amount", "original_currency",
               "running_balance", "exchange_rate", "fee")
_ACCOUNT_FIELDS = ("account_label", "currency", "opening_balance", "closing_balance")
_STATUS = ("resolved", "absent", "ambiguous", "unreadable", "unsupported")
_MONEY = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$")


class EvaluationPair(ContractModel):
    gold: ReleaseSelection
    prediction_record_artifact_id: str = Field(pattern=SHA)
    prediction_evidence_artifact_id: str = Field(pattern=SHA)


class EvaluationSelectionFile(ContractModel):
    selection_version: Literal["evaluation-selection-v1"] = "evaluation-selection-v1"
    pairs: list[EvaluationPair] = Field(min_length=1, max_length=MAX_SELECTIONS)


def load_evaluation_pairs(path: Path) -> list[EvaluationPair]:
    return _validate(EvaluationSelectionFile, load_json(path, max_bytes=MAX_SELECTION_BYTES)).pairs


def _fail(code: str, message: str) -> None:
    raise FinlabError(code, message, exit_code=6)


def _number(value: str | None) -> Decimal | None:
    if value is None or len(value) > 80 or not _MONEY.fullmatch(value):
        return None
    try:
        number = Decimal(value)
        return number if number.is_finite() else None
    except InvalidOperation:
        return None


def _value_valid(name: str, field: FieldValue, task: ReleaseTask) -> bool:
    value = field.raw if task == "visible_extraction" else field.value
    if value is None:
        return False
    if task == "normalization" and name in _NUMERIC:
        return _number(value) is not None
    if task == "normalization" and name in ("transaction_date", "posting_date", "value_date", "period_start", "period_end"):
        try:
            return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)) and date.fromisoformat(value).isoformat() == value
        except ValueError:
            return False
    if task == "normalization" and name in ("currency", "posted_currency", "original_currency"):
        return re.fullmatch(r"[A-Z]{3}", value) is not None
    return True


def _equal(name: str, gold: FieldValue, prediction: FieldValue, task: ReleaseTask) -> bool:
    if task == "visible_extraction":
        if not visible_field_is_printed(gold) or not visible_field_is_printed(prediction):
            return False
    elif gold.status != "resolved" or prediction.status != "resolved":
        return False
    left = gold.raw if task == "visible_extraction" else gold.value
    right = prediction.raw if task == "visible_extraction" else prediction.value
    if left is None or right is None:
        return False
    if task == "normalization" and name in _NUMERIC:
        a, b = _number(left), _number(right)
        return a is not None and b is not None and a == b
    # Dates, ISO currencies, descriptions, and visible lexemes are exact strings.
    return left == right


def _fold(text: str | None) -> set[str]:
    return set(" ".join(unicodedata.normalize("NFC", text or "").casefold().split()).split())


def _similarity(left: str | None, right: str | None) -> int:
    a, b = _fold(left), _fold(right)
    if not a and not b:
        return 100
    return 100 * len(a & b) // len(a | b)


def _components_match(
    left: list[tuple[int, str, tuple[float, float, float, float]]] | None,
    right: list[tuple[int, str, tuple[float, float, float, float]]] | None,
) -> tuple[bool, bool]:
    if left is None or right is None or len(left) != len(right):
        return False, False
    text = all(a[0] == b[0] and whitespace(a[1]) == whitespace(b[1]) for a, b in zip(left, right))
    geometry = all(a[0] == b[0] and box_iou(a[2], b[2]) >= 0.80 for a, b in zip(left, right))
    return text, geometry


def _claim_supported(field: FieldValue, evidence: EvidenceDocument, sha: str,
                     task: ReleaseTask = "normalization") -> bool:
    if task == "visible_extraction":
        return visible_field_supported(field, evidence, sha)
    if field.status != "resolved":
        return False
    if field.raw is not None:
        return field_supported(field, evidence, sha)
    # Derived normalization claims require actual dependency tokens and a rule.
    # Value semantics are scored separately; a plausible numeric value is not evidence.
    return normalized_field_supported(field, evidence, sha)


def _contained_account_words(
    left: FieldValue, right: FieldValue, left_evidence: EvidenceDocument,
    right_evidence: EvidenceDocument,
    left_words: dict[tuple[int, str], EvidenceWord],
    right_words: dict[tuple[int, str], EvidenceWord],
) -> bool:
    """Containment uses actual words on the same original/page, never opaque IDs."""
    if left_evidence.original_sha256 != right_evidence.original_sha256:
        return False
    left_ids = {(r.page_index, token) for r in left.evidence for token in r.token_ids}
    right_ids = {(r.page_index, token) for r in right.evidence for token in r.token_ids}
    if not left_ids or not right_ids or not left_ids.issubset(left_words) or not right_ids.issubset(right_words):
        return False
    if left_ids <= right_ids:
        common = left_ids
    elif right_ids <= left_ids:
        common = right_ids
    else:
        return False
    # Across backend artifacts equal IDs alone cannot establish word identity.
    return all(left_words[key].text == right_words[key].text
               and box_iou(left_words[key].bbox, right_words[key].bbox) >= 0.80 for key in common)


def _account_mapping(
    gold: StatementRecord, prediction: StatementRecord, gold_evidence: EvidenceDocument,
    prediction_evidence: EvidenceDocument,
) -> tuple[dict[int, int], int]:
    """Mutually unique strict anchors or supported equal labels with word containment."""
    candidates: dict[int, list[int]] = {}
    # Build each word index once, rather than rebuilding the entire document
    # for every candidate account pair in the nested matching loop.
    gold_words = {(p.page_index, w.word_id): w for p in gold_evidence.pages for w in p.words}
    prediction_words = {(p.page_index, w.word_id): w for p in prediction_evidence.pages for w in p.words}
    gold_anchors = [evidence_components(gold_evidence, gold.evidence_artifact_id, a.account_label.evidence)
                    for a in gold.accounts]
    prediction_anchors = [evidence_components(prediction_evidence, prediction.evidence_artifact_id,
                                              a.account_label.evidence) for a in prediction.accounts]
    for i, account in enumerate(gold.accounts):
        possible = []
        for j, other in enumerate(prediction.accounts):
            strict_anchor = False
            if gold_anchors[i] is not None and prediction_anchors[j] is not None:
                text, geometry = _components_match(gold_anchors[i], prediction_anchors[j])
                strict_anchor = text and geometry
            contained_label = (
                account.account_label.raw is not None and other.account_label.raw is not None
                and account.product != "unknown" and account.product == other.product
                and whitespace(account.account_label.raw) == whitespace(other.account_label.raw)
                and visible_field_supported(account.account_label, gold_evidence, gold.evidence_artifact_id)
                and visible_field_supported(other.account_label, prediction_evidence, prediction.evidence_artifact_id)
                and _contained_account_words(account.account_label, other.account_label,
                                             gold_evidence, prediction_evidence,
                                             gold_words, prediction_words)
            )
            if strict_anchor or contained_label:
                possible.append(j)
        candidates[i] = possible
    frequencies = Counter(j for values in candidates.values() for j in values)
    mapping = {i: values[0] for i, values in candidates.items()
               if len(values) == 1 and frequencies[values[0]] == 1}
    ambiguous = sum(bool(values) and i not in mapping for i, values in candidates.items())
    return mapping, ambiguous


def _row_cost(gold: Transaction, prediction: Transaction, i: int, j: int,
              n: int, m: int, task: ReleaseTask) -> tuple[int, int, int, int]:
    critical = ("transaction_date", "signed_amount", "posted_currency") if task == "normalization" else (
        "transaction_date", "amount", "debit", "credit")
    disagreements = 0
    exact = 0
    for name in critical:
        field = getattr(gold, name)
        if (not visible_field_is_printed(field) if task == "visible_extraction" else field.status != "resolved"):
            continue
        if _equal(name, field, getattr(prediction, name), task):
            exact += 1
        else:
            disagreements += 1
    similarity = _similarity(gold.description.raw, prediction.description.raw)
    position = abs(25 * i // max(1, n - 1) - 25 * j // max(1, m - 1))
    return (CRITICAL_COST * disagreements + 100 - similarity + position, -exact, -similarity, position)


def _add(left: tuple[int, int, int, int], right: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    return (left[0] + right[0], left[1] + right[1], left[2] + right[2], left[3] + right[3])


def _align(
    gold: list[Transaction], prediction: list[Transaction], task: ReleaseTask, bound: int,
) -> tuple[list[tuple[int, int]], list[int], list[int]]:
    """Suffix DP: O(n*m) time, O(m) metric storage plus bounded byte trace.

    Compare cost, most exact critical matches, greatest description similarity,
    least displacement. Equal metrics choose the earliest available indices and
    match/delete/insert priority. Duplicate rows remain separate occurrences.
    """
    n, m = len(gold), len(prediction)
    if n > bound or m > bound:
        _fail("scoring_size_limit", "An account exceeds the scoring row bound; no truncation occurred.")
    trace = [bytearray(m + 1) for _ in range(n + 1)]
    following = [(GAP_COST * (m - j), 0, 0, 0) for j in range(m + 1)]
    trace[n][:m] = bytes([2]) * m
    for i in range(n - 1, -1, -1):
        current = [(0, 0, 0, 0)] * (m + 1)
        current[m] = (GAP_COST * (n - i), 0, 0, 0)
        trace[i][m] = 1
        for j in range(m - 1, -1, -1):
            choices = [(_add(_row_cost(gold[i], prediction[j], i, j, n, m, task), following[j + 1]), 0),
                       (_add((GAP_COST, 0, 0, 0), following[j]), 1),
                       (_add((GAP_COST, 0, 0, 0), current[j + 1]), 2)]
            metric, operation = min(choices, key=lambda item: (*item[0], item[1]))
            current[j] = metric
            trace[i][j] = operation
        following = current
    matches, missed, spurious = [], [], []
    i = j = 0
    while i < n or j < m:
        operation = trace[i][j]
        if operation == 0:
            matches.append((i, j))
            i += 1
            j += 1
        elif operation == 1:
            missed.append(i)
            i += 1
        else:
            spurious.append(j)
            j += 1
    return matches, missed, spurious


def _field_metric() -> dict[str, Any]:
    return {"gold_total": 0, "gold_resolved": 0, "gold_unresolved": 0,
            "prediction_resolved": 0, "exact": 0, "abstained_or_missed": 0,
            "unsupported_predictions": 0, "evidence_correct": 0,
            "evidence_text_disagreement": 0, "evidence_geometry_disagreement": 0,
            "invalid_or_missing_prediction_evidence": 0,
            "coarse_inline_prediction_spans": 0,
            "gold_status": {status: 0 for status in _STATUS},
            "prediction_status": {status: 0 for status in (*_STATUS, "missing")},
            "status_correct": 0, "sign_correct": 0, "sign_eligible": 0}


def _score_field(
    metrics: dict[str, Any], name: str, gold: FieldValue | None, prediction: FieldValue | None,
    gold_evidence: EvidenceDocument, prediction_evidence: EvidenceDocument, task: ReleaseTask,
    gold_sha: str, prediction_sha: str,
) -> None:
    metric = metrics.setdefault(name, _field_metric())
    if gold is not None:
        metric["gold_total"] += 1
        metric["gold_status"][gold.status] += 1
        resolved = (visible_field_supported(gold, gold_evidence, gold_sha) if task == "visible_extraction"
                    else gold.status == "resolved" and _value_valid(name, gold, task))
        metric["gold_resolved" if resolved else "gold_unresolved"] += 1
        if prediction is not None and prediction.status == gold.status:
            metric["status_correct"] += 1
        if resolved:
            prediction_available = (prediction is not None and (
                visible_field_supported(prediction, prediction_evidence, prediction_sha) if task == "visible_extraction"
                else prediction.status == "resolved"
            ))
            if not prediction_available:
                metric["abstained_or_missed"] += 1
            elif prediction is not None and _equal(name, gold, prediction, task):
                metric["exact"] += 1
            if task == "normalization" and name in _NUMERIC:
                left = _number(gold.value)
                right = _number(prediction.value) if prediction is not None and prediction.status == "resolved" else None
                if left is not None:
                    metric["sign_eligible"] += 1
                    if right is not None and (left > 0) - (left < 0) == (right > 0) - (right < 0):
                        metric["sign_correct"] += 1
    metric["prediction_status"][prediction.status if prediction else "missing"] += 1
    if prediction is None or (
        not visible_field_is_printed(prediction) if task == "visible_extraction" else prediction.status != "resolved"
    ):
        return
    metric["prediction_resolved"] += 1
    supported = _claim_supported(prediction, prediction_evidence, prediction_sha, task)
    prediction_parts = evidence_components(prediction_evidence, prediction_sha, prediction.evidence)
    if supported and prediction.raw is not None and prediction_parts:
        raw = whitespace(prediction.raw)
        texts = [whitespace(part[1]) for part in prediction_parts]
        if raw not in texts and whitespace(" ".join(texts)) != raw:
            from finlab.util import inline_value_spans
            if sum(len(inline_value_spans(text, prediction.raw)) for text in texts) == 1:
                metric["coarse_inline_prediction_spans"] += 1
    if not supported:
        metric["invalid_or_missing_prediction_evidence"] += 1
    gold_available = gold is not None and (
        visible_field_supported(gold, gold_evidence, gold_sha) if task == "visible_extraction" else gold.status == "resolved"
    )
    if not gold_available or not supported:
        metric["unsupported_predictions"] += 1
    if gold_available and gold is not None:
        left = evidence_components(gold_evidence, gold_sha, gold.evidence)
        right = prediction_parts
        text, geometry = _components_match(left, right)
        if not text:
            metric["evidence_text_disagreement"] += 1
        if not geometry:
            metric["evidence_geometry_disagreement"] += 1
        if text and geometry and supported and _claim_supported(gold, gold_evidence, gold_sha, task):
            metric["evidence_correct"] += 1


def _score_fields(
    metrics: dict[str, Any], names: tuple[str, ...], gold: Any, prediction: Any,
    gold_evidence: EvidenceDocument, prediction_evidence: EvidenceDocument, task: ReleaseTask,
    gold_sha: str, prediction_sha: str,
) -> None:
    for name in names:
        if task == "visible_extraction" and name in ("signed_amount", "posted_currency", "original_currency"):
            continue
        _score_field(metrics, name, getattr(gold, name) if gold is not None else None,
                     getattr(prediction, name) if prediction is not None else None,
                     gold_evidence, prediction_evidence, task, gold_sha, prediction_sha)
    # Extensions are scored only as their own names; no merging into core fields.
    gext = gold.extensions if gold is not None else {}
    pext = prediction.extensions if prediction is not None else {}
    for name in sorted(gext.keys() | pext.keys()):
        _score_field(metrics, f"extension:{name}", gext.get(name), pext.get(name),
                     gold_evidence, prediction_evidence, task, gold_sha, prediction_sha)


def _row_key(row: Transaction, task: ReleaseTask) -> tuple[Any, ...]:
    """Diagnostic multiset key; never deduplicates or changes alignment."""
    names = ("transaction_date", "description", "signed_amount", "posted_currency") if task == "normalization" else (
        "transaction_date", "description", "amount", "debit", "credit")
    if task == "visible_extraction":
        return tuple((visible_field_is_printed(getattr(row, name)),
                      getattr(row, name).raw if visible_field_is_printed(getattr(row, name)) else None) for name in names)
    return tuple((getattr(row, name).status, getattr(row, name).value) for name in names)


def _critical_names(row: Transaction, task: ReleaseTask) -> tuple[str, ...]:
    if task == "normalization":
        return ("transaction_date", "signed_amount", "posted_currency")
    amounts = tuple(name for name in ("amount", "debit", "credit") if visible_field_is_printed(getattr(row, name)))
    return ("transaction_date", "description", *amounts)


def _row_supported(row: Transaction, evidence: EvidenceDocument, sha: str, task: ReleaseTask) -> bool:
    names = _critical_names(row, task)
    if task == "visible_extraction" and len(names) == 2:
        return False
    if task == "visible_extraction" and (
        row.row_status in ("ambiguous", "unsupported") or "fixture_visible_field_unresolved" in row.issues
    ):
        return False
    return all(_claim_supported(getattr(row, name), evidence, sha, task) for name in names)


def _record_structure(record: StatementRecord, *, bound: int, gold: bool) -> None:
    if len(record.accounts) > MAX_ACCOUNTS:
        _fail("scoring_size_limit", "Account sections exceed the scoring bound.")
    sections = [(a.account_id, a.section_id) for a in record.accounts]
    if len(set(sections)) != len(sections):
        _fail("invalid_selection", "Account section identifiers are duplicated.")
    if gold:
        ids = [r.row_id for a in record.accounts for r in a.rows]
        if len(set(ids)) != len(ids):
            _fail("gold_ineligible", "Gold row identifiers are duplicated.")
    for account in record.accounts:
        if len(account.rows) > bound:
            _fail("scoring_size_limit", "An account exceeds the scoring row bound; no truncation occurred.")
        if gold and any(r.account_id != account.account_id or r.section_id != account.section_id for r in account.rows):
            _fail("gold_ineligible", "Gold row account relationships are invalid.")


def _ratio(numerator: int, denominator: int) -> str | None:
    if not denominator:
        return None
    with localcontext() as context:
        context.prec = 12
        return str(Decimal(numerator) / Decimal(denominator))


def _score_document(
    gold: StatementRecord, prediction: StatementRecord, gold_evidence: EvidenceDocument,
    prediction_evidence: EvidenceDocument, *, task: ReleaseTask, bound: int,
) -> dict[str, Any]:
    _record_structure(gold, bound=bound, gold=True)
    _record_structure(prediction, bound=bound, gold=False)
    fields: dict[str, Any] = {}
    mapping, ambiguous = _account_mapping(gold, prediction, gold_evidence, prediction_evidence)
    gsha, psha = gold.evidence_artifact_id, prediction.evidence_artifact_id
    counts = {"gold_rows": sum(len(a.rows) for a in gold.accounts),
              "prediction_rows": sum(len(a.rows) for a in prediction.accounts),
              "matched_rows": 0, "missed_rows": 0, "spurious_rows": 0,
              "unsupported_prediction_rows": 0, "wrong_account_rows": 0,
              "exact_critical_rows": 0, "eligible_critical_rows": 0,
              "extra_duplicate_rows": 0, "duplicate_collapse_errors": 0,
              "gold_duplicate_occurrences": 0, "prediction_duplicate_occurrences": 0,
              "duplicate_prediction_identifiers": 0}
    counts["mapped_account_product_correct"] = sum(
        gold.accounts[i].product == prediction.accounts[j].product for i, j in mapping.items()
    )
    pred_ids = [r.row_id for a in prediction.accounts for r in a.rows]
    counts["duplicate_prediction_identifiers"] = len(pred_ids) - len(set(pred_ids))
    account_results = []
    matched_prediction_rows: list[Transaction] = []
    _score_fields(fields, ("institution", "period_start", "period_end"), gold, prediction,
                  gold_evidence, prediction_evidence, task, gsha, psha)
    for i, account in enumerate(gold.accounts):
        other = prediction.accounts[mapping[i]] if i in mapping else None
        _score_fields(fields, _ACCOUNT_FIELDS, account, other, gold_evidence, prediction_evidence, task, gsha, psha)
        valid_prediction = ([r for r in other.rows if r.account_id == other.account_id and r.section_id == other.section_id]
                            if other is not None else [])
        invalid_prediction = ([r for r in other.rows if r.account_id != other.account_id or r.section_id != other.section_id]
                              if other is not None else [])
        matches, missed, spurious = _align(account.rows, valid_prediction, task, bound)
        counts["matched_rows"] += len(matches)
        counts["missed_rows"] += len(missed)
        counts["spurious_rows"] += len(spurious) + len(invalid_prediction)
        counts["wrong_account_rows"] += len(invalid_prediction)
        for row in account.rows:
            critical = _critical_names(row, task)
            required = [getattr(row, name) for name in critical]
            eligible = (_row_supported(row, gold_evidence, gsha, task) if task == "visible_extraction" else
                        all(f.status == "resolved" and f.value is not None for f in required))
            if eligible:
                counts["eligible_critical_rows"] += 1
        for g, p in matches:
            grow, prow = account.rows[g], valid_prediction[p]
            matched_prediction_rows.append(prow)
            critical = _critical_names(grow, task)
            if (task == "normalization" or len(critical) > 2) and all(
                _equal(name, getattr(grow, name), getattr(prow, name), task) for name in critical
            ) and (task == "normalization" or (
                _row_supported(grow, gold_evidence, gsha, task) and _row_supported(prow, prediction_evidence, psha, task)
            )):
                counts["exact_critical_rows"] += 1
            _score_fields(fields, _ROW_FIELDS, grow, prow, gold_evidence, prediction_evidence, task, gsha, psha)
        for g in missed:
            _score_fields(fields, _ROW_FIELDS, account.rows[g], None, gold_evidence, prediction_evidence, task, gsha, psha)
        for row in [valid_prediction[p] for p in spurious] + invalid_prediction:
            _score_fields(fields, _ROW_FIELDS, None, row, gold_evidence, prediction_evidence, task, gsha, psha)
        gkeys = Counter(_row_key(r, task) for r in account.rows)
        pkeys = Counter(_row_key(r, task) for r in valid_prediction)
        counts["gold_duplicate_occurrences"] += sum(max(0, n - 1) for n in gkeys.values())
        counts["prediction_duplicate_occurrences"] += sum(max(0, n - 1) for n in pkeys.values())
        counts["extra_duplicate_rows"] += sum(max(0, n - max(1, gkeys[key])) for key, n in pkeys.items())
        counts["duplicate_collapse_errors"] += sum(max(0, n - pkeys[key]) for key, n in gkeys.items()
                                                   if n > 1 and 0 < pkeys[key] < n)
        account_results.append({"gold_account_index": i, "prediction_account_index": mapping.get(i),
                                "matched": len(matches), "missed": len(missed),
                                "spurious": len(spurious) + len(invalid_prediction),
                                "gold_reconciliation": account.reconciliation,
                                "prediction_reconciliation": other.reconciliation if other else None,
                                "gold_product": account.product,
                                "prediction_product": other.product if other else None})
    used = set(mapping.values())
    for j, account in enumerate(prediction.accounts):
        if j in used:
            continue
        counts["spurious_rows"] += len(account.rows)
        _score_fields(fields, _ACCOUNT_FIELDS, None, account, gold_evidence, prediction_evidence, task, gsha, psha)
        for row in account.rows:
            _score_fields(fields, _ROW_FIELDS, None, row, gold_evidence, prediction_evidence, task, gsha, psha)
    counts["unsupported_prediction_rows"] = counts["spurious_rows"] + sum(
        not _row_supported(row, prediction_evidence, psha, task) for row in matched_prediction_rows
    )
    # All gold rows and all prediction occurrences are accounted for separately.
    assert counts["gold_rows"] == counts["matched_rows"] + counts["missed_rows"]
    assert counts["prediction_rows"] == counts["matched_rows"] + counts["spurious_rows"]
    return {"counts": counts, "fields": fields, "accounts": account_results,
            "gold_row_status": dict(Counter(r.row_status for a in gold.accounts for r in a.rows)),
            "prediction_row_status": dict(Counter(r.row_status for a in prediction.accounts for r in a.rows)),
            "gold_accounts": len(gold.accounts), "prediction_accounts": len(prediction.accounts),
            "mapped_accounts": len(mapping), "ambiguous_account_mappings": ambiguous,
            "unmatched_gold_accounts": len(gold.accounts) - len(mapping),
            "unmatched_prediction_accounts": len(prediction.accounts) - len(mapping),
            "row_recall": _ratio(counts["matched_rows"], counts["gold_rows"]),
            "row_precision": _ratio(counts["matched_rows"], counts["prediction_rows"]),
            "exact_critical_row_recall": _ratio(counts["exact_critical_rows"], counts["eligible_critical_rows"])}


def _merge_fields(total: dict[str, Any], fields: dict[str, Any]) -> None:
    for name, values in fields.items():
        target = total.setdefault(name, _field_metric())
        for key, value in values.items():
            if isinstance(value, dict):
                for status, count in value.items():
                    target[key][status] += count
            else:
                target[key] += value


def evaluate_records(
    session: StoreSession, pairs: list[EvaluationPair], *, manifest_id: str,
    task: ReleaseTask = "normalization",
) -> dict[str, Any]:
    """Score supplied artifacts only. Partial gold retains rows/status coverage.

    Gold provenance and original identity are mandatory. A failed/needs-OCR gold
    document is refused; missing predicted accounts/rows are counted as misses.
    """
    if task not in ("visible_extraction", "normalization"):
        _fail("invalid_selection", "The evaluation task is unsupported.")
    if not pairs or len(pairs) > MAX_SELECTIONS:
        _fail("prediction_selection_required", "Explicit bounded gold/prediction pairs are required.")
    pairs = [_validate(EvaluationPair, pair) for pair in pairs]
    if len({p.gold.document_id for p in pairs}) != len(pairs):
        _fail("invalid_selection", "A gold document is selected more than once.")
    split_ref, frozen = _frozen(session, manifest_id)
    reports = []
    totals: dict[str, int] = {}
    fields: dict[str, Any] = {}
    originals: set[str] = set()
    slices: dict[str, Any] = {}
    for pair in pairs:
        fixture = pair.gold.alignment_manifest_artifact_id is not None
        if pair.gold.review_revision_artifact_id is not None:
            from finlab.contracts import ReviewRevision
            revision = _load_model(session, pair.gold.review_revision_artifact_id, ReviewRevision)
            fixture = revision.method == "fixture_authored"
        purpose = "fixture_test" if fixture else "private_benchmark"
        gold, gevidence, provenance = selected_gold(session, pair.gold, frozen, purpose=purpose)
        if gold.status in ("failed", "needs_ocr") or gevidence.status in ("failed", "needs_ocr"):
            _fail("gold_ineligible", "Selected gold lacks usable evidence; no score was produced.")
        unsupported_gold = any(
            (visible_field_is_printed(f) and not visible_field_supported(f, gevidence, pair.gold.evidence_artifact_id))
            if task == "visible_extraction" else
            (f.status == "resolved" and not normalized_field_supported(f, gevidence, pair.gold.evidence_artifact_id))
            for f in _record_fields(gold)
        )
        if unsupported_gold:
            _fail("gold_ineligible", "A resolved gold label lacks actual visible or dependency evidence.")
        if gold.original_sha256 in originals:
            _fail("split_conflict", "The same original is evaluated more than once.")
        originals.add(gold.original_sha256)
        prediction = _load_model(session, pair.prediction_record_artifact_id, StatementRecord)
        pevidence = _load_model(session, pair.prediction_evidence_artifact_id, EvidenceDocument)
        _evidence_structure(pevidence, session)
        if (prediction.document_id != gold.document_id or pevidence.document_id != gold.document_id
                or prediction.original_sha256 != gold.original_sha256 or pevidence.original_sha256 != gold.original_sha256
                or prediction.evidence_artifact_id != pair.prediction_evidence_artifact_id):
            _fail("integrity_failure", "Prediction and gold original/evidence identities differ.")
        scored = _score_document(gold, prediction, gevidence, pevidence, task=task,
                                 bound=session.config.limits.max_rows_per_account_for_scoring)
        counts = scored["counts"]
        for key, count in counts.items():
            totals[key] = totals.get(key, 0) + count
        _merge_fields(fields, scored["fields"])
        input_types = sorted({p.classification for p in gevidence.pages})
        currencies = sorted({a.currency.value for a in gold.accounts if a.currency.status == "resolved" and a.currency.value})
        dimensions = {"language": [gold.language], "product": sorted({a.product for a in gold.accounts}),
                      "currency": currencies or ["unresolved"], "input_type": input_types or ["unknown"],
                      "split": [provenance["split"]], "group": [provenance["group_id"]],
                      "provenance": ["fixture" if fixture else "human_reviewed"],
                      "layout_relation": ["declared_train_family" if provenance["split"] == "train" else "declared_withheld_group"]}
        for dimension, values in dimensions.items():
            for value in values:
                key = f"{dimension}:{value}"
                item = slices.setdefault(key, {"documents": 0, "gold_rows": 0, "matched_rows": 0,
                                               "missed_rows": 0, "spurious_rows": 0})
                item["documents"] += 1
                for metric in ("gold_rows", "matched_rows", "missed_rows", "spurious_rows"):
                    item[metric] += counts[metric]
        reports.append({"document_id": gold.document_id, "provenance": provenance,
                        "prediction_record_artifact_id": pair.prediction_record_artifact_id,
                        "prediction_evidence_artifact_id": pair.prediction_evidence_artifact_id,
                        "gold_status": gold.status, "prediction_status": prediction.status,
                        "gold_adapter": gold.adapter, "prediction_adapter": prediction.adapter,
                        "dimensions": dimensions, **scored})
    for metric in fields.values():
        metric["exact_recall"] = _ratio(metric["exact"], metric["gold_resolved"])
        metric["coverage"] = _ratio(metric["gold_resolved"] - metric["abstained_or_missed"], metric["gold_resolved"])
    return {"evaluation_version": "evaluation-v1", "task": task, "created_at": utc_now(),
            "split_manifest_id": manifest_id, "split_manifest_sha256": split_ref.sha256,
            "source_fingerprint": source_fingerprint(), "prediction_source": "supplied_record_artifacts",
            "documents": len(reports), "totals": totals, "fields": fields, "reports": reports, "slices": slices,
            "row_recall": _ratio(totals["matched_rows"], totals["gold_rows"]),
            "row_precision": _ratio(totals["matched_rows"], totals["prediction_rows"]),
            "alignment": {"version": "ordered-dp-v1", "gap_cost": GAP_COST,
                          "critical_disagreement_cost": CRITICAL_COST, "description_cost": "100-floor(100*Jaccard)",
                          "position_cost": "abs(floor(25*i/max(1,n-1))-floor(25*j/max(1,m-1)))",
                          "max_rows_per_account": session.config.limits.max_rows_per_account_for_scoring,
                          "tie_order": ["cost", "most_exact_critical", "description_similarity", "position",
                                        "earliest_indices", "match_delete_insert"],
                          "tradeoff": "Resolved date/amount/currency values influence alignment as required by the plan;"
                                      " this can alter correspondence when several critical values are wrong."
                                      " Missed and spurious rows remain in denominators; unresolved gold keys are ignored in cost."},
            "known_gaps": ["Fixture/synthetic diagnostics do not establish real-bank or model performance.",
                           "Slices may overlap; small counts carry no support guarantee or confidence claim.",
                           "Declared withheld groups do not prove unseen real layouts or untouched holdouts.",
                           "No latency, RSS, model inference or automated rerun was measured."]}


def save_evaluation(
    session: StoreSession, pairs: list[EvaluationPair], *, manifest_id: str,
    task: ReleaseTask = "normalization", report_id: str | None = None,
) -> ArtifactRef:
    """Persist exact gold/prediction manifests and report after successful scoring."""
    report = evaluate_records(session, pairs, manifest_id=manifest_id, task=task)
    selections = [p.model_dump(mode="json") for p in pairs]
    gold_set = {"gold_set_version": "gold-set-v1", "task": task,
                "split_manifest_sha256": report["split_manifest_sha256"],
                "selections": [r["provenance"] for r in report["reports"]]}
    prediction_set = {"prediction_set_version": "prediction-set-v1", "task": task,
                      "pairs": selections}
    gold_ref = session.publish_bytes(canonical_json(gold_set), "application/json")
    prediction_ref = session.publish_bytes(canonical_json(prediction_set), "application/json")
    key = identity({"gold_set": gold_ref.sha256, "prediction_set": prediction_ref.sha256,
                    "task": task, "source_fingerprint": report["source_fingerprint"]})
    report_id = report_id or key
    _identifier(report_id)
    report.update({"report_id": report_id, "evaluation_key": key,
                   "gold_set_artifact_id": gold_ref.sha256, "prediction_set_artifact_id": prediction_ref.sha256})
    existing = session.get_named("evaluation", report_id)
    if existing is not None:
        if session.read_json(existing.sha256).get("evaluation_key") != key:
            _fail("evaluation_conflict", "An immutable report ID selects different inputs.")
        return existing
    payload = canonical_json(report)
    if len(payload) > session.config.limits.max_worker_output_bytes:
        _fail("scoring_size_limit", "The evaluation report exceeds its byte bound.")
    ref = session.publish_bytes(payload, "application/json")
    session.put_named("gold_set", gold_ref.sha256, gold_ref)
    session.put_named("prediction_set", prediction_ref.sha256, prediction_ref)
    namespace = "fixtures" if all(not r["provenance"]["human_approved"] for r in report["reports"]) else "reviewed"
    session.export_bundle((namespace, "evaluations", report_id), {"report.json": payload})
    session.put_named("evaluation", report_id, ref)
    return ref


def release_record_coverage(
    record: StatementRecord, evidence: EvidenceDocument, *, task: ReleaseTask,
) -> dict[str, int]:
    """Count source row/field loss without claiming extraction accuracy or gold.

    Alignment records retain truth rows missing from visible evidence. These
    counts are recorded even when release eligibility excludes the whole case.
    Blank-by-design fields and fields unprinted by the layout are not misses.
    """
    sha = record.evidence_artifact_id
    support = visible_field_supported if task == "visible_extraction" else normalized_field_supported
    rows = [row for account in record.accounts for row in account.rows]
    result = Counter({"rows": len(rows), "rows_resolved": sum(r.row_status == "resolved" for r in rows),
                      "rows_with_unresolved_fields": sum(r.row_status != "resolved" for r in rows)})
    for value in _record_fields(record):
        if value.reason in ("blank in the printed cell", "not printed by this layout"):
            continue
        result["fields:" + value.status] += 1
        if value.status == "resolved" and not support(value, evidence, sha):
            result["fields:unsupported_claim"] += 1
    for row in rows:
        if task == "normalization":
            critical = (row.transaction_date, row.signed_amount, row.posted_currency)
            complete = all(support(f, evidence, sha) for f in critical)
        else:
            complete = (support(row.transaction_date, evidence, sha)
                        and support(row.description, evidence, sha)
                        and any(support(f, evidence, sha) for f in (row.amount, row.debit, row.credit)))
        result["critical_rows_supported" if complete else "critical_rows_unresolved"] += 1
    return dict(result)
