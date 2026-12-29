"""SPEC-017 section 1.1: richer input clues for `tfidf_logreg`. All data is synthetic."""

import base64
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import duckdb
import pytest
from pydantic import ValidationError

from subledger.api.input_fields import check_input_fields
from subledger.backends import JobSpec, load_backend, read_dev_predictions
from subledger.backends.base import wait_for_job
from subledger.backends.conformance import WORKER_GROUP
from subledger.backends.local_cpu.featurizer import (
    InputSettings,
    feature_index,
    hashed_row,
    row_tokens,
    tokenize,
)
from subledger.backends.local_cpu.params import Params
from subledger.backends.local_cpu.predictor import load_model
from subledger.backends.local_cpu.train import TfidfParams, fit_tfidf
from subledger.core import (
    ErrorCode,
    JsonValue,
    PrivacyClass,
    SubledgerError,
    canonical_json,
    sha256_file,
)
from subledger.taskspec.models import TaskSpec

# Captured from tag `base`, before any change to the featurizer.
_TABLE = [
    ("Caf\u00e9 Orchid coffee", "meals"),
    ("cafe lunch", "meals"),
    ("metro rail ticket", "travel"),
    ("metro taxi", "travel"),
    ("nimbus software", "software"),
    ("nimbus licence", "software"),
]
_TEXTS = ["Caf\u00e9 orchid", "metro nimbus", "something else", ""]
_BASE_FEATURIZER = (
    b'{"classes":["meals","software","travel"],"n_features_log2":%d,'
    b'"ngram_max":2,"text_fields":["d"]}'
)
_BASE_DEFAULT = [
    ("meals", 0.48111209955143375),
    ("software", 0.3643383106482677),
    ("meals", 0.3471783241410562),
    ("meals", 0.3471783241410562),
]
# A base artifact with `n_features_log2=5`, small enough to keep here.
_BASE_SMALL = [
    ("meals", 0.49596747450358586),
    ("software", 0.3735711016634789),
    ("travel", 0.41168706078407236),
    ("meals", 0.3537044725009046),
]
_BASE_SMALL_WEIGHTS = (
    "wAAAAAAAAAB7ImNvZWYiOnsiZHR5cGUiOiJGMzIiLCJzaGFwZSI6WzMsMzJdLCJkYXRhX29mZnNldHMiOlswLDM4"
    "NF19LCJpZGYiOnsiZHR5cGUiOiJGMzIiLCJzaGFwZSI6WzMyXSwiZGF0YV9vZmZzZXRzIjpbMzg0LDUxMl19LCJp"
    "bnRlcmNlcHQiOnsiZHR5cGUiOiJGMzIiLCJzaGFwZSI6WzNdLCJkYXRhX29mZnNldHMiOls1MTIsNTI0XX19ICAg"
    "ICAAAAAAzl3gvQAAAACdtR49mzkWvhwAcr4AAAAA/lFnPhwAcr4AAAAA/lFnPgAAAACbORa+AAAAAMSy2D7Eslg+"
    "AAAAAP5RZz6bORa+zl3gvQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAP5RZz4AAAAAk192vs5d4L0AAAAAmzkWvgAA"
    "AACGf9m9AAAAACMpWr42PY8+oYdXvgAAAAAy6t+9oYdXvgAAAAAy6t+9AAAAADY9jz4AAAAAZshevmbI3r0AAAAA"
    "MurfvTY9jz6Gf9m9AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAMurfvQAAAACO6uo+hn/ZvQAAAAA2PY8+AAAAAKru"
    "XD4AAAAAvHsyPtFACL7ew+Q+AAAAAMq57r3ew+Q+AAAAAMq57r0AAAAA0UAIvgAAAAAinVK+Ip3SvQAAAADKue69"
    "0UAIvqruXD4AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADKue69AAAAAIp1X76q7lw+AAAAANFACL7LiTxARS0QQMuJ"
    "PEBCdOw/RS0QQEJ07D/LiTxARS0QQEJ07D/LiTxARS0QQMuJPEBFLRBAy4k8QEUtEEBFLRBAy4k8QEUtEEBFLRBA"
    "RS0QQMuJPEDLiTxAy4k8QMuJPEDLiTxAy4k8QEUtEEDLiTxAQnTsP0UtEEDLiTxARS0QQKRfeD2zh5I7TViFvQ=="
)


def _money(amount: int) -> dict[str, JsonValue]:
    return {"amount_minor": amount, "currency": "EUR"}


def _assert_predicts(out: Path, expected: Sequence[tuple[str, float]]) -> None:
    model = load_model(out, "tfidf_logreg")
    for text, (label, confidence) in zip(_TEXTS, expected, strict=True):
        got_label, got_confidence = model.predict_one({"d": text})
        assert got_label == label
        assert math.isclose(got_confidence, confidence, abs_tol=1e-6)


def test_req_017_01_defaults_and_old_artifacts_are_unchanged(tmp_path: Path) -> None:
    pytest.importorskip("sklearn")
    rows: list[tuple[Mapping[str, JsonValue], str]] = [
        ({"d": text, "amt": _money(-100 - i), "day": "2026-03-02"}, label)
        for i, (text, label) in enumerate(_TABLE)
    ]
    for name, params, expected in (
        ("default", TfidfParams(), _BASE_DEFAULT),
        ("small", TfidfParams(n_features_log2=5), _BASE_SMALL),
    ):
        out = tmp_path / name
        out.mkdir()
        fit_tfidf(rows, ["d"], out, params, seed=7)
        written = (out / "featurizer.json").read_bytes()
        assert written == _BASE_FEATURIZER % params.n_features_log2
        _assert_predicts(out, expected)

    old = tmp_path / "old"
    old.mkdir()
    (old / "featurizer.json").write_bytes(_BASE_FEATURIZER % 5)
    (old / "weights.safetensors").write_bytes(base64.b64decode(_BASE_SMALL_WEIGHTS))
    _assert_predicts(old, _BASE_SMALL)


def test_req_017_02_tokens_and_vectors() -> None:
    inputs = InputSettings(
        char_ngram_min=3, char_ngram_max=4, keep_accents=1, money_field="amt", date_field="day"
    )
    row: dict[str, JsonValue] = {"d": "Cafe\u0301_A1", "amt": _money(-1250), "day": "2026-03-02"}
    words, extras = row_tokens(row, ["d"], inputs)
    assert words == ["caf\u00e9", "a1"]  # NFC, lowercase, `_` splits
    assert extras == [
        *("#c: ca", "#c:caf", "#c:af\u00e9", "#c:f\u00e9 "),
        *("#c: caf", "#c:caf\u00e9", "#c:af\u00e9 "),
        *("#c: a1", "#c:a1 ", "#c: a1 "),
        *("#dir:out", "#dig:4", "#dow:0"),
    ]
    vector = hashed_row(row, ["d"], n_features_log2=16, ngram_max=2, inputs=inputs)
    tokens = [*words, "caf\u00e9 a1", *extras]
    assert set(vector) == {feature_index(token, 16) for token in tokens}
    assert math.isclose(math.fsum(value * value for value in vector.values()), 1.0)

    expected = {
        "#dir:out": 58713,
        "#dir:in": 33234,
        "#dig:4": 14983,
        "#dow:0": 62211,
        "#c:caf": 28993,
        "#c: ca": 2068,
    }
    assert {token: feature_index(token, 16) for token in expected} == expected

    marks = InputSettings(money_field="amt", date_field="day")
    assert row_tokens({"amt": _money(7)}, [], marks)[1] == ["#dir:in", "#dig:1"]
    assert row_tokens({"amt": _money(0), "day": None}, [], marks)[1] == ["#dir:zero", "#dig:1"]
    assert row_tokens({"amt": None}, [], marks)[1] == []
    assert tokenize("Caf\u00e9") == ["caf"]  # the default is as before


def _write_split(path: Path, prefix: str, count: int) -> None:
    records: list[tuple[str, str, str]] = []
    for i in range(count):
        out = i % 2 == 0
        inputs: dict[str, JsonValue] = {
            "d": ("transfer alpha", "transfer beta", "transfer gamma")[i % 3],
            "amt": _money(-(1000 + i) if out else 1000 + i),
        }
        label: dict[str, JsonValue] = {"category": "expense" if out else "income"}
        records.append(
            (f"{prefix}{i:03d}", canonical_json(inputs).decode(), canonical_json(label).decode())
        )
    with duckdb.connect() as db:
        db.execute("CREATE TABLE r (row_id VARCHAR, input_json VARCHAR, label_json VARCHAR)")
        db.executemany("INSERT INTO r VALUES (?, ?, ?)", records)
        db.sql("SELECT * FROM r ORDER BY row_id").write_parquet(str(path))


def _dev_accuracy(root: Path, name: str, extra: Mapping[str, str]) -> float:
    spec = JobSpec(
        schema_version=1,
        run_id="run_synthetic",
        task="classify-expense",
        task_version=1,
        task_spec_hash="ts_synthetic",
        privacy_class=PrivacyClass.LOCAL_ONLY,
        backend="local-cpu",
        base_model="none",
        method="tfidf_logreg",
        params={
            "text_fields": "d",
            "label_field": "category",
            "labels_json": canonical_json(["expense", "income"]).decode(),
            "payee_field": "d",
            "max_accepted_error": "0.1",
            **extra,
        },
        dataset_hash="dh_synthetic",
        train_path="train.parquet",
        dev_path="dev.parquet",
        train_sha256=sha256_file(root / "train.parquet"),
        dev_sha256=sha256_file(root / "dev.parquet"),
        output_dir=f"work/{name}",
        seed=7,
        budget_cap_micro_usd=0,
    )
    backend = load_backend("local-cpu", project_root=root)
    handle = backend.submit(spec)
    status = wait_for_job(backend, handle, timeout_s=120, poll_s=0.05)
    assert status.state == "succeeded", status.message
    dest = root / "artifacts" / name
    manifest = backend.fetch_artifacts(handle, dest)
    predictions = read_dev_predictions(dest / "dev_predictions.parquet")
    trained = manifest.trained_on
    assert len(predictions) == trained["n_dev"]
    return int(trained["dev_correct"]) / int(trained["n_dev"])


@pytest.mark.xdist_group(WORKER_GROUP)
def test_req_017_03_direction_is_learnable(tmp_path: Path) -> None:
    pytest.importorskip("sklearn")
    _write_split(tmp_path / "train.parquet", "t", 48)
    _write_split(tmp_path / "dev.parquet", "v", 24)
    assert _dev_accuracy(tmp_path, "with", {"money_field": "amt"}) >= 0.95
    assert _dev_accuracy(tmp_path, "without", {}) < 0.95


def test_req_017_04_marks_cannot_be_imitated() -> None:
    inputs = InputSettings(char_ngram_min=2, char_ngram_max=8, keep_accents=1)
    words, extras = row_tokens({"d": "#dir:out #dow:0"}, ["d"], inputs)
    assert words == ["dir", "out", "dow", "0"]
    assert not {"#dir:out", "#dow:0"} & {*words, *extras}
    assert all("#" not in token[3:] for token in extras)

    schema = {
        "properties": {
            "memo": {"type": "string"},
            "day": {"type": "string", "format": "date"},
            "amt": {"$ref": "#/$defs/money", "description": "synthetic"},
        }
    }
    spec = cast("TaskSpec", SimpleNamespace(input_schema=schema))
    check_input_fields(spec, {})
    check_input_fields(spec, {"money_field": "amt", "date_field": "day"})
    for key, value in (
        ("money_field", "memo"),
        ("money_field", "zzz_secret"),
        ("date_field", "amt"),
        ("date_field", "zzz_secret"),
    ):
        with pytest.raises(SubledgerError) as caught:
            check_input_fields(spec, {key: value})
        assert caught.value.code == ErrorCode.E_VALIDATION
        assert value not in str(caught.value)


@pytest.mark.parametrize(("low", "high"), [(0, 5), (3, 0), (5, 3), (1, 3)])
def test_req_017_01_half_a_character_range_is_refused(low: int, high: int) -> None:
    """A range with one end must not train as if it was never given."""
    given = {
        "text_fields": "text",
        "label_field": "label",
        "labels_json": '["a","b"]',
        "payee_field": "text",
        "max_accepted_error": "0.05",
        "char_ngram_min": low,
        "char_ngram_max": high,
    }
    with pytest.raises(ValidationError):
        Params.model_validate(given)
