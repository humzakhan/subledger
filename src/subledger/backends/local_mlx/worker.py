"""The detached `local-mlx` worker: `python -m subledger.backends.local_mlx.worker ...`."""

import sys
from collections.abc import Sequence
from pathlib import Path

from subledger.backends.local_mlx import BACKEND_NAME, mlx_methods
from subledger.backends.local_mlx.lineage import write_device
from subledger.backends.local_mlx.runtime import AppleMlxRuntime, MlxRuntime
from subledger.backends.torch_common.backend import job_directory
from subledger.backends.torch_common.worker import run_worker

__all__ = ["main"]


def main(argv: Sequence[str], *, runtime: MlxRuntime | None = None) -> int:
    runtime = AppleMlxRuntime() if runtime is None else runtime
    write_device(job_directory(Path(argv[0]), BACKEND_NAME, argv[1]), runtime.device())
    return run_worker(argv, backend=BACKEND_NAME, methods=mlx_methods(runtime), device="mps")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
