"""Look up shape descriptors (SPEC-004 section 1.1). M0 has Classify only."""

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.shapes.classify import CLASSIFY_DESCRIPTOR
from subledger.shapes.descriptors import ShapeDescriptor
from subledger.shapes.enums import Shape

__all__ = ["get_descriptor", "require_implemented"]


def get_descriptor(shape: Shape, plugin: str | None = None) -> ShapeDescriptor:
    """Return the descriptor of a built shape, else raise `E_SHAPE_NOT_IMPLEMENTED`.

    `plugin` is unused until the plugin hook exists (REQ-004-09, M1).
    """
    if shape is Shape.CLASSIFY:
        return CLASSIFY_DESCRIPTOR
    raise SubledgerError(
        ErrorCode.E_SHAPE_NOT_IMPLEMENTED,
        f"Shape {shape.value} is not implemented (implemented_in: later).",
    )


def require_implemented(shape: Shape) -> ShapeDescriptor:
    """Return the Classify descriptor; raise `E_SHAPE_NOT_IMPLEMENTED` otherwise (REQ-004-04)."""
    return get_descriptor(shape)
