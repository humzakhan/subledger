"""REQ-001-44: operations, commands and tools are composed from the feature modules."""

import importlib
import pkgutil
from dataclasses import replace

import pytest

from subledger.api import features
from subledger.api.catalog import COMMANDS, FEATURES
from subledger.api.features.common import compose_commands, compose_operations, compose_tools
from subledger.api.registry import OPERATIONS
from subledger.surfaces.mcp_manifest import TOOLS


def test_req_001_44_features_compose_without_duplicates() -> None:
    """REQ-001-44: Each feature MUST register its operations, commands and MCP tools in its own
    module under `subledger.api.features`, and `OPERATIONS`, `COMMANDS` and `TOOLS` MUST be built
    from those modules and MUST refuse a duplicate name."""
    modules = [m.name for m in pkgutil.iter_modules(features.__path__) if m.name != "common"]
    registered = [
        importlib.import_module(f"{features.__name__}.{name}").FEATURE for name in modules
    ]
    assert {"jobs", "hardware", "data", "promotion", "presets", "planning"} <= set(modules)
    assert sorted(map(id, registered)) == sorted(map(id, FEATURES))

    assert list(OPERATIONS) == [name for f in FEATURES for name, _ in f.operations(COMMANDS)]
    assert [c.path for c in COMMANDS] == [c.path for f in FEATURES for c in f.commands]
    assert {t.name for t in TOOLS} == {t.name for f in FEATURES for t in f.tools}

    # A second feature with one name of the first is refused, for each of the three tables.
    first = FEATURES[0]
    with pytest.raises(ValueError, match=r"duplicate operation: project\.init"):
        compose_operations((first, replace(first, commands=(), tools=())), COMMANDS)
    with pytest.raises(ValueError, match="duplicate command: project init"):
        compose_commands((first, replace(first, tools=())))
    with pytest.raises(ValueError, match="duplicate tool: project_init"):
        compose_tools((first, replace(first, commands=())))
