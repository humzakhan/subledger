"""A synthetic plugin for tests: two blocks, a predictor and a writer of installed packages.

The tests copy this whole file into a small package on `sys.path`, so it imports only what a
real plugin may import.
"""

import json
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from subledger.backends.base import (
    DECISION_FILE,
    MANIFEST_FILE,
    ArtifactFile,
    ArtifactManifest,
    Predictor,
)
from subledger.core.ids import canonical_json, sha256_file
from subledger.core.types import JsonValue
from subledger.pipelines.types import (
    MODEL,
    PREDICTIONS,
    ROWS,
    Block,
    BlockContext,
    BlockDescriptor,
    ModelValue,
    NoConfig,
    Port,
    Table,
    expect,
)
from subledger.shapes.enums import Shape

__all__ = [
    "PREDICTOR",
    "SOFTEN",
    "TRAIN",
    "SoftenConfig",
    "install_fake",
    "load_constant",
    "write_package",
]

PREDICTOR: Final = "fake-constant"
_MODEL_FILE: Final = "constant.json"


class SoftenConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    percent: StrictInt = Field(default=90, ge=1, le=100)


def _soften(
    config: BaseModel,
    _models: Mapping[str, Predictor],
    table: Sequence[Mapping[str, JsonValue]],
) -> list[dict[str, JsonValue]]:
    assert isinstance(config, SoftenConfig)  # noqa: S101 - the config model of this block
    return [
        {
            "label": row["label"],
            "confidence": float(str(row["confidence"])) * config.percent / 100,
        }
        for row in table
    ]


SOFTEN: Final = Block(
    BlockDescriptor(
        name="fake.soften",
        version=1,
        summary="Synthetic: lower each confidence.",
        shapes=[Shape.CLASSIFY],
        inputs={"predictions": Port(accepts=[PREDICTIONS], use="apply")},
        outputs={"predictions": PREDICTIONS},
        config_model=SoftenConfig,
        phase="apply",
        runs_as="inline",
        determinism="exact",
        whole_batch=False,
        source="builtin",  # a claim that the core must overwrite
    ),
    apply=_soften,
)


class _Constant:
    def __init__(self, manifest: ArtifactManifest, label: str) -> None:
        self.manifest = manifest
        self._label = label

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        return [{"label": self._label, "confidence": 0.5} for _ in inputs]


def load_constant(artifact_dir: Path, manifest: ArtifactManifest) -> Predictor:
    """The loader of the predictor `fake-constant`."""
    content = json.loads((artifact_dir / _MODEL_FILE).read_text(encoding="utf-8"))
    return _Constant(manifest, str(content["label"]))


def _train(
    context: BlockContext, _config: BaseModel, inputs: Mapping[str, object]
) -> dict[str, object]:
    """The most common train label, as a model with its own predictor."""
    train = expect(inputs, "train", Table)
    [(label, _)] = Counter(str(record.label) for record in train.records).most_common(1)
    directory = context.out_dir.parent / context.step
    directory.mkdir(parents=True)
    (directory / _MODEL_FILE).write_bytes(canonical_json({"label": label}))
    (directory / DECISION_FILE).write_bytes(
        canonical_json(
            {
                "threshold": 0.5,
                "max_accepted_error": context.max_accepted_error,
                "n_dev": 0,
                "dev_accepted": 0,
                "dev_errors": 0,
            }
        )
    )
    files = [
        ArtifactFile(
            path=name,
            sha256=sha256_file(directory / name),
            bytes=(directory / name).stat().st_size,
        )
        for name in (_MODEL_FILE, DECISION_FILE)
    ]
    manifest = ArtifactManifest(
        format_version=1,
        files=files,
        base_model=PREDICTOR,
        method=PREDICTOR,
        adapter_format="json",
        predictor=PREDICTOR,
        label_field=context.label_field,
        labels=list(context.labels),
        trained_on={
            "dataset_hash": context.dataset_hash,
            "n_train": len(train.records),
            "n_dev": 0,
            "dev_correct": 0,
        },
    )
    (directory / MANIFEST_FILE).write_bytes(canonical_json(manifest.model_dump(mode="json")))
    return {"model": ModelValue(context.step, directory)}


TRAIN: Final = Block(
    BlockDescriptor(
        name="fake.constant",
        version=1,
        summary="Synthetic: a model that always answers the most common train label.",
        shapes=[Shape.CLASSIFY],
        inputs={"train": Port(accepts=[ROWS], use="fit")},
        outputs={"model": MODEL},
        config_model=NoConfig,
        phase="fit",
        runs_as="inline",
        determinism="exact",
        whole_batch=False,
        source="plugin",
    ),
    run=_train,
)


def write_package(  # noqa: PLR0913 - the parts of one distribution
    root: Path,
    name: str,
    *,
    entries: Mapping[str, Mapping[str, str]],
    modules: Mapping[str, str],
    version: str = "1.0",
    listed: bool = True,
) -> None:
    """Write an installed distribution into `root`: modules, metadata, entry points, RECORD.

    `modules` maps a path under `root` to its text. `listed=False` leaves the modules out of
    RECORD, as an editable install does.
    """
    info = f"{name}-{version}.dist-info"
    points = "".join(
        f"[{group}]\n" + "".join(f"{key} = {value}\n" for key, value in found.items())
        for group, found in entries.items()
    )
    files = {
        f"{info}/METADATA": f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n",
        f"{info}/entry_points.txt": points,
    }
    record = [*files, *(modules if listed else ()), f"{info}/RECORD"]
    files[f"{info}/RECORD"] = "".join(f"{path},,\n" for path in record)
    for path, text in {**files, **modules}.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")


def install_fake(root: Path, *, listed: bool = True) -> None:
    """Install this file into `root` as the package `fake_plugin`, with a data file."""
    module = "fake_plugin.blocks"
    write_package(
        root,
        "fake_plugin",
        entries={
            "subledger.blocks": {
                "fake.soften@1": f"{module}:SOFTEN",
                "fake.constant@1": f"{module}:TRAIN",
            },
            "subledger.predictors": {PREDICTOR: f"{module}:load_constant"},
        },
        modules={
            "fake_plugin/__init__.py": "",
            "fake_plugin/blocks.py": Path(__file__).read_text(encoding="utf-8"),
            "fake_plugin/data.txt": "synthetic",
        },
        listed=listed,
    )
