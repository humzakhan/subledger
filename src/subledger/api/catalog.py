"""`FEATURES`, and `COMMANDS`: every command as data (SPEC-013 section 1.3).

`COMMANDS` is built from the feature modules (REQ-001-44) and is the single source: the CLI tree
and `commands --json` are both generated from it. It lives in `api` so that `meta.commands` can
return it (`api` must not import `cli`).
"""

from typing import Final

from subledger.api.features import (
    data,
    hardware,
    improve,
    jobs,
    meta,
    pipelines,
    planning,
    presets,
    project,
    promotion,
    replay,
)
from subledger.api.features.common import compose_commands
from subledger.api.models import ArgSpec

__all__ = ["COMMANDS", "FEATURES", "arg_dest"]

# The order of this list is the order of `OPERATIONS`, `COMMANDS` and `TOOLS`.
FEATURES: Final = (
    project.FEATURE,
    data.FEATURE,
    planning.FEATURE,
    replay.FEATURE,
    improve.FEATURE,
    promotion.FEATURE,
    jobs.FEATURE,
    hardware.FEATURE,
    presets.FEATURE,
    pipelines.FEATURE,
    meta.FEATURE,
)

COMMANDS: Final = compose_commands(FEATURES)


def arg_dest(arg: ArgSpec) -> str:
    """Return the request field that an argument or option fills."""
    return arg.name.lstrip("-").replace("-", "_").lower()
