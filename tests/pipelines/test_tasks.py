"""SPEC-015 section 1.10: a chain that uses the model of another task. All data is synthetic."""

import copy
import json
import shutil
import stat
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pyarrow.parquet
import pytest
import yaml

from subledger.api import pipeline_upstream
from subledger.api import pipelines as api_pipelines
from subledger.backends.base import ArtifactManifest, verify_manifest
from subledger.backends.conformance import WORKER_GROUP
from subledger.backends.registry import load_predictor
from subledger.core.errors import SubledgerError
from subledger.core.ids import sha256_file
from subledger.core.types import JsonValue
from subledger.pipelines.builtin.tasks import (
    BLOCKS,
    FromTaskConfig,
    KeepLabelsConfig,
    ScoredFacts,
    UpstreamFacts,
    check_v13,
)
from subledger.pipelines.chain import load_chain_predictor
from subledger.pipelines.types import LABELLED_ROWS, TABLE_TYPES, NoConfig
from subledger.shapes.enums import Shape
from subledger.storage.project import Project
from subledger.testing.project import write_csv, write_task
from tests.cli.conftest import Cli, LockedProject, cli
from tests.pipelines.test_match_run import MATCH_TASK, example, match_project

__all__ = ["cli"]

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

_UPSTREAM = "tag-kind"
_TRANSFER = "Own transfer: $1, yes?"  # a label with odd text
_SPEND = "card spend"
_PHRASES = (
    "transfer to",
    "transfer from",
    "xfer to",
    "xfer from",
    "funds moved to",
    "funds received from",
    "incoming transfer",
    "online transfer",
)
_PLACES = ("fernvault savings", "brindlecrest payroll", "quillmoor operating", "tallowick tax")
_SHOPS = ("coffee", "taxi", "hotel", "software", "printing", "parking", "catering", "books")

_CUT = date(2025, 3, 1)
_DATES = (
    "model.from_task needs both tasks to hold a locked holdout with a time split, and every "
    "train and dev record of this task to be dated before the holdout of the upstream task."
)


class _Model:
    """Reads `<label>|<confidence>` from the description and keeps what it was shown."""

    manifest: ArtifactManifest

    def __init__(self) -> None:
        self.seen: list[Mapping[str, JsonValue]] = []

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        self.seen.extend(inputs)
        parts = [str(item["description"]).split("|") for item in inputs]
        return [{"label": label, "confidence": float(score)} for label, score in parts]


def test_req_015_50_label_and_keep_blocks() -> None:
    """REQ-015-50: the two steps between the upstream model and the pairs."""
    label, keep, _from_task = BLOCKS
    assert label.descriptor.outputs == {"rows": LABELLED_ROWS}
    assert LABELLED_ROWS in TABLE_TYPES
    assert keep.descriptor.inputs["rows"].accepts == [LABELLED_ROWS]
    assert label.apply is not None
    assert keep.apply is not None
    texts = {
        "r1": "Transfer|0.57",  # at the limit
        "r2": "Transfer|0.5699",  # under it
        "r3": "transfer|0.99",  # another label: case matters
        "r4": "Transfer |0.99",  # and so does a space
        "r5": "Card payment|1.0",
        "r6": "Überweisung|0.8",
        "r7": "Other|0.99",
    }
    records: list[JsonValue] = [{"record_id": i, "description": t} for i, t in texts.items()]
    cases: list[dict[str, JsonValue]] = [
        {"case_id": "c1", "records": records},
        {"case_id": "c2", "records": [{"record_id": "r8", "description": "Other|0.9"}]},
        {"case_id": "c3", "records": []},
    ]
    model = _Model()
    labelled = label.apply(NoConfig(), {"model": model}, cases)
    assert [case["case_id"] for case in labelled] == ["c1", "c2", "c3"]
    assert labelled[0]["records"] == records  # the labels sit beside the records
    # The model gets record fields only: no id, and nothing of the case.
    assert all(set(item) == {"description"} for item in model.seen)

    config = KeepLabelsConfig(
        labels=["Transfer", "Card payment", "Überweisung"], min_confidence_bp=5700
    )
    kept = keep.apply(config, {}, labelled)
    ids = [[r["record_id"] for r in case["records"]] for case in kept]  # type: ignore[index, union-attr]
    assert ids == [["r1", "r5", "r6"], [], []]  # no case is dropped
    assert [set(case) for case in kept] == [{"case_id", "records"}] * 3
    assert keep.apply(KeepLabelsConfig(labels=["Other"]), {}, labelled)[1]["records"]  # limit 0
    for wrong in ({"labels": []}, {"labels": ["a"], "min_confidence_bp": 10_001}):
        with pytest.raises(ValueError, match=r"labels|min_confidence_bp"):
            KeepLabelsConfig.model_validate(wrong)


def _upstream() -> UpstreamFacts:
    return UpstreamFacts(
        shape=Shape.CLASSIFY,
        succeeded=True,
        replay=False,
        run_spec_hash="up",
        spec_hash="up",
        frozen_spec_hash="up",
        split_method="time",
        first_holdout_day=_CUT,
        read_fields={"description": "string"},
    )


def _scored() -> ScoredFacts:
    return ScoredFacts(
        record_fields={"description": "string", "amount": "Money"},
        spec_hash="down",
        frozen_spec_hash="down",
        split_method="time",
        days=(date(2025, 1, 5), date(2025, 2, 28)),
    )


type _Up = Callable[[UpstreamFacts], UpstreamFacts | None]
type _Down = Callable[[ScoredFacts], ScoredFacts]

_FAULTS: list[tuple[str, _Up, _Down, str]] = [
    ("no_run", lambda u: None, lambda s: s, "needs a run of the task it names"),
    ("shape", lambda u: replace(u, shape=Shape.MATCH), lambda s: s, "Classify task"),
    ("failed", lambda u: replace(u, succeeded=False), lambda s: s, "did not succeed"),
    ("replay", lambda u: replace(u, replay=True), lambda s: s, "replay run"),
    ("run_spec", lambda u: replace(u, run_spec_hash="old"), lambda s: s, "frozen spec"),
    ("changed_spec", lambda u: replace(u, spec_hash="new"), lambda s: s, "frozen spec"),
    ("no_field", lambda u: u, lambda s: replace(s, record_fields={}), "'description'"),
    (
        "field_type",
        lambda u: u,
        lambda s: replace(s, record_fields={"description": "integer"}),
        "'description'",
    ),
    (
        "upstream_unlocked",
        lambda u: replace(u, frozen_spec_hash=None, split_method=None, first_holdout_day=None),
        lambda s: s,
        _DATES,
    ),
    ("upstream_random", lambda u: replace(u, split_method="random"), lambda s: s, _DATES),
    ("unknown_cut", lambda u: replace(u, first_holdout_day=None), lambda s: s, _DATES),
    (
        "scored_unlocked",
        lambda u: u,
        lambda s: replace(s, frozen_spec_hash=None, split_method=None),
        _DATES,
    ),
    ("scored_random", lambda u: u, lambda s: replace(s, split_method="random"), _DATES),
    ("scored_changed", lambda u: u, lambda s: replace(s, spec_hash="new"), _DATES),
    ("no_date", lambda u: u, lambda s: replace(s, days=(*s.days, None)), _DATES),
    ("on_the_cut", lambda u: u, lambda s: replace(s, days=(*s.days, _CUT)), _DATES),
    ("after_the_cut", lambda u: u, lambda s: replace(s, days=(date(2026, 1, 1),)), _DATES),
]


@pytest.mark.parametrize(
    ("upstream", "scored", "expected"),
    [case[1:] for case in _FAULTS],
    ids=[case[0] for case in _FAULTS],
)
def test_req_015_51_v13_refuses(upstream: _Up, scored: _Down, expected: str) -> None:
    """REQ-015-51: each condition of V13 refuses, and a date fault says nothing of a date."""
    assert check_v13(_upstream(), _scored()) == ()
    facts = upstream(_upstream())
    faults = check_v13(facts, scored(_scored()))
    assert len(faults) == 1
    assert expected in faults[0].text
    if expected == _DATES:
        assert (faults[0].text, faults[0].expected, faults[0].actual) == (_DATES, None, None)
    assert "2025" not in f"{faults} {facts}"  # the first holdout date is never shown


@dataclass(frozen=True)
class _Two:
    """A Match project that also holds a trained Classify task."""

    project: LockedProject
    run_id: str  # the upstream run
    task: str = _UPSTREAM

    @property
    def served(self) -> Path:
        run_dir = self.project.root / "runs" / self.run_id
        config = json.loads((run_dir / "config.json").read_bytes())
        return run_dir / "artifacts" / str(config.get("serving_rung", "candidate"))


_TIME = "{method: time, train: 60, dev: 10, holdout: 30, time_field: date}"
_RANDOM = "{method: random, allow_random: true, train: 60, dev: 10, holdout: 30}"


def _classify_run(
    project: LockedProject,
    name: str,
    holdout: date,
    *,
    upstream_class: str = "public",
    split: str = _TIME,
) -> str:
    """Carve and train a Classify task whose time holdout starts on `holdout`. Return the run.

    The train and dev rows (the first 168 of 240) are dated in 2024, before the holdout of the
    Match task.
    """
    # YAML holds the odd label in quotes.
    write_task(
        Project.open(project.root),
        name,
        labels=(f'"{_TRANSFER}"', _SPEND),
        privacy_class=upstream_class,
        split=split,
    )
    early = date(2024, 1, 1)
    rows = [
        {
            "date": (
                early + timedelta(days=i) if i < 168 else holdout + timedelta(days=i - 168)
            ).isoformat(),
            "description": f"{_PHRASES[i // 2 % 8]} {_PLACES[i // 16 % 4]} #{i}"
            if i % 2
            else f"{_SHOPS[i // 2 % 8]} purchase #{i}",
            "amount": f"{i + 1}.25",
            "currency": "USD",
            "category": _TRANSFER if i % 2 else _SPEND,
        }
        for i in range(240)
    ]
    source = write_csv(project.root.parent / f"{name}.csv", rows)
    carve = project.run("data", "carve", "--task", name, str(source), "--provenance", "synthetic")
    assert carve.code == 0, carve.stdout
    dataset = carve.envelope["data"]["ds_id"]
    started = project.run("run", "start", "--task", name, "--dataset", dataset)
    assert started.code == 0, started.stdout
    return started.envelope["data"]["run_id"]


def _two_tasks(cli: Cli, tmp_path: Path, upstream_class: str = "public") -> _Two:
    project = match_project(cli, tmp_path, "public", max_error="0.2")
    holdout = date(2026, 1, 1)  # after every Match row (2025)
    run_id = _classify_run(project, _UPSTREAM, holdout, upstream_class=upstream_class)
    return _Two(project, run_id)


def _document(two: _Two, name: str = "pipeline-date-gap.yaml") -> dict[str, Any]:
    """The example pipeline, with the records that the upstream model calls transfers."""
    document = example(name, two.project.dataset_id)
    steps = document["steps"]
    steps["kind"] = {
        "uses": "model.from_task@1",
        "config": {"task": two.task, "run": two.run_id},
    }
    steps["labelled"] = {
        "uses": "apply.label_records@1",
        "in": {"rows": "rows.rows", "model": "kind.model"},
    }
    steps["likely"] = {
        "uses": "rows.keep_labels@1",
        "config": {"labels": [_TRANSFER]},
        "in": {"rows": "labelled.rows"},
    }
    if "model" in steps:  # the pair model learns on the cases, and serves the filtered ones
        steps["train_pairs"] = copy.deepcopy(steps["pairs"])  # YAML takes no alias
        steps["model"]["in"] = {"train": "train_pairs.pairs", "dev": "train_pairs.pairs"}
    steps["pairs"]["in"] = {"rows": "likely.rows"}
    return document


def _pipeline(two: _Two, command: str, document: Mapping[str, Any]) -> Any:
    path = two.project.root / "two-task.yaml"
    path.write_text(yaml.safe_dump(document, sort_keys=False), "utf-8")
    return two.project.run("pipeline", command, "--file", str(path))


def _run(two: _Two, document: Mapping[str, Any]) -> Path:
    result = _pipeline(two, "run", document)
    assert result.code == 0, result.stdout
    return two.project.root / "runs" / result.envelope["data"]["run_id"]


def _score(two: _Two, run_dir: Path) -> int:
    scored = two.project.run("eval", "run", "--task", MATCH_TASK, "--run", run_dir.name)
    return scored.code


_SCORED = (0, 4)  # exit 4 is a failed gate: the run was scored


def _case() -> str:
    """Two records of a transfer, and a purchase with the amount that would also match."""
    records = [
        ("out", "transfer to fernvault savings #1", -5000),
        ("in", "transfer from quillmoor operating #3", 5000),
        ("shop", "coffee purchase #2", 5000),
    ]
    return json.dumps(
        {
            "case_id": "one",
            "records": [
                {
                    "record_id": record_id,
                    "date": "2026-03-02",
                    "account": "quillmoor operating",
                    "description": text,
                    "amount": {"amount_minor": minor, "currency": "USD"},
                }
                for record_id, text, minor in records
            ],
        }
    )


def _predict(two: _Two, run_dir: Path) -> Any:
    return two.project.run(
        "predict", "run", "--task", MATCH_TASK, "--run", run_dir.name, "--input", _case()
    )


def _runs(two: _Two) -> list[str]:
    return sorted(path.name for path in (two.project.root / "runs").iterdir())


def test_req_015_50_two_task_chain_is_scored(cli: Cli, tmp_path: Path) -> None:
    """REQ-015-50: a Match pipeline runs, is scored and predicts with a Classify model first."""
    two = _two_tasks(cli, tmp_path)
    document = _document(two)

    checked = _pipeline(two, "check", document)
    assert checked.code == 0, checked.stdout
    codes = [warning["code"] for warning in checked.envelope["warnings"]]
    assert codes == ["upstream_not_champion"]

    # A hand-made upstream folder that a chain cannot hold is refused before any run exists.
    manifest_file = two.served / "manifest.json"
    kept = manifest_file.read_bytes()
    before = _runs(two)
    (two.served / "members.json").write_text("{}", "utf-8")
    refused = _pipeline(two, "run", document)
    assert refused.error_code == "E_PIPELINE_INVALID", refused.stdout
    assert "V13" in refused.stdout
    assert "other run folders" in refused.stdout
    (two.served / "members.json").unlink()
    manifest_file.chmod(stat.S_IRUSR | stat.S_IWUSR)
    nested = {**json.loads(kept), "predictor": "chain"}
    manifest_file.write_text(json.dumps(nested), "utf-8")
    refused = _pipeline(two, "check", document)
    assert refused.error_code == "E_PIPELINE_INVALID", refused.stdout
    assert "is itself a chain" in refused.stdout
    manifest_file.write_bytes(kept)
    assert _runs(two) == before

    run_dir = _run(two, document)
    config = json.loads((run_dir / "config.json").read_bytes())
    assert config["upstream"] == [{"task": _UPSTREAM, "run_id": two.run_id}]
    assert (config["privacy_class"], config["privacy_allow"]) == ("public", [])
    assert _score(two, run_dir) in _SCORED
    report = (run_dir / "report.json").read_text("utf-8")
    assert json.loads(report)["evidence"] == "smoke"

    predicted = _predict(two, run_dir)
    assert predicted.code == 0 or predicted.error_code == "E_NEEDS_REVIEW", predicted.stdout
    item = predicted.envelope["data"]["items"][0]
    # The purchase has the amount of a match, and the filter took it out.
    assert sorted(item["links"] + item["review"]) == [["in", "out"]]
    for text in (predicted.stdout, report, checked.stdout):
        assert _TRANSFER not in text
        assert _SPEND not in text

    # The labels of another task are let in for an upstream member only.
    chain = run_dir / "artifacts" / "chain"
    manifest = verify_manifest(chain)
    assert not {_TRANSFER, _SPEND} & set(manifest.labels)
    assert load_predictor(chain)
    own = [member.model_copy(update={"upstream": None}) for member in manifest.members]
    with pytest.raises(SubledgerError):
        load_chain_predictor(chain, manifest.model_copy(update={"members": own}))


def test_req_015_53_training_uses_unfiltered_cases(cli: Cli, tmp_path: Path) -> None:
    """REQ-015-53: no `fit` port after the upstream model; a model of the cases serves them
    filtered."""
    two = _two_tasks(cli, tmp_path)
    document = _document(two, "pipeline-pair-logreg.yaml")
    wrong = _document(two, "pipeline-pair-logreg.yaml")
    wrong["steps"]["model"]["in"] = {"train": "pairs.pairs", "dev": "pairs.pairs"}

    refused = _pipeline(two, "check", wrong)
    assert refused.error_code == "E_PIPELINE_INVALID", refused.stdout
    assert "V6 /steps/model/in/train" in refused.stdout

    run_dir = _run(two, document)
    assert _score(two, run_dir) in _SCORED
    predicted = _predict(two, run_dir)
    assert predicted.code == 0 or predicted.error_code == "E_NEEDS_REVIEW", predicted.stdout
    item = predicted.envelope["data"]["items"][0]
    assert all("shop" not in link for link in item["links"] + item["review"])


def test_req_015_54_member_is_bound(cli: Cli, tmp_path: Path) -> None:
    """REQ-015-54: the copy names its upstream run and manifest hash, and a changed file in it
    or in a member of it stops the evaluation."""
    two = _two_tasks(cli, tmp_path, upstream_class="local_only")  # the Match task is public
    # Give the upstream artifact a member of its own: a copy of itself, made by hand.
    served = two.served
    inner = verify_manifest(served)
    nested = served / "members" / "inner"
    nested.mkdir(parents=True)
    for name in [*(entry.path for entry in inner.files), "manifest.json"]:
        shutil.copyfile(served / name, nested / name)
    manifest_file = served / "manifest.json"
    manifest = json.loads(manifest_file.read_bytes())
    listed = {"name": "inner", "manifest_sha256": sha256_file(nested / "manifest.json")}
    manifest_file.chmod(stat.S_IRUSR | stat.S_IWUSR)
    manifest_file.write_text(json.dumps({**manifest, "members": [listed]}), "utf-8")

    run_dir = _run(two, _document(two))

    chain = run_dir / "artifacts" / "chain"
    [member] = verify_manifest(chain).members
    assert member.upstream is not None
    assert (member.upstream.task, member.upstream.run_id) == (_UPSTREAM, two.run_id)
    assert member.manifest_sha256 == sha256_file(manifest_file)
    copy = chain / "members" / member.name
    for folder in (copy, copy / "members" / "inner"):
        target = folder / inner.files[0].path
        target.chmod(stat.S_IRUSR | stat.S_IWUSR)
        content = target.read_bytes()
        target.write_bytes(content + b" ")
        assert _score(two, run_dir) not in _SCORED
        target.write_bytes(content)
    assert _score(two, run_dir) in _SCORED

    # The run and the chain keep the class of both tasks, and the stricter of the two holds.
    config_file = run_dir / "config.json"
    config = json.loads(config_file.read_bytes())
    stored = json.loads((chain / "chain.json").read_bytes())["privacy"]
    assert config["privacy_class"] == stored["privacy_class"] == "local_only"
    config_file.chmod(stat.S_IRUSR | stat.S_IWUSR)
    looser = {**config, "privacy_class": "public", "privacy_allow": []}
    config_file.write_text(json.dumps(looser), "utf-8")
    predicted = _predict(two, run_dir)
    assert predicted.envelope["data"]["result_ref"]
    assert "items" not in predicted.envelope["data"]
    manifest = verify_manifest(chain)
    chain_file = chain / "chain.json"
    chain_file.chmod(stat.S_IRUSR | stat.S_IWUSR)
    steps = json.loads(chain_file.read_bytes())["steps"]
    chain_file.write_text(json.dumps({"steps": steps}), "utf-8")
    with pytest.raises(SubledgerError):
        load_chain_predictor(chain, manifest)


def _last_scored_day(project: LockedProject) -> date:
    """The latest date of a train or dev record of the Match task, which no case holds first."""
    path = next((project.root / "data" / MATCH_TASK).rglob("rows.parquet"))
    rows: list[dict[str, str]] = pyarrow.parquet.read_table(path).to_pylist()
    cases: list[list[dict[str, str]]] = [
        json.loads(row["input_json"])["records"] for row in rows if row["split"] in ("train", "dev")
    ]
    last = max(record["date"] for case in cases for record in case)
    # So a check of the first record of each case alone would miss it.
    assert last > max(case[0]["date"] for case in cases)
    return date.fromisoformat(last)


@contextmanager
def _edited(path: Path, **changes: object) -> Iterator[None]:
    """A JSON file with `changes`, put back afterwards."""
    path.chmod(stat.S_IRUSR | stat.S_IWUSR)
    kept = path.read_bytes()
    path.write_text(json.dumps({**json.loads(kept), **changes}), "utf-8")
    try:
        yield
    finally:
        path.write_bytes(kept)


def _refused(two: _Two, document: Mapping[str, Any], *texts: str) -> None:
    before = _runs(two)
    result = _pipeline(two, "run", document)
    assert result.error_code == "E_PIPELINE_INVALID", result.stdout
    for text in ("V13", *texts):
        assert text in result.stdout, result.stdout
    assert _runs(two) == before


def test_req_015_51_v13_refuses_a_real_run(  # noqa: PLR0915 - one project serves every case
    cli: Cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-51, REQ-015-54: V13 and the copy read what the project holds. One project for
    every case."""
    project = match_project(cli, tmp_path, "public", max_error="0.2")
    last = _last_scored_day(project)
    two = _Two(project, _classify_run(project, _UPSTREAM, last + timedelta(days=1)))
    document = _document(two)
    accepted = _pipeline(two, "check", document)
    assert accepted.code == 0, accepted.stdout

    run_dir = project.root / "runs" / two.run_id
    config = run_dir / "config.json"
    with _edited(config, purpose="replay"):
        _refused(two, document, "is a replay run")
    with _edited(config, task_spec_hash="sh_0000000000000000"):
        _refused(two, document, "was not made from the frozen spec")
    with _edited(config, serving_rung="../x"):
        _refused(two, document, "has no artifact")
    metrics = run_dir / "dev_metrics.json"
    metrics.rename(run_dir / "kept.json")
    _refused(two, document, "did not succeed")
    (run_dir / "kept.json").rename(metrics)
    spec_file = project.root / "tasks" / _UPSTREAM / "task.yaml"
    spec = spec_file.read_text("utf-8")
    text = "{type: string, minLength: 1}"
    spec_file.write_text(spec.replace(text, "{type: string, format: uri}"), "utf-8")
    _refused(two, document, "reads the field 'description'", "another type", "frozen spec")
    spec_file.write_text(spec, "utf-8")

    evidence = api_pipelines._evidence  # pyright: ignore[reportPrivateUsage] - one source real
    with monkeypatch.context() as patch:  # only the second source, the upstream, is synthetic
        patch.setattr(
            api_pipelines,
            "_evidence",
            lambda *args: "real" if args[1] == MATCH_TASK else evidence(*args),
        )
        checked = _pipeline(two, "check", document)
    assert checked.envelope["data"]["evidence"] == "smoke", checked.stdout

    copy_artifact = pipeline_upstream.copy_artifact

    def changed(source: Path, target: Path) -> None:
        copy_artifact(source, target)
        with (target / "manifest.json").open("ab") as handle:
            handle.write(b"\n")

    with monkeypatch.context() as patch:
        patch.setattr(pipeline_upstream, "copy_artifact", changed)
        result = _pipeline(two, "run", document)
    assert "changed after it was checked" in result.stdout, result.stdout

    # Last, because each needs a task of its own: the cut on the last scored date, another
    # task's run, and a holdout that is not split by time.
    equal = _Two(project, _classify_run(project, "tag-equal", last), "tag-equal")
    _refused(equal, _document(equal), _DATES)
    run_id = _classify_run(project, "tag-random", last + timedelta(days=1), split=_RANDOM)
    shuffled = _Two(project, run_id, "tag-random")
    _refused(shuffled, _document(shuffled), _DATES)
    other = _document(replace(two, task="tag-equal"))
    _refused(two, other, "needs a run of the task it names")
    unsafe = _pipeline(two, "check", _document(replace(two, task="../x")))
    assert "/config/task" in unsafe.stdout, unsafe.stdout
    # `earliest_day` refuses such a split too, so only the fact itself shows the method.
    config_of = FromTaskConfig(task=shuffled.task, run=shuffled.run_id)
    opened = pipeline_upstream._open(Project.open(project.root), "kind", config_of)  # pyright: ignore[reportPrivateUsage]
    assert opened.facts is not None
    assert opened.facts.split_method == "random"
