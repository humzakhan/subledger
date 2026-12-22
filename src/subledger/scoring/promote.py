"""`model promote` in M0: the precedence table of SPEC-007 section 1.6, which always refuses."""

from typing import TYPE_CHECKING, TextIO

from subledger.scoring.models import Champion

if TYPE_CHECKING:
    from subledger.storage.project import Project

__all__ = ["promote"]


def promote(project: "Project", task: str, run_id: str, *, tty: TextIO | None = None) -> Champion:
    """Raise the first refusal that applies. M0 never writes a champion or reads a terminal.

    `tty` is a private test seam for M1; the CLI and API do not expose it.
    """
    raise NotImplementedError
