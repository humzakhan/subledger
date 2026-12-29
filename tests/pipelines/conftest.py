"""Pipeline files and projects for the pipeline tests. All data is synthetic."""

from collections.abc import Callable
from pathlib import Path

import pytest
import yaml

from tests.cli.conftest import TASK, LockedProject, cli, locked

__all__ = ["TASK", "cli", "document", "locked", "write_pipeline"]


def document(dataset_id: str = "ds_0000000000000000", task: str = TASK) -> dict[str, object]:
    """The composed Classify pipeline: the built-in blocks, wired as `run start` trains."""
    splits = {"train": "rows.rows", "dev": "rows.rows"}
    return {
        "pipeline_version": 1,
        "name": "tag-chain",
        "task": task,
        "steps": {
            "rows": {"uses": "rows.select@1", "config": {"datasets": [dataset_id]}},
            "baselines": {"uses": "train.classify_baselines@1", "in": dict(splits)},
            "model": {"uses": "train.tfidf_logreg@1", "in": dict(splits)},
            "output": {
                "uses": "apply.classifier@1",
                "in": {"rows": "rows.rows", "model": "model.model"},
            },
            "threshold": {
                "uses": "fit.threshold@1",
                "in": {"output": "output.predictions", "dev": "rows.rows"},
            },
            "chain": {
                "uses": "chain.freeze@1",
                "in": {
                    "output": "output.predictions",
                    "threshold": "threshold.threshold",
                    "baselines": "baselines.models",
                },
            },
        },
    }


def write_pipeline(root: Path, content: dict[str, object]) -> Path:
    path = root / "pipeline.yaml"
    path.write_text(yaml.safe_dump(content, sort_keys=False), "utf-8")
    return path


@pytest.fixture
def composed(locked: Callable[..., LockedProject]) -> Callable[..., tuple[LockedProject, str]]:
    """Run the composed pipeline on a new locked project. Returns the project and the run id."""

    def build(**project: object) -> tuple[LockedProject, str]:
        made = locked(**project)
        path = write_pipeline(made.root, document(made.dataset_id))
        result = made.run("pipeline", "run", "--file", str(path))
        assert result.code == 0, result.stdout
        return made, result.envelope["data"]["run_id"]

    return build
