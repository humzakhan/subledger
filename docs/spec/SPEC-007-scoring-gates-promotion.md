# SPEC-007 Scoring, gates, promotion

- ID: SPEC-007
- Status: draft
- Serves: [OUT-01](../01-outcomes.md#out-01), [OUT-03](../01-outcomes.md#out-03), [OUT-04](../01-outcomes.md#out-04)
- Milestone: M0 (M1 items are marked)
- Built by: S-M0-07

The scorer is the part of the system the engineer agent cannot change. It reads
the locked holdout, runs the candidate model, applies the checks, computes
metrics, applies the gate and writes an aggregate report. A person approves
promotion with a token that agents never hold.

Decisions behind this spec: [ADR-006](../adr/ADR-006-code-decides.md).

## 1 Contract

Code: `src/subledger/scoring/` (`metrics.py`, `evaluator.py`, `gate.py`,
`report.py`, `approval.py`, `promote.py`). It uses `subledger.backends.base.Predictor`
(SPEC-009), `subledger.checks` (SPEC-005) and `ProtectedStore` (SPEC-001).

### 1.1 Rules that make the holdout safe

1. Only `scoring/evaluator.py` calls `ProtectedStore.holdout_read`. No other module in `src/subledger/` does.
2. Predictions on holdout inputs are written to the protected store only.
3. Reports hold aggregates. No report field holds a holdout input, a holdout label value or a per-row result. Class names (labels) appear as keys in per-class metrics.
4. Per-class metrics are shown only for classes with at least `min_cell_size` holdout rows (default 10, set in `project.toml`).
5. Each task has a holdout evaluation quota per holdout (`holdout_eval_quota`, default 20 in `project.toml`; the number is a placeholder, see Q-007-2). The count is stored in `holdout_evals` and cannot be reset by an agent.
6. A model can be promoted only on `real` evidence, with a gate pass, with a token bound to that report.

### 1.2 Metrics

All metric values are integers in basis points (0 to 10000). They are computed
from integer counts with `fractions.Fraction` and rounded half-up:
`bp = (2 * 10000 * num + den) // (2 * den)` for a fraction `num/den`.

Classify, with `n` holdout rows, `scored_fields` from the task, and `labels` from `shape_config`:

- `accuracy` = rows where **every** scored field of the prediction equals the label's field exactly, divided by `n`.
- Per class `c` (support `s_c` = holdout rows whose label is `c`): `tp`, `fp`, `fn` counted on `label_field`. A predicted value outside `labels` counts as a miss for the true class and is not a false positive for any class.
- `precision_c = tp/(tp+fp)` (0 when `tp+fp == 0`), `recall_c = tp/(tp+fn)`, `f1_c = 2tp/(2tp+fp+fn)`.
- `macro_f1` = mean of `f1_c` over classes with `s_c > 0`, as a single exact fraction. Classes with `s_c == 0` are listed in `unscored_classes`.
- `fields_bp[f]` = exact-match rate of field `f` for every `f` in `scored_fields`.
- `checks_pass_rate` = `CheckReport.pass_rate_bp` of the output checks (SPEC-005).

Worked vector (3 classes, 10 rows). True labels: `a a a a b b b c c c`.
Predicted: `a a a b b b c c c c`. Confusion: a: tp 3, fn 1, fp 0; b: tp 2, fn 1, fp 1;
c: tp 3, fn 0, fp 1. `f1_a = 6/7`, `f1_b = 4/6`, `f1_c = 6/7`. macro_f1 = `(6/7 + 2/3 + 6/7) / 3 = 50/63`, which is 7937 bp
(`50/63 = 0.79365...`). `accuracy = 8/10 = 8000` bp. Class `b` has support 3, so with `min_cell_size = 10`
all three classes are suppressed from `per_class`.

### 1.3 Report

```python
class ClassMetrics(BaseModel):  support: int; precision_bp: int; recall_bp: int; f1_bp: int
class GateReason(BaseModel):    metric: str; required_bp: int; observed_bp: int | None; code: Literal["below_threshold", "metric_missing", "holdout_too_small"]
class GateResult(BaseModel):    passed: bool; reasons: list[GateReason]
class Lineage(BaseModel):
    task: str; task_version: int; task_spec_hash: str
    dataset_ids: list[str]; dataset_hash: str
    recipe_id: str; backend: str; base_model: str; method: str
    job_id: str; seed: int; artifact_manifest_sha256: str
    cost_usd: str | None                           # 6-place decimal string

class Report(BaseModel):                           # extra="forbid"
    report_id: str                                 # content_id("rep", body without generated_at)
    run_id: str; task: str; scorer_version: Literal["1"]
    evidence: Literal["real", "smoke"]
    evidence_note: str                             # smoke: "synthetic holdout; smoke test only"; real: "real holdout"
    n_holdout: int; holdout_hash: str
    metrics_bp: dict[str, int]                     # {"accuracy": 8000, "macro_f1": 7937, "checks_pass_rate": 10000}
    fields_bp: dict[str, int]
    per_class: dict[str, ClassMetrics]
    suppressed_classes: int; unscored_classes: list[str]
    checks: CheckReport                            # SPEC-005, public form
    gate: GateResult
    promotable: bool                               # gate.passed and evidence == "real"
    teacher_margin_bp: int | None                  # M1; None in M0
    lineage: Lineage
    generated_at: str
```

Files: `runs/<run_id>/metrics.json` (`metrics_bp`, `fields_bp`, `n_holdout`, `evidence`),
`report.json` (the full `Report`), `report.md`. `report.md` starts with, for smoke evidence,
the line `**SMOKE TEST ONLY.** Synthetic holdout. This score is not evidence of real-world performance.`
Then the gate verdict line (`Gate: PASSED` or `Gate: FAILED`), a metrics table
(basis points shown as `79.37%`, built with integer division), the lineage block.

### 1.4 Gate

For each `(metric, required_bp)` in `task.gate.thresholds`: pass when
`metrics_bp[metric] >= required_bp`. A required metric that was not computed fails
with `metric_missing`. `n_holdout < gate.min_holdout_rows` fails with
`holdout_too_small`. `passed` is true when `reasons` is empty.

### 1.5 Operations

| Operation | Request | Response | Mutating | Costly | Errors |
|---|---|---|---|---|---|
| `eval.run` | `{task, run}` | `Report` | yes (writes report, uses quota) | no | `E_HOLDOUT_NOT_LOCKED`, `E_HOLDOUT_QUOTA`, `E_RUN_NOT_FOUND`, `E_GATE_FAILED` (data = report) |
| `eval.report` | `{run, format: json or md}` | stored report | no | no | `E_RUN_NOT_FOUND` |
| `approval.issue` | `{task, run}` | `{token, expires_at}` | yes | no | `E_APPROVAL_DENIED` |
| `model.promote` | `{task, run, token}` | `Champion` | yes | no | `E_GATE_FAILED`, `E_GATE_EVIDENCE_NOT_REAL`, `E_APPROVAL_INVALID` |
| `model.champion` | `{task}` | `Champion` or none | no | no | none |

`eval.run` with a failed gate returns `ok: false` with `E_GATE_FAILED`, exit 4,
and the report in `data`. A passed gate on smoke evidence returns `ok: true` with
warning `smoke_evidence` and `promotable: false` in the report.

### 1.6 Approval and promotion

```python
class HumanConfirmation:        # constructed only by confirm_on_tty; has no public constructor
    task: str; run_id: str; confirmed_at: str

def confirm_on_tty(task: str, run_id: str, summary: str, *, stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout, env: Mapping[str, str] = os.environ) -> HumanConfirmation
def issue_approval(project: Project, confirmation: HumanConfirmation, *, clock: Callable[[], datetime]) -> IssuedApproval
def promote(project: Project, task: str, run_id: str, token: str, *, clock: Callable[[], datetime]) -> Champion

class IssuedApproval(BaseModel): token: str; expires_at: str
class Champion(BaseModel): task: str; run_id: str; report_id: str; spec_hash: str; promoted_at: str
```

`confirm_on_tty` refuses with `E_APPROVAL_DENIED` unless `stdin.isatty()` and
`stdout.isatty()` are both true and `env` has no non-empty `SUBLEDGER_AGENT`. It prints
`summary` (task, run, evidence, gate verdict, metrics) and requires the person to
type exactly `promote <run_id>`.

Token: `"subl-" + secrets.token_urlsafe(32)`. Only `sha256(token)` is stored in
`approvals`, with `(task, run_id, report_id)`, `issued_at` and `expires_at =
issued_at + approval_ttl_minutes`. A token is single use.

`promote` checks in this order, and stops at the first failure: a report exists
for the run (else `E_RUN_NOT_FOUND`); `gate.passed` (else `E_GATE_FAILED`);
`evidence == "real"` (else `E_GATE_EVIDENCE_NOT_REAL`); the report's `task_spec_hash`
equals the current task spec hash (else `E_GATE_FAILED`, message "report is stale"); the token matches an
unused, unexpired approval for the same `(task, run_id, report_id)` (else
`E_APPROVAL_INVALID`). Then in one transaction it marks the token used and inserts
the `champions` row.

## 2 Requirements

- **REQ-007-01** `[M0 · S-M0-07]` Files under `src/subledger/` other than `scoring/evaluator.py` MUST NOT contain a call to `holdout_read`.
- **REQ-007-02** `[M0 · S-M0-07]` `eval.run` MUST fail with `E_HOLDOUT_NOT_LOCKED` when the holdout for the task is not locked, and MUST NOT write any file.
- **REQ-007-03** `[M0 · S-M0-07]` `eval.run` MUST fail with `E_HOLDOUT_QUOTA` before reading any holdout row when the count in `holdout_evals` for the task and current `holdout_hash` has reached `holdout_eval_quota`, and MUST add one `holdout_evals` row for every evaluation that produced predictions.
- **REQ-007-04** `[M0 · S-M0-07]` Holdout predictions MUST be written only under the protected store, and no file under the project directory MUST contain a holdout input text after `eval.run`.
- **REQ-007-05** `[M0 · S-M0-07]` `Report` MUST NOT contain any holdout input text or per-row field, and a serialised report from a holdout with sentinel strings MUST NOT contain those sentinels.
- **REQ-007-06** `[M0 · S-M0-07]` The Classify metrics MUST equal the worked vector in section 1.2 (`macro_f1` 7937, `accuracy` 8000) and the half-up rounding rule MUST hold for the fractions `1/2 -> 5000`, `1/3 -> 3333`, `2/3 -> 6667`, `1/8 -> 1250` and `1/16 -> 625`.
- **REQ-007-07** `[M0 · S-M0-07]` `macro_f1` MUST average only classes with holdout support above zero and MUST list the others in `unscored_classes`, and a predicted value outside `labels` MUST count as a miss for the true class.
- **REQ-007-08** `[M0 · S-M0-07]` `accuracy` MUST count a row as correct only when every scored field matches, and a row whose prediction is wrong only in a secondary scored field MUST lower `accuracy` and that field's `fields_bp`.
- **REQ-007-09** `[M0 · S-M0-07]` `eval.run` MUST fail with `E_VALIDATION` when an `output_schema` property is in neither `scored_fields` nor `ignore_fields`.
- **REQ-007-10** `[M0 · S-M0-07]` `eval.run` MUST run the task's `output` checks on every prediction, MUST report `checks_pass_rate`, MUST emit an `unchecked_field` warning when `uncovered_fields` is not empty, and MUST still score a prediction that failed a check.
- **REQ-007-11** `[M0 · S-M0-07]` `per_class` MUST omit every class with fewer than `min_cell_size` holdout rows and `suppressed_classes` MUST count them, with a `suppressed_classes` warning when the count is above zero.
- **REQ-007-12** `[M0 · S-M0-07]` The gate MUST pass only when every threshold is met, MUST fail a threshold whose metric is missing with `metric_missing`, and MUST fail with `holdout_too_small` when `n_holdout < gate.min_holdout_rows`.
- **REQ-007-13** `[M0 · S-M0-07]` A failed gate MUST make `eval.run` return `E_GATE_FAILED` (exit 4) with the report in `data`.
- **REQ-007-14** `[M0 · S-M0-07]` `Report.evidence` MUST be `smoke` when any holdout row has provenance `synthetic`, and `promotable` MUST be false whenever `evidence` is `smoke` or the gate failed.
- **REQ-007-15** `[M0 · S-M0-07]` Two `eval.run` calls on the same run and holdout MUST give the same `report_id` and the same metrics, and `generated_at` MUST NOT affect `report_id`.
- **REQ-007-16** `[M0 · S-M0-07]` `report.md` MUST start with the smoke line for smoke evidence, MUST contain a `Gate:` verdict line, and MUST format basis points with integer division only.
- **REQ-007-17** `[M0 · S-M0-07]` `Lineage` MUST be complete: every field set, except `cost_usd` which is `None` only when the job had no cost record.
- **REQ-007-18** `[M0 · S-M0-07]` `metrics.json` and `report.json` MUST contain no JSON float token in any metric value.
- **REQ-007-19** `[M0 · S-M0-07]` `confirm_on_tty` MUST raise `E_APPROVAL_DENIED` when stdin or stdout is not a terminal, when `SUBLEDGER_AGENT` is set to a non-empty value, or when the typed text is not exactly `promote <run_id>`.
- **REQ-007-20** `[M0 · S-M0-07]` `issue_approval` MUST store only the SHA-256 of the token, MUST bind it to `(task, run_id, report_id)`, MUST set the expiry from `approval_ttl_minutes`, and MUST fail with `E_APPROVAL_DENIED` if no report exists for the run.
- **REQ-007-21** `[M0 · S-M0-07]` `promote` MUST apply the checks in the order in section 1.6 and MUST NOT consume the token when an earlier check fails.
- **REQ-007-22** `[M0 · S-M0-07]` `promote` MUST refuse a token that is expired, already used, for another run, or for another report, with `E_APPROVAL_INVALID`.
- **REQ-007-23** `[M0 · S-M0-07]` A successful `promote` MUST insert exactly one `champions` row, mark the token used in the same transaction, and `model.champion` MUST return that row.
- **REQ-007-24** `[M0 · S-M0-07]` `promote` MUST refuse a report whose `task_spec_hash` differs from the current task spec hash.
- **REQ-007-25** `[M0 · S-M0-07]` `eval.run` MUST refuse a task whose shape is not implemented in M0 with `E_SHAPE_NOT_IMPLEMENTED` and MUST resolve metric names only from the built-in metric table.
- **REQ-007-26** `[M0 · S-M0-07]` Events and log lines written by `eval.run` MUST contain counts, IDs and metric values only.
- **REQ-007-27** `[M1]` An explicit `designated` evidence class MUST exist, MUST require an approval token to set, and MUST make a gate-passing report promotable.
- **REQ-007-28** `[M1]` `Report.teacher_margin_bp` MUST be computed when the task has a teacher and MUST gate on `gate.teacher_margin_bp` when set.

## 3 Acceptance

- **AC-007-01** `[REQ-007-01]` `tests/scoring/test_boundary.py::test_req_007_01_only_evaluator_reads_holdout`
- **AC-007-02** `[REQ-007-02]` `tests/scoring/test_evaluator.py::test_req_007_02_requires_locked_holdout`
- **AC-007-03** `[REQ-007-03]` `tests/scoring/test_evaluator.py::test_req_007_03_quota_enforced_and_recorded`
- **AC-007-04** `[REQ-007-04]` `tests/scoring/test_evaluator.py::test_req_007_04_predictions_stay_protected`
- **AC-007-05** `[REQ-007-05]` `tests/scoring/test_report.py::test_req_007_05_report_has_no_row_content`
- **AC-007-06** `[REQ-007-06]` `tests/scoring/test_metrics.py::test_req_007_06_worked_vector_and_rounding`
- **AC-007-07** `[REQ-007-07]` `tests/scoring/test_metrics.py::test_req_007_07_macro_f1_support_and_invalid_labels`
- **AC-007-08** `[REQ-007-08]` `tests/scoring/test_metrics.py::test_req_007_08_every_scored_field_counts`
- **AC-007-09** `[REQ-007-09]` `tests/scoring/test_evaluator.py::test_req_007_09_unscored_property_refused`
- **AC-007-10** `[REQ-007-10]` `tests/scoring/test_evaluator.py::test_req_007_10_output_checks_applied`
- **AC-007-11** `[REQ-007-11]` `tests/scoring/test_report.py::test_req_007_11_min_cell_suppression`
- **AC-007-12** `[REQ-007-12]` `tests/scoring/test_gate.py::test_req_007_12_gate_rules`
- **AC-007-13** `[REQ-007-13]` `tests/scoring/test_evaluator.py::test_req_007_13_failed_gate_returns_exit_4_with_report`
- **AC-007-14** `[REQ-007-14]` `tests/scoring/test_report.py::test_req_007_14_evidence_and_promotable`
- **AC-007-15** `[REQ-007-15]` `tests/scoring/test_report.py::test_req_007_15_report_id_deterministic`
- **AC-007-16** `[REQ-007-16]` `tests/scoring/test_report.py::test_req_007_16_markdown_layout`
- **AC-007-17** `[REQ-007-17]` `tests/scoring/test_report.py::test_req_007_17_lineage_complete`
- **AC-007-18** `[REQ-007-18]` `tests/scoring/test_report.py::test_req_007_18_no_float_tokens`
- **AC-007-19** `[REQ-007-19]` `tests/scoring/test_approval.py::test_req_007_19_confirm_on_tty_refusals`
- **AC-007-20** `[REQ-007-20]` `tests/scoring/test_approval.py::test_req_007_20_token_hashed_bound_and_expiring`
- **AC-007-21** `[REQ-007-21]` `tests/scoring/test_promote.py::test_req_007_21_check_order_and_token_not_consumed`
- **AC-007-22** `[REQ-007-22]` `tests/scoring/test_promote.py::test_req_007_22_invalid_tokens_refused`
- **AC-007-23** `[REQ-007-23]` `tests/scoring/test_promote.py::test_req_007_23_champion_row_and_single_use`
- **AC-007-24** `[REQ-007-24]` `tests/scoring/test_promote.py::test_req_007_24_stale_report_refused`
- **AC-007-25** `[REQ-007-25]` `tests/scoring/test_evaluator.py::test_req_007_25_unimplemented_shape_and_metric_table`
- **AC-007-26** `[REQ-007-26]` `tests/scoring/test_evaluator.py::test_req_007_26_events_carry_no_row_content`
- **AC-007-27** `[REQ-007-27]` `tests/scoring/test_promote.py::test_req_007_27_designated_evidence`
- **AC-007-28** `[REQ-007-28]` `tests/scoring/test_report.py::test_req_007_28_teacher_margin`

## 4 Failure modes

- [RISK-02](../risks.md#risk-02) Holdout leakage and eval overfitting by the engineer agent. Controls: single read site (REQ-007-01), predictions stay protected (REQ-007-04), aggregate-only reports (REQ-007-05), class suppression (REQ-007-11), evaluation quota (REQ-007-03). **Residual risk.** An agent can still tune toward the holdout through repeated aggregate scores up to the quota, and through large metric movements on small classes. The quota and suppression reduce this. They do not remove it. A same-OS-user process can read the protected files (SPEC-001 failure modes). The M6 sandbox must close that.
- [RISK-01](../risks.md#risk-01) Synthetic-to-real gap. Smoke evidence cannot be promoted (REQ-007-14), and its report begins with a plain warning (REQ-007-16).
- [RISK-13](../risks.md#risk-13) Weak checks. The report shows `checks_pass_rate` and `uncovered_fields`. A high score with uncovered fields is flagged in the report body.
- [RISK-01](../risks.md#risk-01) A scorer that ignores a field (the old scorer ignored sign). `accuracy` requires every scored field (REQ-007-08), and the loader forces each output field to be scored or ignored with a reason (REQ-003-20, REQ-007-09).
- Approval is typed at a terminal. An agent with control of a pseudo-terminal could type it. `SUBLEDGER_AGENT` is a convention, not a barrier. The M4 desktop app and M6 sandbox must move approval out of the agent's reach (separate OS user or GUI-only approval).
- Report is for an older task spec. `promote` compares `task_spec_hash` (REQ-007-24).
- Token leaks into a transcript. It is bound to one run and report, expires, and works once.
- Holdout has too few rows for a stable metric. The gate fails on `holdout_too_small`. The number is the task's own `min_holdout_rows`.

## 5 Out of scope

- Teacher comparison and margin (REQ-007-28, M1).
- Designated holdouts (REQ-007-27, M1).
- Model-judged or human-judged scoring for Explain (later).
- Rollback and demotion of a champion (M1).
- Confidence intervals and significance tests. Reports give point values and the holdout size; Q-007-4.

## 6 Open questions

- **Q-007-1** How is a holdout "explicitly designated" when real data does not exist yet? M1 proposal: approval token plus a written reason stored in the holdout state. Owner: coordinator. Due: M1 planning.
- **Q-007-2** The default `holdout_eval_quota = 20` and `min_cell_size = 10` are placeholders. Set them from the first real task. Owner: coordinator. Due: M1.
- **Q-007-3** Should `eval.run` on smoke evidence exit non-zero instead of exit 0 with a `smoke_evidence` warning? M0 assumes exit 0, because the gate result is what exit 4 reports. Owner: coordinator. Due: before S-M0-07 starts.
- **Q-007-4** Report a confidence interval for each metric? Needs a method that uses integer arithmetic. Owner: coordinator. Due: M1.
