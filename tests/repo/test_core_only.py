"""REQ-001-01: a core-only install imports subledger and declares exactly the SPEC-001 packages."""

import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Literal lists from SPEC-001 section 1.2.
CORE = [
    "pydantic>=2.7",
    "pyyaml>=6",
    "typer>=0.12",
    "jsonschema>=4.21",
    "duckdb>=1.0",
    "pyarrow>=16",
    "numpy>=1.26",
    "safetensors>=0.4",
    "platformdirs>=4",
]
TRAIN = ["scikit-learn>=1.10"]
MCP = ["mcp>=2.4,<3"]
_NOT_MACOS = "; sys_platform != 'darwin'"
CUDA = [
    f"{name}{_NOT_MACOS}"
    for name in (
        "torch>=2.16",
        "transformers>=5.27",
        "peft>=0.22",
        "accelerate>=1.16",
        "bitsandbytes>=0.51",
    )
]
_MACOS = "; sys_platform == 'darwin' and platform_machine == 'arm64'"
MLX = [
    f"{name}{_MACOS}" for name in ("mlx>=0.33", "mlx-lm>=0.32", "torch>=2.16", "transformers>=5.27")
]
DEV = [
    "pytest>=8",
    "pytest-cov",
    "pytest-xdist>=3.9",
    "ruff",
    "pyright",
    "import-linter>=2",
    "types-PyYAML",
    "types-jsonschema",
    "hatchling==1.33.0",
]

BLOCK_AND_IMPORT = """
import sys

BLOCKED = ("torch", "transformers", "mlx", "sklearn")


class Blocker:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in BLOCKED:
            raise ImportError("blocked: " + name)
        return None


sys.meta_path.insert(0, Blocker())
import subledger
import subledger.core
import subledger.jobs.budget

loaded = [name for name in sys.modules if name.split(".")[0] in BLOCKED]
assert not loaded, loaded
print(subledger.__version__)
"""


def test_req_001_01_import_without_ml_packages() -> None:
    """REQ-001-01: import subledger with torch, transformers, mlx and sklearn unimportable."""
    done = subprocess.run(
        [sys.executable, "-c", BLOCK_AND_IMPORT],
        capture_output=True,
        text=True,
        check=False,
        cwd=ROOT,
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "0.1.0.dev0"

    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert project["project"]["dependencies"] == CORE
    assert project["project"]["optional-dependencies"] == {
        "train": TRAIN,
        "mcp": MCP,
        "cuda": CUDA,
        "mlx": MLX,
    }
    assert project["dependency-groups"] == {"dev": DEV}
    names = {entry.split(">")[0].lower() for entry in project["project"]["dependencies"]}
    assert not names & {"torch", "transformers", "mlx", "sentence-transformers"}
