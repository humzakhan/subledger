"""Look up shape descriptors (SPEC-004 section 1.1). Classify and Match exist."""

from typing import Final

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.shapes.classify import CLASSIFY_DESCRIPTOR
from subledger.shapes.descriptors import ShapeDescriptor
from subledger.shapes.enums import Shape
from subledger.shapes.match import MATCH_DESCRIPTOR

__all__ = ["get_descriptor", "require_implemented"]

_DESCRIPTORS: Final = {Shape.CLASSIFY: CLASSIFY_DESCRIPTOR, Shape.MATCH: MATCH_DESCRIPTOR}


def _not_implemented(shape: Shape) -> SubledgerError:
    return SubledgerError(
        ErrorCode.E_SHAPE_NOT_IMPLEMENTED,
        f"Shape {shape.value} is not implemented (implemented_in: later).",
    )


def get_descriptor(shape: Shape, plugin: str | None = None) -> ShapeDescriptor:
    """Return the descriptor of a shape whose tasks load, else raise `E_SHAPE_NOT_IMPLEMENTED`.

    `plugin` is unused until the plugin hook exists (REQ-004-09, M1).
    """
    found = _DESCRIPTORS.get(shape)
    if found is None:
        raise _not_implemented(shape)
    return found


def require_implemented(shape: Shape) -> ShapeDescriptor:
    """Return the descriptor of a shape that can run, which is one with a recipe (REQ-004-04).

    A Match task loads, imports and carves, but has no recipe yet.
    """
    descriptor = get_descriptor(shape)
    if descriptor.recipe is None:
        raise _not_implemented(shape)
    return descriptor
