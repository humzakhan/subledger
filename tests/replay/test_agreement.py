"""Replay challenger agreement acceptance, with synthetic rows and two CPU linear models."""

import csv
import json
import shutil
from collections.abc import Mapping
from datetime import date
from fractions import Fraction
from pathlib import Path
from string import ascii_lowercase
from typing import Any

import pytest

from subledger.api import replay_agreement
from subledger.api.batch import MemberEntry, RunEntry
from subledger.api.replay_agreement import agreement_summary
from subledger.backends.lookup_first import lookup_first_dev
from subledger.backends.predictions import read_dev_predictions
from subledger.backends.threshold import select_threshold
from subledger.core.ids import canonical_json, sha256_bytes
from subledger.core.types import JsonValue
from subledger.replay import Choice
from subledger.replay.agreement import lookup_cap_status
from subledger.storage.parquet import read_parquet
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from subledger.testing.project import make_project
from tests.cli.conftest import TASK, Cli, LockedProject, write_task
from tests.replay.test_run import _replay  # pyright: ignore[reportPrivateUsage]

_PLAIN = "- name: reference\n  lookup_first: true\n"
_COMPANION = (
    "  agreement: top1_v1\n  companion:\n    rung: tfidf_logreg\n"
    "    params: {char_ngram_min: 3, char_ngram_max: 5, c_milli: 4000}\n"
)
_AGREE = "- name: agree\n  lookup_first: true\n" + _COMPANION
_MEMBER = MemberEntry(rung="tfidf_logreg")


def _write(project: LockedProject, *entries: str) -> None:
    (project.root / "candidates.yaml").write_text("runs:\n" + "".join(entries), encoding="utf-8")


def _folder(project: LockedProject, report: Mapping[str, Any]) -> Path:
    return RunStore(Project.open(project.root)).get(report["run_id"]).run_dir


def _rows(folder: Path, entry: str) -> dict[tuple[object, object], dict[str, object]]:
    rows = read_parquet(folder / "replay" / "predictions.parquet").rows
    return {(row["month"], row["row_id"]): row for row in rows if row["entry"] == entry}


@pytest.fixture
def agreement_project(cli: Cli, tmp_path: Path) -> LockedProject:
    """Half the rows repeat a shop. The other half name a word that is wrong now and then."""
    source = tmp_path / "rows.csv"
    labels = ("alpha", "bravo")
    with source.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("date", "description", "category"))
        for i in range(14 * 60):
            year, month = divmod(i // 60, 12)
            day = date(2022 + year, month + 1, 1 + i % 28)
            truth = labels[(i // 2) % 2]
            if i % 2 == 0:
                description = f"{truth} shop {ascii_lowercase[i // 4 % 7]} {i}"
            else:
                clue = labels[labels.index(truth) ^ (i % 5 == 0)]
                unique = "".join(ascii_lowercase[i // 26**p % 26] for p in range(3))
                description = f"{clue} {unique}{truth[:3]}"  # only pieces see the end
            writer.writerow((day.isoformat(), description, truth))
    root = make_project(tmp_path, name="agreement").root
    write_task(root, labels, "local_only")
    carved = cli(
        "data", "carve", "--task", TASK, str(source), "--provenance", "synthetic",
        "--project", str(root), "--json",
    )  # fmt: skip
    assert carved.code == 0, carved.stdout
    project = LockedProject(root, carved.envelope["data"]["ds_id"], cli, carved)
    _write(project, _PLAIN, _AGREE)
    return project


def test_req_016_50_option_identity_and_refusals(agreement_project: LockedProject) -> None:
    """The replay accepts `agreement: top1_v1` with a companion only as section 1.14 says."""
    project = agreement_project
    _write(project, _PLAIN)
    plain = _replay(project)
    folder = _folder(project, plain)
    config = json.loads((folder / "config.json").read_bytes())
    old_entry: dict[str, JsonValue] = {
        "rung": "tfidf_logreg", "backend": None, "seed": 1337, "params": {},
        "lookup_first": True, "name": "reference", "blend": None,
    }  # fmt: skip
    assert config["entries"] == [old_entry]
    assert plain["entries"][0]["settings_hash"] == sha256_bytes(
        canonical_json({k: v for k, v in old_entry.items() if k not in ("name", "seed")})
    )
    assert _replay(project, "--resume", plain["run_id"]) == plain
    assert not (folder / "replay" / "agreement.json").exists()

    refused = (
        (_AGREE,),  # no reference
        (_PLAIN, "- name: agree\n  lookup_first: true\n  agreement: top1_v1\n"),
        (_PLAIN, _AGREE.replace("  agreement: top1_v1\n", "")),
        (_PLAIN, _AGREE.replace("rung: tfidf_logreg", "rung: majority")),
        (_PLAIN, _AGREE + "  blend: {rung: tfidf_logreg}\n"),
        (_PLAIN, _AGREE + "  category_rerank: top5_neighbour_logit_v1\n"),
        (_PLAIN, _AGREE.replace("lookup_first: true", "lookup_first: false")),
        (_PLAIN, _AGREE + "  seed: 7\n"),
    )
    args = ("--task", TASK, "--dataset", project.dataset_id, "--file")
    file = str(project.root / "candidates.yaml")
    for entries in refused:
        _write(project, *entries)
        assert project.run("replay", "run", *args, file).error_code == "E_VALIDATION", entries
    _write(project, _PLAIN, _AGREE)
    assert project.run("run", "batch", *args, file).error_code == "E_VALIDATION"

    paired = _replay(project)
    hashes = [entry["settings_hash"] for entry in paired["entries"]]
    assert hashes[0] == plain["entries"][0]["settings_hash"] != hashes[1]
    _write(project, _PLAIN, _AGREE.replace("c_milli: 4000", "c_milli: 2000"))
    changed = project.run("replay", "run", *args, file, "--resume", paired["run_id"])
    assert changed.error_code == "E_VALIDATION"


def test_req_016_51_gate_threshold_and_resume(
    agreement_project: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Keep labels, confidences and lookup filing; defer disagreement; tune on eligible rows."""
    project = agreement_project
    seen: list[tuple[list[tuple[float, bool]], list[tuple[float, bool]]]] = []
    tune = replay_agreement.tune_agreement

    def checked(
        artifacts: Path, model: str, dev_path: Path, limit: str, *, lookup_first: bool
    ) -> tuple[float | None, float | None]:
        routed = lookup_first_dev(artifacts / "payee_lookup", artifacts / model, dev_path)
        other = {
            p.row_id: p.label
            for p in read_dev_predictions(artifacts / "companion" / "dev_predictions.parquet")
        }
        reference = select_threshold(
            [(p.confidence, p.label == row.label) for row, p, _ in routed], limit
        )
        eligible = [
            (p.confidence, p.label == row.label)
            for row, p, lookup in routed
            if (lookup and reference is not None) or (not lookup and other[row.row_id] == p.label)
        ]
        found = tune(artifacts, model, dev_path, limit, lookup_first=lookup_first)
        assert found == (reference, select_threshold(eligible, limit))
        seen.append((eligible, [(p.confidence, p.label == row.label) for row, p, _ in routed]))
        return found

    monkeypatch.setattr(replay_agreement, "tune_agreement", checked)
    report = _replay(project)
    assert report["failures"] == []
    assert len(seen) == len(report["months"])
    assert any(len(eligible) < len(every) for eligible, every in seen)
    folder = _folder(project, report)
    reference, agree = _rows(folder, "reference"), _rows(folder, "agree")
    assert reference.keys() == agree.keys()
    deferred = 0
    for key, row in agree.items():
        base = reference[key]
        assert (row["label"], row["confidence"]) == (base["label"], base["confidence"])
        cut = row["threshold"]
        over = cut is not None and float(str(row["confidence"])) >= float(str(cut))
        if row["route"] == "lookup":
            assert row["filed"] == base["filed"]
            assert row["companion_label"] is None
            assert bool(row["filed"]) == over
        else:
            same = row["companion_label"] == row["label"]
            deferred += not same
            assert bool(row["filed"]) == (same and over)
    assert deferred
    assert {row["route"] for row in agree.values()} == {"lookup", "model"}

    # A window that finished before the stop is read back, and the rest is computed again.
    (folder / "replay" / "report.json").unlink()
    sorted((folder / "replay" / "windows").glob("e2-*.parquet"))[-1].unlink()
    assert _replay(project, "--resume", report["run_id"]) == report
    assert _rows(folder, "agree") == agree


def test_req_016_52_lookup_cap_status(agreement_project: LockedProject) -> None:
    """Report the lookup-route cap from recorded routes, without counts."""
    limit = Fraction(1, 10)

    def status(lookup_right: int, lookup_wrong: int, right: int, wrong: int) -> str:
        rows = [(True, True)] * lookup_right + [(True, False)] * lookup_wrong
        rows += [(False, True)] * right + [(False, False)] * wrong
        return lookup_cap_status(rows, limit)

    assert status(45, 5, 0, 5) == "feasible"  # 5 <= 0.1 * 50
    assert status(44, 6, 0, 9) == "infeasible"  # 6 > 0.1 * 50
    assert status(44, 6, 10, 0) == "feasible"  # 6 <= 0.1 * 60
    for small in ((45, 4, 9, 9), (4, 45, 9, 9), (45, 5, 4, 9), (45, 5, 9, 1)):
        assert status(*small) == "unavailable"

    report = _replay(agreement_project)
    folder = _folder(agreement_project, report) / "replay"
    saved = json.loads((folder / "agreement.json").read_bytes())
    assert saved["isolation_tier"] == "T1"
    assert saved["scorer_code_hash"]
    (entry,) = saved["entries"]
    assert set(entry) == {"name", "reference_match", "selection", "confirmation"}
    assert entry["name"] == "agree"
    assert entry["reference_match"] is True
    values = {"feasible", "infeasible", "unavailable"}
    assert entry["selection"] in values
    if report["choice"]["chosen"] != "agree":
        assert entry["confirmation"] == "unavailable"

    _check_every_seed_counts()

    _write(agreement_project, _PLAIN.replace("true", "false"), _AGREE.replace("true", "false"))
    bare = _replay(agreement_project)
    saved = json.loads(
        (_folder(agreement_project, bare) / "replay" / "agreement.json").read_bytes()
    )
    assert saved["entries"][0]["selection"] == "unavailable"
    assert saved["entries"][0]["confirmation"] == "unavailable"


def test_req_016_53_kept_heads(
    agreement_project: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Keep fitted heads only on request, never overwrite, and change nothing else."""
    project = agreement_project
    plain = _replay(project)
    assert not (_folder(project, plain) / "replay" / "heads").exists()
    kept = _replay(project, "--keep-heads")
    folder = _folder(project, kept) / "replay"
    config = json.loads((folder.parent / "config.json").read_bytes())
    assert config == json.loads((_folder(project, plain) / "config.json").read_bytes())
    assert {**kept, "run_id": plain["run_id"]} == plain
    month = kept["months"][-1]
    head = folder / "heads" / f"e2-{month}"
    assert sorted(path.name for path in head.iterdir()) == ["companion", "tfidf_logreg"]
    assert (head / "companion" / "weights.safetensors").is_file()
    assert [path.name for path in (folder / "heads" / f"e1-{month}").iterdir()] == ["tfidf_logreg"]

    marker = head / "marker"
    marker.write_text("first copy", encoding="utf-8")
    (folder / "report.json").unlink()
    (folder / "windows" / f"e2-{month}.parquet").unlink()
    _replay(project, "--keep-heads", "--resume", kept["run_id"])
    assert marker.read_text(encoding="utf-8") == "first copy"
    assert (folder / "heads" / f"e2-{month}.2" / "companion").is_dir()

    _check_lost_heads(project, plain, monkeypatch)


def _check_every_seed_counts() -> None:
    """A configured seed that lost a month, or every month, withholds the cap and the match."""
    months = ("2025-01", "2025-02")
    rows: list[dict[str, object]] = [
        {
            "entry": entry, "seed": seed, "month": month, "row_id": f"{month}-{i}",
            "label": "alpha", "confidence": "1.0", "filed": 1, "route": "lookup",
        }
        for entry in ("reference", "agree")
        for seed in (1, 2)
        for month in months
        for i in range(6)
    ]  # fmt: skip
    truths = {str(row["row_id"]): "alpha" for row in rows}
    challengers = [
        ("agree", RunEntry(seed=seed, lookup_first=True, agreement="top1_v1", companion=_MEMBER))
        for seed in (1, 2)
    ]
    choice = Choice(
        reason="winner",
        chosen="agree",
        choose_months=months[:1],
        confirm_months=months[1:],
        verdicts=(),
    )

    def summary(found: list[dict[str, object]]) -> tuple[object, object, object]:
        (entry,) = agreement_summary(
            challengers, found, truths, Fraction(1, 10), "reference", choice
        )
        return entry["selection"], entry["confirmation"], entry["reference_match"]

    assert summary(rows) == ("feasible", "feasible", True)
    lost = [row for row in rows if row["seed"] == 1]  # seed 2 failed in its first window
    assert summary(lost) == ("unavailable", "unavailable", False)
    late = [row for row in rows if (row["seed"], row["month"]) != (2, months[1])]
    assert summary(late) == ("feasible", "unavailable", False)


def _check_lost_heads(
    project: LockedProject, plain: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A head that cannot be copied or renamed is a warning, and no window or count changes."""
    copytree, rename = shutil.copytree, Path.rename

    def no_copy(source: Path, target: Path) -> Path:
        if target.parent.name.startswith("e1-"):
            raise OSError("private path text")
        return copytree(source, target)

    def no_rename(path: Path, target: Path) -> Path:
        if path.name.startswith("e2-") and path.name.endswith(".partial"):
            raise PermissionError("private path text")
        return rename(path, target)

    monkeypatch.setattr(shutil, "copytree", no_copy)
    monkeypatch.setattr(Path, "rename", no_rename)
    result = project.run(
        "replay", "run", "--task", TASK, "--dataset", project.dataset_id,
        "--file", str(project.root / "candidates.yaml"), "--windows", "3",
        "--confirm-months", "1", "--keep-heads",
    )  # fmt: skip
    assert result.code == 0, result.stdout
    assert "private path text" not in result.stdout
    report = result.envelope["data"]
    assert {**report, "run_id": plain["run_id"]} == plain
    codes = [warning["code"] for warning in result.envelope["warnings"]]
    assert codes == ["head_not_kept"] * 6  # two entries, three months
    folder = _folder(project, report) / "replay"
    assert list((folder / "heads").iterdir()) == []
    expected = _folder(project, plain) / "replay" / "predictions.parquet"
    assert read_parquet(folder / "predictions.parquet").rows == read_parquet(expected).rows
