"""`preset list`: the recipes and what this machine can train."""

import json
from pathlib import Path

import pytest

from subledger.api.registry import invoke
from subledger.storage.project import Project

_RECIPES = [
    "business-or-personal",
    "capitalise-or-expense",
    "sales-tax-code",
    "transaction-categorisation",
]
_QWEN = ["qwen3.5-0.8b", "qwen3.5-2b", "qwen3.5-4b"]


def _machine(accelerator: str, *, ram_mb: int = 16384, vram_mb: int | None = None) -> str:
    return json.dumps(
        {
            "os": "darwin" if accelerator == "mlx" else "linux",
            "arch": "arm64",
            "accelerator": accelerator,
            "accelerator_ready": True,
            "cpu_cores": 8,
            "ram_mb": ram_mb,
            "ram_known": True,
            "vram_mb": vram_mb,
        }
    )


def test_req_014_17_trainable_on_this_machine(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-014-17: `preset list` returns each recipe with the rungs this machine can train and a
    reason for each rung it cannot, from the registry and the hardware profile, without reading
    project data."""

    def refuse(*_args: object) -> None:
        pytest.fail("preset list opened a project")

    monkeypatch.setattr(Project, "open", refuse)
    monkeypatch.chdir(tmp_path)

    def listed(machine: str) -> dict[str, tuple[bool, str | None]]:
        monkeypatch.setenv("SUBLEDGER_HARDWARE", machine)
        envelope = invoke("preset.list", {})
        assert envelope.ok, envelope.errors
        data = json.loads(envelope.model_dump_json())["data"]
        assert [preset["id"] for preset in data["presets"]] == _RECIPES
        assert data["custom"]["metric_tolerance_bp"] == 100
        rungs = data["presets"][0]["rungs"]
        assert all(preset["rungs"] == rungs for preset in data["presets"])
        for rung in rungs:
            assert rung["trainable"] is (rung["reason"] is None)
        return {r["model_id"] or r["kind"]: (r["trainable"], r["reason"]) for r in rungs}

    def trainable(found: dict[str, tuple[bool, str | None]]) -> set[str]:
        return {name for name, (ok, _) in found.items() if ok}

    cheap = {"baseline", "rules", "classical-tfidf-logreg"}
    gpu = {"qwen3-embedding-0.6b", *_QWEN}
    assert trainable(listed(_machine("cpu"))) == cheap
    assert trainable(listed(_machine("cuda", vram_mb=12288))) == cheap | gpu

    mac = listed(_machine("mlx"))  # MLX has no 4-bit QLoRA path for the 4B model
    assert trainable(mac) == cheap | gpu - {"qwen3.5-4b"}
    assert "0.8B and 2B" in str(mac["qwen3.5-4b"][1])
    assert "not available" in str(mac["reranker"][1]).lower()

    small = listed(_machine("cuda", vram_mb=1024))
    assert "MB" in str(small["qwen3.5-0.8b"][1])
    not_ready = _machine("mlx").replace('"accelerator_ready": true', '"accelerator_ready": false')
    assert "mlx" in str(listed(not_ready)["qwen3.5-0.8b"][1])
