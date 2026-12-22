"""The privacy check that stops data from leaving the machine (SPEC-002 section 1.7).

The check fails closed: an unknown destination counts as leaving the machine.
"""

from enum import StrEnum
from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from subledger.core.errors import ErrorCode, SubledgerError

__all__ = [
    "CORE_NETWORK_ALLOWLIST",
    "Destination",
    "DestinationKind",
    "PrivacyClass",
    "PrivacyPolicy",
    "enforce_privacy",
]

# Names of network destinations that core trusts to keep data at home. Empty in M0.
CORE_NETWORK_ALLOWLIST: Final[frozenset[str]] = frozenset()


class PrivacyClass(StrEnum):
    LOCAL_ONLY = "local_only"
    CLOUD_ALLOWED = "cloud_allowed"
    PUBLIC = "public"


class PrivacyPolicy(BaseModel):
    """A task's privacy class. The YAML key is `class`."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    privacy_class: PrivacyClass = Field(default=PrivacyClass.LOCAL_ONLY, alias="class")
    allow: list[str] = Field(default_factory=list)  # destinations that may receive data

    @model_validator(mode="after")
    def _allow_matches_class(self) -> Self:
        if self.privacy_class is PrivacyClass.CLOUD_ALLOWED and not self.allow:
            msg = "cloud_allowed needs a non-empty allow list"
            raise ValueError(msg)
        if self.privacy_class is not PrivacyClass.CLOUD_ALLOWED and self.allow:
            msg = "allow must be empty unless the class is cloud_allowed"
            raise ValueError(msg)
        return self


class DestinationKind(StrEnum):
    BACKEND = "backend"
    TEACHER = "teacher"
    LOG_SINK = "log_sink"
    MCP_OUTPUT = "mcp_output"


class Destination(BaseModel):
    """Where data would go. `data_leaves_machine=None` means unknown."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: DestinationKind
    name: str
    data_leaves_machine: bool | None
    requires_network: bool = False


def _leaves_machine(dest: Destination) -> bool:
    untrusted_network = dest.requires_network and dest.name not in CORE_NETWORK_ALLOWLIST
    return dest.data_leaves_machine is not False or untrusted_network


def enforce_privacy(policy: PrivacyPolicy, dest: Destination) -> None:
    """Return None to allow the destination, or raise `E_PRIVACY_REFUSED`."""
    if not _leaves_machine(dest) or policy.privacy_class is PrivacyClass.PUBLIC:
        return
    if policy.privacy_class is PrivacyClass.CLOUD_ALLOWED and dest.name in policy.allow:
        return
    raise SubledgerError(
        ErrorCode.E_PRIVACY_REFUSED,
        f"Privacy class {policy.privacy_class.value} does not allow this {dest.kind.value}.",
    )
