"""Lazy imports of the optional ML libraries, offline by construction (REQ-009-35)."""

import importlib
import os
from typing import Any, Final

__all__ = ["OFFLINE_ENV", "Dynamic", "load_ml"]

# torch, transformers and peft are optional and only partly typed, so their objects are dynamic.
type Dynamic = Any  # the one `Any` of the torch backends, for the reason above

# Set before a hub library is imported: they read these once, at import.
OFFLINE_ENV: Final = {
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1",
    "HF_HUB_DISABLE_TELEMETRY": "1",
    "TOKENIZERS_PARALLELISM": "false",
    # transformers would otherwise fetch GPU kernel code from the Hub and run it at model load.
    "USE_HUB_KERNELS": "NO",
}


def load_ml(name: str) -> Dynamic:
    """Import an optional ML module with hub access switched off."""
    os.environ.update(OFFLINE_ENV)
    return importlib.import_module(name)
