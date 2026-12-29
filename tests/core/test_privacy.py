"""REQ-002-22, REQ-002-24 and REQ-015-52: the decision table, validation and combination."""

import itertools
import json
from pathlib import Path

import pytest
from pydantic import BaseModel, Field, ValidationError

from subledger.core import (
    Destination,
    DestinationKind,
    ErrorCode,
    PrivacyClass,
    PrivacyPolicy,
    SubledgerError,
    enforce_privacy,
)
from subledger.core import privacy as privacy_module
from subledger.core.privacy import combine_policies, is_looser, run_policy, stricter_policy


def _dest(leaves: bool | None, network: bool = False, name: str = "backend-a") -> Destination:
    return Destination(
        kind=DestinationKind.BACKEND,
        name=name,
        data_leaves_machine=leaves,
        requires_network=network,
    )


def _policy(privacy_class: PrivacyClass, allow: list[str] | None = None) -> PrivacyPolicy:
    return PrivacyPolicy.model_validate({"class": privacy_class.value, "allow": allow or []})


def _refused(policy: PrivacyPolicy, dest: Destination) -> bool:
    try:
        enforce_privacy(policy, dest)
    except SubledgerError as err:
        return err.code is ErrorCode.E_PRIVACY_REFUSED
    return False


def test_req_002_22_decision_table(monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-002-22: every row of the SPEC-002 section 1.7 table, plus unknown and network."""
    # Row 1: a destination that stays on the machine and needs no network is always allowed.
    for privacy_class in PrivacyClass:
        allow = ["backend-a"] if privacy_class is PrivacyClass.CLOUD_ALLOWED else []
        assert not _refused(_policy(privacy_class, allow), _dest(False))
    # Row 2: public allows everything.
    for leaves, network in itertools.product([True, None, False], [True, False]):
        assert not _refused(_policy(PrivacyClass.PUBLIC), _dest(leaves, network))
    # Row 3: local_only refuses True, None and requires_network.
    local = _policy(PrivacyClass.LOCAL_ONLY)
    assert _refused(local, _dest(True))
    assert _refused(local, _dest(None))
    assert _refused(local, _dest(False, network=True))
    # Rows 4 and 5: cloud_allowed refuses unless the name is in allow.
    cloud = _policy(PrivacyClass.CLOUD_ALLOWED, ["backend-a"])
    for leaves, network in [(True, False), (None, False), (False, True)]:
        assert _refused(cloud, _dest(leaves, network, name="backend-b"))
        assert not _refused(cloud, _dest(leaves, network, name="backend-a"))

    # A network destination named in CORE_NETWORK_ALLOWLIST is not treated as leaving.
    monkeypatch.setattr(privacy_module, "CORE_NETWORK_ALLOWLIST", frozenset({"backend-a"}))
    assert not _refused(local, _dest(False, network=True))
    assert _refused(local, _dest(True, network=True))


class _TaskLike(BaseModel):
    """Stands in for a task spec: SPEC-003 loads `privacy` with this default."""

    privacy: PrivacyPolicy = Field(default_factory=PrivacyPolicy)


def test_req_002_24_policy_defaults_and_validation() -> None:
    """REQ-002-24: default local_only, cloud_allowed needs allow, others forbid it."""
    default = PrivacyPolicy()
    assert default.privacy_class is PrivacyClass.LOCAL_ONLY
    assert default.allow == []
    assert _TaskLike().privacy.privacy_class is PrivacyClass.LOCAL_ONLY

    with pytest.raises(ValidationError):
        PrivacyPolicy.model_validate({"class": "cloud_allowed", "allow": []})
    with pytest.raises(ValidationError):
        PrivacyPolicy.model_validate({"class": "cloud_allowed"})
    with pytest.raises(ValidationError):
        PrivacyPolicy.model_validate({"class": "local_only", "allow": ["x"]})
    with pytest.raises(ValidationError):
        PrivacyPolicy.model_validate({"class": "public", "allow": ["x"]})
    with pytest.raises(ValidationError):
        PrivacyPolicy.model_validate({"class": "local_only", "unknown": 1})
    assert PrivacyPolicy.model_validate({"class": "cloud_allowed", "allow": ["x"]}).allow == ["x"]


_PUBLIC = _policy(PrivacyClass.PUBLIC)
_LOCAL = _policy(PrivacyClass.LOCAL_ONLY)


def _cloud(*allow: str) -> PrivacyPolicy:
    return _policy(PrivacyClass.CLOUD_ALLOWED, list(allow))


def test_req_015_52_classes_combine() -> None:
    """REQ-015-52: data of two tasks takes the stricter of both policies."""
    cloud = _cloud("a", "b")
    table = [
        (_LOCAL, _LOCAL, _LOCAL),
        (_LOCAL, cloud, _LOCAL),
        (_LOCAL, _PUBLIC, _LOCAL),
        (cloud, cloud, cloud),
        (cloud, _PUBLIC, cloud),
        (_PUBLIC, _PUBLIC, _PUBLIC),
        (cloud, _cloud("c", "b"), _cloud("b")),
        (cloud, _cloud("c"), _LOCAL),  # no destination in common
    ]
    for first, second, expected in table:
        assert combine_policies(first, second) == expected
        assert combine_policies(second, first) == expected
    order = [PrivacyClass.LOCAL_ONLY, PrivacyClass.CLOUD_ALLOWED, PrivacyClass.PUBLIC]
    for (i, one), (j, two) in itertools.product(enumerate(order), repeat=2):
        assert is_looser(one, than=two) is (i > j)

    # What a run or a chain stored never loosens the class of the task.
    for own in (_LOCAL, cloud, _PUBLIC):
        assert stricter_policy(own, {}) == own  # no stored class: as before
    assert stricter_policy(_PUBLIC, {"privacy_class": "local_only"}) == _LOCAL
    assert stricter_policy(_LOCAL, {"privacy_class": "public"}) == _LOCAL
    assert stricter_policy(cloud, {"privacy_class": "public"}) == cloud
    assert stricter_policy(cloud, {"privacy_class": "cloud_allowed"}) == cloud
    two = {"privacy_class": "cloud_allowed", "upstream": []}  # of two tasks, with no list
    assert stricter_policy(cloud, two) == _LOCAL
    assert stricter_policy(_PUBLIC, {"upstream": []}) == _LOCAL  # no class at all
    assert stricter_policy(cloud, {**two, "privacy_allow": ["b"]}) == _cloud("b")
    stored = {"privacy_class": "cloud_allowed", "privacy_allow": ["b"]}
    assert stricter_policy(_PUBLIC, stored) == _cloud("b")
    assert stricter_policy(cloud, stored) == _cloud("b")
    # With no list, a stricter class names no destination. An unreadable value is `local_only`.
    for broken in (
        {"privacy_class": "cloud_allowed"},
        {"privacy_class": "secret"},
        {"privacy_class": None},
        {"privacy_class": "public", "privacy_allow": ["a"]},
        {"privacy_class": "cloud_allowed", "privacy_allow": "a"},
    ):
        assert stricter_policy(_PUBLIC, broken) == _LOCAL, broken


def test_req_015_52_a_run_of_two_tasks_needs_its_chain(tmp_path: Path) -> None:
    """REQ-015-52: a run that names another task is `local_only` when its chain gives no class."""
    config: dict[str, object] = {"privacy_class": "public", "privacy_allow": []}
    two = {**config, "upstream": []}
    chain = tmp_path / "artifacts" / "chain" / "chain.json"
    assert run_policy(_PUBLIC, config, tmp_path) == _PUBLIC
    assert run_policy(_PUBLIC, two, tmp_path) == _LOCAL  # the chain is gone
    chain.parent.mkdir(parents=True)
    chain.write_text(json.dumps({"steps": []}), encoding="utf-8")
    assert run_policy(_PUBLIC, config, tmp_path) == _PUBLIC  # a chain of one task
    assert run_policy(_PUBLIC, two, tmp_path) == _LOCAL  # its class is gone
    chain.write_text(json.dumps({"steps": [], "privacy": config}), encoding="utf-8")
    assert run_policy(_PUBLIC, two, tmp_path) == _PUBLIC
