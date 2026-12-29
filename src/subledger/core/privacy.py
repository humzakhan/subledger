"""The privacy check that stops data from leaving the machine (SPEC-002 section 1.7).

The check fails closed: an unknown destination counts as leaving the machine.

Data of two tasks takes the stricter of both policies (SPEC-015 section 1.10). What a run or a
chain stored never loosens the class of its task, and a stored value that cannot be read counts
as `local_only`.
"""

import json
from collections.abc import Mapping
from enum import StrEnum
from pathlib import Path
from typing import Final, Self, cast

from pydantic import BaseModel, ConfigDict, Field, model_validator

from subledger.core.errors import ErrorCode, SubledgerError

__all__ = [
    "CORE_NETWORK_ALLOWLIST",
    "Destination",
    "DestinationKind",
    "PrivacyClass",
    "PrivacyPolicy",
    "combine_policies",
    "enforce_privacy",
    "is_looser",
    "run_policy",
    "stricter_policy",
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


_STRICTNESS: Final = {  # the lowest is the strictest
    PrivacyClass.LOCAL_ONLY: 0,
    PrivacyClass.CLOUD_ALLOWED: 1,
    PrivacyClass.PUBLIC: 2,
}


def is_looser(privacy_class: PrivacyClass, than: PrivacyClass) -> bool:
    """True when `privacy_class` lets data go further than `than` does."""
    return _STRICTNESS[privacy_class] > _STRICTNESS[than]


def combine_policies(first: PrivacyPolicy, second: PrivacyPolicy) -> PrivacyPolicy:
    """The policy of data that comes from two tasks: the strictest class of both.

    Two `cloud_allowed` policies keep the destinations that both allow, and with none in common
    the class is `local_only`.
    """
    if first.privacy_class is second.privacy_class is PrivacyClass.CLOUD_ALLOWED:
        shared = sorted(set(first.allow) & set(second.allow))
        if not shared:
            return PrivacyPolicy()
        return PrivacyPolicy.model_validate({"class": PrivacyClass.CLOUD_ALLOWED, "allow": shared})
    return second if is_looser(first.privacy_class, second.privacy_class) else first


def stricter_policy(own: PrivacyPolicy, stored: Mapping[str, object]) -> PrivacyPolicy:
    """The stricter of the task's own policy and the one in `stored`, a run config or a chain.

    `stored` holds `privacy_class` and, for a combined class, `privacy_allow`. With no class it
    gives `own`. With no allow list only the classes are compared.
    """
    if "privacy_class" not in stored:
        # Another task's run with no class at all says nothing of what that task allows.
        return PrivacyPolicy() if "upstream" in stored else own
    allow = stored.get("privacy_allow")
    # A run or chain of two tasks with no list cannot show what both allow.
    if allow is None and "upstream" in stored and stored["privacy_class"] == "cloud_allowed":
        return PrivacyPolicy()
    try:
        if allow is None:
            kept = PrivacyClass(str(stored["privacy_class"]))
            # A stricter class with no list names no destination, so it is `local_only`.
            return PrivacyPolicy() if is_looser(own.privacy_class, kept) else own
        found = {"class": stored["privacy_class"], "allow": allow}
        return combine_policies(own, PrivacyPolicy.model_validate(found))
    except ValueError:  # an unknown class, or a list that does not fit the class
        return PrivacyPolicy()


def run_policy(own: PrivacyPolicy, config: Mapping[str, object], run_dir: Path) -> PrivacyPolicy:
    """The stricter of the task's own policy, the run config's and that of the run's chain."""
    policy = stricter_policy(own, config)
    # A run that used another task's data has a chain that says what both allow.
    without_chain = PrivacyPolicy() if "upstream" in config else policy
    path = run_dir / "artifacts" / "chain" / "chain.json"
    if not path.is_file():
        return without_chain
    try:
        chain: object = json.loads(path.read_bytes())
    except (OSError, ValueError):
        return PrivacyPolicy()
    if not isinstance(chain, dict):
        return PrivacyPolicy()
    kept = cast("dict[str, object]", chain).get("privacy")
    if kept is None:  # a chain of one task
        return without_chain
    if not isinstance(kept, dict):
        return PrivacyPolicy()
    return stricter_policy(policy, cast("dict[str, object]", kept))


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
