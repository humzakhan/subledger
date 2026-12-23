"""The GPU, driver and MLX cache cap of a `local-mlx` job (REQ-009-36, REQ-009-37).

`torch_common` names a GPU only for CUDA. So the MLX worker writes `device.json` into the job
directory, and `fetch_artifacts` puts its values into the artifact manifest.
"""

from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict, ValidationError

from subledger.core import ErrorCode, SubledgerError, atomic_write_bytes, canonical_json

__all__ = ["DEVICE_FILE", "DeviceRecord", "read_device", "write_device"]

DEVICE_FILE: Final = "device.json"


class DeviceRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    gpu_name: str
    driver_version: str
    cache_limit_bytes: int | None = None  # None for a job that ran without the cap


def write_device(job_dir: Path, record: DeviceRecord) -> None:
    atomic_write_bytes(job_dir / DEVICE_FILE, canonical_json(record.model_dump(mode="json")))


def read_device(job_dir: Path) -> DeviceRecord:
    try:
        return DeviceRecord.model_validate_json((job_dir / DEVICE_FILE).read_bytes())
    except (OSError, ValidationError) as err:
        raise SubledgerError(
            ErrorCode.E_CHECK_FAILED, "The job recorded no GPU.", "Train again."
        ) from err
