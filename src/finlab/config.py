"""Bounded, strict YAML configuration; relative paths use the config directory."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError

from finlab.contracts import ContractModel, SourceKind
from finlab.errors import FinlabError


class RuntimeConfig(ContractModel):
    profile: Literal["fictional_development", "private_local"] = "fictional_development"


class StorageConfig(ContractModel):
    mode: Literal["directory", "external_volume"] = "directory"
    root: Path
    binding_file: Path
    mount_root: Path | None = None
    expected_volume_id: str | None = None
    expected_dataset_id: str | None = None
    operator_record: Path | None = None


class SourceConfig(ContractModel):
    source_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
    path: Path
    kind: SourceKind
    permission_record: Path
    recursive: bool = False


class Limits(ContractModel):
    max_pdf_bytes: int = Field(default=26_214_400, gt=0)
    max_pages: int = Field(default=100, gt=0)
    max_page_pixels: int = Field(default=20_000_000, gt=0)
    max_words_per_page: int = Field(default=20_000, gt=0)
    max_cells_per_page: int = Field(default=20_000, gt=0)
    max_worker_seconds: int = Field(default=120, gt=0)
    max_worker_memory_bytes: int = Field(default=2_147_483_648, gt=0)
    max_worker_tasks: int = Field(default=64, gt=0)
    max_worker_open_files: int = Field(default=256, ge=32)
    max_worker_output_bytes: int = Field(default=134_217_728, gt=0)
    max_rows_per_account_for_scoring: int = Field(default=1000, gt=0)
    max_pending_tasks: Literal[1] = 1
    workers: Literal[1] = 1
    native_threads: Literal[1] = 1


class IntakeConfig(ContractModel):
    native_backend: Literal["pdfplumber"] = "pdfplumber"
    ocr_backend: Literal["disabled", "docling"] = "disabled"
    ocr_artifacts_subdir: str = Field(default="models/docling",
        pattern=r"^models/[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
    ocr_manifest_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")


class NormalizationConfig(ContractModel):
    ruleset_version: Literal["1"] = "1"
    currency_snapshot: Path


class LoggingConfig(ContractModel):
    include_source_paths: Literal[False] = False


class AppConfig(ContractModel):
    config_version: Literal["1"] = "1"
    runtime: RuntimeConfig = Field(default_factory=RuntimeConfig)
    storage: StorageConfig
    sources: list[SourceConfig] = Field(default_factory=list)
    limits: Limits = Field(default_factory=Limits)
    intake: IntakeConfig = Field(default_factory=IntakeConfig)
    normalization: NormalizationConfig
    logging: LoggingConfig = Field(default_factory=LoggingConfig)

    def source(self, source_id: str) -> SourceConfig:
        for source in self.sources:
            if source.source_id == source_id:
                return source
        raise FinlabError("unknown_source", "Source ID is not configured.", exit_code=2)


def load_config(path: Path) -> AppConfig:
    """No YAML variable/shell expansion; guards own subsequent symlink checks."""
    import yaml

    path = Path(os.path.abspath(path.expanduser()))
    try:
        with path.open("rb") as stream:
            payload = stream.read(1_048_577)
        if len(payload) > 1_048_576:
            raise FinlabError("invalid_config", "Configuration exceeds size limit.", exit_code=2)
        config = AppConfig.model_validate(yaml.safe_load(payload))
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError) as exc:
        raise FinlabError("invalid_config", "Cannot read a valid configuration.", exit_code=2) from exc

    def resolve(value: Path | None) -> Path | None:
        if value is None:
            return None
        # Normalize lexical '.'/'..' without resolving filesystem symlinks.
        # The descriptor-based storage/source guards still reject symlink hops.
        return Path(os.path.abspath(value if value.is_absolute() else path.parent / value))

    storage = config.storage.model_copy(update={
        name: resolve(getattr(config.storage, name))
        for name in ("root", "binding_file", "mount_root", "operator_record")
    })
    sources = [source.model_copy(update={
        "path": resolve(source.path), "permission_record": resolve(source.permission_record)
    }) for source in config.sources]
    if len({source.source_id for source in sources}) != len(sources):
        raise FinlabError("invalid_config", "Source IDs must be unique.", exit_code=2)
    normalization = config.normalization.model_copy(update={
        "currency_snapshot": resolve(config.normalization.currency_snapshot)
    })
    return config.model_copy(update={
        "storage": storage, "sources": sources, "normalization": normalization
    })
