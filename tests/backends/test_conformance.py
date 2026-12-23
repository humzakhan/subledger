"""REQ-009-21: the conformance suite, run by backend name over every backend under test.

A new backend adds one `BackendConformance` subclass to `SUITES`.
"""

from pathlib import Path
from typing import ClassVar, override

import pytest

from subledger.backends import BackendProtocol
from subledger.backends.conformance import BackendConformance
from subledger.testing.fake_backend import make_fake_backend


class FakeConformance(BackendConformance):
    backend_name: ClassVar[str] = "fake"
    method: ClassVar[str] = "fake"

    @override
    def make_backend(self, tmp_path: Path) -> BackendProtocol:
        return make_fake_backend(self.allowed_root)


class LocalCpuConformance(BackendConformance):
    backend_name: ClassVar[str] = "local-cpu"
    method: ClassVar[str] = "tfidf_logreg"


SUITES: dict[str, type[BackendConformance]] = {
    "fake": FakeConformance,
    "local-cpu": LocalCpuConformance,
}
CHECKS = sorted(name for name in vars(BackendConformance) if name.startswith("test_conf_"))


@pytest.mark.parametrize("check", CHECKS)
@pytest.mark.parametrize("backend_name", sorted(SUITES))
def test_req_009_21_fake_and_local_cpu_pass_suite(
    backend_name: str, check: str, tmp_path: Path
) -> None:
    """REQ-009-21: `BackendConformance` MUST define tests C-01 to C-13 as in section 1.5, and both
    `FakeBackend` and `LocalCpuBackend` MUST pass all of them."""
    defined = {name.split("_")[2] for name in CHECKS}
    assert {f"{number:02d}" for number in range(1, 14)} <= defined
    getattr(SUITES[backend_name](), check)(tmp_path)
