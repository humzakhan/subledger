"""REQ-009-21: the conformance suite, run by backend name over every backend under test.

A new backend adds one `BackendConformance` subclass to `SUITES`.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar

import pytest

from subledger.backends.conformance import CONFORMANCE_CASES, WORKER_GROUP, BackendConformance


class FakeConformance(BackendConformance):
    backend_name: ClassVar[str] = "fake"
    method: ClassVar[str] = "fake"


class LocalCpuConformance(BackendConformance):
    backend_name: ClassVar[str] = "local-cpu"
    method: ClassVar[str] = "tfidf_logreg"


SUITES: dict[str, type[BackendConformance]] = {
    "fake": FakeConformance,
    "local-cpu": LocalCpuConformance,
}
# The `local-cpu` cases start workers; the fake ones start none.
_BACKENDS = ["fake", pytest.param("local-cpu", marks=pytest.mark.xdist_group(WORKER_GROUP))]


@pytest.mark.parametrize("case", CONFORMANCE_CASES)
@pytest.mark.parametrize("backend_name", _BACKENDS)
def test_req_009_21_fake_and_local_cpu_pass_suite(
    backend_name: str, case: str, tmp_path: Path
) -> None:
    """REQ-009-21: `BackendConformance` MUST define tests C-01 to C-13 as in section 1.5, and both
    `FakeBackend` and `LocalCpuBackend` MUST pass all of them."""
    defined = {name.split("_")[2] for name in CONFORMANCE_CASES}
    assert {f"{number:02d}" for number in range(1, 14)} <= defined
    getattr(SUITES[backend_name](), case)(tmp_path)


def test_req_009_21_unknown_backend_fails_the_suite(tmp_path: Path) -> None:
    """REQ-009-21, SPEC-009 1.5 suite rules: an unknown backend name fails; it never skips."""

    class Misspelled(FakeConformance):
        backend_name: ClassVar[str] = "fkae"

    for case in CONFORMANCE_CASES:
        with pytest.raises((AssertionError, pytest.skip.Exception)) as caught:
            getattr(Misspelled(), case)(tmp_path)
        assert caught.type is AssertionError, case


def test_req_009_21_params_override_removes_keys(tmp_path: Path) -> None:
    """REQ-009-21, SPEC-009 1.5 suite rules: `params` may add, replace or remove default keys."""

    class Overridden(FakeConformance):
        params: ClassVar[Mapping[str, bool | int | str | None]] = {
            "payee_field": None,
            "label_field": "other",
            "extra": 1,
        }

    suite = Overridden()
    suite.allowed_root = tmp_path
    params = suite.make_job_spec(tmp_path).params
    assert "payee_field" not in params
    assert (params["label_field"], params["extra"]) == ("other", 1)
