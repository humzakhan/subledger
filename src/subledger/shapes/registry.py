"""Look up shape descriptors (SPEC-004 section 1.1). M0 has Classify only."""

from subledger.shapes.descriptors import ShapeDescriptor
from subledger.shapes.enums import Shape

__all__ = ["get_descriptor", "require_implemented"]


def get_descriptor(shape: Shape) -> ShapeDescriptor:
    """Return the descriptor of a built shape, else raise `E_SHAPE_NOT_IMPLEMENTED`."""
    raise NotImplementedError


def require_implemented(shape: Shape) -> ShapeDescriptor:
    """Return the Classify descriptor; raise `E_SHAPE_NOT_IMPLEMENTED` otherwise (REQ-004-04)."""
    raise NotImplementedError
