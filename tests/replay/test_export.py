"""Synthetic aggregate replay inputs. No replay jobs or prediction files are needed."""

import os
from collections.abc import Sequence
from fractions import Fraction
from pathlib import Path
from typing import Literal

import pytest
from pydantic import TypeAdapter

from subledger.api.batch import RunEntry
from subledger.api.replay import ReplayCandidate, ReplayEntry, ReplayReport
from subledger.core.ids import sha256_file
from subledger.core.types import JsonValue
from subledger.replay.choose import choose
from subledger.replay.hashing import settings_hash
from subledger.replay.report import Counts, WindowCounts, pool_seeds, pooled_counts
from subledger.replay.windows import WindowSettings
from subledger.storage.runs import RunStore
from subledger.taskspec.loader import load_task_bytes, spec_hash
from subledger.testing.project import make_project
from tests.cli.conftest import TASK, LockedProject, write_task
from tools.replay_export import main

_PRIVATE = "private-synthetic-name"
_MONTHS = ["2024-04", "2024-05"]
_JSON = TypeAdapter(dict[str, JsonValue])
_DATASET_HASH = "dh_0123456789abcdef"


@pytest.fixture
def visible_export_project(tmp_path: Path) -> tuple[Path, str]:
    return _save(tmp_path)


def _save(
    tmp_path: Path,
    *,
    scenario: Literal["ordinary", "complement", "seed_cell", "total_difference"] = "ordinary",
    extra: Sequence[RunEntry] = (),
) -> tuple[Path, str]:
    project = make_project(tmp_path, name="synthetic-export")
    root = project.root
    write_task(root, ("alpha", "bravo"), "local_only")
    spec = load_task_bytes((project.paths().task_dir(TASK) / "task.yaml").read_bytes(), TASK)
    min_test = 2 if scenario == "total_difference" else 50
    settings = WindowSettings(windows=2, min_test=min_test)
    configured = [
        RunEntry(name=_PRIVATE),
        RunEntry(name="candidate-synthetic", lookup_first=True),
    ]
    if scenario in {"seed_cell", "total_difference"}:
        configured.append(configured[1].model_copy(update={"seed": 1338}))
    configured.extend(extra)
    inputs = [entry.model_dump(mode="json") for entry in configured]
    for candidate in inputs[1:]:
        candidate["encoder"] = {"id": "synthetic-encoder", "revision": "a" * 40, "dtype": "float16"}
        if candidate["category_rerank"] == "qwen3_4b_fp16_v1":
            candidate["reranker"] = {
                "id": "synthetic-reranker", "revision": "c" * 40, "dtype": "float16",
            }  # fmt: skip
    hashes = [settings_hash(item) for item in inputs]
    config: dict[str, JsonValue] = {
        "task": TASK,
        "task_version": spec.version,
        "task_spec_hash": spec_hash(spec),
        "purpose": "replay",
        "serving_rung": "replay",
        "privacy_class": "local_only",
        "dataset_ids": ["ds_0123456789abcdef"],
        "dataset_hash": _DATASET_HASH,
        "settings": {
            **settings.model_dump(mode="json"),
            "confirm_months": 1,
            "reference": _PRIVATE,
        },
        "entries": list[JsonValue](inputs),
        "settings_hashes": list[JsonValue](hashes),
        "file_sha256": "b" * 64,
    }
    record = RunStore(project).create(TASK, config, None)
    entries: list[ReplayEntry] = []
    for index, (entry, digest) in enumerate(zip(configured, hashes, strict=True), 1):
        if scenario == "total_difference":
            counts = Counts(n_rows=2, n_filed=2, filed_errors=0, n_correct=2)
        elif index == 1:
            counts = Counts(n_rows=60, n_filed=30, filed_errors=5, n_correct=45)
        else:
            # The deferred correct cell is one per month at the first seed.
            correct = 46 if scenario in {"complement", "seed_cell"} else 45
            if index == 3:
                correct = 50
            counts = Counts(n_rows=60, n_filed=50, filed_errors=5, n_correct=correct)
        assert entry.name is not None
        entries.append(
            ReplayEntry(
                index=index,
                name=entry.name,
                rung=entry.rung,
                seed=entry.seed,
                settings_hash=digest,
                state="succeeded",
                error_code=None,
                windows=[
                    WindowCounts(month=month, seed=entry.seed, **counts.model_dump(), new=counts)
                    for month in _MONTHS
                ],
            )
        )
    grouped: dict[str, list[WindowCounts]] = {}
    for entry in entries:
        grouped.setdefault(entry.name, []).extend(entry.windows)
    report = ReplayReport(
        run_id=record.run_id,
        task=TASK,
        dataset_ids=["ds_0123456789abcdef"],
        dataset_hash=_DATASET_HASH,
        file_sha256="b" * 64,
        reference=_PRIVATE,
        windows=2,
        tune_months=2,
        min_test=min_test,
        confirm_months=1,
        months=_MONTHS,
        passed_over=[],
        entries=entries,
        failures=[],
        n_settings_tried=len(hashes),
        candidates=[
            ReplayCandidate(name=name, windows=pool_seeds(windows), pooled=pooled_counts(windows))
            for name, windows in grouped.items()
        ],
        choice=choose(grouped, _PRIVATE, Fraction("0.1"), 1, planned=_MONTHS, wanted=2),
    )
    folder = record.run_dir / "replay"
    folder.mkdir()
    (folder / "report.json").write_text(report.model_dump_json() + "\n", encoding="utf-8")
    return root, record.run_id


def _export(root: Path, run: str, name: str = "export", version: int | None = None) -> int:
    option = [] if version is None else ["--schema-version", str(version)]
    return main(["--project", str(root), "--run", run, "--output-dir", name, *option])


def test_req_016_67_exports_deterministic_reports(
    visible_export_project: tuple[Path, str],
    months_project: LockedProject,
) -> None:
    """Write deterministic JSON v1 and Markdown from a saved visible replay."""
    root, run = visible_export_project
    assert _export(root, run) == _export(root, run, "second") == 0
    for filename in ("report.json", "report.md"):
        assert (root / "export" / filename).read_bytes() == (
            root / "second" / filename
        ).read_bytes()
    saved = root / "runs" / run
    data = _JSON.validate_json((root / "export" / "report.json").read_bytes())
    assert data["schema_version"] == 1
    assert data["privacy_class"] == "local_only"
    assert data["source_sha256"] == sha256_file(saved / "replay" / "report.json")
    assert data["config_sha256"] == sha256_file(saved / "config.json")
    assert data["provenance"] == {"isolation_tier": "unknown", "scorer_code_hash": "unknown"}
    assert data["selection"] == {"chosen_index": 2, "reason": "winner", "winner_index": 2}
    candidates = data["candidates"]
    assert isinstance(candidates, list)
    reference, candidate = candidates
    assert isinstance(reference, dict)
    assert isinstance(candidate, dict)
    assert reference["role"] == "reference"
    assert candidate["role"] == "candidate"
    assert reference["model_fingerprint"] == "unknown" != candidate["model_fingerprint"]
    assert reference["candidate_fingerprint"] != candidate["candidate_fingerprint"]
    assert candidate["gate"] == "qualified"
    assert candidate["metrics"] == {
        "evaluated": 120, "filed": 100, "errors": 10, "correct": 90,
        "filing_rate": 100 / 120, "filed_error_rate": 0.1, "accuracy": 0.75,
    }  # fmt: skip
    generated = months_project.run(
        "replay", "run", "--task", TASK, "--dataset", months_project.dataset_id,
        "--file", str(months_project.root / "candidates.yaml"),
        "--windows", "3", "--confirm-months", "1",
    )  # fmt: skip
    assert generated.code == 0, generated.stdout
    assert _export(months_project.root, generated.envelope["data"]["run_id"]) == 0


def test_req_016_68_withholds_reconstructible_cells(tmp_path: Path) -> None:
    """Withhold a metric bundle when its totals would reveal a small complement."""
    root, run = _save(tmp_path / "complement", scenario="complement")
    assert _export(root, run) == 0
    for filename in ("report.json", "report.md"):
        output = (root / "export" / filename).read_text(encoding="utf-8")
        for private in (_PRIVATE, "candidate-synthetic", "synthetic-encoder", "2024-04", run, TASK):
            assert private not in output
    assert _exported_evaluated(root) == [120, None]
    assert "withheld" in (root / "export" / "report.md").read_text(encoding="utf-8")

    # Pooled cells are all zero or >=5, but the first seed has two deferred correct decisions.
    root, run = _save(tmp_path / "seed-cell", scenario="seed_cell")
    assert _export(root, run) == 0
    assert _exported_evaluated(root) == [120, None]

    # The candidate has eight decisions, four more than the reference.
    root, run = _save(tmp_path / "total-difference", scenario="total_difference")
    assert _export(root, run) == 0
    assert _exported_evaluated(root) == [None, None]


def _exported_evaluated(root: Path) -> list[JsonValue]:
    data = _JSON.validate_json((root / "export" / "report.json").read_bytes())
    candidates = data["candidates"]
    assert isinstance(candidates, list)
    evaluated: list[JsonValue] = []
    for candidate in candidates:
        assert isinstance(candidate, dict)
        metrics = candidate["metrics"]
        assert isinstance(metrics, dict)
        assert len(metrics) == 7
        if metrics["evaluated"] is None:
            assert set(metrics.values()) == {None}
        evaluated.append(metrics["evaluated"])
    return evaluated


def test_req_016_69_refuses_invalid_input_and_existing_output(
    visible_export_project: tuple[Path, str], capsys: pytest.CaptureFixture[str]
) -> None:
    """Refuse missing, incomplete, malformed and mismatched inputs before writing."""
    root, run = visible_export_project
    path = root / "runs" / run / "replay" / "report.json"
    original = path.read_bytes()
    path.unlink()
    assert _export(root, run) == 2
    for corrupt in (
        b'{"task":"private-synthetic-name"}',
        original.replace(b'"state":"succeeded"', b'"state":"failed"', 1),
        original.replace(b'"n_correct":45', b'"n_correct":61', 1),
        original.replace(b'"winner":"candidate-synthetic"', b'"winner":null', 1),
    ):
        assert corrupt != original
        path.write_bytes(corrupt)
        assert _export(root, run) == 2
        assert not (root / "export").exists()
    sibling = path.with_name("linked-report.json")
    sibling.write_bytes(original)
    path.unlink()
    os.link(sibling, path)
    assert _export(root, run) == 2
    path.unlink()
    path.write_bytes(original)
    assert _export(root, run) == 0
    marker = root / "export" / "report.json"
    marker.write_text("keep", encoding="utf-8")
    assert _export(root, run) == 2
    assert marker.read_text(encoding="utf-8") == "keep"
    captured = capsys.readouterr()
    assert _PRIVATE not in captured.err
    assert not captured.out


_ORDINARY_FIELDS = {
    "index", "role", "candidate_fingerprint", "model_fingerprint", "gate", "metrics",
}  # fmt: skip


def _exported(root: Path, name: str) -> tuple[JsonValue, dict[int, dict[str, JsonValue]], str]:
    data = _JSON.validate_json((root / name / "report.json").read_bytes())
    candidates = data["candidates"]
    assert isinstance(candidates, list)
    found = [_JSON.validate_python(candidate) for candidate in candidates]
    indexed = {int(str(candidate["index"])): candidate for candidate in found}
    markdown = (root / name / "report.md").read_text(encoding="utf-8")
    assert f"Schema version {data['schema_version']} " in markdown
    return data["schema_version"], indexed, markdown


def _marked_lines(markdown: str) -> list[str]:
    return [line for line in markdown.splitlines() if "replay-only" in line]


def test_req_016_77_marks_replay_only_candidates(tmp_path: Path) -> None:
    """The export MUST write schema version 1 with its six candidate fields by default, MUST
    write version 2 on request, and by default for a run with `rerank_confidence`, which it MUST
    refuse as version 1, and MUST mark replay-only candidates in version 2 only."""
    plain = RunEntry(lookup_first=True)
    dedicated = plain.model_copy(update={"category_rerank": "qwen3_4b_fp16_v1"})
    older = (
        plain.model_copy(update={"fallback_confidence": "top_gap_logistic_v1"}),
        plain.model_copy(update={"category_rerank": "top5_neighbour_logit_v1"}),
        plain.model_copy(update={"category_intelligence": "frozen_cosine_v1"}),
        plain.model_copy(update={"rerank_history": "rolling_logit_v1"}),
    )
    fitted = dedicated.model_copy(update={"rerank_confidence": "evidence_logistic_v1"})
    extra = [
        entry.model_copy(update={"name": f"extra-{number}"})
        for number, entry in enumerate((dedicated, *older, fitted))
    ]

    # Plain pipelines: version 1 by default, and version 2 adds no field to them.
    root, run = _save(tmp_path / "plain", extra=extra[:1])
    assert _export(root, run) == _export(root, run, "one", 1) == _export(root, run, "two", 2) == 0
    for filename in ("report.json", "report.md"):
        assert (root / "export" / filename).read_bytes() == (root / "one" / filename).read_bytes()
    version, plain_one, markdown = _exported(root, "export")
    assert version == 1
    assert all(set(candidate) == _ORDINARY_FIELDS for candidate in plain_one.values())
    assert plain_one[2]["model_fingerprint"] != "unknown" != plain_one[3]["model_fingerprint"]
    assert not _marked_lines(markdown)
    version, plain_two, markdown = _exported(root, "two")
    assert (version, plain_two) == (2, plain_one)
    assert not _marked_lines(markdown)

    # Older replay-fitted pipelines keep the six fields and the pinned fingerprint by default.
    root, run = _save(tmp_path / "older", extra=extra[:5])
    assert _export(root, run) == _export(root, run, "two", 2) == 0
    version, legacy, markdown = _exported(root, "export")
    assert version == 1
    assert all(set(candidate) == _ORDINARY_FIELDS for candidate in legacy.values())
    assert {legacy[i]["model_fingerprint"] for i in range(4, 8)} == {legacy[2]["model_fingerprint"]}
    assert not _marked_lines(markdown)

    # A mixed report with the new option is version 2 by default and has no version 1.
    root, run = _save(tmp_path / "mixed", extra=extra)
    assert _export(root, run, "one", 1) == 2
    assert not (root / "one").exists()
    assert _export(root, run) == _export(root, run, "two", 2) == 0
    for filename in ("report.json", "report.md"):
        assert (root / "export" / filename).read_bytes() == (root / "two" / filename).read_bytes()
    version, mixed, markdown = _exported(root, "export")
    assert version == 2
    for index in (1, 2, 3):
        assert set(mixed[index]) == _ORDINARY_FIELDS
        assert mixed[index]["model_fingerprint"] == plain_one[index]["model_fingerprint"]
        assert mixed[index]["candidate_fingerprint"] == plain_one[index]["candidate_fingerprint"]
    for index in range(4, 9):
        assert set(mixed[index]) == _ORDINARY_FIELDS | {"replay_only"}
        assert mixed[index]["replay_only"] is True
        assert mixed[index]["model_fingerprint"] == "unknown"
    assert len({str(candidate["candidate_fingerprint"]) for candidate in mixed.values()}) == 8
    assert _marked_lines(markdown) == [
        f"- Candidate {index} is replay-only: fitted or added in the replay and not kept. "
        "It is not a model to import or serve."
        for index, candidate in mixed.items()
        if "replay_only" in candidate
    ]
