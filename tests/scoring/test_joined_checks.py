"""The chain checks of SPEC-007 section 1.2b on joined artifacts, and for both callers.

SYNTHETIC: every task, row, date and artifact is made up. Rows marked `real` only exercise the
built-in predictor rule. A joined artifact names sibling folders in `members.json`; the fixtures
write that file beside a test artifact.
"""

import json
import shutil
from collections.abc import Callable
from dataclasses import replace
from importlib.metadata import EntryPoint
from pathlib import Path
from typing import Final

import pytest

from subledger.backends import registry
from subledger.backends.base import (
    MANIFEST_FILE,
    MEMBERS_DIR,
    ArtifactManifest,
    sibling_artifacts,
    verify_manifest,
)
from subledger.backends.blend import load_blend
from subledger.backends.lookup_first import load_lookup_first
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import canonical_json, sha256_bytes, sha256_file
from subledger.scoring import chain_checks, evaluator
from subledger.scoring.chain_checks import verified_digest
from subledger.scoring.compare import ReferenceAnswer, eval_compare
from subledger.scoring.quota import Charge, charge_quota
from subledger.storage.protected import ProtectedStore
from tests.scoring.conftest import CUTOFF, TASK, Bench, Setup, build_bench

UP: Final = "categorise"
SERVING: Final = "tfidf_logreg"
FOREIGN: Final = "A real holdout needs predictors that ship with Subledger."
ROWS: Final = "A model of this run was not trained on the rows that the run names."
UPSTREAM: Final = "An upstream model of this chain failed a check."
CHANGED: Final = "The artifact changed after it was checked."
TREE: Final = "An artifact of this run names a model outside the run folder, or itself."


def _served(bench: Bench, rung: str = SERVING) -> Path:
    return bench.run_dir / "artifacts" / rung


def _edit(directory: Path, **changes: object) -> None:
    path = directory / MANIFEST_FILE
    document: dict[str, object] = json.loads(path.read_bytes()) | changes
    path.write_text(json.dumps(document), "utf-8")


def _copy(bench: Bench, target: Path, **changes: object) -> Path:
    """A copy of the run's `majority` artifact at `target`, with manifest `changes`."""
    shutil.copytree(_served(bench, "majority"), target)
    if changes:
        _edit(target, **changes)
    return target


def _stale(bench: Bench) -> dict[str, object]:
    trained = {"dataset_hash": "dh_other", "n_train": 1, "n_dev": 10, "dev_correct": 10}
    assert trained["dataset_hash"] != bench.dataset_hash
    return {"trained_on": trained}


def _list_members(directory: Path, upstream: dict[str, str] | None = None) -> None:
    """List every folder under `members/`; `upstream` marks the one named `model`."""
    members: list[dict[str, object]] = []
    for folder in sorted((directory / MEMBERS_DIR).iterdir()):
        member: dict[str, object] = {
            "name": folder.name,
            "manifest_sha256": sha256_file(folder / MANIFEST_FILE),
        }
        if upstream is not None and folder.name == "model":
            member["upstream"] = upstream
        members.append(member)
    _edit(directory, members=members)


def _join(directory: Path, predictor: str, **siblings: Path) -> None:
    """Make `directory` a joined artifact that names `siblings`, folders beside it."""
    named = {
        role: {"rung": folder.name, "manifest_sha256": sha256_file(folder / MANIFEST_FILE)}
        for role, folder in siblings.items()
    }
    content = canonical_json(named)
    (directory / "members.json").write_bytes(content)
    files = json.loads((directory / MANIFEST_FILE).read_bytes())["files"]
    files = [entry for entry in files if entry["path"] != "members.json"]
    files.append({"path": "members.json", "sha256": sha256_bytes(content), "bytes": len(content)})
    _edit(directory, predictor=predictor, files=files)


def _joined(bench: Bench, **changes: object) -> Path:
    """Make the serving artifact `lookup-first` over one sibling with `changes`."""
    served = _served(bench)
    _join(served, "lookup-first", model=_copy(bench, served.parent / "model", **changes))
    verify_manifest(served)
    return served


def _deep_sibling(bench: Bench, **changes: object) -> None:
    """`lookup-first` over a `blend` over a model with `changes`: a sibling of a sibling."""
    served = _served(bench)
    first = _copy(bench, served.parent / "first", **changes)
    blend = _copy(bench, served.parent / "blend")
    _join(blend, "blend", first=first)
    _join(served, "lookup-first", model=blend)


def _sibling_of_member(bench: Bench, **changes: object) -> None:
    """A member that is joined, so that its sibling is another folder under `members/`."""
    served = _served(bench)
    other = _copy(bench, served / MEMBERS_DIR / "other", **changes)
    pair = _copy(bench, served / MEMBERS_DIR / "pair")
    _join(pair, "blend", first=other)
    _list_members(served)


def _member_of_sibling(bench: Bench, **changes: object) -> None:
    served = _served(bench)
    sibling = _copy(bench, served.parent / "model")
    _copy(bench, sibling / MEMBERS_DIR / "inner", **changes)
    _list_members(sibling)
    _join(served, "lookup-first", model=sibling)


SHAPES: Final = (_joined, _deep_sibling, _sibling_of_member, _member_of_sibling)


def _refusal(bench: Bench, evaluate: Callable[[], object] | None = None) -> str:
    """The message of a refused evaluation, after checking that the quota did not move."""
    before = bench.evaluations()
    with pytest.raises(SubledgerError) as refused:
        (evaluate or bench.evaluate)()
    assert refused.value.code is ErrorCode.E_VALIDATION
    assert bench.evaluations() == before
    return str(refused.value.message)


def _count_reads(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Every read of holdout rows or of stored answers."""
    reads: list[str] = []
    rows, answers = ProtectedStore.holdout_read, ProtectedStore.holdout_read_predictions

    def read_rows(store: ProtectedStore, task: str) -> object:
        reads.append("rows")
        return rows(store, task)

    def read_answers(store: ProtectedStore, task: str, run_id: str) -> object:
        reads.append("answers")
        return answers(store, task, run_id)

    monkeypatch.setattr(ProtectedStore, "holdout_read", read_rows)
    monkeypatch.setattr(ProtectedStore, "holdout_read_predictions", read_answers)
    return reads


def _upstream(root: Path, down: Bench, **changes: object) -> Bench:
    """A run of the task `categorise` in the project of `down`."""
    setup = replace(Setup(task=UP, provenance="real", carved=True), **changes)  # pyright: ignore[reportArgumentType] - the tests pass Setup fields
    return build_bench(root, setup, down.project)


def _chain(down: Bench, holder: Path, up: Bench) -> None:
    """Make `holder` hold a copy of the served model of `up` as an upstream member."""
    shutil.copytree(_served(up), holder / MEMBERS_DIR / "model")
    _list_members(holder, {"task": UP, "run_id": up.run_id})


def test_req_007_52_every_sibling_and_member_has_a_built_in_predictor(
    make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-007-52: a foreign predictor is refused behind any mix of siblings and members."""
    reads = _count_reads(monkeypatch)
    for shape in SHAPES:
        ours = make_bench(provenance="real")
        shape(ours)
        ours.evaluate()
        assert len(ours.evaluations()) == 1, shape.__name__
        foreign = make_bench(provenance="real")
        shape(foreign, predictor="fake")
        reads.clear()
        assert _refusal(foreign) == FOREIGN, shape.__name__
        assert reads == []


def test_req_007_53_every_sibling_was_trained_on_the_rows_of_its_run(
    tmp_path: Path, make_bench: Callable[..., Bench]
) -> None:
    """REQ-007-53: check 3 covers siblings, and a sibling inside an upstream member counts as
    trained on the rows of the upstream run; check 2 reaches an upstream member below a sibling."""
    for shape in SHAPES:
        bench = make_bench()
        shape(bench, **_stale(bench))
        assert _refusal(bench) == ROWS, shape.__name__

    # An upstream model that holds a joined member and the sibling it names.
    for name, stale in (("own_rows", False), ("copied_rows", True)):
        down = make_bench(cutoff=CUTOFF)
        upstream = _upstream(tmp_path / name, down)
        served = _served(upstream)
        other = _copy(upstream, served / MEMBERS_DIR / "other")
        if stale:  # the rows of the scored run, which this upstream run never saw
            trained = {"dataset_hash": down.dataset_hash, "n_train": 1, "n_dev": 10}
            _edit(other, trained_on=trained | {"dev_correct": 10})
        pair = _copy(upstream, served / MEMBERS_DIR / "pair")
        _join(pair, "blend", first=other)
        _list_members(served)
        _chain(down, _served(down), upstream)
        if stale:
            assert _refusal(down) == UPSTREAM
        else:
            down.evaluate()

    # An upstream member of a sibling: its run's rows are dated and checked.
    for name, day in (("early", "2025-12-31"), ("late", "2026-01-01")):
        down = make_bench(cutoff=CUTOFF)
        upstream = _upstream(tmp_path / name, down, train_dates=[day])
        sibling = _copy(down, _served(down).parent / "model")
        _chain(down, sibling, upstream)
        _join(_served(down), "lookup-first", model=sibling)
        if name == "late":
            assert _refusal(down) == UPSTREAM
        else:
            down.evaluate()


def test_req_007_53_each_sibling_is_the_one_its_parent_lists(
    tmp_path: Path, make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-007-53: check 4. A sibling or a list of siblings swapped after the verification is
    refused, and so is a tree that holds itself or leaves the run folder."""
    real_verify = evaluator.verify_manifest

    def refused_after(bench: Bench, swap: Callable[[Path], None]) -> str:
        def verify_then_swap(directory: Path) -> ArtifactManifest:
            manifest = real_verify(directory)
            if directory.name == SERVING:
                swap(directory)
            return manifest

        with monkeypatch.context() as patch:
            patch.setattr(evaluator, "verify_manifest", verify_then_swap)
            return _refusal(bench)

    sibling = make_bench()
    _joined(sibling)
    swapped = refused_after(sibling, lambda d: _edit(d.parent / "model", method="swapped"))
    assert swapped == "artifact_hash_mismatch"

    # Swapped after the list was checked: the walk reads against the listed hash.
    late = make_bench()
    _joined(late)
    real_siblings = chain_checks.sibling_artifacts

    def list_then_swap(directory: Path, manifest: ArtifactManifest) -> list[tuple[Path, str]]:
        found = real_siblings(directory, manifest)
        for folder, _ in found:
            _edit(folder, method="swapped")
        return found

    with monkeypatch.context() as patch:
        patch.setattr(chain_checks, "sibling_artifacts", list_then_swap)
        assert _refusal(late) == CHANGED

    renamed = make_bench()
    served = _joined(renamed)
    other = _copy(renamed, served.parent / "other", predictor="fake")
    members = (served / "members.json").read_bytes()
    listed = members.replace(b'"rung":"model"', b'"rung":"other"')
    listed = listed.replace(
        sha256_file(served.parent / "model" / MANIFEST_FILE).encode(),
        sha256_file(other / MANIFEST_FILE).encode(),
    )
    assert listed != members
    checked = verify_manifest(served)
    mismatch = refused_after(renamed, lambda d: (d / "members.json").write_bytes(listed) and None)
    assert mismatch == "artifact_hash_mismatch"
    with pytest.raises(SubledgerError) as relisted_walk:  # the walk itself takes only that list
        sibling_artifacts(served, checked)
    assert relisted_walk.value.message == "artifact_hash_mismatch"

    # No real hashes can make a loop, so the walk is given one.
    looped = make_bench()
    _joined(looped)

    def itself(directory: Path, _manifest: ArtifactManifest) -> list[tuple[Path, str]]:
        return [(directory, sha256_file(directory / MANIFEST_FILE))]

    with monkeypatch.context() as patch:
        patch.setattr(chain_checks, "sibling_artifacts", itself)
        assert _refusal(looped) == TREE

    outside = make_bench()
    moved = tmp_path / "moved_out_of_the_run"
    shutil.move(_served(outside), moved)
    _link_directory(_served(outside), moved)
    assert _refusal(outside) == TREE


def test_req_007_39_only_the_verified_manifest_is_named(
    make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-007-39: the hash is that of the verified manifest. A serving manifest swapped after the
    verification is refused, also by the holdout comparison, which loads no predictor."""
    bench = make_bench()
    served = _served(bench)
    verified = [(SERVING, served, verify_manifest(served))]
    assert verified_digest(verified, SERVING) == sha256_file(served / MANIFEST_FILE)

    bench.evaluate()
    real_verify = evaluator.verify_manifest

    def verify_then_swap(directory: Path) -> ArtifactManifest:
        manifest = real_verify(directory)
        if directory.name == SERVING:
            _edit(directory, method="swapped")
        return manifest

    def compare() -> object:
        answers = {row.row_id: ReferenceAnswer(None, False) for row in bench.rows}
        return eval_compare(bench.project, TASK, bench.run_id, "holdout", answers)

    reads = _count_reads(monkeypatch)
    monkeypatch.setattr(evaluator, "verify_manifest", verify_then_swap)
    assert _refusal(bench, compare) == CHANGED
    assert reads == []
    with pytest.raises(SubledgerError) as refused:
        verified_digest(verified, SERVING)
    assert refused.value.message == CHANGED


def _link_directory(link: Path, target: Path) -> None:
    """A junction on Windows, which needs no privilege, else a symbolic link."""
    try:
        import _winapi  # noqa: PLC0415 - Windows only

        _winapi.CreateJunction(str(target), str(link))
    except ImportError:
        link.symlink_to(target, target_is_directory=True)


@pytest.mark.parametrize(
    ("predictor", "load", "roles"),
    [
        ("lookup-first", load_lookup_first, ("lookup", "model")),
        ("blend", load_blend, ("first", "second")),
    ],
)
def test_req_007_53_a_joined_loader_takes_only_what_was_checked(
    make_bench: Callable[..., Bench],
    monkeypatch: pytest.MonkeyPatch,
    predictor: str,
    load: Callable[[Path, ArtifactManifest], object],
    roles: tuple[str, str],
) -> None:
    """REQ-007-53: check 4 for the joined predictors. A sibling swapped before its load, and a
    list of siblings that the manifest does not hold, are refused before any import."""
    bench = make_bench()
    served = _served(bench)
    siblings = {role: _copy(bench, served.parent / role) for role in roles}
    extra = {"first_percent": 50} if predictor == "blend" else {}
    _join(served, predictor, **siblings)
    if extra:
        content = canonical_json(json.loads((served / "members.json").read_bytes()) | extra)
        (served / "members.json").write_bytes(content)
        files = json.loads((served / MANIFEST_FILE).read_bytes())["files"]
        files[-1] = {"path": "members.json", "sha256": sha256_bytes(content), "bytes": len(content)}
        _edit(served, files=files)
    checked = verify_manifest(served)

    imported: list[str] = []
    monkeypatch.setattr(EntryPoint, "load", lambda point: imported.append(point.name))
    real_verify = registry.verify_manifest

    def swap_then_verify(directory: Path) -> ArtifactManifest:
        _edit(directory, method="swapped")
        return real_verify(directory)

    # A sibling swapped before the loader reads it: the hash in `members.json` refuses it.
    first = served.parent / roles[0]
    kept = (first / MANIFEST_FILE).read_bytes()
    _edit(first, method="swapped before the load")
    with pytest.raises(SubledgerError) as early:
        load(served, checked)
    assert early.value.message == CHANGED
    (first / MANIFEST_FILE).write_bytes(kept)

    with monkeypatch.context() as patch:
        patch.setattr(registry, "verify_manifest", swap_then_verify)
        with pytest.raises(SubledgerError) as swapped:
            load(served, checked)
    assert swapped.value.message == CHANGED

    content = (served / "members.json").read_bytes()
    (served / "members.json").write_bytes(content + b"\n")
    with pytest.raises(SubledgerError) as relisted:
        load(served, checked)
    assert relisted.value.message == "artifact_hash_mismatch"
    assert imported == []


@pytest.mark.parametrize("caller", ["eval_run", "holdout_evidence"])
@pytest.mark.parametrize(
    "fault", ["used_up", "foreign_predictor", "upstream_member", "after_the_check"]
)
def test_req_007_03_both_callers_check_before_the_charge(
    tmp_path: Path,
    make_bench: Callable[..., Bench],
    monkeypatch: pytest.MonkeyPatch,
    caller: str,
    fault: str,
) -> None:
    """REQ-007-03, REQ-007-52 and REQ-007-53: `eval.run` and the holdout comparison pass the
    same checks. A refusal leaves the quota as it was and reads no holdout row or stored answer."""
    # One real row among synthetic ones: without the up-front quota test, a check would read it.
    mixed = fault == "used_up"
    bench = make_bench(
        provenance="synthetic" if mixed else "real",
        n_real=1 if mixed else 0,
        carved=True,
        cutoff=CUTOFF,
    )
    upstream = _upstream(tmp_path / "up", bench)
    _chain(bench, _served(bench), upstream)

    def compare() -> object:
        answers = {row.row_id: ReferenceAnswer(None, False) for row in bench.rows}
        return eval_compare(bench.project, TASK, bench.run_id, "holdout", answers)

    evaluate: Callable[[], object] = bench.evaluate
    if caller == "holdout_evidence":
        bench.evaluate()
        compare()  # a first charge for the comparison, so that the count is not at its start
        assert len(bench.evaluations()) == 2
        evaluate = compare

    if fault == "upstream_member":
        (upstream.run_dir / "inputs" / "dev.parquet").unlink()
    elif fault == "after_the_check":  # passes every check, then fails before the charge
        (bench.run_dir / "inputs" / "train.parquet").unlink()
    else:
        _edit(_served(bench, "majority"), predictor="fake")
    if fault == "used_up":
        store = bench.project.protected()
        holdout_hash = store.holdout_state(TASK).holdout_hash
        assert holdout_hash is not None
        for _ in range(store.controls().holdout_eval_quota - len(bench.evaluations())):
            other = Charge(TASK, "run_other", "synthetic", holdout_hash, "synthetic")
            charge_quota(store, other, "2026-01-01T00:00:00Z")

    reads = _count_reads(monkeypatch)
    before = bench.evaluations()
    with pytest.raises(SubledgerError) as refused:
        evaluate()
    code = ErrorCode.E_HOLDOUT_QUOTA if fault == "used_up" else ErrorCode.E_VALIDATION
    assert refused.value.code is code
    if fault != "used_up":
        # With an upstream member, a later fault must not show that the upstream check passed.
        assert refused.value.message == (FOREIGN if fault == "foreign_predictor" else UPSTREAM)
    assert bench.evaluations() == before
    assert reads == []
