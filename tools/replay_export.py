"""Export a finished visible Classify replay as local aggregate JSON and Markdown."""

import argparse
import json
import os
import re
import stat
import sys
from collections.abc import Sequence
from datetime import date
from fractions import Fraction
from itertools import pairwise
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from subledger.api.batch import RunEntry
from subledger.api.replay import ReplayCandidate, ReplayEntry, ReplayReport
from subledger.core.errors import SubledgerError
from subledger.core.ids import canonical_json, sha256_bytes
from subledger.core.types import JsonValue
from subledger.improve.replay import check_counts
from subledger.replay.choose import choose
from subledger.replay.diagnostic_types import is_publishable
from subledger.replay.hashing import settings_hash
from subledger.replay.report import Counts, WindowCounts, pool_seeds, pooled_counts
from subledger.replay.windows import WindowSettings
from subledger.shapes.enums import Shape
from subledger.storage.project import PrivacyClassName, Project
from subledger.taskspec.loader import load_task_bytes, spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = ["main"]

_MIN_GROUP = 5
_MIN_WINDOWS = 2
_RUN_ID = re.compile(r"run_[0-9a-f]{16}")
_OUTPUT_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
_OBJECT = TypeAdapter(dict[str, JsonValue])
# Options that fit or add a step in the replay that no retained model weights hold.
_UNRETAINED = (
    "fallback_confidence",
    "rerank_confidence",
    "category_intelligence",
    "rerank_history",
)
_REPLAY_ONLY_NOTE = (
    "is replay-only: fitted or added in the replay and not kept. "
    "It is not a model to import or serve."
)
_METRICS = (
    "evaluated",
    "filed",
    "errors",
    "correct",
    "filing_rate",
    "filed_error_rate",
    "accuracy",
)
_CAVEATS = (
    "Visible replay is development evidence. The selection gate applies to replay only.",
    "Repeated testing on the visible rows can bias selection.",
    "Test months and seeds are pooled. A visible row can count once per seed.",
    "A null metric is withheld or has a zero denominator.",
)


class _Meta(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    task: str
    idempotency_key: str | None
    created_at: str


class _Settings(WindowSettings):
    confirm_months: int = Field(ge=1)
    reference: str


class _Config(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    task: str
    task_version: int = Field(ge=1)
    task_spec_hash: str
    purpose: Literal["replay"]
    serving_rung: Literal["replay"]
    privacy_class: PrivacyClassName
    dataset_ids: list[str] = Field(min_length=1)
    dataset_hash: str = Field(pattern=r"^dh_[0-9a-f]{16}$")
    settings: _Settings
    entries: list[dict[str, JsonValue]] = Field(min_length=1, max_length=50)
    settings_hashes: list[str]
    file_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class _Pin(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    id: str = Field(min_length=1)
    revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    dtype: str = Field(min_length=1)


def _require(condition: bool) -> None:
    if not condition:
        raise ValueError("The visible replay is invalid or incomplete.")


def _read_visible(path: Path, root: Path) -> bytes:
    _require(path.is_relative_to(root) and path.resolve(strict=True) == path)
    expected = path.stat()
    _require(stat.S_ISREG(expected.st_mode) and expected.st_nlink == 1)
    with path.open("rb") as handle:
        opened = os.fstat(handle.fileno())
        _require(os.path.samestat(expected, opened) and opened.st_nlink == 1)
        return handle.read()


def _unique_object(pairs: list[tuple[str, JsonValue]]) -> dict[str, JsonValue]:
    result = dict(pairs)
    _require(len(result) == len(pairs))
    return result


def _json_object(data: bytes) -> dict[str, JsonValue]:
    return _OBJECT.validate_python(json.loads(data, object_pairs_hook=_unique_object))


def _saved_task(project: Project, config: _Config) -> TaskSpec:
    folder = project.paths().task_dir(config.task)
    try:
        source = _read_visible(folder / "history" / f"v{config.task_version}.yaml", project.root)
    except FileNotFoundError:
        source = _read_visible(folder / "task.yaml", project.root)
    spec = load_task_bytes(source, config.task)
    _require(
        spec.shape == Shape.CLASSIFY
        and spec.split.method == "time"
        and spec.version == config.task_version
        and spec_hash(spec) == config.task_spec_hash
        and spec.privacy.privacy_class == config.privacy_class
    )
    return spec


def _check_identity(report: ReplayReport, config: _Config, run: str) -> None:
    settings = config.settings
    reported_settings = (
        report.reference,
        report.windows,
        report.tune_months,
        report.min_test,
        report.confirm_months,
    )
    saved_settings = (
        settings.reference,
        settings.windows,
        settings.tune_months,
        settings.min_test,
        settings.confirm_months,
    )
    _require(
        (report.run_id, report.task, report.dataset_ids, report.dataset_hash, report.file_sha256)
        == (run, config.task, config.dataset_ids, config.dataset_hash, config.file_sha256)
        and reported_settings == saved_settings
        and not report.failures
        and _MIN_WINDOWS <= len(report.months) <= settings.windows
        and report.months == sorted(set(report.months))
        and len(report.entries) == len(config.entries) == len(config.settings_hashes)
        and report.n_settings_tried >= len(set(config.settings_hashes))
    )
    for month in report.months:
        _require(re.fullmatch(r"[0-9]{4}-[0-9]{2}", month) is not None)
        date.fromisoformat(f"{month}-01")


def _check_entry(
    entry: ReplayEntry, raw: dict[str, JsonValue], digest: str, index: int, report: ReplayReport
) -> str:
    configured = RunEntry.model_validate(
        {key: value for key, value in raw.items() if key not in {"encoder", "reranker"}}
    )
    _require(
        (entry.index, entry.name, entry.rung, entry.seed, entry.settings_hash)
        == (index, configured.name or f"entry-{index}", configured.rung, configured.seed, digest)
        and digest == settings_hash(raw)
        and entry.state == "succeeded"
        and entry.error_code is None
        and [window.month for window in entry.windows] == report.months
    )
    for window in entry.windows:
        _require(window.seed == entry.seed and window.n_rows >= report.min_test)
        check_counts(window)

    pins = {key: _Pin.model_validate(raw[key]) for key in ("encoder", "reranker") if key in raw}
    _require("reranker" not in pins or "encoder" in pins)
    if "encoder" not in pins or configured.blend is not None or configured.companion is not None:
        return "unknown"
    return sha256_bytes(
        canonical_json({key: pin.model_dump(mode="json") for key, pin in pins.items()})
    )


def _group_entries(
    report: ReplayReport, config: _Config
) -> dict[str, list[tuple[ReplayEntry, str]]]:
    groups: dict[str, list[tuple[ReplayEntry, str]]] = {}
    months = [(w.n_rows, w.repeat.n_rows, w.new.n_rows) for w in report.entries[0].windows]
    for index, (entry, raw, digest) in enumerate(
        zip(report.entries, config.entries, config.settings_hashes, strict=True), start=1
    ):
        fingerprint = _check_entry(entry, raw, digest, index, report)
        _require(months == [(w.n_rows, w.repeat.n_rows, w.new.n_rows) for w in entry.windows])
        group = groups.setdefault(entry.name, [])
        _require(all(old.seed != entry.seed and old.settings_hash == digest for old, _ in group))
        group.append((entry, fingerprint))
    _require(report.reference in groups)
    return groups


def _replay_only(raw: dict[str, JsonValue]) -> bool:
    return any(raw.get(key) is not None for key in _UNRETAINED) or (
        raw.get("category_rerank") == "top5_neighbour_logit_v1"
    )


def _publishable(counts: Counts) -> bool:
    filed_correct = counts.n_filed - counts.filed_errors
    deferred_correct = counts.n_correct - filed_correct
    cells = (
        filed_correct,
        counts.filed_errors,
        deferred_correct,
        counts.n_rows - counts.n_filed - deferred_correct,
    )
    return counts.n_rows >= _MIN_GROUP and all(is_publishable(cell, _MIN_GROUP) for cell in cells)


def _metrics(counts: Counts, visible: bool) -> dict[str, JsonValue]:
    if not visible:
        return dict.fromkeys(_METRICS)
    return {
        "evaluated": counts.n_rows,
        "filed": counts.n_filed,
        "errors": counts.filed_errors,
        "correct": counts.n_correct,
        "filing_rate": counts.n_filed / counts.n_rows,
        "filed_error_rate": counts.filed_errors / counts.n_filed if counts.n_filed else None,
        "accuracy": counts.n_correct / counts.n_rows,
    }


def _export_candidates(
    report: ReplayReport, config: _Config, spec: TaskSpec, version: int
) -> tuple[list[dict[str, JsonValue]], dict[str, JsonValue]]:
    groups = _group_entries(report, config)
    windows: dict[str, list[WindowCounts]] = {
        name: [window for entry, _ in entries for window in entry.windows]
        for name, entries in groups.items()
    }
    pooled = {name: pooled_counts(parts) for name, parts in windows.items()}
    _require(report.candidates == [
        ReplayCandidate(name=name, windows=pool_seeds(parts), pooled=pooled[name])
        for name, parts in windows.items()
    ])  # fmt: skip
    choice = choose(
        windows, report.reference, Fraction(str(spec.gate.max_accepted_error)),
        report.confirm_months, planned=report.months, wanted=report.windows,
    )  # fmt: skip
    _require(report.choice == choice)
    indices = {name: index for index, name in enumerate(groups, start=1)}
    totals = sorted({counts.n_rows for counts in pooled.values()})
    safe_difference = all(b - a >= _MIN_GROUP for a, b in pairwise(totals))
    candidates: list[dict[str, JsonValue]] = []
    for verdict in choice.verdicts:
        name = verdict.name
        entries = groups[name]
        first, model = entries[0]
        counts = pooled[name]
        visible = (
            safe_difference
            and _publishable(counts)
            and all(_publishable(pooled_counts(entry.windows)) for entry, _ in entries)
        )
        gate = "not_evaluated"
        if verdict.is_reference:
            gate = "reference"
        elif verdict.totals is not None:
            gate = "qualified" if verdict.qualified else "not_qualified"
        candidate: dict[str, JsonValue] = {
            "index": indices[name],
            "role": "reference" if verdict.is_reference else "candidate",
            "candidate_fingerprint": first.settings_hash,
            "model_fingerprint": model,
            "gate": gate,
            "metrics": _metrics(counts, visible),
        }
        if version > 1 and _replay_only(config.entries[first.index - 1]):
            candidate |= {"replay_only": True, "model_fingerprint": "unknown"}
        candidates.append(candidate)
    return candidates, {
        "reason": choice.reason,
        "chosen_index": None if choice.chosen is None else indices[choice.chosen],
        "winner_index": None if choice.winner is None else indices[choice.winner],
    }


def _schema_version(config: _Config, asked: int | None) -> int:
    """Version 1 cannot mark an evidence confidence, so such a run has version 2 only."""
    fitted = any(raw.get("rerank_confidence") is not None for raw in config.entries)
    _require(not (fitted and asked == 1))
    return asked or (2 if fitted else 1)


def _markdown(
    version: int,
    candidates: list[dict[str, JsonValue]],
    selection: dict[str, JsonValue],
    source: str,
    config: str,
) -> bytes:
    lines = [
        "# Visible classification replay",
        "",
        f"Schema version {version} · Local only",
        "",
        f"- Source SHA-256 `{source}`",
        f"- Config SHA-256 `{config}`",
        "- Isolation tier `unknown`",
        "- Scorer code hash `unknown`",
        f"- Selection `{selection['reason']}`",
        f"- Chosen candidate {selection['chosen_index'] or 'none'}",
        f"- Confirmed winner {selection['winner_index'] or 'none'}",
        "",
        "| Index | Role | Replay gate | Evaluated | Filed | Filed errors | Top-1 correct "
        "| Filing rate | Filed error rate | Top-1 accuracy |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in candidates:
        metrics = _OBJECT.validate_python(row["metrics"])
        values = [row["index"], row["role"], row["gate"], *(metrics[key] for key in _METRICS)]
        cells = ["—" if value is None else str(value) for value in values]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    lines.extend(
        f"- Candidate {row['index']} settings `{row['candidate_fingerprint']}`, "
        f"model `{row['model_fingerprint']}`"
        for row in candidates
    )
    lines.extend(
        f"- Candidate {row['index']} {_REPLAY_ONLY_NOTE}"
        for row in candidates
        if "replay_only" in row
    )
    lines.extend(("", *(f"- {caveat}" for caveat in _CAVEATS), ""))
    return "\n".join(lines).encode("utf-8")


def _read(project: Project, run: str, asked: int | None) -> tuple[bytes, bytes]:
    directory = project.paths().run_dir(run)
    meta = _Meta.model_validate(
        _json_object(_read_visible(directory / "record.json", project.root))
    )
    config_bytes = _read_visible(directory / "config.json", project.root)
    config = _Config.model_validate(_json_object(config_bytes), strict=True)
    _require(meta.task == config.task)
    report_bytes = _read_visible(directory / "replay" / "report.json", project.root)
    report = ReplayReport.model_validate_json(report_bytes, strict=True)
    # Reject missing or unexpected fields even in nested models with defaults.
    _require(
        canonical_json(_json_object(report_bytes)) == canonical_json(report.model_dump(mode="json"))
    )
    _check_identity(report, config, run)
    version = _schema_version(config, asked)
    spec = _saved_task(project, config)
    candidates, selection = _export_candidates(report, config, spec, version)
    source, config_hash = sha256_bytes(report_bytes), sha256_bytes(config_bytes)
    payload: dict[str, JsonValue] = {
        "schema_version": version,
        "evidence": "visible_classification_replay",
        "privacy_class": "local_only",
        "source_sha256": source,
        "config_sha256": config_hash,
        "provenance": {"isolation_tier": "unknown", "scorer_code_hash": "unknown"},
        "min_group": _MIN_GROUP,
        "candidates": list[JsonValue](candidates),
        "selection": selection,
        "caveats": list(_CAVEATS),
    }
    markdown = _markdown(version, candidates, selection, source, config_hash)
    return canonical_json(payload) + b"\n", markdown


def _write(output: Path, machine: bytes, markdown: bytes) -> None:
    output.mkdir(mode=0o700)
    created: list[Path] = []
    try:
        for filename, data in (("report.json", machine), ("report.md", markdown)):
            path = output / filename
            with path.open("xb") as handle:
                created.append(path)
                handle.write(data)
    except OSError:
        for path in created:
            path.unlink()
        output.rmdir()
        raise


def main(argv: Sequence[str] | None = None) -> int:
    """Write the two reports to a new directory in the visible project."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--output-dir", required=True, metavar="NAME")
    parser.add_argument(
        "--schema-version", type=int, choices=(1, 2),
        help="Default 2 for a run with rerank_confidence, which has no version 1, else 1.",
    )  # fmt: skip
    args = parser.parse_args(argv)
    try:
        _require(_RUN_ID.fullmatch(args.run) is not None)
        _require(_OUTPUT_NAME.fullmatch(args.output_dir) is not None)
        project = Project.open_visible(args.project)
        machine, markdown = _read(project, args.run, args.schema_version)
        _write(project.root / args.output_dir, machine, markdown)
    except (OSError, ValueError, SubledgerError, RecursionError):
        sys.stderr.write(
            "E_VALIDATION: The replay is invalid or the export directory could not be created.\n"
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
