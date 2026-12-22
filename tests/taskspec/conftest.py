"""Helpers that write a changed copy of the synthetic example task."""

from collections.abc import Callable
from pathlib import Path
from typing import cast

import pytest
import yaml
from pydantic import JsonValue

EXAMPLE = Path(__file__).parent / "fixtures" / "classify-expense" / "task.yaml"

type Spec = dict[str, JsonValue]
type WriteTask = Callable[[Spec], Path]


@pytest.fixture
def example() -> Spec:
    # cast: the fixture file is a YAML mapping with string keys
    return cast("Spec", yaml.safe_load(EXAMPLE.read_text(encoding="utf-8")))


@pytest.fixture
def write_task(tmp_path: Path) -> WriteTask:
    def write(spec: Spec) -> Path:
        path = tmp_path / "classify-expense" / "task.yaml"
        path.parent.mkdir(exist_ok=True)
        path.write_text(yaml.safe_dump(spec, sort_keys=False), encoding="utf-8", newline="\n")
        return path

    return write
