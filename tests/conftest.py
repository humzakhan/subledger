"""Shared test setup: a clean environment for every test and the `e2e`, `slow` and `gpu` markers."""

import sys
from pathlib import Path

import pytest


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "e2e: end-to-end synthetic flow, labelled smoke")
    config.addinivalue_line("markers", "slow: slow tests, run in their own job")
    config.addinivalue_line(
        "markers", "gpu: needs a CUDA or MLX device; `tools.check` runs it only with --gpu"
    )


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Keep the `gpu` tests in one group: one device runs one test at a time."""
    for item in items:
        if item.get_closest_marker("gpu") is not None:
            item.add_marker(pytest.mark.xdist_group("gpu"))


@pytest.fixture(autouse=True)
def _clean_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "home"
    protected = tmp_path / "protected"
    home.mkdir()
    protected.mkdir()
    monkeypatch.setenv("HOME", str(home))
    if sys.platform == "win32":  # the binding records live under %LOCALAPPDATA%
        local = str(tmp_path / "localappdata")
        monkeypatch.setenv("LOCALAPPDATA", local)
        monkeypatch.setenv("WIN_PD_OVERRIDE_LOCAL_APPDATA", local)  # platformdirs reads this
    monkeypatch.setenv("SUBLEDGER_PROTECTED_HOME", str(protected))
    for name in ("SUBLEDGER_AGENT", "SUBLEDGER_PROJECT", "SUBLEDGER_JSON", "XDG_DATA_HOME"):
        monkeypatch.delenv(name, raising=False)
