"""Scenario truth for recipe cases: exact integer minor units, snapshot-driven scale.

Everything numeric or temporal is decided here in code. Currency precision and
historical eligibility come only from the supplied currency snapshot; nothing
assumes two decimals or that every currency exists. Output is `synth-truth-2`
and is checked by `verify_truth`, which recomputes from the serialized strings.
Not supported in this cut: multiple accounts per statement.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from typing import Any

from finlab.errors import FinlabError
from finlab.synth.recipe import RecipeCase
from finlab.synth.truth import (
    SCENARIO_TRUTH_VERSION, SyntheticTruth, TruthRow, _dec, _title, institution_for, verify_truth,
)
from finlab.synth.wording import WordingPool, builtin_pool

MAX_SNAPSHOT_CURRENCIES = 500
_MAX_MINOR_UNITS = 6


def _invalid(reason: str) -> FinlabError:
    return FinlabError("invalid_scenario", f"Scenario cannot be generated: {reason}.", exit_code=2)


def currency_places(snapshot: dict[str, Any], *, snapshot_id: str, code: str, start: date,
                    end: date) -> int:
    """Minor units for `code` if one snapshot entry covers the whole period."""
    if not isinstance(snapshot, dict) or snapshot.get("snapshot_id") != snapshot_id:
        raise _invalid("currency snapshot does not match the recipe")
    entries = snapshot.get("currencies")
    if not isinstance(entries, list) or not 0 < len(entries) <= MAX_SNAPSHOT_CURRENCIES:
        raise _invalid("malformed currency snapshot")
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("code") != code:
            continue
        places = entry.get("minor_units")
        if type(places) is not int or not 0 <= places <= _MAX_MINOR_UNITS:
            raise _invalid("malformed currency snapshot")
        try:
            first = date.fromisoformat(entry["valid_from"]) if entry.get("valid_from") else date.min
            last = date.fromisoformat(entry["valid_to"]) if entry.get("valid_to") else date.max
        except (TypeError, ValueError):
            raise _invalid("malformed currency snapshot") from None
        if first <= start and end <= last:
            return places
    raise _invalid("currency is not valid for the whole statement period in the snapshot")


def generate_scenario(case: RecipeCase, *, currency_snapshot: dict[str, Any],
                      wording: WordingPool | None = None) -> SyntheticTruth:
    """Deterministic: the same case, snapshot and wording always give the same truth."""
    pool = wording or builtin_pool()
    if pool.wording_id != case.wording_id:
        raise _invalid("wording artifact does not match the recipe")
    start = date.fromisoformat(case.period_start)
    end = start + timedelta(days=case.period_days - 1)
    places = currency_places(currency_snapshot, snapshot_id=case.snapshot_id,
                             code=case.currency, start=start, end=end)
    # Base amounts are written in hundredths; scale up for >2 places, with low-order
    # noise so extra digits are exercised. 0/1-place currencies use the base as-is.
    unit = 10 ** (places - 2) if places > 2 else 1

    def money(base: int) -> int:
        return base * unit + (rng.randrange(unit) if unit > 1 else 0)

    rng = random.Random(case.seed)
    is_card = case.product == "credit_card"
    length = case.period_days
    offsets = sorted(rng.randint(0, length - 1) for _ in range(case.row_count))

    opening = money(rng.randint(50_000, 400_000) if is_card else rng.randint(120_000, 900_000))
    balance = opening
    rows: list[TruthRow] = []
    repeated = False
    for index, offset in enumerate(offsets, start=1):
        previous = rows[-1] if rows else None
        day = start + timedelta(days=offset)
        post = min(day + timedelta(days=rng.randint(0, 2)), end)
        if previous and rng.randrange(1000) < case.duplicate_permille:
            # Exact repeat of the previous row (same dates, text and amount) when affordable.
            day = date.fromisoformat(previous.transaction_date)
            post = date.fromisoformat(previous.posting_date)
            kind, text = previous.kind, previous.description
            amount = int((previous.debit or previous.credit or "0").replace(".", ""))
        else:
            roll = rng.randrange(1000)
            kind = ("fee" if roll < case.fee_permille else
                    "credit" if roll < case.fee_permille + case.credit_permille else "debit")
            text = pool.choose(case.language, kind, rng)
            if kind == "fee":
                amount = money(rng.randint(150, 2_500))
            elif kind == "credit":
                amount = money(rng.randint(2_500, 160_000))
            else:
                amount = money(rng.randint(350, 38_000))
        # Deposits cannot go negative and card payments cannot exceed the balance owed.
        reduces = (kind == "credit") if is_card else (kind != "credit")
        if reduces and amount > balance:
            if balance >= 100 * unit:
                amount = balance // 2
            else:  # nothing meaningful to reduce: switch to a balance-raising row
                kind = "debit" if is_card else "credit"
                text = pool.choose(case.language, kind, rng)
                amount = money(rng.randint(2_500, 38_000))
        raises = (kind != "credit") if is_card else (kind == "credit")
        balance = balance + amount if raises else balance - amount
        is_debit = kind != "credit"
        row = TruthRow(
            row_id=f"r{index:03d}", transaction_date=day.isoformat(), posting_date=post.isoformat(),
            description=text, debit=_dec(amount, places) if is_debit else None,
            credit=None if is_debit else _dec(amount, places), balance=_dec(balance, places),
            kind=kind,
        )
        if (previous and (row.kind, row.description, row.debit, row.credit)
                == (previous.kind, previous.description, previous.debit, previous.credit)
                and row.transaction_date == previous.transaction_date):
            repeated = True
        rows.append(row)

    difficulty: list[str] = []
    if repeated:
        difficulty.append("repeated_row")
    if any(len(r.description) > 40 for r in rows):
        difficulty.append("wrapped_description")
    if len(rows) > 26:
        difficulty.append("multi_page_expected")
    if len(rows) >= 100:
        difficulty.append("many_rows")
    if start.year != end.year:
        difficulty.append("period_year_rollover")
    if places == 0:
        difficulty.append("zero_minor_unit_currency")
    if places >= 3:
        difficulty.append("high_precision_currency")
    if case.language == "fr":
        difficulty.append("fr_number_grouping")

    truth = SyntheticTruth(
        truth_version=SCENARIO_TRUTH_VERSION, family_id=case.family_id, parent_id=case.parent_id,
        seed=case.seed, product=case.product, language=case.language, currency=case.currency,
        minor_units=places, institution=institution_for(case.family_id),
        account_title=_title(case.product, case.language, case.currency, rng),
        account_number=str(rng.randint(10_000_000, 99_999_999)),
        period_start=start.isoformat(), period_end=end.isoformat(),
        opening_balance=_dec(opening, places), closing_balance=_dec(balance, places),
        rows=rows, difficulty=difficulty,
    )
    verify_truth(truth)
    return truth
