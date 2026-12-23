"""The detached `local-cuda` worker: `python -m subledger.backends.local_cuda.worker ...`."""

import sys
from collections.abc import Sequence

from subledger.backends.local_cuda import BACKEND_NAME, METHODS
from subledger.backends.torch_common.worker import run_worker

__all__ = ["main"]


def main(argv: Sequence[str]) -> int:
    return run_worker(argv, backend=BACKEND_NAME, methods=METHODS, device="cuda")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
