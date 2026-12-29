"""The whole file is checked before anything trains. All data is synthetic."""

from collections.abc import Callable, Mapping, Sequence
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import BaseModel

from subledger.api import pipelines as pipelines_module
from subledger.backends.base import BackendProtocol, CostEstimate
from subledger.backends.local_cpu import LocalCpuBackend
from subledger.core.errors import ErrorCode, OpFailure
from subledger.hardware.profile import HardwareProfile
from subledger.pipelines.builtin import apply as apply_family
from subledger.pipelines.checker import CheckedStep, check_pipeline, read_document
from subledger.pipelines.faults import Faults
from subledger.pipelines.limits import check_models
from subledger.pipelines.registry import BUILTIN_BLOCKS
from subledger.pipelines.types import MODEL, ROWS, Block, BlockDescriptor, NoConfig, Port
from subledger.registry.loader import Registry, load_registry
from subledger.shapes.enums import Shape
from subledger.taskspec.models import LimitsSpec
from tests.pipelines.conftest import LockedProject, document, write_pipeline

Edit = Callable[[dict[str, Any]], None]

# A block that keeps only dev rows: no built-in block can put them on a `fit` port.
_DEV_ONLY = Block(
    BlockDescriptor(
        name="test.dev_only",
        version=1,
        summary="Synthetic: passes on the dev rows.",
        shapes=[Shape.CLASSIFY],
        inputs={"rows": Port(accepts=[ROWS], use="tune")},
        outputs={"rows": ROWS},
        config_model=NoConfig,
        phase="apply",
        runs_as="inline",
        determinism="exact",
        whole_batch=False,
        source="builtin",
    ),
    apply=apply_family.BLOCKS[0].apply,
)
_BLOCKS: Mapping[str, Block] = {**BUILTIN_BLOCKS, "test.dev_only@1": _DEV_ONLY}


def _faults(content: dict[str, Any], shape: Shape = Shape.CLASSIFY) -> list[str]:
    with pytest.raises(OpFailure) as refused:
        check_pipeline(read_document(yaml.safe_dump(content).encode()), shape, _BLOCKS)
    assert {item.code for item in refused.value.errors} == {ErrorCode.E_PIPELINE_INVALID}
    return [item.message.partition(": ")[0] for item in refused.value.errors]


def _v1_block(content: dict[str, Any]) -> None:
    content["steps"]["model"]["uses"] = "train.nothing@1"


def _v1_config(content: dict[str, Any]) -> None:
    content["steps"]["model"]["config"] = {"max_iter": "synthetic-secret-value"}


def _v2_type(content: dict[str, Any]) -> None:
    content["steps"]["model"]["in"]["train"] = "baselines.models"


def _v2_empty(content: dict[str, Any]) -> None:
    del content["steps"]["threshold"]["in"]["dev"]


def _v3_unused(content: dict[str, Any]) -> None:
    content["steps"]["spare"] = {
        "uses": "apply.classifier@1",
        "in": {"rows": "rows.rows", "model": "model.model"},
    }


def _v3_cycle(content: dict[str, Any]) -> None:
    content["steps"]["output"]["in"]["rows"] = "output.predictions"


def _v5(content: dict[str, Any]) -> None:
    content["steps"]["kept"] = {"uses": "test.dev_only@1", "in": {"rows": "rows.rows"}}
    content["steps"]["model"]["in"]["train"] = "kept.rows"


def _v8_comparators(content: dict[str, Any]) -> None:
    del content["steps"]["chain"]["in"]["baselines"]
    del content["steps"]["baselines"]


def _v8_no_chain(content: dict[str, Any]) -> None:
    for name in ("chain", "threshold", "output", "model", "baselines"):
        del content["steps"][name]
    content["steps"]["model"] = {
        "uses": "train.classify_baselines@1",
        "in": {"train": "rows.rows", "dev": "rows.rows"},
    }


def _v8_threshold(content: dict[str, Any]) -> None:
    """The threshold is fitted on a second output, and the chain freezes the first."""
    content["steps"]["other"] = {
        "uses": "apply.classifier@1",
        "in": {"rows": "rows.rows", "model": "model.model"},
    }
    content["steps"]["threshold"]["in"]["output"] = "other.predictions"


def _v12(content: dict[str, Any]) -> None:
    content["gate"] = {"coverage": 0.0}


CASES: list[tuple[Edit, str]] = [
    (_v1_block, "V1 /steps/model/uses"),
    (_v1_config, "V1 /steps/model/config/max_iter"),
    (_v2_type, "V2 /steps/model/in/train"),
    (_v2_empty, "V2 /steps/threshold/in/dev"),
    (_v3_unused, "V3 /steps/spare"),
    (_v3_cycle, "V3 /steps"),
    (_v5, "V5 /steps/model/in/train"),
    (_v8_comparators, "V8 /steps/chain/in/baselines"),
    (_v8_threshold, "V8 /steps/chain/in/threshold"),
    (_v12, "V12 /gate"),
]


def test_req_015_03_the_composed_file_passes() -> None:
    checked = check_pipeline(
        read_document(yaml.safe_dump(document()).encode()), Shape.CLASSIFY, BUILTIN_BLOCKS
    )
    assert [step.name for step in checked.steps] == list(document()["steps"])  # pyright: ignore[reportArgumentType]
    assert checked.seed == 1337


@pytest.mark.parametrize(("edit", "fault"), CASES, ids=[edit.__name__[1:] for edit, _ in CASES])
def test_req_015_03_each_rule_refuses(edit: Edit, fault: str) -> None:
    """REQ-015-03: each rule refuses the file, and names itself and a JSON pointer."""
    content: dict[str, Any] = document()
    edit(content)
    faults = _faults(content)
    assert fault in faults, faults


def test_req_015_03_each_rule_refuses_v4_and_a_missing_chain() -> None:
    assert "V4 /steps/model/uses" in _faults(document(), Shape.EXTRACT)
    content: dict[str, Any] = document()
    _v8_no_chain(content)
    assert "V8 /steps" in _faults(content)


def test_req_015_03_no_message_repeats_a_value() -> None:
    content: dict[str, Any] = document()
    _v1_config(content)
    content["steps"]["model"]["in"]["synthetic secret key"] = "synthetic-secret-ref"
    with pytest.raises(OpFailure) as refused:
        check_pipeline(read_document(yaml.safe_dump(content).encode()), Shape.CLASSIFY, _BLOCKS)
    assert not any("secret" in item.message for item in refused.value.errors)


def test_req_015_03_a_repeated_key_or_an_alias_is_refused() -> None:
    repeated = yaml.safe_dump(document()) + "name: again\n"
    with pytest.raises(OpFailure) as refused:
        check_pipeline(read_document(repeated.encode()), Shape.CLASSIFY, BUILTIN_BLOCKS)
    assert refused.value.errors[0].message.startswith("V1 /name")
    with pytest.raises(OpFailure):
        read_document(b"a: &x 1\nb: *x\n")


def test_req_015_03_all_faults_are_returned(locked: Callable[..., LockedProject]) -> None:
    """REQ-015-03: three faults give three errors, before a run is created."""
    project = locked()
    content: dict[str, Any] = document(project.dataset_id)
    content["gate"] = {}
    content["steps"]["threshold"]["in"]["output"] = "model.model"
    content["steps"]["model"]["config"] = {"nothing": 1}
    path = write_pipeline(project.root, content)
    for command in ("check", "run"):
        result = project.run("pipeline", command, "--file", str(path))
        assert result.code == 4, result.stdout
        errors = result.envelope["errors"]
        assert sorted(error["message"].partition(" ")[0] for error in errors) == ["V1", "V12", "V2"]
    assert not list((project.root / "runs").glob("run_*"))


def _rename(content: dict[str, Any], old: str, new: str) -> None:
    """Rename a step, and every reference to it."""
    steps: dict[str, Any] = content["steps"]
    content["steps"] = {new if name == old else name: step for name, step in steps.items()}
    for step in content["steps"].values():
        wiring: dict[str, str] = step.get("in", {})
        for port, ref in wiring.items():
            source, _, output = ref.partition(".")
            if source == old:
                wiring[port] = f"{new}.{output}"


def test_req_015_03_certain_faults_survive_an_unknown_block() -> None:
    """REQ-015-03: an unknown block hides no V3 or V8 fault that is certain."""
    content: dict[str, Any] = document()
    content["steps"]["model"]["uses"] = "train.nothing@1"
    content["steps"]["spare"] = {
        "uses": "apply.classifier@1",
        "in": {"rows": "rows.rows", "model": "model.model"},
    }
    del content["steps"]["chain"]["in"]["baselines"]
    assert sorted(_faults(content)) == [
        "V1 /steps/model/uses",
        "V3 /steps/baselines",
        "V3 /steps/spare",
        "V8 /steps/chain/in/baselines",
    ]


def test_req_015_03_an_unknown_or_badly_named_chain_is_not_called_missing() -> None:
    """REQ-015-03: what such a step takes still counts, and it may be the chain."""
    content: dict[str, Any] = document()
    content["steps"]["chain"]["uses"] = "chain.nothing@1"
    assert _faults(content) == ["V1 /steps/chain/uses"]
    content = document()
    _rename(content, "chain", "Chain")
    assert _faults(content) == ["V1 /steps/Chain"]


def test_req_015_03_a_threshold_fault_survives_an_unknown_source() -> None:
    """REQ-015-03: fitted on another step's output, whatever that unknown step gives."""
    content: dict[str, Any] = document()
    content["steps"]["other"] = {"uses": "apply.nothing@1", "in": {"model": "model.model"}}
    content["steps"]["threshold"]["in"]["output"] = "other.predictions"
    assert sorted(_faults(content)) == [
        "V1 /steps/other/uses",
        "V8 /steps/chain/in/threshold",
    ]


def _unreadable_in(content: dict[str, Any]) -> None:
    content["steps"]["chain"]["in"] = "baselines.models"


def _misspelt_in(content: dict[str, Any]) -> None:
    content["steps"]["chain"]["inn"] = content["steps"]["chain"].pop("in")


def _bad_reference(content: dict[str, Any]) -> None:
    content["steps"]["chain"]["in"]["baselines"] = "baselines"


def _unreadable_step(content: dict[str, Any]) -> None:
    content["steps"]["chain"] = "chain.freeze@1"


@pytest.mark.parametrize("edit", [_unreadable_step, _unreadable_in, _misspelt_in, _bad_reference])
def test_req_015_03_unreadable_wiring_reports_no_unused_output(edit: Edit) -> None:
    content: dict[str, Any] = document()
    edit(content)
    assert not [fault for fault in _faults(content) if fault.startswith("V3")]


def test_req_015_03_a_repeated_wiring_key_reports_no_unused_output() -> None:
    text = yaml.safe_dump(document(), sort_keys=False).replace(
        "      baselines: baselines.models\n",
        "      baselines: baselines.models\n      baselines: model.model\n",
    )
    with pytest.raises(OpFailure) as refused:
        check_pipeline(read_document(text.encode()), Shape.CLASSIFY, BUILTIN_BLOCKS)
    faults = [item.message.partition(": ")[0] for item in refused.value.errors]
    assert "V1 /steps/chain/in/baselines" in faults
    assert not [fault for fault in faults if fault.startswith("V3")]


@pytest.mark.parametrize("value", ["!!int ''", "!!bool x", "!!float ''", "!!timestamp foo"])
def test_req_015_03_a_bad_tagged_value_is_refused(value: str) -> None:
    with pytest.raises(OpFailure) as refused:
        read_document(f"seed: {value}\n".encode())
    assert [item.code for item in refused.value.errors] == [ErrorCode.E_PIPELINE_INVALID]


def test_req_015_03_a_merge_key_is_refused() -> None:
    """A merge would hide the second `seed`."""
    text = "<<: {seed: 1}\nseed: 2\n" + yaml.safe_dump(document())
    with pytest.raises(OpFailure) as refused:
        read_document(text.encode())
    assert refused.value.errors[0].code == ErrorCode.E_PIPELINE_INVALID
    assert "merge" in refused.value.errors[0].message


@pytest.mark.parametrize("name", ["con", "prn", "aux", "nul", "com1", "com9", "lpt1", "lpt9"])
def test_req_015_03_a_device_name_is_refused(name: str) -> None:
    content: dict[str, Any] = document()
    _rename(content, "output", name)
    assert _faults(content) == [f"V1 /steps/{name}"]


@pytest.mark.parametrize(
    "name", ["majority", "keyword_rules", "payee_lookup", "tfidf_logreg", "chain"]
)
def test_req_015_03_a_reserved_step_name_is_refused(name: str) -> None:
    content: dict[str, Any] = document()
    _rename(content, "chain", "last")
    _rename(content, "model", name)
    assert _faults(content) == [f"V1 /steps/{name}"]


def test_req_015_03_a_second_source_of_rows_is_refused() -> None:
    content: dict[str, Any] = document()
    content["steps"]["more"] = deepcopy(content["steps"]["rows"])
    content["steps"]["threshold"]["in"]["dev"] = "more.rows"
    assert _faults(content) == ["V5 /steps/rows"]  # the later of the two in run order


def test_req_015_03_the_ngram_setting_has_a_limit() -> None:
    content: dict[str, Any] = document()
    content["steps"]["model"]["config"] = {"ngram_max": 6}
    assert _faults(content) == ["V1 /steps/model/config/ngram_max"]
    content["steps"]["model"]["config"] = {"ngram_max": 5}
    check_pipeline(read_document(yaml.safe_dump(content).encode()), Shape.CLASSIFY, _BLOCKS)


def test_req_015_10_errors_say_how_to_repair() -> None:
    """REQ-015-10: Every `E_PIPELINE_INVALID` item MUST have `path`, `expected`, `actual` and a
    hint, and MUST hold no row text."""
    edits: list[Edit] = [
        value for name, value in globals().items() if name.startswith("_v") and callable(value)
    ]
    assert len(edits) > 5
    for edit in edits:
        content = document()
        edit(content)
        with pytest.raises(OpFailure) as refused:
            check_pipeline(read_document(yaml.safe_dump(content).encode()), Shape.CLASSIFY, _BLOCKS)
        for item in refused.value.errors:
            assert item.path is not None, item.message
            assert item.path.startswith("/")
            assert all((item.expected, item.actual, item.hint, item.next_tool)), item.message
            assert "synthetic-secret-value" not in item.model_dump_json()
    content = document()
    content["steps"]["model"]["in"]["train"] = "baselines.models"
    with pytest.raises(OpFailure) as refused:
        check_pipeline(read_document(yaml.safe_dump(content).encode()), Shape.CLASSIFY, _BLOCKS)
    [wrong] = [item for item in refused.value.errors if item.path == "/steps/model/in/train"]
    assert (wrong.expected, wrong.actual) == (ROWS, "models@1")
    assert wrong.choices == ["rows.rows"]


def _extra(name: str, ports: dict[str, Any], output: str, *, whole_batch: bool = False) -> Block:
    descriptor = _DEV_ONLY.descriptor.model_copy(
        update={
            "name": name,
            "inputs": ports,
            "outputs": {"rows" if output == ROWS else "predictions": output},
            "whole_batch": whole_batch,
        }
    )
    return Block(descriptor, apply=_DEV_ONLY.apply)


def _planned(content: dict[str, Any], block: Block) -> list[str]:
    blocks = {**_BLOCKS, f"{block.descriptor.name}@1": block}
    with pytest.raises(OpFailure) as refused:
        check_pipeline(read_document(yaml.safe_dump(content).encode()), Shape.CLASSIFY, blocks)
    return [item.message.partition(": ")[0] for item in refused.value.errors]


def _refused_v6(_locked: Callable[..., LockedProject], _patch: pytest.MonkeyPatch) -> None:
    relabel = _extra(
        "test.relabel",
        {"rows": Port(accepts=[ROWS], use="apply"), "model": Port(accepts=[MODEL], use="apply")},
        ROWS,
    )
    content = document()
    content["steps"]["relabel"] = {
        "uses": "test.relabel@1",
        "in": {"rows": "rows.rows", "model": "model.model"},
    }
    content["steps"]["second"] = {
        "uses": "train.tfidf_logreg@1",
        "in": {"train": "relabel.rows", "dev": "rows.rows"},
    }
    assert "V6 /steps/second/in/train" in _planned(content, relabel)

    # A model is fitted on what its `fit` and `tune` ports received, and on nothing else: one
    # tuned on dev rows saw no train row, whatever its `apply` port read.
    descriptor = BUILTIN_BLOCKS["train.tfidf_logreg@1"].descriptor.model_copy(
        update={
            "name": "test.dev_fitter",
            "inputs": {
                "dev": Port(accepts=[ROWS], use="tune"),
                "seen": Port(accepts=[ROWS], use="apply"),
            },
        }
    )
    fitter = Block(descriptor, run=BUILTIN_BLOCKS["train.tfidf_logreg@1"].run)
    content["steps"]["on_dev"] = {
        "uses": "test.dev_fitter@1",
        "in": {"dev": "rows.rows", "seen": "rows.rows"},
    }
    content["steps"]["relabel"]["in"]["model"] = "on_dev.model"
    blocks = {**_BLOCKS, "test.relabel@1": relabel, "test.dev_fitter@1": fitter}
    with pytest.raises(OpFailure) as refused:
        check_pipeline(read_document(yaml.safe_dump(content).encode()), Shape.CLASSIFY, blocks)
    faults = [item.message.partition(": ")[0] for item in refused.value.errors]
    assert faults == ["V3 /steps/second"]  # the second model is unused; there is no V6


def _refused_v7(_locked: Callable[..., LockedProject], _patch: pytest.MonkeyPatch) -> None:
    apply_port = Port(accepts=[ROWS], use="apply")
    for ports, whole_batch, expected in (
        ({"rows": apply_port, "seen": Port(accepts=[ROWS], use="tune")}, False, "in/seen"),
        ({"rows": apply_port}, True, "uses"),
    ):
        block = _extra("test.served", ports, ROWS, whole_batch=whole_batch)
        content = document()
        content["steps"]["served"] = {
            "uses": "test.served@1",
            "in": dict.fromkeys(ports, "rows.rows"),
        }
        content["steps"]["output"]["in"]["rows"] = "served.rows"
        assert _planned(content, block) == [f"V7 /steps/served/{expected}"]


def _refusals(project: LockedProject) -> list[tuple[str, str, str]]:
    path = write_pipeline(project.root, document(project.dataset_id))
    result = project.run("pipeline", "check", "--file", str(path))
    return [
        (item["code"], item["message"].partition(": ")[0], item["actual"])
        for item in result.envelope["errors"]
    ]


def _refused_v9(locked: Callable[..., LockedProject], patch: pytest.MonkeyPatch) -> None:
    project = locked()
    real = pipelines_module.load_backend

    def leaving(name: str, *, project_root: Path) -> BackendProtocol:
        backend = real(name, project_root=project_root)
        capabilities = backend.capabilities().model_copy(update={"data_leaves_machine": True})
        patch.setattr(backend, "capabilities", lambda: capabilities)
        return backend

    patch.setattr(pipelines_module, "load_backend", leaving)
    found = _refusals(project)
    assert ("E_PRIVACY_REFUSED", "V9 /steps/model/uses", "data would leave this machine") in found
    # Only V9 faults: the privacy code and its exit status.
    assert {code for code, _, _ in found} == {"E_PRIVACY_REFUSED"}
    path = write_pipeline(project.root, document(project.dataset_id))
    assert project.run("pipeline", "check", "--file", str(path)).code == 8

    # With any other fault every item is `E_PIPELINE_INVALID`, and V9 is still listed.
    content = document(project.dataset_id)
    content["steps"]["model"]["in"]["train"] = "baselines.models"
    result = project.run("pipeline", "check", "--file", str(write_pipeline(project.root, content)))
    mixed = result.envelope["errors"]
    assert result.code == 4
    assert {item["code"] for item in mixed} == {"E_PIPELINE_INVALID"}
    rules = {item["message"].partition(": ")[0] for item in mixed}
    assert {"V2 /steps/model/in/train", "V9 /steps/model/uses"} <= rules


def _limit_faults(  # noqa: PLR0913, PLR0917 - the machine and the backends a case varies
    config: BaseModel,
    registry: Registry,
    limits: LimitsSpec,
    ram_mb: int = 10**9,
    accelerator: str = "cpu",
    runs_on: Mapping[str, Sequence[str]] | None = None,
) -> list[str]:
    hardware = HardwareProfile(
        os="linux",
        arch="x86_64",
        accelerator=accelerator,
        ram_mb=ram_mb,
        ram_known=True,
        cpu_cores=8,
        accelerator_ready=accelerator != "cpu",
        vram_mb=ram_mb if accelerator == "cuda" else None,
        detected_at="2026-01-01T00:00:00Z",
    )
    faults = Faults()
    check_models(
        [CheckedStep("model", _DEV_ONLY, config, {})],
        registry,
        limits,
        hardware,
        faults,
        runs_on or {},
    )
    return [item.actual or "" for item in faults.items]


class _Named(BaseModel):
    base_model: str


class _Elsewhere(BaseModel):
    encoder: str
    members: list[dict[str, str]]


def _refused_v10(_locked: Callable[..., LockedProject], _patch: pytest.MonkeyPatch) -> None:
    registry = load_registry()
    entry = next(e for e in registry.entries if e.verified and e.memory_mb and e.params_total)

    def reason(model: str, limits: LimitsSpec, ram_mb: int = 10**9) -> list[str]:
        return _limit_faults(_Named(base_model=model), registry, limits, ram_mb)

    assert reason(entry.id, LimitsSpec()) == []
    assert reason("no-such-model", LimitsSpec()) == ["unknown model"]
    # The classical models are verified and need no weights.
    for model in ("classical-tfidf-logreg", "classical-rules"):
        assert reason(model, LimitsSpec(max_memory_mb=0), 1) == [], model
    # The memory limit and this machine are judged at the precision the step uses: 4 bits for
    # the 4B model on a CUDA card, 16 on Apple silicon, 32 for a frozen embedding model.
    for model, accelerator, needed in (
        ("qwen3.5-4b", "cuda", 2222),
        ("qwen3.5-4b", "mlx", 8888),
        ("qwen3.5-2b", "cuda", 4338),
        ("qwen3-embedding-0.6b", "cuda", 2273),
        ("modernbert-base", "cuda", 571),
    ):
        named = _Named(base_model=model)
        for limit, expected in ((needed, []), (needed - 1, ["above the memory limit"])):
            limits = LimitsSpec(max_memory_mb=limit)
            found = _limit_faults(named, registry, limits, accelerator=accelerator)
            assert found == expected, (model, accelerator, limit)
    # An encoder stays at 32 bits above the size where another model loads 4.
    encoder = next(e for e in registry.entries if e.id == "modernbert-base")
    large = Registry((encoder.model_copy(update={"params_total": 4_000_000_000}),))
    named = _Named(base_model=encoder.id)
    found = _limit_faults(named, large, LimitsSpec(max_memory_mb=570), accelerator="cuda")
    assert found == ["above the memory limit"]
    four_bit = _Named(base_model="qwen3.5-4b")
    assert _limit_faults(four_bit, registry, LimitsSpec(), 2667, "cuda") == []
    too_small = _limit_faults(four_bit, registry, LimitsSpec(), 2666, "cuda")
    assert too_small == ["does not fit this machine"]
    # A job backend of another accelerator cannot run the step here, whatever the model's size.
    on_cuda = {"model": ("cuda",)}
    rules = _Named(base_model="classical-rules")
    assert _limit_faults(rules, registry, LimitsSpec(), 10**9, "cuda", on_cuda) == []
    found = _limit_faults(rules, registry, LimitsSpec(), 10**9, "cpu", on_cuda)
    assert found == ["does not fit this machine"]
    # A model in any field of the config is judged, each one of them.
    elsewhere = _Elsewhere(
        encoder="gte-reranker-modernbert-base", members=[{"model_id": "glm-ocr-0.9b"}]
    )
    found = _limit_faults(elsewhere, registry, LimitsSpec())
    assert found == ["unverified model", "unverified model"]

    unverified = entry.model_copy(update={"verified": False})
    registry = Registry((unverified,))
    assert reason(entry.id, LimitsSpec()) == ["unverified model"]
    registry = Registry((entry,))
    assert reason(entry.id, LimitsSpec(max_params=1)) == ["above the parameter limit"]
    assert reason(entry.id, LimitsSpec(max_memory_mb=0)) == ["above the memory limit"]
    assert reason(entry.id, LimitsSpec(), 1) == ["does not fit this machine"]


def _refused_v11(locked: Callable[..., LockedProject], patch: pytest.MonkeyPatch) -> None:
    project = locked()
    quote = CostEstimate(quote_micro_usd=1, confidence="exact", basis="synthetic")
    patch.setattr(LocalCpuBackend, "estimate", lambda _self, _job: quote)
    assert ("E_PIPELINE_INVALID", "V11 /steps/model/uses", "a quote above zero") in _refusals(
        project
    )


@pytest.mark.parametrize(
    "rule",
    [_refused_v6, _refused_v7, _refused_v9, _refused_v10, _refused_v11],
    ids=["V6", "V7", "V9", "V10", "V11"],
)
def test_req_015_11_planning_rules_refuse(
    rule: Callable[[Callable[..., LockedProject], pytest.MonkeyPatch], None],
    locked: Callable[..., LockedProject],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-015-11: The checker MUST apply V6, V7, V9, V10 and V11."""
    rule(locked, monkeypatch)
