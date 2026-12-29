"""Read `task.yaml` into a `TaskSpec` and collect every issue (SPEC-003 sections 1.4 and 1.5)."""

from collections.abc import Iterator, Mapping
from datetime import date
from pathlib import Path
from typing import Final

import yaml
from pydantic import BaseModel, ConfigDict, JsonValue, TypeAdapter, ValidationError

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import content_id
from subledger.core.privacy import PrivacyClass, PrivacyPolicy
from subledger.shapes.enums import Shape
from subledger.shapes.match import LINKS_FIELD, schema_issues
from subledger.shapes.registry import get_descriptor
from subledger.taskspec.models import (
    MAX_PARAMS,
    GateSpec,
    LimitsSpec,
    MetricSpec,
    SplitSpec,
    TaskSpec,
)
from subledger.taskspec.schemas import (
    inject_money,
    money_field_paths,
    non_finite_paths,
    schema_is_valid,
    unsupported_keyword_paths,
)
from subledger.taskspec.yamlread import read_yaml

__all__ = [
    "TaskSpecError",
    "TaskSpecIssue",
    "TaskSpecIssues",
    "load_task_bytes",
    "load_task_file",
    "load_task_text",
    "spec_hash",
    "validate_task_file",
]

_DOCUMENT: Final = TypeAdapter(dict[str, JsonValue])
_ANY: Final = TypeAdapter(dict[object, object])
_SCHEMA_KEYS: Final = ("input_schema", "output_schema")
# Fields whose values are free JSON: pydantic's error location below them is not a pointer.
_FREE_JSON: Final = ("shape_config", "input_schema", "output_schema")
# Checked from high to low (SPEC-003 section 1.5).
_CODE_ORDER: Final = (
    ("cloud_teacher_on_local_only", ErrorCode.E_PRIVACY_REFUSED),
    ("float_money", ErrorCode.E_MONEY_FLOAT),
    ("model_too_large", ErrorCode.E_MODEL_TOO_LARGE),
)


class TaskSpecIssue(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str  # JSON pointer, e.g. "/gate/floors/macro_f1"
    code: str  # an issue code of SPEC-003 section 1.4
    message: str


class TaskSpecIssues(BaseModel):
    """Every issue of a file, as the `data` of a failed operation."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    issues: list[TaskSpecIssue]


class TaskSpecError(SubledgerError):
    """What `load_task_file` raises. `code` is chosen by SPEC-003 section 1.5.

    An operation returns the issues with `OpFailure.from_error(err, TaskSpecIssues(...))`.
    """

    def __init__(self, code: ErrorCode, message: str, issues: list[TaskSpecIssue]) -> None:
        super().__init__(code, message)
        self.issues = issues


def _issue(path: str, code: str, message: str) -> TaskSpecIssue:
    return TaskSpecIssue(path=path, code=code, message=message)


def _pointer(parts: tuple[int | str, ...]) -> str:
    return "".join("/" + str(part).replace("~", "~0").replace("/", "~1") for part in parts)


def _model_issue(kind: str, loc: tuple[int | str, ...]) -> TaskSpecIssue:
    """Turn one pydantic error into an issue. The message never holds the value."""
    if loc[0] in _FREE_JSON:
        loc = loc[:2]
    path = _pointer(loc)
    if kind == "extra_forbidden":
        return _issue(path, "unknown_key", "Unknown key.")
    if kind == "missing":
        return _issue(path, "missing_key", "Required key is missing.")
    if path == "/name" and kind == "string_pattern_mismatch":
        return _issue(path, "bad_name", "name must match ^[a-z][a-z0-9-]{1,62}$.")
    if path in {"/version", "/spec_version"}:
        return _issue(path, "bad_version", "Version is not a supported whole number.")
    if path == "/split/method":
        return _issue(path, "bad_split", "method must be time, group or random.")
    return _issue(path, "bad_type", "Value has the wrong type or form.")


def _structure(raw: Mapping[str, JsonValue]) -> tuple[TaskSpec | None, list[TaskSpecIssue]]:
    try:
        return TaskSpec.model_validate(raw), []
    except ValidationError as err:
        issues = [
            _model_issue(e["type"], e["loc"])
            for e in err.errors(include_input=False, include_url=False)
        ]
        # One location can fail every branch of a union; report it once.
        return None, list(dict.fromkeys(issues))


def _section[M: BaseModel](model: type[M], value: JsonValue) -> M | None:
    """Return one section as its model, or None. `_structure` has already reported why."""
    try:
        return model.model_validate(value)
    except ValidationError:
        return None


def _mapping(value: JsonValue) -> dict[str, JsonValue]:
    return value if isinstance(value, dict) else {}


def _partial[M: BaseModel](
    model: type[M], value: JsonValue, stand_in: Mapping[str, JsonValue]
) -> tuple[M, frozenset[str]]:
    """Return the section with each bad or missing key replaced, and the names of those keys.

    The other keys are still checked, so one bad key does not hide their issues (REQ-003-21).
    """
    data = _mapping(value)
    try:
        return model.model_validate(data), frozenset()
    except ValidationError as err:
        errors = err.errors(include_input=False, include_url=False)
        bad = frozenset(str(e["loc"][0]) for e in errors)
        kept = {key: item for key, item in data.items() if key not in bad}
        return model.model_validate({**stand_in, **kept}), bad


def _outside(issues: list[TaskSpecIssue], paths: list[str]) -> list[TaskSpecIssue]:
    """Drop each issue at or below one of `paths`: those keys already have an issue."""
    return [i for i in issues if not any(i.path == p or i.path.startswith(f"{p}/") for p in paths)]


def _reserved(raw: dict[str, JsonValue]) -> list[TaskSpecIssue]:
    """Report and remove the keys reserved in M0 (REQ-003-02)."""
    issues: list[TaskSpecIssue] = []
    nothing: list[JsonValue] = []
    for key, empty in (("plugin", None), ("checks", nothing), ("context", nothing)):
        if key in raw and raw[key] != empty:
            issues.append(_issue(f"/{key}", "reserved_key", f"{key} is reserved in M0."))
            del raw[key]
    privacy = raw.get("privacy")
    if isinstance(privacy, dict) and "privacy_class" in privacy:  # the YAML key is `class`
        issues.append(_issue("/privacy/privacy_class", "unknown_key", "Unknown key."))
    return issues


def _float_money(value: JsonValue, parts: tuple[int | str, ...]) -> Iterator[TaskSpecIssue]:
    """Find an `amount_minor` written as a float (only reachable through free JSON values)."""
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "amount_minor" and isinstance(child, float):
                yield _issue(_pointer((*parts, key)), "float_money", "Money must be an integer.")
            yield from _float_money(child, (*parts, key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _float_money(child, (*parts, index))


def _teacher_issues(raw: Mapping[str, JsonValue]) -> list[TaskSpecIssue]:
    """Refuse a cloud teacher the privacy policy does not allow. An unreadable policy refuses."""
    teacher = _mapping(raw.get("teacher"))
    if teacher.get("kind") != "cloud":
        return []
    policy = _section(PrivacyPolicy, raw.get("privacy", {}))
    if (
        policy is not None
        and policy.privacy_class is not PrivacyClass.LOCAL_ONLY
        and teacher.get("name") in policy.allow
    ):
        return []
    return [
        _issue(
            "/teacher",
            "cloud_teacher_on_local_only",
            "The privacy policy does not allow this cloud teacher.",
        )
    ]


def _schema_issues(raw: dict[str, JsonValue]) -> list[TaskSpecIssue]:
    """Check both schemas and inject `$defs/money` into them (REQ-003-08)."""
    issues: list[TaskSpecIssue] = []
    for key in _SCHEMA_KEYS:
        schema = raw.get(key)
        if not isinstance(schema, dict):
            continue
        issues += [
            _issue(path, "money_field_not_money", "A money-named property must use $defs/money.")
            for path in money_field_paths(schema, f"/{key}")
        ]
        issues += [
            _issue(path, "schema_keyword_unsupported", "This keyword or $ref is not supported.")
            for path in unsupported_keyword_paths(schema, f"/{key}")
        ]
        issues += [
            _issue(path, "schema_invalid", "A number must be finite.")
            for path in non_finite_paths(schema, f"/{key}")
        ]
        raw[key] = injected = inject_money(schema)
        if not schema_is_valid(injected):
            issues.append(_issue(f"/{key}", "schema_invalid", "Not a valid JSON Schema."))
    return issues


def _gate_issues(gate: GateSpec, primary: str | None, allowed: list[str]) -> list[TaskSpecIssue]:
    issues: list[TaskSpecIssue] = []
    for name, floor in gate.floors.items():
        path = _pointer(("gate", "floors", name))
        if name not in allowed:
            issues.append(_issue(path, "unknown_metric", "The shape does not allow this metric."))
        if not 0.0 <= floor <= 1.0:
            issues.append(_issue(path, "bad_threshold", "A floor must be from 0.0 to 1.0."))
    if primary is not None and primary not in gate.floors:
        issues.append(_issue("/gate/floors", "bad_gate", "The primary metric needs a floor."))
    ranges = (
        ("coverage", 0.0 < gate.coverage <= 1.0, "above 0.0 and at most 1.0"),
        ("max_accepted_error", 0.0 <= gate.max_accepted_error <= 1.0, "from 0.0 to 1.0"),
        ("baseline_margin", 0.0 <= gate.baseline_margin <= 1.0, "from 0.0 to 1.0"),
        ("min_holdout_rows", gate.min_holdout_rows >= 1, "at least 1"),
        ("min_units", gate.min_units >= 1, "at least 1"),
    )
    issues += [
        _issue(f"/gate/{field}", "bad_threshold", f"{field} must be {rule}.")
        for field, ok, rule in ranges
        if not ok
    ]
    return issues


def _metric_issues(
    metric: MetricSpec, label_field: JsonValue, allowed: list[str], shape_title: str
) -> list[TaskSpecIssue]:
    named = [("/metric/primary", metric.primary)] + [
        (f"/metric/secondary/{index}", name) for index, name in enumerate(metric.secondary)
    ]
    issues = [
        _issue(path, "unknown_metric", "The shape does not allow this metric.")
        for path, name in named
        if name not in allowed
    ]
    if metric.scored_fields != [label_field]:
        issues.append(
            _issue("/metric/scored_fields", "field_not_scored", "Score exactly the label field.")
        )
    if metric.ignore_fields:
        issues.append(
            _issue("/metric/ignore_fields", "field_not_scored", f"{shape_title} ignores no field.")
        )
    return issues


def _dates_fit(split: SplitSpec) -> bool:
    """Whether a split by date has both dates, in order, and nothing that contradicts them."""
    dates = (split.dev_from or "", split.holdout_from or "")
    try:
        valid = all(date.fromisoformat(text).isoformat() == text for text in dates)
    except ValueError:
        return False
    percents = {"train", "dev", "holdout"} & split.model_fields_set
    return valid and dates[0] < dates[1] and split.method == "time" and not percents


def _split_issues(
    value: JsonValue, input_schema: JsonValue, *, group_allowed: bool
) -> list[TaskSpecIssue]:
    split, bad = _partial(SplitSpec, value, {"train": 1, "dev": 1, "holdout": 1})
    properties = _mapping(_mapping(input_schema).get("properties"))
    issues: list[TaskSpecIssue] = []
    percents = (split.train, split.dev, split.holdout)
    percents_read = not bad & {"train", "dev", "holdout"}
    dated = any(_mapping(value).get(name) is not None for name in ("dev_from", "holdout_from"))
    if dated:
        if not bad & {"dev_from", "holdout_from"} and not _dates_fit(split):
            message = (
                "dev_from and holdout_from are two quoted YYYY-MM-DD dates, dev_from first, with "
                "method time and no percents."
            )
            issues.append(_issue("/split", "bad_split", message))
    elif percents_read and (min(percents) < 1 or sum(percents) != 100):  # noqa: PLR2004 - percents
        issues.append(_issue("/split", "bad_split", "Percents must be at least 1 and sum to 100."))
    if split.method == "time":
        field = _mapping(properties.get(split.time_field or ""))
        if field.get("type") != "string" or field.get("format") != "date":
            issues.append(
                _issue(
                    "/split/time_field",
                    "time_field_missing",
                    "Method time needs a date property of input_schema.",
                )
            )
    if not group_allowed and (split.method == "group" or split.group_by):
        # SPEC-006 section 1.3a: Match has no group split in this version.
        issues.append(_issue("/split/group_by", "bad_split", "Match does not take group_by."))
    elif split.method == "group":
        if not split.group_by or any(name not in properties for name in split.group_by):
            issues.append(
                _issue(
                    "/split/group_by",
                    "group_by_missing",
                    "Method group needs group_by names that are input properties.",
                )
            )
    elif split.group_by:
        issues.append(_issue("/split/group_by", "bad_split", "group_by needs method group."))
    if split.method == "random" and not split.allow_random:
        issues.append(
            _issue(
                "/split/allow_random",
                "random_split_not_allowed",
                "Method random needs allow_random: true.",
            )
        )
    if "method" in bad:  # the method is unknown, so no rule of one method applies
        issues = [i for i in issues if i.path == "/split"]
    return _outside(issues, [f"/split/{name}" for name in bad])


def _match_issues(
    input_schema: dict[str, JsonValue], output_schema: dict[str, JsonValue]
) -> list[TaskSpecIssue]:
    """The rules of a Match task on its two schemas (SPEC-004 section 1.4a)."""
    return [_issue(i.path, i.code, i.message) for i in schema_issues(input_schema, output_schema)]


def _shape_issues(raw: Mapping[str, JsonValue]) -> tuple[list[TaskSpecIssue], bool]:
    """Return the shape-dependent issues, and True when the shape has no code."""
    name = raw.get("shape")
    if name not in [shape.value for shape in Shape]:
        return [], False  # a missing or unknown name is a structure issue
    try:
        descriptor = get_descriptor(Shape(name))
    except SubledgerError as err:
        return [_issue("/shape", "shape_config_invalid", err.message)], True

    allowed = descriptor.allowed_metrics
    config = raw.get("shape_config")
    issues: list[TaskSpecIssue] = []
    primary: str | None = None
    metric: MetricSpec | None = None
    bad: list[str] = []
    if "metric" in raw:
        metric, keys = _partial(MetricSpec, raw["metric"], {"primary": "", "scored_fields": []})
        primary = None if "primary" in keys else metric.primary
        bad += [f"/metric/{name}" for name in keys]
    input_schema = _mapping(raw.get("input_schema"))
    output_schema = _mapping(raw.get("output_schema"))
    if descriptor.shape is Shape.MATCH:
        issues += _match_issues(input_schema, output_schema)
    if isinstance(config, dict):
        found = descriptor.validate_config(config, input_schema, output_schema)
        issues += [_issue(f"/shape_config{i.path}", i.code, i.message) for i in found]
        if metric is not None:
            scored = LINKS_FIELD if descriptor.shape is Shape.MATCH else config.get("label_field")
            issues += _metric_issues(metric, scored, allowed, descriptor.title)
    if "gate" in raw:
        stand_in: dict[str, JsonValue] = {
            "floors": {},
            "max_accepted_error": 0.0,
            "min_holdout_rows": 1,
        }
        gate, keys = _partial(GateSpec, raw["gate"], stand_in)
        bad += [f"/gate/{name}" for name in keys]
        issues += _gate_issues(gate, primary, allowed)
    return _outside(issues, bad), False


def _check(
    raw: dict[str, JsonValue], directory: str
) -> tuple[TaskSpec | None, list[TaskSpecIssue], bool]:
    issues = _reserved(raw)
    issues += _float_money(raw, ())
    issues += _schema_issues(raw)
    spec, structure = _structure(raw)
    issues += structure

    name = raw.get("name")
    if isinstance(name, str) and name != directory:
        issues.append(_issue("/name", "name_dir_mismatch", "name must equal the directory name."))
    limits, _ = _partial(LimitsSpec, raw.get("limits", {}), {})
    if limits.max_params > MAX_PARAMS:
        issues.append(
            _issue("/limits/max_params", "model_too_large", "max_params is above 9,000,000,000.")
        )
    issues += _teacher_issues(raw)
    if "split" in raw:
        group_allowed = raw.get("shape") != Shape.MATCH.value
        issues += _split_issues(raw["split"], raw.get("input_schema"), group_allowed=group_allowed)
    shape_issues, unbuilt = _shape_issues(raw)
    # A missing or bad output_schema has its issue already: one per fault (REQ-004-26).
    broken = any(i.path.split("/")[1:2] == ["output_schema"] for i in issues)
    return spec, issues + _outside(shape_issues, ["/output_schema"] if broken else []), unbuilt


def _load(path: Path) -> tuple[TaskSpec | None, list[TaskSpecIssue], bool]:
    try:
        data = path.read_bytes()
    except FileNotFoundError as err:
        raise SubledgerError(ErrorCode.E_TASK_NOT_FOUND, "task.yaml was not found.") from err
    return _decode(data, path.absolute().parent.name)


def _decode(data: bytes, directory: str) -> tuple[TaskSpec | None, list[TaskSpecIssue], bool]:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None, [_issue("", "yaml_syntax", "The file is not UTF-8 text.")], False
    return _parse(text, directory)


def _parse(text: str, directory: str) -> tuple[TaskSpec | None, list[TaskSpecIssue], bool]:
    try:
        document, duplicates = read_yaml(text)
    except (
        yaml.YAMLError,
        ValueError,
        RecursionError,
        # The safe constructor leaks these for a bad value behind an explicit tag.
        KeyError,
        IndexError,
        AttributeError,
    ):
        return None, [_issue("", "yaml_syntax", "The file is not valid YAML.")], False
    repeated = [_issue(pointer, "duplicate_key", "Key is repeated.") for pointer in duplicates]
    try:
        raw = _DOCUMENT.validate_python(document, strict=True)
    except ValidationError as err:
        # A date, a non-string key or a file that is not a mapping. Name the top key only:
        # deeper locations hold pydantic union tags, not pointer tokens.
        bad = [
            _issue(_pointer(e["loc"][:1]), "bad_type", "Not a JSON value or mapping key.")
            for e in err.errors(include_input=False, include_url=False)
        ]
        found = [*repeated, *dict.fromkeys(bad)]
        if not isinstance(document, dict):
            return None, found, False
        # Check the rest of the file too, without the keys that could not be read.
        dropped = {e["loc"][0] for e in err.errors(include_input=False, include_url=False)}
        kept = {k: v for k, v in _ANY.validate_python(document).items() if k not in dropped}
        raw = _DOCUMENT.validate_python(kept, strict=True)
        _, others, unbuilt = _check(raw, directory)
        return None, found + _outside(others, [i.path for i in bad]), unbuilt
    spec, issues, unbuilt = _check(raw, directory)
    return spec, repeated + issues, unbuilt


def _error_code(issues: list[TaskSpecIssue], unbuilt_shape: bool) -> ErrorCode:
    found = {issue.code for issue in issues}
    for code, error in _CODE_ORDER:
        if code in found:
            return error
    return ErrorCode.E_SHAPE_NOT_IMPLEMENTED if unbuilt_shape else ErrorCode.E_TASK_SPEC_INVALID


def load_task_file(path: Path) -> TaskSpec:
    """Return the spec in `path`, or raise `TaskSpecError` with all issues."""
    return _accept(*_load(path))


def load_task_bytes(data: bytes, directory: str) -> TaskSpec:
    """`load_task_file` for the bytes of a `task.yaml` that the caller has read."""
    return _accept(*_decode(data, directory))


def load_task_text(text: str, directory: str) -> TaskSpec:
    """`load_task_file` for text that is not in its task directory, such as a history copy."""
    return _accept(*_parse(text, directory))


def _accept(spec: TaskSpec | None, issues: list[TaskSpecIssue], unbuilt: bool) -> TaskSpec:
    if spec is not None and not issues:
        return spec
    first = issues[0]
    message = f"task.yaml has {len(issues)} issue(s). First: {first.path or '/'}: {first.message}"
    raise TaskSpecError(_error_code(issues, unbuilt), message, issues)


def validate_task_file(path: Path) -> list[TaskSpecIssue]:
    """Return every issue of the file; [] means valid. Never raises for content problems."""
    return _load(path)[1]


def spec_hash(spec: TaskSpec) -> str:
    """Return the content id (`ts_...`) of a spec."""
    return content_id("ts", spec.model_dump(mode="json", by_alias=True))
