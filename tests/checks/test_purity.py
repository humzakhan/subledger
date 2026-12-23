import ast
import os
import random
import time
from pathlib import Path
from typing import NoReturn

import pytest
from pydantic import JsonValue

from subledger.checks import builtin, registry
from subledger.checks.base import CheckContext, Target
from subledger.taskspec.models import TaskSpec

_FORBIDDEN = frozenset(
    ["socket", "http", "urllib", "requests", "random", "secrets", "subprocess", "sqlite3", "time"]
)


def test_req_005_06_no_forbidden_imports_or_clock_calls() -> None:
    """REQ-005-06: Modules under `src/subledger/checks/builtin/` MUST NOT import `socket`,
    `http`, `urllib`, `requests`, `random`, `secrets`, `subprocess`, `sqlite3` or `time`, and
    MUST NOT call `datetime.now`, `datetime.utcnow` or `date.today`."""
    modules = sorted(Path(builtin.__path__[0]).glob("*.py"))
    assert len(modules) > 3
    for path in modules:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                assert not {a.name.split(".")[0] for a in node.names} & _FORBIDDEN, path.name
            elif isinstance(node, ast.ImportFrom):
                assert (node.module or "").split(".")[0] not in _FORBIDDEN, path.name
            elif isinstance(node, ast.Attribute):
                assert node.attr not in {"now", "utcnow", "today"}, path.name


def _raise(*_: object) -> NoReturn:
    raise AssertionError("a check read the clock, randomness or the environment")


class _NoEnviron:
    __getitem__ = get = __iter__ = __contains__ = _raise


def test_req_005_07_deterministic_results(task: TaskSpec) -> None:
    """REQ-005-07: Running any built-in check twice on the same context MUST give equal results,
    and MUST give the same result when `time.time`, `random.random` and `os.environ` are replaced
    by functions that raise."""
    value: dict[str, JsonValue] = {
        "category": "nope",
        "fee": {"amount_minor": 1.5, "currency": "USD"},
    }
    for name in registry.list_checks():
        check = registry.get_check(name)
        ctx = CheckContext(
            target=Target.OUTPUT,
            input={},
            value=value,
            task=task,
            tables={},
            params=check.ParamsModel(),
        )
        first = check().run(ctx)
        assert check().run(ctx) == first
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(time, "time", _raise)
            patch.setattr(random, "random", _raise)
            patch.setattr(os, "environ", _NoEnviron())
            sealed = check().run(ctx)
        assert sealed == first
