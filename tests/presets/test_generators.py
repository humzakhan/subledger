"""The synthetic data of each recipe (tools/synth_classify)."""

import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.money import CURRENCY_EXPONENTS, parse_amount
from subledger.presets.loader import load_presets
from tools.synth_classify import PROFILES, generate_rows, render_csv


def test_req_014_16_deterministic_synthetic() -> None:
    """REQ-014-16: each recipe has a generator that gives identical synthetic data for the same
    seed, with integer minor units, an ISO currency and `provenance = synthetic`, and no real
    name or account."""
    presets = load_presets()
    assert set(PROFILES) == {preset.manifest.id for preset in presets}
    for preset in presets:
        profile = PROFILES[preset.manifest.id]
        config = preset.task.shape_config
        assert profile.label_field == config["label_field"]
        assert list(profile.labels) == config["labels"]
        assert profile.provenance == "synthetic"

        rows = generate_rows(500, 7, profile=profile)
        data = render_csv(rows, profile)
        assert data == render_csv(generate_rows(500, 7, profile=profile), profile)
        assert data != render_csv(generate_rows(500, 8, profile=profile), profile)
        header = data.decode("ascii").splitlines()[0]
        assert header == f"date,description,amount,currency,{profile.label_field}"

        # Every word is one of the fictional words; a number is a four-digit store number.
        words = {w for group in profile.vocabulary.values() for w in group}
        words |= set(profile.ambiguous_words)
        for row in rows:
            assert row.currency in CURRENCY_EXPONENTS
            assert type(parse_amount(row.amount, row.currency)) is int
            for token in row.description.split():
                assert token in words or (len(token) == 5 and token[0] == "#")
        assert {row.label for row in rows} == set(profile.labels)


def test_req_005_23_float_rejected() -> None:
    """REQ-005-23: each recipe generator rejects a float `amount_minor` with `E_MONEY_FLOAT`,
    and does not round it."""
    for profile in PROFILES.values():
        for bounds in ((100.0, 500), (100, 500.5)):
            with pytest.raises(SubledgerError) as refused:
                generate_rows(
                    1,
                    7,
                    profile=profile,
                    amount_range_minor=bounds,  # pyright: ignore[reportArgumentType] - the input under test
                )
            assert refused.value.code is ErrorCode.E_MONEY_FLOAT
