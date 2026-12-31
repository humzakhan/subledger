"""The CLI and locked-project fixtures of the CLI tests. All data is synthetic."""

from tests.cli.conftest import cli, locked
from tests.replay.conftest import months_project
from tests.surfaces.conftest import serve

__all__ = ["cli", "locked", "months_project", "serve"]
