"""The shape and ladder-rung names (SPEC-004 section 1.1)."""

from enum import StrEnum

__all__ = ["RungKind", "Shape"]


class Shape(StrEnum):
    EXTRACT = "extract"
    CLASSIFY = "classify"
    MATCH = "match"
    DETECT = "detect"
    TRANSFORM = "transform"
    EXPLAIN = "explain"
    CUSTOM = "custom"


class RungKind(StrEnum):
    BASELINE = "baseline"
    RULES = "rules"
    CODE_PARSER = "code_parser"
    OCR = "ocr"
    TEMPLATE = "template"
    CLASSICAL = "classical"
    EMBEDDING_HEAD = "embedding_head"
    ENCODER_FINETUNE = "encoder_finetune"
    RERANKER = "reranker"
    GRADIENT_BOOSTING = "gradient_boosting"
    LORA = "lora"
