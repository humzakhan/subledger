"""Frozen reading-v1 scoring rubric and paired statement-cluster bootstrap."""
from __future__ import annotations

import random
from bisect import bisect_right
from collections import Counter, defaultdict
from decimal import Decimal, localcontext
from functools import lru_cache
from itertools import combinations
from statistics import mean

from .align import ACCOUNT_FIELDS, ROW_FIELDS, normalize_description
from .history import score_question
from .io import loads, schema

BOOTSTRAP_SEED = 2026111904
BOOTSTRAP_DRAWS = 2000
IDENTITY_FIELDS = ("account_id", "transaction_date", "description")
ROW_LOCAL_FIELDS = ("raw_date", "raw_posting_date", "description", "raw_amount")
MONEY = {"amount", "original_amount", "opening", "closing"}
METRICS = {
    "row_recall": ("matched", "gold_rows"), "row_precision": ("matched", "emitted"),
    "unsupported_rows": ("extras", "gold_rows"), "complete_row_exact": ("complete", "gold_rows"),
    "signed_amount_exact": ("signed", "matched"), "strict_json": ("strict", "observations"),
    "schema_valid": ("valid", "observations"), "reconcile": ("reconciled", "observations"),
    "known_null_rate": ("known_null", "known_fields"),
    "unknown_abstain_exact": ("unknown_exact", "unknown_fields"),
    "tool_call_validity": ("valid_calls", "attempted_calls"),
    "history_valid_traces": ("valid_trace", "questions"),
    "history_exact_supported": ("exact_supported", "questions"),
}


@lru_cache(maxsize=1)
def rows_validator():
    from jsonschema import Draft202012Validator

    return Draft202012Validator(schema("rows"))


def _identity_parts(row: dict) -> tuple:
    account, date, description = (row[field] for field in IDENTITY_FIELDS)
    return account, date, normalize_description(description) if description else None


def _identity(row: dict) -> tuple | None:
    parts = _identity_parts(row)
    return parts if None not in parts else None


def _same(name: str, value, expected) -> bool:
    if value is None or expected is None:
        return value is expected
    if name in MONEY:
        return Decimal(value) == Decimal(expected)
    if name == "description":
        return normalize_description(value) == normalize_description(expected)
    return value == expected


def _field_counts(target: dict, response: dict, names: tuple[str, ...], counts: Counter) -> None:
    for name in names:
        gold, predicted = target[name], response.get(name)
        if gold is not None:
            counts["field_den"] += 1
            counts["field_num"] += _same(name, predicted, gold)
            counts["known_fields"] += 1
            counts["known_null"] += predicted is None
        elif predicted is not None:
            # An unsupported value increases the denominator.
            counts["field_den"] += 1
        if gold is None:
            counts["unknown_fields"] += 1
            counts["unknown_exact"] += (bool(response) and predicted is None and
                                       response["unknown"].get(name) == target["unknown"].get(name))


def _row_exact(target: dict, response: dict) -> bool:
    return all(_same(name, response[name], target[name])
               and (target[name] is not None
                    or response["unknown"].get(name) == target["unknown"].get(name))
               for name in ROW_FIELDS)


def _row_positions(rows: list[dict], lines: dict[int, list[int]]) -> list[tuple[int, int] | None]:
    """Locate a transaction using its own line, excluding document-wide context spans."""
    positions = []
    for row in rows:
        evidence = row.get("evidence", {})
        local = set()
        for name in ROW_LOCAL_FIELDS:
            if row.get(name) is None:
                continue
            # A wrapped description starts on the transaction line.
            for span in evidence.get(name, [])[:1]:
                page, start, end = span["page"], span["start"], span["end"]
                offsets = lines.get(page)
                if offsets and 0 <= start < end <= offsets[-1]:
                    line = bisect_right(offsets, start) - 1
                    if end <= offsets[line + 1]:
                        local.add((page, line))
        positions.append(next(iter(local)) if len(local) == 1 else None)
    return positions


def _scopes(parts: list[tuple], matched: set[int]) -> dict[tuple, list[int]]:
    groups: dict[tuple, list[int]] = defaultdict(list)
    for i, key in enumerate(parts):
        if i not in matched:
            visible = [(j, value) for j, value in enumerate(key) if value is not None]
            for scope in combinations(visible, 2):
                groups[scope].append(i)
    return groups


def _row_pairs(gold: list[dict], emitted: list[dict], pages: list[dict] | None = None) -> dict[int, int]:
    gold_parts = [_identity_parts(row) for row in gold]
    emitted_parts = [_identity_parts(row) for row in emitted]
    predicted: dict[tuple, list[int]] = defaultdict(list)
    for i, key in enumerate(emitted_parts):
        if None not in key:
            predicted[key].append(i)
    pairs: dict[int, int] = {}
    cursor: Counter = Counter()
    for i, key in enumerate(gold_parts):
        available = predicted.get(key, [])
        if cursor[key] < len(available):
            pairs[i] = available[cursor[key]]
            cursor[key] += 1
    if all(None not in key for key in gold_parts):
        return pairs

    lines = {}
    for page in pages or []:
        offsets = [0]
        for line in page["text"].splitlines(keepends=True):
            offsets.append(offsets[-1] + len(line))
        lines[page["page"]] = offsets
    gold_positions = _row_positions(gold, lines)
    emitted_positions = _row_positions(emitted, lines)
    gold_counts = Counter(gold_positions)
    emitted_counts = Counter(emitted_positions)
    used = set(pairs.values())
    # A surplus copy of a keyed prediction cannot represent a null-key row.
    surplus = {i for i, key in enumerate(emitted_parts) if i not in used and cursor[key]}
    unavailable = used | surplus
    by_position = {pos: i for i, pos in enumerate(emitted_positions)
                   if pos is not None and emitted_counts[pos] == 1 and i not in unavailable}
    for i, pos in enumerate(gold_positions):
        if pos is None or gold_counts[pos] != 1 or pos not in by_position:
            continue
        j = by_position[pos]
        known = [(k, value) for k, value in enumerate(gold_parts[i]) if value is not None]
        if 0 < len(known) < len(IDENTITY_FIELDS) and all(emitted_parts[j][k] == value for k, value in known):
            pairs[i] = j
            used.add(j)

    # With no unique row position, require a singleton on both sides of a
    # scope defined by two resolved identity fields. Count all remaining rows,
    # including complete gold rows and surplus predictions, in each scope.
    gold_scopes = _scopes(gold_parts, set(pairs))
    emitted_scopes = _scopes(emitted_parts, used)
    claimed_positions = {emitted_positions[j] for j in used} - {None}
    candidates = {}
    for scope, targets in gold_scopes.items():
        responses = emitted_scopes.get(scope, [])
        if len(targets) != 1 or len(responses) != 1:
            continue
        i, j = targets[0], responses[0]
        target_pos, response_pos = gold_positions[i], emitted_positions[j]
        if (None not in gold_parts[i] or j in surplus or response_pos in claimed_positions
                or (target_pos is not None and response_pos is not None and target_pos != response_pos)):
            continue
        candidates[i] = j
    response_counts = Counter(candidates.values())
    pairs.update((i, j) for i, j in candidates.items() if response_counts[j] == 1)
    return pairs


def _reconcile(target: list[dict], response: dict) -> bool:
    gold_ids = {a["account_id"] for a in target}
    accounts = response["accounts"]
    account_ids = {a["account_id"] for a in accounts}
    if not accounts or None in account_ids or len(accounts) != len(account_ids) or account_ids != gold_ids:
        return False
    if {r["account_id"] for r in response["rows"]} != account_ids:
        return False
    for account in accounts:
        if any(account[key] is None for key in ("product", "currency", "opening", "closing")):
            return False
        rows = [row for row in response["rows"] if row["account_id"] == account["account_id"]]
        if any(r["amount"] is None or r["currency"] != account["currency"] for r in rows):
            return False
        with localcontext() as ctx:
            ctx.prec = 64
            total = sum((Decimal(row["amount"]) for row in rows), Decimal(account["opening"]))
            if total != Decimal(account["closing"]):
                return False
    return True


def _model_output(prediction: dict, intake: dict) -> tuple[bool, bool, dict, int]:
    from .wire import capture

    raw_windows = prediction.get("windows", [])
    if "raw" in prediction:
        raw_windows = [{"raw": prediction["raw"], "pages": [p["page"] for p in intake["pages"]]}]
    if not isinstance(raw_windows, list):
        raw_windows = []
    strict = bool(raw_windows)
    valid = bool(raw_windows) and not prediction.get("error")
    rows: list[dict] = []
    accounts: dict = {}
    pages = {p["page"]: p["text"] for p in intake["pages"]}
    declared = []
    invalid_emitted = 0
    for item in raw_windows:
        if not isinstance(item, dict):
            strict = valid = False
            continue
        page_numbers = item.get("pages", [])
        if (not isinstance(page_numbers, list)
                or any(type(number) is not int for number in page_numbers)):
            strict = valid = False
            continue
        declared += page_numbers
        try:
            parsed = loads(item["raw"])
            if not isinstance(parsed, dict):
                raise ValueError("response is not an object")
        except (ValueError, TypeError, KeyError, RecursionError):
            strict = valid = False
            continue
        emitted = parsed.get("rows", [])
        try:
            selected = [{"page": i, "text": pages[i]} for i in page_numbers]
            document = parsed if parsed.get("version") == "rows-v1" else capture(parsed, selected)
            if not rows_validator().is_valid(document):
                raise ValueError("invalid rows-v1 structure")
            rows.extend(document["rows"])
            for account in document["accounts"]:
                key = account["account_id"]
                if key not in accounts or key is None:
                    accounts[key if key is not None else (None, len(accounts))] = account
                else:
                    prior = accounts[key]
                    for field in ACCOUNT_FIELDS:
                        if account[field] is not None:
                            if prior[field] is not None and not _same(field, prior[field], account[field]):
                                raise ValueError("conflicting continuation account")
                            prior[field] = account[field]
                            prior["unknown"].pop(field, None)
                            if field in account["evidence"]:
                                prior["evidence"][field] = account["evidence"][field]
        except (ValueError, TypeError, KeyError, ArithmeticError, RecursionError):
            valid = False
            invalid_emitted += len(emitted) if isinstance(emitted, list) else 0
    strict = strict and declared == list(pages)
    valid = valid and declared == list(pages)
    if not valid:
        invalid_emitted += len(rows)
        rows, accounts = [], {}
    return strict, valid, {"rows": rows, "accounts": list(accounts.values())}, invalid_emitted


def score_document(gold: dict, intake: dict, prediction: dict) -> dict:
    strict, valid, doc, invalid_emitted = _model_output(prediction, intake)
    counts = Counter(observations=1, gold_rows=len(gold["rows"]), emitted=len(doc["rows"]) + invalid_emitted,
                     strict=int(strict), valid=int(valid))
    counts["ambiguous_or_unresolved_gold"] = sum(_identity(r) is None for r in gold["rows"])
    counts["ambiguous_or_unresolved_emitted"] = sum(_identity(r) is None for r in doc["rows"])
    pairs = _row_pairs(gold["rows"], doc["rows"], intake["pages"])
    for i, target in enumerate(gold["rows"]):
        response = doc["rows"][pairs[i]] if i in pairs else {}
        if response:
            counts["matched"] += 1
            counts["complete"] += _row_exact(target, response)
            counts["signed"] += (target["amount"] is not None and target["currency"] is not None
                                 and _same("amount", target["amount"], response["amount"])
                                 and target["currency"] == response["currency"])
        _field_counts(target, response, ROW_FIELDS, counts)
    counts["extras"] = counts["emitted"] - counts["matched"]
    counts["field_den"] += counts["extras"] * len(ROW_FIELDS)
    accounts = {account["account_id"]: account for account in doc["accounts"] if account["account_id"] is not None}
    for target in gold["accounts"]:
        _field_counts(target, accounts.pop(target["account_id"], {}), ACCOUNT_FIELDS, counts)
    counts["field_den"] += sum(sum(a[key] is not None for key in ACCOUNT_FIELDS) or 1 for a in accounts.values())
    counts["field_den"] += sum(a["account_id"] is None for a in doc["accounts"])
    counts["reconciled"] = int(valid and _reconcile(gold["accounts"], doc))
    return dict(counts)


def _ratio(a: int, b: int) -> float | None:
    return a / b if b else None


def cluster_headline(data: list[dict]) -> float | None:
    """Average paired native/noise field exactness within one parent."""
    values = [_ratio(c.get("field_num", 0), c.get("field_den", 0)) for c in data]
    if any(value is None for value in values):
        return None
    return mean(values) if values else None


def cluster(key: str, stratum: str, data: list[dict]) -> tuple:
    sums: Counter = Counter()
    for obs in data:
        sums.update(obs)
    return key, stratum, cluster_headline(data), sums


def _metrics(items: list[tuple]) -> tuple[dict, dict]:
    totals: Counter = Counter()
    field_scores: dict[str, list[float]] = defaultdict(list)
    for _, stratum, headline, counts in items:
        totals.update(counts)
        if headline is not None:
            field_scores[stratum].append(headline)
    summary = {name: _ratio(totals[num], totals[den]) for name, (num, den) in METRICS.items()}
    expected_groups = {item[1] for item in items}
    extraction = bool(expected_groups - {"history"})
    means = {key: mean(values) for key, values in field_scores.items()}
    summary["headline"] = (mean(means.values()) if extraction and set(means) == expected_groups
                           and all(i[2] is not None for i in items) else None)
    summary["unseen_loss"] = means["seen"] - means["unseen"] if {"seen", "unseen"} <= means.keys() else None
    return summary, dict(totals)


def _percentile(draws: list[float], fraction: float) -> float:
    rank = (len(draws) - 1) * fraction
    lo = int(rank)
    hi = min(lo + 1, len(draws) - 1)
    return draws[lo] + (draws[hi] - draws[lo]) * (rank - lo)


def bootstrap(items: list[tuple], control: list[tuple] | None = None) -> dict:
    """Recompute metrics over identical stratified cluster draws for paired arms."""
    if control is not None and [x[:2] for x in control] != [x[:2] for x in items]:
        raise ValueError("paired clusters differ")
    strata: dict[str, list[int]] = defaultdict(list)
    for i, (_, group, *_) in enumerate(items):
        strata[group].append(i)
    point, counts = _metrics(items)
    comparison = _metrics(control)[0] if control is not None else {}
    rng = random.Random(BOOTSTRAP_SEED)
    arm_draws: dict[str, list] = defaultdict(list)
    deltas: dict[str, list] = defaultdict(list)
    for _ in range(BOOTSTRAP_DRAWS):
        indices = [index for key in sorted(strata) for index in rng.choices(strata[key], k=len(strata[key]))]
        arm = _metrics([items[i] for i in indices])[0]
        other = _metrics([control[i] for i in indices])[0] if control is not None else {}
        for metric, value in arm.items():
            if value is not None:
                arm_draws[metric].append(value)
            alternate = other.get(metric)
            if value is not None and alternate is not None:
                deltas[metric].append(value - alternate)

    def interval(draws: list) -> dict:
        draws.sort()
        return {"ci90": [_percentile(draws, q) for q in (0.05, 0.95)] if len(draws) == BOOTSTRAP_DRAWS
                and len(items) > 1 else None, "undefined_draws": BOOTSTRAP_DRAWS - len(draws)}

    metrics = {key: {"value": value, **interval(arm_draws[key])} for key, value in point.items()}
    if control is not None:
        for key, value in point.items():
            alt = comparison[key]
            metrics[key]["paired_delta"] = {
                "value": value - alt if value is not None and alt is not None else None,
                **interval(deltas[key]),
            }
    return {"metrics": metrics, "counts": counts, "clusters": len(items),
            "iterations": BOOTSTRAP_DRAWS, "seed": BOOTSTRAP_SEED}


def observations(record: dict, loader, predictions: dict) -> list[tuple[str, dict]]:
    return [(v["input_type"], score_document(loader(v["targets"]), loader(v["intake"]),
                                             predictions.get(v["id"], {}))) for v in record["variants"]]


def report(records: list[dict], histories: list[dict], loader, predictions: dict,
           control: dict | None = None) -> dict:
    extractions, comparisons = defaultdict(list), defaultdict(list)
    details, history_scores, history_base = {}, [], []
    history_slices, slice_base = defaultdict(list), defaultdict(list)
    for record in records:
        parent = record["parent"]
        name, stratum = record["group_id"], record["stratum"]
        values = observations(record, loader, predictions)
        base = observations(record, loader, control) if control is not None else []
        details[name] = dict(values)
        tags = ["overall", parent["lang"], parent["currency"], parent["family"], stratum,
                "multi_page" if record["pages"] > 1 else "single_page",
                "fx" if record["fx_count"] else "no_fx"]
        for tag in tags:
            extractions[tag].append(cluster(name, stratum, [v for _, v in values]))
            if control is not None:
                comparisons[tag].append(cluster(name, stratum, [v for _, v in base]))
        for label, value in values:
            extractions[label].append(cluster(name, stratum, [value]))
        for label, value in base:
            comparisons[label].append(cluster(name, stratum, [value]))
    for record in histories:
        ledger = loader(record["ledger"])
        questions = record["questions"]
        current = [score_question(ledger, q, predictions.get(q["id"], {})) for q in questions]
        sample = cluster(record["group_id"], "history", current)
        history_scores.append(sample)
        tags = (questions[0]["language"], questions[0]["currency"])
        for tag in tags:
            history_slices[tag].append(sample)
        if control is not None:
            other = [score_question(ledger, q, control.get(q["id"], {})) for q in questions]
            other_sample = cluster(record["group_id"], "history", other)
            history_base.append(other_sample)
            for tag in tags:
                slice_base[tag].append(other_sample)
    return {"extraction": {name: bootstrap(data, comparisons[name] if control is not None else None)
                           for name, data in extractions.items()},
            "history": bootstrap(history_scores, history_base if control is not None else None),
            "history_slices": {tag: bootstrap(data, slice_base[tag] if control is not None else None)
                               for tag, data in history_slices.items()},
            "per_statement": details}
