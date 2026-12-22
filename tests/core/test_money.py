"""REQ-002-17 and REQ-002-20: strict Money, parse_amount vectors, micro-USD."""

import pytest
from pydantic import ValidationError

from subledger.core import (
    CURRENCY_EXPONENTS,
    ErrorCode,
    Money,
    SubledgerError,
    format_usd_micro,
    parse_amount,
    parse_usd_micro,
)
from subledger.core import money as money_module


def _code(call: object) -> ErrorCode:
    assert callable(call)
    with pytest.raises(SubledgerError) as raised:
        call()
    return raised.value.code


def test_req_002_17_money_is_strict(monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-002-17: Money rejects float, bool, numeric string, unknown currency; vectors parse."""
    assert Money(amount_minor=123456, currency="USD").amount_minor == 123456
    for bad_amount in (1.5, 2.0, True, "100", None):
        with pytest.raises(ValidationError):
            Money.model_validate({"amount_minor": bad_amount, "currency": "USD"})
    for bad_currency in ("ZZZ", "usd", "US", ""):
        with pytest.raises(ValidationError):
            Money.model_validate({"amount_minor": 1, "currency": bad_currency})
    with pytest.raises(ValidationError):
        Money.model_validate({"amount_minor": 1, "currency": "USD", "extra": 1})
    assert CURRENCY_EXPONENTS["USD"] == 2
    assert CURRENCY_EXPONENTS["JPY"] == 0
    assert CURRENCY_EXPONENTS["KWD"] == 3
    assert CURRENCY_EXPONENTS["CLF"] == 4

    def no_float(*_args: object) -> object:
        msg = "float() was called"
        raise AssertionError(msg)

    # parse_amount must not call float(): a module-level `float` would shadow the builtin.
    monkeypatch.setattr(money_module, "float", no_float, raising=False)
    assert parse_amount("1,234.56", "USD") == 123456
    assert parse_amount("(12.30)", "USD") == -1230
    assert parse_amount("1234", "JPY") == 1234
    assert parse_amount("1.234", "KWD") == 1234
    assert parse_amount("-0.01", "USD") == -1
    assert parse_amount("5.1", "USD") == 510
    assert parse_amount(" +7 ", "USD") == 700
    assert parse_amount("1.234,56", "EUR", decimal=",") == 123456
    for bad in ("12.345", "1e3", "nan", "inf", "", "$5", "1,23", "(5", "1.2.3", "--1", "12.0"):
        currency = "JPY" if bad == "12.0" else "USD"
        assert (
            _code(lambda text=bad, cur=currency: parse_amount(text, cur)) is ErrorCode.E_VALIDATION
        )
    assert _code(lambda: parse_amount("1", "ZZZ")) is ErrorCode.E_VALIDATION


def test_req_002_20_usd_micro_parse_and_format() -> None:
    """REQ-002-20: "5.00" and 5 parse, a float is E_MONEY_FLOAT, format has 6 places."""
    assert parse_usd_micro("5.00") == 5_000_000
    assert parse_usd_micro(5) == 5_000_000
    assert parse_usd_micro("0.012300") == 12_300
    assert _code(lambda: parse_usd_micro(5.0)) is ErrorCode.E_MONEY_FLOAT  # type: ignore[arg-type]
    assert _code(lambda: parse_usd_micro("0.0000001")) is ErrorCode.E_VALIDATION
    assert format_usd_micro(12_300) == "0.012300"
    assert format_usd_micro(0) == "0.000000"
    assert format_usd_micro(5_000_000) == "5.000000"
    assert format_usd_micro(123_456_789_012_345_678) == "123456789012.345678"
