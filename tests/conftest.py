"""Shared test setup: a clean environment for every test and the `e2e` and `slow` markers."""

from collections.abc import Iterator
from pathlib import Path

import pytest


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "e2e: end-to-end synthetic flow, labelled smoke")
    config.addinivalue_line("markers", "slow: slow tests, run in their own job")


@pytest.fixture(autouse=True)
def _clean_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    home = tmp_path / "home"
    protected = tmp_path / "protected"
    home.mkdir()
    protected.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("SUBLEDGER_PROTECTED_HOME", str(protected))
    for name in ("SUBLEDGER_AGENT", "SUBLEDGER_PROJECT", "SUBLEDGER_JSON"):
        monkeypatch.delenv(name, raising=False)
    yield
