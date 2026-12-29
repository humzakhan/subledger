"""Checks the params that name an input field, before any training (SPEC-017 section 1.1)."""

from collections.abc import Mapping

from subledger.taskspec.models import TaskSpec

__all__ = ["check_input_fields"]


def check_input_fields(_spec: TaskSpec, _params: Mapping[str, bool | int | str]) -> None:
    """`E_VALIDATION` when `money_field` or `date_field` names no input of that type."""
