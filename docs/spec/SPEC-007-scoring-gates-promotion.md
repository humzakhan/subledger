# SPEC-007 Scoring, gates, promotion

- ID: SPEC-007
- Status: draft
- Serves: [OUT-01](../01-outcomes.md#out-01), [OUT-03](../01-outcomes.md#out-03), [OUT-04](../01-outcomes.md#out-04)
- Milestone: M0 (M1 items are marked; approval and promotion are M1)
- Built by: S-M0-07

The scorer is the part of the system the engineer agent cannot change. It reads
the locked holdout, runs the candidate model, computes metrics with confidence
intervals, compares them with the baselines, applies the frozen gate and writes an
aggregate report that states its isolation tier. A person approves promotion in one
human-only step (M1); no token exists.

Decisions behind this spec: [ADR-006](../adr/ADR-006-code-decides.md),
[ADR-017](../adr/ADR-017-isolation-tiers.md) (tiers, frozen gate, one approval design),
[ADR-019](../adr/ADR-019-metrics-gates-splits.md) (baseline-relative gates, intervals, accuracy at coverage, float metrics).

## 1 Contract

Code: `src/subledger/scoring/` (`metrics.py`, `evaluator.py`, `gate.py`,
`report.py`, `promote.py`; `approval.py` is M1). It uses `subledger.backends.base.Predictor`
(SPEC-009) and `ProtectedStore` (SPEC-001). Output checks (SPEC-005) are M1.

### 1.1 Rules that make the holdout safe

1. Only `scoring/evaluator.py` calls `ProtectedStore.holdout_read`. No other module in `src/subledger/` does.
2. Predictions on holdout inputs are written to the protected store only.
3. Reports hold aggregates. No report field holds a holdout input, a holdout label value or a per-row result. Class names (labels) appear as keys only in the M1 per-class table.
4. Per-class metrics (M1) are shown only for classes with at least `min_cell_size` holdout rows (`min_cell_size` is in the protected `controls` table).
5. Each task has a holdout evaluation quota per holdout (`holdout_eval_quota` in the protected `controls` table, default 20; the number is a placeholder, see Q-007-2). The count is stored in `holdout_evals` and cannot be reset by an agent. The holdout is scored once per final candidate. Rung selection reads dev results only (SPEC-011).
6. `eval.run` scores against the gate, metric and split **frozen at carve** (`frozen` table). It refuses when the current `task.yaml` hashes differently from the frozen `spec_hash` (REQ-007-32).
7. Every report states its isolation tier (T0, T1 or T2, ADR-017) and the hash of the scorer code (REQ-007-29).
8. A model can be promoted only on `real` evidence, with a gate pass, after one human-only step (M1, section 1.6).

### 1.2 Metrics

Metrics are floats in [0, 1] (ADR-019: the no-float rule is for money only). The record
keeps the exact integer counts beside every value, so any value can be rechecked.
Proportions use `fractions.Fraction` and are converted with `float()` once.

Classify, with `n` holdout rows, `scored_fields` from the task, and `labels` from `shape_config`:

- `accuracy` = rows where **every** scored field of the prediction equals the label's field exactly, divided by `n`. A predicted value outside `labels` is a miss.
- Per class `c` (support `s_c`): `tp`, `fp`, `fn` counted on `label_field`. A value outside `labels` is a miss for the true class and not a false positive for any class. `f1_c = 2tp/(2tp+fp+fn)`.
- `macro_f1` = mean of `f1_c` over classes with `s_c > 0`, as one exact fraction. Classes with `s_c == 0` are listed in `unscored_classes`.
- `accuracy_at_coverage` at `gate.coverage = c`: sort rows by the model's confidence descending (ties by `row_id` ascending), take the first `k = ceil(c * n)` rows (computed with `Fraction`), and report correct-in-top-k over `k`. The `n - k` rows left out are the abstentions: they are routed to review, not counted as errors. The report states `k`, `abstained` and `coverage`.
- Intervals, 95% two-sided: **Wilson** for `accuracy` and `accuracy_at_coverage` (a proportion, with `z = 1.959964`); a **bootstrap** percentile interval for `macro_f1` with 1,000 resamples of holdout rows from `random.Random(int(sha256(holdout_hash)[:8], 16))`, so the interval is reproducible.

Worked vector (3 classes, 10 rows). True labels: `a a a a b b b c c c`.
Predicted: `a a a b b b c c c c`. Confusion: a: tp 3, fn 1, fp 0; b: tp 2, fn 1, fp 1;
c: tp 3, fn 0, fp 1. `f1_a = 6/7`, `f1_b = 4/6`, `f1_c = 6/7`. macro_f1 = `(6/7 + 2/3 + 6/7) / 3 = 50/63 = 0.7936508`.
`accuracy = 8/10 = 0.8`, Wilson interval `(0.4901625, 0.9433178)` (tolerance 1e-6).
Wilson for `0/10` is `(0.0, 0.2775328)` and for `10/10` is `(0.7224672, 1.0)`.

### 1.3 Report

```python
class Metric(BaseModel):          # one value with its exact counts and interval
    num: int; den: int; value: float; lower: float; upper: float
    interval: Literal["wilson", "bootstrap"]
class BaselineRow(BaseModel):     # one rung scored on the SAME holdout rows
    rung: str                     # "majority", "keyword_rules", "tfidf_logreg"
    metrics: dict[str, Metric]
class GateReason(BaseModel):
    metric: str; required: float; observed: float | None
    code: Literal["below_floor", "not_above_baseline", "metric_missing", "holdout_too_small"]
class GateResult(BaseModel):    passed: bool; reasons: list[GateReason]
class Lineage(BaseModel):
    task: str; task_version: int; task_spec_hash: str
    dataset_hash: str
    recipe_id: str; backend: str; method: str
    artifact_manifest_sha256: str
    # No run_id, job_id, absolute path or timestamp: report_id is computed over a body without them (REQ-007-15).

class Report(BaseModel):                           # extra="forbid"
    report_id: str                                 # content_id("rep", body); body = every field below except run_id and generated_at
    run_id: str; generated_at: str                 # outside the body
    task: str; scorer_version: Literal["2"]
    tier: Literal["T0", "T1", "T2"]; scorer_hash: str    # sha256 over the bytes of src/subledger/scoring/*.py, in name order
    evidence: Literal["real", "smoke"]
    evidence_note: str                             # smoke: "synthetic holdout; smoke test only"; real: "real holdout"
    split: dict[str, JsonValue]                    # method, percents, cutoffs (from the frozen controls); random splits say so
    n_holdout: int; holdout_hash: str
    metrics: dict[str, Metric]                     # accuracy, macro_f1, accuracy_at_coverage
    coverage: float; n_covered: int; n_abstained: int
    unscored_classes: list[str]
    baselines: list[BaselineRow]                   # majority class, keyword rules, each lower rung; a "best baseline" is the highest primary value
    gate: GateResult
    promotable: bool                               # gate.passed and evidence == "real"
    teacher_margin: float | None                   # M1; None in M0
    lineage: Lineage
    # M1 fields: per_class (min_cell_size applies), suppressed_classes, checks (SPEC-005)
```

Files: `runs/<run_id>/metrics.json` (`metrics`, `baselines`, `n_holdout`, `evidence`, `tier`),
`report.json` (the full `Report`), `report.md`. `report.md` has, in order: a first line with the
tier (`Tier T1 (sealed): ...`, and when the tier is below T2 the words "an agent in the loop
is not isolated from the holdout"); for smoke evidence the line
`**SMOKE TEST ONLY.** Synthetic holdout. This score is not evidence of real-world performance.`;
the `Gate: PASSED` or `Gate: FAILED` line; a metrics table with the interval and the baselines
table; the lineage block.

### 1.4 Gate

The gate is relative to the best baseline plus absolute floors, judged on the **lower
bound** of each interval (ADR-019). With `best_baseline` = the highest primary-metric value
among `baselines`:

- for each `(metric, floor)` in the frozen `gate.floors`: pass when `metrics[metric].lower >= floor`, else `below_floor`;
- for the primary metric: pass when `metrics[primary].lower >= best_baseline.value + gate.baseline_margin`, else `not_above_baseline`;
- a required metric that was not computed fails with `metric_missing`;
- `n_holdout < gate.min_holdout_rows` fails with `holdout_too_small`.

`passed` is true when `reasons` is empty. A small holdout gives a wide interval, and the gate fails
honestly. The teacher margin applies only where the teacher may see the data (M1, REQ-007-28).

### 1.5 Operations

| Operation | Request | Response | Mutating | Costly | Errors |
|---|---|---|---|---|---|
| `eval.run` | `{task, run}` | `Report` | yes (writes report, uses quota) | no | `E_HOLDOUT_NOT_LOCKED`, `E_HOLDOUT_QUOTA`, `E_RUN_NOT_FOUND`, `E_GATE_FAILED` (data = report) |
| `eval.report` | `{run, format: json or md}` | stored report | no | no | `E_RUN_NOT_FOUND` |
| `model.promote` | `{task, run}` | `Champion` | yes | no | `E_GATE_FAILED`, `E_GATE_EVIDENCE_NOT_REAL`, `E_APPROVAL_REQUIRED` |
| `model.champion` (M1) | `{task}` | `Champion` or none | no | no | none |

`eval.run` with a failed gate returns `ok: false` with `E_GATE_FAILED`, exit 4,
and the report in `data`. A passed gate on smoke evidence returns `ok: true` with
warning `smoke_evidence` and `promotable: false` in the report. `eval.report` is
the same data as `report.json`; the M0 CLI has no separate command for it.

### 1.6 Promotion and the single approval design (M0 refusals, M1 build)

`model promote` (ADR-017) is **one human-only step**: the process opens `/dev/tty` itself (not stdin),
shows the gate summary and the spec hash, reads a typed confirmation `promote <run_id>`, and promotes
**in the same process**. No approval token ever exists. A hashed `approvals` row is kept only as an
audit record. A budget increase uses the same mechanism. Without a terminal the command refuses with
`E_APPROVAL_REQUIRED` (exit 6). The pseudo-terminal bypass (an agent with `script` or a pty) is an
accepted risk at T0 and T1 and is closed at T2, where the agent cannot reach the user's terminal.

```python
class Champion(BaseModel): task: str; run_id: str; report_id: str; spec_hash: str; promoted_at: str
def promote(project: Project, task: str, run_id: str, *, tty: TextIO | None = None) -> Champion   # tty opens /dev/tty when None
```

`promote` checks in this order, and stops at the first failure: a report exists for the run (else
`E_RUN_NOT_FOUND`); `gate.passed` (else `E_GATE_FAILED`); `evidence == "real"` (else
`E_GATE_EVIDENCE_NOT_REAL`); the report's `spec_hash` equals the frozen spec hash (else
`E_GATE_FAILED`, message "report is stale"); a human confirms on the terminal (else
`E_APPROVAL_REQUIRED`). Then in one transaction it inserts the `champions` row and the audit row.

**M0 builds the refusals only** (REQ-007-33): the first three checks run, and a promote that
would reach the confirmation returns `E_APPROVAL_REQUIRED` because the human step is not built.
M0 never writes a champion.

## 2 Requirements

- **REQ-007-01** `[M0 · S-M0-07]` Files under `src/subledger/` other than `scoring/evaluator.py` MUST NOT contain a call to `holdout_read`.
- **REQ-007-02** `[M0 · S-M0-07]` `eval.run` MUST fail with `E_HOLDOUT_NOT_LOCKED` when the holdout for the task is not locked, and MUST NOT write any file.
- **REQ-007-03** `[M0 · S-M0-07]` `eval.run` MUST fail with `E_HOLDOUT_QUOTA` before reading any holdout row when the count in `holdout_evals` for the task and current `holdout_hash` has reached `holdout_eval_quota` from the protected `controls` table, and MUST record each successful call in `holdout_evals`.
- **REQ-007-04** `[withdrawn]` Withdrawn, merged into REQ-007-05. The ID stays so links and tests keep resolving.
- **REQ-007-05** `[M0 · S-M0-07]` `Report` MUST NOT contain any holdout input text or per-row field, predictions on holdout inputs MUST be written only under the protected store, and `report.json`, `report.md` and every message of `eval.run` MUST pass `subledger.testing.leakscan` with sentinel strings planted in the holdout (REQ-001-33).
- **REQ-007-06** `[M0 · S-M0-07]` The Classify metrics MUST equal the worked vector in section 1.2 (`macro_f1` 50/63, `accuracy` 8/10, with the Wilson interval given there), the exact counts MUST be stored beside each value, `accuracy` MUST count a row as correct only when every scored field matches (a value outside `labels` is a miss), and `macro_f1` MUST average only classes with support above zero and list the others in `unscored_classes`.
- **REQ-007-07** `[withdrawn]` Withdrawn, merged into REQ-007-06. The ID stays so links and tests keep resolving.
- **REQ-007-08** `[withdrawn]` Withdrawn, merged into REQ-007-06. The ID stays so links and tests keep resolving.
- **REQ-007-09** `[withdrawn]` Withdrawn, merged into REQ-003-20. The ID stays so links and tests keep resolving.
- **REQ-007-10** `[M1]` `eval.run` MUST run the task's `output` checks on every prediction, MUST report `checks_pass_rate`, MUST emit an `unchecked_field` warning when `uncovered_fields` is not empty, and MUST still score a prediction that failed a check. Trigger: the first output check on a task (SPEC-005).
- **REQ-007-11** `[M1]` `per_class` MUST omit every class with fewer than `min_cell_size` holdout rows and `suppressed_classes` MUST count them, with a `suppressed_classes` warning when the count is above zero. Trigger: the first report shown to a person other than the owner.
- **REQ-007-12** `[M0 · S-M0-07]` The gate MUST be computed as in section 1.4: pass only when every floor is met on the interval lower bound and the primary lower bound is at least the best baseline's value plus `gate.baseline_margin`; a missing metric MUST fail with `metric_missing`; `n_holdout < gate.min_holdout_rows` MUST fail with `holdout_too_small`; and a failed gate MUST make `eval.run` return `E_GATE_FAILED` (exit 4) with the report in `data`.
- **REQ-007-13** `[withdrawn]` Withdrawn, merged into REQ-007-12. The ID stays so links and tests keep resolving.
- **REQ-007-14** `[M0 · S-M0-07]` `Report.evidence` MUST be `smoke` when any holdout row has provenance `synthetic`, `promotable` MUST be false whenever `evidence` is `smoke` or the gate failed, a smoke report MUST carry the `smoke_evidence` warning, and `report.md` MUST have the line order in section 1.3.
- **REQ-007-15** `[M0 · S-M0-07]` `report_id` MUST be computed over a body that holds no `run_id`, `job_id`, `generated_at` or absolute path, so two `eval.run` calls on the same holdout and the same trained artifacts MUST give the same `report_id` and the same metrics. Replaying a stored report MUST NOT consume quota.
- **REQ-007-16** `[withdrawn]` Withdrawn, merged into REQ-007-14. The ID stays so links and tests keep resolving.
- **REQ-007-17** `[M1]` `Lineage` MUST be complete: every field set, except `cost_usd` which is `None` only when the job had no cost record. Trigger: the first report shown to a person other than the owner, or the first promotion.
- **REQ-007-18** `[withdrawn]` Withdrawn, merged into ADR-019 (metrics may be floats). The ID stays so links and tests keep resolving.
- **REQ-007-19** `[M1]` `promote` MUST read the confirmation from `/dev/tty`, MUST refuse with `E_APPROVAL_REQUIRED` when `/dev/tty` cannot be opened or when the typed text is not exactly `promote <run_id>`, and MUST NOT read stdin for the confirmation. Trigger: the first real gate pass (ADR-017: one human-only step, no token).
- **REQ-007-20** `[M1]` The audit row in `approvals` MUST hold the SHA-256 of a random record id, `(task, run_id, report_id)` and `confirmed_at` only, and no value from it MUST ever be accepted as authority by any command. Trigger: the first real gate pass (ADR-017).
- **REQ-007-21** `[M1]` `promote` MUST apply the checks in the order in section 1.6 and MUST insert nothing when an earlier check fails. Trigger: the first real gate pass (ADR-017: one human-only step, no token).
- **REQ-007-22** `[withdrawn]` Withdrawn, merged into REQ-007-19 (no token exists, ADR-017). The ID stays so links and tests keep resolving.
- **REQ-007-23** `[M1]` A successful `promote` MUST insert exactly one `champions` row and one audit row in the same transaction, and `model.champion` MUST return that row. Trigger: the first real gate pass (ADR-017).
- **REQ-007-24** `[M1]` `promote` MUST refuse a report whose `spec_hash` differs from the frozen spec hash. Trigger: the first real gate pass (ADR-017).
- **REQ-007-25** `[withdrawn]` Withdrawn, merged into REQ-004-04. The ID stays so links and tests keep resolving.
- **REQ-007-26** `[withdrawn]` Withdrawn, merged into REQ-001-33. The ID stays so links and tests keep resolving.
- **REQ-007-27** `[M1]` An explicit `designated` evidence class MUST exist, MUST require the single human step of ADR-017 to set, and MUST make a gate-passing report promotable.
- **REQ-007-28** `[M1]` `Report.teacher_margin` MUST be computed only when the task has a teacher and the teacher may see the data (privacy class not `local_only`), MUST gate on `gate.teacher_margin` when set, and MUST be absent for `local_only` tasks. OUT-01 is stated as beating the baselines on a real holdout; the teacher line is extra (ADR-019).
- **REQ-007-29** `[M0 · S-M0-07]` Every `Report` MUST carry `tier` (`T1` after a carve, `T0` otherwise) and `scorer_hash` (SHA-256 over the bytes of `src/subledger/scoring/*.py` in name order), and the first line of `report.md` MUST name the tier. A `real` gate pass below T2 MUST say on that first line that an agent in the loop is not isolated from the holdout.
- **REQ-007-30** `[M0 · S-M0-07]` Every `Report` MUST list a `baselines` table scored on the same holdout rows: the majority-class baseline, the keyword-rules baseline and the TF-IDF rung, each with its metrics and intervals.
- **REQ-007-31** `[M0 · S-M0-07]` `accuracy_at_coverage` MUST be computed as in section 1.2 from the model's confidence, MUST report `n_covered` and `n_abstained`, and MUST NOT count an abstained row as an error.
- **REQ-007-32** `[M0 · S-M0-07]` `eval.run` MUST score against the gate, metric and split frozen at carve, and MUST fail with `E_GATE_FAILED` and the message "gate changed since lock" when the current `task.yaml` hashes differently from the frozen `spec_hash`, without reading any holdout row or using quota.
- **REQ-007-33** `[M0 · S-M0-07]` `model.promote` MUST apply the first three checks of section 1.6 and, for a run on `smoke` evidence, MUST return `E_GATE_EVIDENCE_NOT_REAL` (exit 4); for any run that would reach the human step it MUST return `E_APPROVAL_REQUIRED` (exit 6); in M0 it MUST NEVER insert a `champions` row or read any token.
- **REQ-007-34** `[M0 · S-M0-07]` The Wilson interval MUST equal the vectors in section 1.2, the bootstrap interval for `macro_f1` MUST be identical on two runs with the same holdout and predictions, and an interval MUST satisfy `lower <= value <= upper` and lie in [0, 1].
- **REQ-007-35** `[M1]` A promote on real, gate-passing evidence MUST open `/dev/tty`, require the typed text `promote <run_id>`, insert exactly one `champions` row and one audit row in one transaction, and refuse with `E_APPROVAL_REQUIRED` when no terminal is available. Trigger: the first real gate pass (ADR-017). Budget increases use the same mechanism.

## 3 Acceptance

- **AC-007-01** `[REQ-007-01]` `tests/scoring/test_boundary.py::test_req_007_01_only_evaluator_reads_holdout`
- **AC-007-02** `[REQ-007-02]` `tests/scoring/test_evaluator.py::test_req_007_02_requires_locked_holdout`
- **AC-007-03** `[REQ-007-03]` `tests/scoring/test_evaluator.py::test_req_007_03_quota_enforced_and_recorded`
- **AC-007-05** `[REQ-007-05]` `tests/scoring/test_report.py::test_req_007_05_report_has_no_row_content`
- **AC-007-06** `[REQ-007-06]` `tests/scoring/test_metrics.py::test_req_007_06_worked_vector_and_rounding`
- **AC-007-10** `[REQ-007-10]` `tests/scoring/test_evaluator.py::test_req_007_10_output_checks_applied`
- **AC-007-11** `[REQ-007-11]` `tests/scoring/test_report.py::test_req_007_11_min_cell_suppression`
- **AC-007-12** `[REQ-007-12]` `tests/scoring/test_gate.py::test_req_007_12_gate_rules`
- **AC-007-14** `[REQ-007-14]` `tests/scoring/test_report.py::test_req_007_14_evidence_and_promotable`
- **AC-007-15** `[REQ-007-15]` `tests/scoring/test_report.py::test_req_007_15_report_id_deterministic`
- **AC-007-17** `[REQ-007-17]` `tests/scoring/test_report.py::test_req_007_17_lineage_complete`
- **AC-007-19** `[REQ-007-19]` `tests/scoring/test_promote.py::test_req_007_19_promote_reads_dev_tty_and_refuses_without`
- **AC-007-20** `[REQ-007-20]` `tests/scoring/test_approval.py::test_req_007_20_token_hashed_bound_and_expiring`
- **AC-007-21** `[REQ-007-21]` `tests/scoring/test_promote.py::test_req_007_21_check_order_and_token_not_consumed`
- **AC-007-23** `[REQ-007-23]` `tests/scoring/test_promote.py::test_req_007_23_champion_row_and_single_use`
- **AC-007-24** `[REQ-007-24]` `tests/scoring/test_promote.py::test_req_007_24_stale_report_refused`
- **AC-007-27** `[REQ-007-27]` `tests/scoring/test_promote.py::test_req_007_27_designated_evidence`
- **AC-007-28** `[REQ-007-28]` `tests/scoring/test_report.py::test_req_007_28_teacher_margin`
- **AC-007-29** `[REQ-007-29]` `tests/scoring/test_report.py::test_req_007_29_tier_and_scorer_hash_stamped`
- **AC-007-30** `[REQ-007-30]` `tests/scoring/test_report.py::test_req_007_30_baselines_table_present`
- **AC-007-31** `[REQ-007-31]` `tests/scoring/test_metrics.py::test_req_007_31_accuracy_at_coverage_and_abstentions`
- **AC-007-32** `[REQ-007-32]` `tests/scoring/test_evaluator.py::test_req_007_32_gate_changed_since_lock_refused`
- **AC-007-33** `[REQ-007-33]` `tests/scoring/test_promote.py::test_req_007_33_promote_refusals_and_no_champion`
- **AC-007-34** `[REQ-007-34]` `tests/scoring/test_metrics.py::test_req_007_34_wilson_and_bootstrap_intervals`
- **AC-007-35** `[REQ-007-35]` `tests/scoring/test_promote.py::test_req_007_35_promote_on_tty_single_process`

## 4 Failure modes

- [RISK-02](../risks.md#risk-02) Holdout leakage and eval overfitting by the engineer agent. Controls: single read site (REQ-007-01), aggregate-only reports (REQ-007-05), evaluation quota in the protected store (REQ-007-03), gate frozen at carve (REQ-007-32), tier and scorer hash on every report (REQ-007-29). **Residual risk.** An agent can still tune toward the holdout through repeated aggregate scores up to the quota. The quota reduces this. A same-OS-user process can read the protected files at T0 and T1; only T2 (M1) closes that, and an autonomous engineer loop runs only at T2 (ADR-017).
- [RISK-01](../risks.md#risk-01) Synthetic-to-real gap. Smoke evidence cannot be promoted (REQ-007-14, REQ-007-33), and its report says so on line two (section 1.3). The M0 gate also needs one real export (REQ-004-22).
- [RISK-15](../risks.md#risk-15) Gates that do not predict production. The gate is relative to the best baseline and judged on interval lower bounds (REQ-007-12, REQ-007-34), and the split is time-based by default (SPEC-006).
- [RISK-01](../risks.md#risk-01) A scorer that ignores a field (the old scorer ignored sign). `accuracy` requires every scored field (REQ-007-06), and the loader forces each output field to be scored or ignored with a reason (REQ-003-20).
- Approval is one human step on `/dev/tty` (M1). An agent that allocates a pseudo-terminal could type it. This is an accepted risk at T0 and T1 and is closed at T2 (ADR-017). `SUBLEDGER_AGENT` is a convention, not a barrier.
- Report is for an older task spec. `eval.run` compares the frozen `spec_hash` (REQ-007-32) and `promote` compares it again (REQ-007-24).
- Holdout has too few rows for a stable metric. The gate fails on `holdout_too_small`. The number is the task's own `min_holdout_rows`.

## 5 Out of scope

- Teacher comparison and margin (REQ-007-28, M1).
- Designated holdouts (REQ-007-27, M1).
- Model-judged or human-judged scoring for Explain (later).
- Rollback and demotion of a champion (M1).
- Significance tests between two models (M1). Intervals per metric are in scope (REQ-007-34).

## 6 Open questions

- **Q-007-1** How is a holdout "explicitly designated" when real data does not exist yet? M1 proposal: the single human step (ADR-017) plus a written reason stored in the holdout state. Owner: coordinator. Due: M1 planning.
- **Q-007-2** The default `holdout_eval_quota = 20` and `min_cell_size = 10` are placeholders. Set them from the first real task. Owner: coordinator. Due: M1. The values live in the protected `controls` table (REQ-001-32).
- **Q-007-3** Should `eval.run` on smoke evidence exit non-zero instead of exit 0 with a `smoke_evidence` warning? M0 assumes exit 0, because the gate result is what exit 4 reports. Owner: coordinator. Due: before S-M0-07 starts.
