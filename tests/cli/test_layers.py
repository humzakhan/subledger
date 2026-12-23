"""What the surfaces may import (SPEC-013 section 1.2)."""

import ast
import sys
from collections.abc import Iterator
from pathlib import Path

_CLI_ALLOWED = ("typer", "click", "subledger.api", "subledger.core", "subledger.cli")
_HEAVY = ("pyarrow", "duckdb", "sklearn", "numpy", "sqlite3")


def _imports(package: Path) -> Iterator[tuple[str, str]]:
    """Every `(file name, imported module)` of a package, at any depth of the code."""
    for path in sorted(package.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                yield from ((path.name, alias.name) for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                yield path.name, node.module


def _under(module: str, prefixes: tuple[str, ...]) -> bool:
    return any(module == prefix or module.startswith(f"{prefix}.") for prefix in prefixes)


def test_req_013_13_no_logic_in_surfaces() -> None:
    """REQ-013-13: Modules under `subledger.cli` MUST import only `typer`, `click`, the standard
    library, `subledger.api` and `subledger.core`; modules under `subledger.api` MUST NOT import
    `typer` or `click`; and neither MUST import `pyarrow`, `duckdb`, `sklearn`, `numpy` or
    `sqlite3`."""
    source = Path(__file__).resolve().parents[2] / "src" / "subledger"
    for file, module in _imports(source / "cli"):
        stdlib = module.split(".")[0] in sys.stdlib_module_names
        assert stdlib or _under(module, _CLI_ALLOWED), (file, module)
        assert not _under(module, _HEAVY), (file, module)
    for file, module in _imports(source / "api"):
        assert not _under(module, ("typer", "click", *_HEAVY)), (file, module)
