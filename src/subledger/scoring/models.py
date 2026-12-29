"""The report contract of SPEC-007 section 1.3, and the failure type the operations raise."""

from collections.abc import Sequence
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, JsonValue, StrictInt, model_validator

from subledger.core.errors import ErrorItem, OpFailure, WarningItem

__all__ = [
    "CANDIDATE",
    "COMPARATORS",
    "MATCH_COMPARATORS",
    "MATCH_RULE",
    "RUNGS",
    "SCORER_VERSION",
    "Automation",
    "Champion",
    "Delta",
    "DevMetrics",
    "GateInputs",
    "GateReason",
    "GateReasonCode",
    "GateResult",
    "Increment",
    "Lineage",
    "Metric",
    "Report",
    "RungRow",
    "ScoringFailure",
]

CANDIDATE: Final = "tfidf_logreg"
COMPARATORS: Final[tuple[str, ...]] = ("majority", "keyword_rules", "payee_lookup")
RUNGS: Final[tuple[str, ...]] = (*COMPARATORS, CANDIDATE)
# Match (SPEC-007 section 1.2a). `no_link` never proposes a link.
MATCH_RULE: Final = "exact_rule"
MATCH_COMPARATORS: Final[tuple[str, ...]] = ("no_link", MATCH_RULE)
SCORER_VERSION: Final = "4"

_STRICT = ConfigDict(extra="forbid", frozen=True)

GateReasonCode = Literal[
    "below_floor",
    "not_above_baseline",
    "metric_missing",
    "holdout_too_small",
    "comparator_missing",
    "coverage_below_minimum",
    "no_automation",
    "evidence_insufficient",
]


class Metric(BaseModel):
    """One value with its exact counts and interval."""

    model_config = _STRICT

    num: int
    den: int
    value: float
    lower: float | None  # None only for a unit bootstrap that was not computed
    upper: float | None
    interval: Literal["wilson", "unit_bootstrap"]


class Automation(BaseModel):
    """One rung at its frozen dev threshold."""

    model_config = _STRICT

    threshold: float | None
    n: int
    n_accepted: int
    n_review: int
    accepted_errors: int
    achieved_coverage: Metric
    accepted_error_rate: Metric
    reviews_saved_per_100: float
    accepted_errors_per_100: float
    reviews_per_100: float


class RungRow(BaseModel):
    """The candidate or one comparator, scored on the same holdout rows."""

    model_config = _STRICT

    rung: str
    # Classify: accuracy, macro_f1, accuracy_at_coverage. Match: the names of section 1.2a.
    metrics: dict[str, Metric]
    automation: Automation


class Delta(BaseModel):
    model_config = _STRICT

    value: float
    lower: float | None
    upper: float | None


class Increment(BaseModel):
    """Candidate minus another model on the same rows: in a report, payee_lookup (Classify) or
    exact_rule (Match)."""

    model_config = _STRICT

    # `reference` is in `eval.compare` only.
    versus: Literal["payee_lookup", "exact_rule", "reference"]
    reviews_saved_per_100: Delta
    accepted_errors_per_100: Delta
    interval: Literal["unit_bootstrap"]
    sufficient: bool  # False when n_units < gate.min_units; the deltas then carry no interval
    by_novelty: dict[Literal["repeat", "new"], Delta] | None


class GateInputs(BaseModel):
    """Everything the verdict depends on, so `replay_gate` needs nothing else."""

    model_config = _STRICT

    primary: str
    floors: dict[str, float]
    baseline_margin: float
    coverage: float
    max_accepted_error: float
    min_holdout_rows: int
    min_units: int
    candidate: str
    comparators: list[str]


class GateReason(BaseModel):
    model_config = _STRICT

    metric: str
    required: float
    observed: float | None
    code: GateReasonCode


class GateResult(BaseModel):
    model_config = _STRICT

    passed: bool
    reasons: list[GateReason]


class Lineage(BaseModel):
    model_config = _STRICT

    task: str
    task_version: int
    task_spec_hash: str
    dataset_hash: str
    recipe_id: str
    backend: str
    method: str
    artifact_manifest_sha256: str  # of the candidate's manifest.json
    library_versions: dict[str, str] = {}  # name to version, recorded at training time
    gpu_name: str | None = None  # None for a job that used no GPU
    driver_version: str | None = None
    seeds: dict[str, StrictInt] = {}


class Report(BaseModel):
    """`report.json`, version 4; a stored version 3 report still loads.

    `report_id` covers every field except itself, `run_id`, `generated_at` and
    `n_prior_evaluations`. A version 3 report holds none of the version 4 fields.
    """

    model_config = _STRICT

    report_id: str
    run_id: str
    generated_at: str
    task: str
    scorer_version: Literal["3", "4"]
    tier: Literal["T0", "T1", "T2"]
    scorer_hash: str
    evidence: Literal["real", "smoke"]
    evidence_note: str
    split: dict[str, JsonValue]
    n_holdout: int
    holdout_hash: str
    sampling_unit: Literal["payee_key", "match_unit"]
    n_units: int
    n_cases: int | None = None  # Match only
    n_distinct_unit_values: int | None = None  # Match only
    n_prior_evaluations: int | None = None  # charged on this holdout before this one
    candidate: RungRow
    baselines: list[RungRow]
    increment: Increment
    n_unscored_classes: int
    gate_inputs: GateInputs
    gate: GateResult
    promotable: bool
    teacher_margin: float | None  # M1; None in M0
    lineage: Lineage

    @model_validator(mode="after")
    def _fields_fit_version_and_shape(self) -> "Report":
        match = self.sampling_unit == "match_unit"
        counts = (self.n_cases, self.n_distinct_unit_values)
        if (self.increment.versus == MATCH_RULE) != match:
            raise ValueError("the increment does not fit the sampling unit")
        if self.scorer_version == "3":
            if match or self.n_prior_evaluations is not None or counts != (None, None):
                raise ValueError("a version 3 report holds no version 4 value")
        elif self.n_prior_evaluations is None or any((n is None) == match for n in counts):
            raise ValueError("a version 4 count is missing or does not fit the sampling unit")
        return self


class DevMetrics(BaseModel):
    """Dev-split results of one rung, for `run start` (SPEC-009 section 1.4)."""

    model_config = _STRICT

    rung: str
    n_dev: int
    dev_correct: int
    threshold: float | None
    metrics: dict[str, Metric]  # macro_f1 carries no interval on dev
    automation: Automation


class Champion(BaseModel):
    model_config = _STRICT

    task: str
    run_id: str
    report_id: str
    spec_hash: str
    promoted_at: str


class ScoringFailure(OpFailure):
    """The `OpFailure` of an evaluation or a promotion (SPEC-007 sections 1.5 and 1.6)."""

    def __init__(
        self,
        errors: Sequence[ErrorItem],
        data: BaseModel | None = None,
        run_id: str | None = None,
        warnings: Sequence[WarningItem] = (),
    ) -> None:
        super().__init__(errors, data, run_id, warnings=warnings)
