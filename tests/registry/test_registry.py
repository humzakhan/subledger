"""The registry rules (SPEC-010 sections 1.1 and 1.2). Every entry here is synthetic."""

import shutil
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

import pytest
import yaml

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.registry.loader import Registry, check_ladders, load_registry, validate_entry
from subledger.registry.models import ModelEntry
from subledger.shapes.enums import Shape

_ROOT = Path(__file__).resolve().parents[2]


def _fields(**changes: object) -> dict[str, object]:
    fields: dict[str, object] = {
        "id": "synthetic-model",
        "family": "synthetic",
        "kind": "generative",
        "shapes": ["classify"],
        "source": "hf:synthetic/model",
        "revision": "a" * 40,
        "file_sha256": {"config.json": "0" * 64},
        "params_total": 1_000_000,
        "params_active": None,
        "licence": "Apache-2.0",
        "licence_url": None,
        "memory_mb": {"q4": 100},
        "verified": True,
        "verified_on": "2026-12-23",
    }
    return fields | changes


def _unverified(**changes: object) -> dict[str, object]:
    return (
        _fields(
            source="unverified",
            revision=None,
            params_total=None,
            licence="unverified",
            memory_mb={},
            verified=False,
            verified_on=None,
        )
        | changes
    )


def _load(tmp_path: Path, *entries: dict[str, object], **top: object) -> Registry:
    path = tmp_path / "models.yaml"
    path.write_text(yaml.safe_dump({"models": list(entries)} | top), encoding="utf-8")
    return load_registry(path)


def _code(tmp_path: Path, *entries: dict[str, object], **top: object) -> ErrorCode:
    with pytest.raises(SubledgerError) as caught:
        _load(tmp_path, *entries, **top)
    return caught.value.code


def _check_build_backend_pin() -> None:
    """Tests make no network calls (AGENTS section 6), so the wheel is built with
    `--no-build-isolation --offline` and the build backend is a pinned dev dependency."""
    project = tomllib.loads((_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    pins = [e for e in project["dependency-groups"]["dev"] if e.startswith("hatchling")]
    assert len(pins) == 1
    name, _, version = pins[0].partition("==")
    lock = tomllib.loads((_ROOT / "uv.lock").read_text(encoding="utf-8"))
    assert [p["version"] for p in lock["package"] if p["name"] == name] == [version]


def test_req_010_01_loads_packaged_file(tmp_path: Path) -> None:
    """REQ-010-01: `load_registry()` MUST load the packaged `models.yaml` into `ModelEntry`
    objects, reject unknown keys and duplicate `id`s, and the file MUST be present in an installed
    wheel."""
    registry = load_registry()
    assert registry.entries
    assert all(isinstance(entry, ModelEntry) for entry in registry.entries)

    assert _code(tmp_path, _fields(surprise=1)) is ErrorCode.E_VALIDATION
    assert _code(tmp_path, _fields(), surprise=1) is ErrorCode.E_VALIDATION
    assert _code(tmp_path, _fields(), _fields()) is ErrorCode.E_VALIDATION
    twice = tmp_path / "twice.yaml"
    twice.write_text("models: []\nmodels: []\n", encoding="utf-8")
    with pytest.raises(SubledgerError, match="duplicate key"):
        load_registry(twice)

    _check_build_backend_pin()
    uv = shutil.which("uv")
    assert uv is not None
    # No download: hatchling is locked in the dev group, so this environment builds the wheel.
    build = [
        uv,
        "build",
        "--wheel",
        "--no-build-isolation",
        "--offline",
        "--python",
        sys.executable,
    ]
    done = subprocess.run(
        [*build, "--out-dir", str(tmp_path / "dist"), str(_ROOT)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    (wheel,) = (tmp_path / "dist").glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        assert "subledger/registry/models.yaml" in archive.namelist()


def test_req_010_02_verified_requires_fields() -> None:
    """REQ-010-02: `validate_entry` MUST return `incomplete_verified` for a verified entry that
    lacks `params_total`, `revision`, `verified_on`, a real `licence`, or (for kinds other than
    `rules` and `classical`) `memory_mb`, or, for `source: hf`, that lacks a 40-character hex
    `revision` or a non-empty `file_sha256`."""
    assert validate_entry(ModelEntry.model_validate(_fields())) == []
    lacking: list[dict[str, object]] = [
        {"params_total": None},
        {"revision": None},
        {"verified_on": None},
        {"licence": "unverified"},
        {"memory_mb": {}},
        {"revision": "main"},
        {"revision": "A" * 40},
        {"file_sha256": {}},
    ]
    for change in lacking:
        entry = ModelEntry.model_validate(_fields(**change))
        assert validate_entry(entry) == ["incomplete_verified"], change
    for kind in ("rules", "classical"):
        entry = ModelEntry.model_validate(_fields(kind=kind, memory_mb={}, params_total=0))
        assert validate_entry(entry) == []


def test_req_010_03_nine_billion_total_cap(tmp_path: Path) -> None:
    """REQ-010-03: `load_registry` MUST fail with `E_MODEL_TOO_LARGE` for any entry whose
    `params_total` is above 9,000,000,000, and a test entry with 26,000,000,000 total and
    3,000,000,000 active parameters MUST be refused."""
    moe = _fields(params_total=26_000_000_000, params_active=3_000_000_000)
    assert _code(tmp_path, moe) is ErrorCode.E_MODEL_TOO_LARGE
    assert _code(tmp_path, _fields(params_total=9_000_000_001)) is ErrorCode.E_MODEL_TOO_LARGE
    assert _load(tmp_path, _fields(params_total=9_000_000_000)).entries


def test_req_010_04_unverified_shape(tmp_path: Path) -> None:
    """REQ-010-04: `validate_entry` MUST return `unverified_shape` for an unverified entry that has
    a `params_total` or a licence other than `unverified`."""
    assert validate_entry(ModelEntry.model_validate(_unverified())) == []
    for change in ({"params_total": 5}, {"licence": "Apache-2.0"}):
        entry = ModelEntry.model_validate(_unverified(**change))
        assert validate_entry(entry) == ["unverified_shape"]
    assert _code(tmp_path, _unverified(params_total=5)) is ErrorCode.E_VALIDATION


def test_req_010_05_resolve_for_job_guards(tmp_path: Path) -> None:
    """REQ-010-05: `Registry.resolve_for_job` MUST raise `E_MODEL_UNVERIFIED` for an unverified
    entry and `E_MODEL_UNKNOWN` for an unknown id, each with a hint that says what to do."""
    registry = _load(tmp_path, _fields(), _unverified(id="candidate"))
    assert registry.resolve_for_job("synthetic-model").verified
    for model_id, code in (
        ("candidate", ErrorCode.E_MODEL_UNVERIFIED),
        ("nothing", ErrorCode.E_MODEL_UNKNOWN),
    ):
        with pytest.raises(SubledgerError) as caught:
            registry.resolve_for_job(model_id)
        assert caught.value.code is code
        assert caught.value.hint


def test_req_010_06_models_for_shape(tmp_path: Path) -> None:
    """REQ-010-06: `Registry.models_for(shape)` MUST return only verified entries that list the
    shape, and with `verified_only=False` MUST also return unverified candidates."""
    registry = _load(
        tmp_path,
        _fields(),
        _fields(id="other-shape", shapes=["extract"]),
        _unverified(id="candidate"),
    )
    assert [e.id for e in registry.models_for(Shape.CLASSIFY)] == ["synthetic-model"]
    every = registry.models_for(Shape.CLASSIFY, verified_only=False)
    assert [e.id for e in every] == ["synthetic-model", "candidate"]


def test_req_010_07_ladder_refs_exist(tmp_path: Path) -> None:
    """REQ-010-07: `check_ladders` MUST return an empty list, meaning every non-null `model_ref` in
    the ladders of SPEC-004 exists in the registry."""
    registry = load_registry()
    assert check_ladders(registry) == []
    assert check_ladders(_load(tmp_path, _fields())) == [
        "classical-tfidf-logreg",
        "gte-reranker-modernbert-base",
        "modernbert-base",
        "qwen3-embedding-0.6b",
        "qwen3-reranker-0.6b",
        "qwen3-reranker-4b",
        "qwen3.5-0.8b",
        "qwen3.5-2b",
        "qwen3.5-4b",
    ]
    # The model_ref values of the SPEC-004 section 1.2 table. Classify has a built ladder, and
    # Match declares its rungs (section 1.4a).
    table = {
        "glm-ocr-0.9b",
        "paddleocr-vl",
        "lightonocr-2-1b",
        "qwen3.5-0.8b",
        "qwen3.5-2b",
        "qwen3.5-4b",
        "classical-tfidf-logreg",
        "qwen3-embedding-0.6b",
        "modernbert-base",
        "qwen3-reranker-0.6b",
        "gte-reranker-modernbert-base",
        "qwen3-reranker-4b",
        "classical-lightgbm",
    }
    assert table <= {entry.id for entry in registry.entries}
