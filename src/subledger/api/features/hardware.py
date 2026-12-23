"""Hardware and models: `model list`, `model fetch`, `hardware show` (SPEC-013 section 1.11)."""

from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from subledger.api.features.common import (
    Feature,
    Operation,
    argument,
    command,
    flag,
    operation,
    tool,
)
from subledger.api.models import CommandSpec
from subledger.core.operation import OpResult
from subledger.hardware.detect import detect_hardware
from subledger.hardware.profile import HardwareProfile
from subledger.registry.fetch import fetch_model
from subledger.registry.loader import load_registry
from subledger.registry.models import ModelEntry

__all__ = ["FEATURE"]


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    project: Path | None = None  # every command takes it; nothing here belongs to a project


class _ModelListRequest(_Request):
    all: bool = False


class _ModelFetchRequest(_Request):
    id: str


class _ModelList(BaseModel):
    models: list[ModelEntry]


class _ModelFetchResult(BaseModel):
    model_id: str
    downloaded: int  # files; no path, because an MCP result must not hold the home directory


def _list_models(request: _ModelListRequest) -> OpResult[BaseModel]:
    entries = load_registry().entries
    return OpResult(data=_ModelList(models=[e for e in entries if request.all or e.verified]))


def _fetch_model(request: _ModelFetchRequest) -> OpResult[BaseModel]:
    done = fetch_model(load_registry(), request.id)
    return OpResult(data=_ModelFetchResult(model_id=done.model_id, downloaded=done.downloaded))


def _show_hardware(_request: _Request) -> OpResult[BaseModel]:
    return OpResult(data=detect_hardware())


def _operations(_commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return (
        operation("model.list", _ModelListRequest, _ModelList, _list_models),
        operation(
            "model.fetch", _ModelFetchRequest, _ModelFetchResult, _fetch_model, mutating=True
        ),
        operation("hardware.show", _Request, HardwareProfile, _show_hardware),
    )


FEATURE = Feature(
    operations=_operations,
    commands=(
        command(
            "model list",
            "model.list",
            "List the verified models of the registry.",
            "model-list",
            args=(flag("--all", "Also list the unverified candidates."),),
        ),
        command(
            "model fetch",
            "model.fetch",
            "Download a verified model at its pinned revision and check every file. The only "
            "command that downloads weights.",
            "model-fetch-result",
            args=(argument("ID", "str", "Model id from `model list`."),),
            mutating=True,
            errors=(3, 7),
        ),
        command(
            "hardware show",
            "hardware.show",
            "Show the accelerator, CPU cores and memory of this machine.",
            "hardware-profile",
        ),
    ),
    # No output type is a bare name until `schema` serves these types (SPEC-013 REQ-013-12).
    tools=(
        tool(
            "model_list",
            "model.list",
            "model list",
            "{all?, project?}",
            "ModelList object",
            "List the models of the registry. Verified models only unless `all` is true.",
            milestone="M1",
        ),
        tool(
            "model_fetch",
            "model.fetch",
            "model fetch",
            "{id, project?}",
            "ModelFetchResult object",
            "Download a verified model at its pinned revision and check every file. Sends no "
            "project data.",
            milestone="M1",
        ),
        tool(
            "hardware_show",
            "hardware.show",
            "hardware show",
            "{project?}",
            "HardwareProfile object",
            "Return the accelerator, CPU cores and memory of this machine.",
            milestone="M1",
        ),
    ),
)
