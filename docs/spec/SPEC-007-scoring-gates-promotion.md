# SPEC-007 Scoring, gates, promotion

- ID: SPEC-007
- Status: built (M0 parts; later requirements stay tagged by milestone)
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
3. Reports hold aggregates. No report field holds a holdout input, a holdout label value, a class name or a per-row result. Class membership questions are answered as counts (`n_unscored_classes`). Class names appear as keys only in the M1 per-class table.
4. Per-class metrics (M1) are shown only for classes with at least `min_cell_size` holdout rows (`min_cell_size` is in the protected `controls` table).
5. Each task has a holdout evaluation quota per holdout (`holdout_eval_quota` in the protected `controls` table, default 20; the number is a placeholder, see Q-007-2). The count is stored in `holdout_evals` and cannot be reset by an agent. Every evaluation that discloses a new score is charged, including one whose gate fails, and an existing protected score is replayed without a second charge (REQ-007-03). The holdout is scored once per final candidate. Rung selection reads dev results only (SPEC-011).
6. `eval.run` scores against the gate, metric and split **frozen at carve** (`frozen` table). It refuses when the current `task.yaml` hashes differently from the frozen `spec_hash` (REQ-007-32).
7. Every report states its isolation tier (T0, T1 or T2, ADR-017) and the hash of the scorer code (REQ-007-29).
8. A model can be promoted only on `real` evidence, with a gate pass, after one human-only step (M1, section 1.6).

### 1.2 Metrics

Metrics are floats in [0, 1] (ADR-019: the no-float rule is for money only). The record
keeps the exact integer counts beside every value, so any value can be rechecked.
Proportions use `fractions.Fraction` and are converted with `float()` once.

Classify, with `n` holdout rows, `scored_fields` from the task, and `labels` from `shape_config`:

- `accuracy` = rows where the predictor's `label`, projected onto the `shape_config.label_field` key, equals the truth's value for that field, divided by `n`. The predictor's `confidence` is never compared. A predicted value outside `labels` is a miss. A task whose scored fields are not exactly `[label_field]` never reaches the scorer (REQ-003-20).
- Per class `c` (support `s_c`): `tp`, `fp`, `fn` counted on `label_field`. A value outside `labels` is a miss for the true class and not a false positive for any class. `f1_c = 2tp/(2tp+fp+fn)`.
- `macro_f1` = mean of `f1_c` over classes with `s_c > 0`, as one exact fraction. The count of classes with `s_c == 0` is `n_unscored_classes` (a count, never names).
- **Decision rule and frozen threshold (R-03 F-03-04).** Each rung has one `decision_threshold`, chosen on **dev** rows only by `select_threshold` (SPEC-009 REQ-009-31) and stored in that rung's `decision.json`, which the artifact manifest lists, so the manifest hash protects it. `decide(confidence, threshold)` accepts a row iff `threshold is not None and confidence >= threshold`; a rejected row is routed to review. `predict run` and `eval run` both call this one function with the same stored threshold. Ties are inclusive by construction and no label-derived value is used to order anything. An empty dev set or no threshold meeting `gate.max_accepted_error` gives `threshold = None`, so every row goes to review.
- At the frozen threshold, on `n` holdout rows: `n_accepted`, `n_review = n - n_accepted`, `accepted_errors` (accepted rows whose projected label is wrong), `achieved_coverage = n_accepted/n`, `accepted_error_rate = accepted_errors/n_accepted`, and `accuracy_at_coverage = (n_accepted - accepted_errors)/n_accepted` (the accuracy among accepted rows; a review row is not an error). Per 100 transactions: `reviews_saved_per_100 = 100*n_accepted/n`, `accepted_errors_per_100 = 100*accepted_errors/n`, `reviews_per_100 = 100*n_review/n`. With `n_accepted == 0` the metric has `den = 0`, value 0.0 and interval [0.0, 1.0], and the gate fails `no_automation`. The old ranking curve (top fraction by confidence) is a diagnostic and is not built in M0.
- **Sampling unit.** The independent unit is the `payee_key` of `shape_config.payee_field` (SPEC-004); a row with an empty key is its own unit. The report states `sampling_unit: "payee_key"` and `n_units`.
- Intervals, 95% two-sided: **Wilson** (`z = 1.959964`) for `accuracy`, `accuracy_at_coverage`, `achieved_coverage` and `accepted_error_rate`. Wilson treats rows as independent, so it is a row-level interval and the unit count below guards it. Section 1.7 replaces this rule when S-M3-21 is built. A **unit bootstrap** percentile interval for `macro_f1` and for every increment over the lookup: 1,000 resamples of units (with replacement) from `random.Random(int(sha256(holdout_hash)[:8], 16))`, so the interval is reproducible. When `n_units < gate.min_units` the unit-bootstrap interval is not computed (`lower`, `upper` are `None`) and the gate fails `evidence_insufficient`.

Worked vector (3 classes, 10 rows). True labels: `a a a a b b b c c c`.
Predicted: `a a a b b b c c c c`. Confusion: a: tp 3, fn 1, fp 0; b: tp 2, fn 1, fp 1;
c: tp 3, fn 0, fp 1. `f1_a = 6/7`, `f1_b = 4/6`, `f1_c = 6/7`. macro_f1 = `(6/7 + 2/3 + 6/7) / 3 = 50/63 = 0.7936508`.
`accuracy = 8/10 = 0.8`, Wilson interval `(0.4901625, 0.9433178)` (tolerance 1e-6).
Wilson for `0/10` is `(0.0, 0.2775328)` and for `10/10` is `(0.7224672, 1.0)`.

### 1.2a Match metrics (ADR-027)

A Match predictor returns one output for each case:

```json
{"links": [["r1", "r2"]], "confidences": [0.93], "candidates": [["r1", "r2"], ["r2", "r3"]]}
```

`links` and `confidences` have equal length. `candidates` is optional: it holds every pair that candidate
generation kept, under the same rules as `links`. When any case lacks it, `candidate_recall` is absent. A confidence is a
finite number. A link must name two different records of the case, and no pair may occur twice in either order.
Any other output fails the evaluation with `E_INTERNAL` and no row text.

**One accept rule.** `accept_links(output, threshold)` in `subledger.backends.links` returns the accepted links and
the links for review. A link is accepted when its confidence is above zero and `decide(confidence, threshold)` is true.
Confidence 0 therefore means "a person must look", which is how a rule abstains on a tie. The scorer, the threshold
choice and the chain use this one function.

**Threshold.** `select_link_threshold(cases, max_accepted_error)` in the same module returns the lowest distinct dev
confidence above zero at which `1 - unit_precision` is at most the limit, else `None`.

Units come from `match_units` on the true links, over all cases. A link **touches** the unit of each of its two records.
A link is **right** only when it is a true link. A wrong link that touches two units counts against both.

| Name | Numerator | Denominator |
|---|---|---|
| `unit_precision` | Units touched by an accepted link and by no wrong accepted link | Units touched by an accepted link |
| `unit_recall` | Units with a true link where every true link is accepted and no wrong accepted link touches it | Units with a true link |
| `link_precision` | Right accepted links | Accepted links |
| `link_recall` | True links that are accepted | True links |
| `candidate_recall` | True links in `candidates`. Absent when the predictor gives no `candidates` | True links |
| `false_link_rate` | Units with no true link that an accepted link touches | Units with no true link |

Each is an exact proportion with a Wilson interval. The `Automation` block counts units: `n` is all units,
`n_accepted` is the denominator of `unit_precision`, `accepted_errors` is that count less its numerator, `n_review` is
the units touched by a link for review, and `achieved_coverage` is `(n - n_review) / n`. A unit can be accepted and in
review at once, so the two counts need not add up to `n`. `reviews_saved_per_100` is `100 * (n - n_review) / n`.

**Worked example.** The case of ADR-027: A −100, B +100, C −100, D +40, and the true link A–B. The units are {A, B, C}
and {D}. The threshold is 0.8.

| Proposed links | `unit_precision` | `unit_recall` | Coverage | `false_link_rate` |
|---|---|---|---|---|
| A–B 0.9 | 1/1 | 1/1 | 2/2 | 0/1 |
| B–C 0.9 | 0/1 | 0/1 | 2/2 | 0/1 |
| A–B 0.9, C–D 0.85 | 0/2 | 0/1 | 2/2 | 1/1 |
| A–B 0.5 | 0/0 | 0/1 | 1/2 | 0/1 |
| A–B 0.9, C–D 0.5 | 1/1 | 1/1 | 0/2 | 0/1 |
| none | 0/0 | 0/1 | 2/2 | 0/1 |

**Gate.** The gate function does not change. `n_holdout` is the number of records and `n_units` is the number of units
with a true link. The comparators are `no_link` and `exact_rule`. `no_link` never proposes a link. When `exact_rule` is
the candidate, only `no_link` is left to beat, and the report carries the warning `rule_is_candidate`.

**Dev metrics.** `match_dev_metrics` scores the dev cases of one rung with the same functions, for `dev_metrics.json`. There, `dev_correct` and `n_dev` are the two counts of `unit_recall`.

**Report.** `scorer_version` is `4`. New fields: `n_cases` (Match only, else null), `n_distinct_unit_values` (the distinct
values of `unit_fields` over records in units with a true link, Match only) and `n_prior_evaluations` (evaluations charged
on this holdout before this one). `n_prior_evaluations` is outside the body of `report_id`. For Match, `sampling_unit` is
`match_unit`, `increment.versus` is `exact_rule`, its bootstrap resamples units, `by_novelty` is null and
`n_unscored_classes` is 0. The increment counts units: a unit with no link for review counts as a saved review, and a unit
that a wrong accepted link touches counts as an error. It is sufficient when `n_units` reaches `gate.min_units`. A stored version 3 report still loads, and its `report_id` still checks.

### 1.2b Checks on a chain before the charge (ADR-028)

These run on the served artifact, on both comparators and on every member, before the quota is charged. They also run on
every sibling that a `lookup_first` or `blend` artifact names, at any depth and in any mix with members; below, a sibling
counts as a member. Each manifest is read against the hash that its parent lists. A tree that holds itself or leaves the
run folder is refused. `eval.run` and the holdout comparison of `eval.compare` pass these checks. A used-up quota is
refused before them, so no check reads a holdout row then. The charge repeats that test in its own transaction.

1. **Predictor.** On a holdout with real rows, each predictor must ship with Subledger: its name and its loader are both
   on the built-in list. A holdout that is fully synthetic may use any installed predictor.
2. **Upstream task.** An `ArtifactMember` gains `upstream: {task, run_id} | None` (default `None`). It names the run that a copied
   model came from. That run must exist in this project, and its artifact must have the member's `manifest_sha256`. Both
   tasks must use a time split. Every train and dev row of the upstream run must be dated before the earliest record of
   this task's holdout. A row with no date is a refusal. That date is stored in the frozen split: `holdout_cut` for Classify
   and `first_record` for Match (SPEC-006), so this check reads no holdout row. Each `row_id` of the upstream files is
   computed again from the row, so an edited date is a refusal.
3. **Rows.** `trained_on.dataset_hash` of the served artifact, of both comparators and of each member outside every upstream
   member must be the run's `dataset_hash`. For a member with `upstream`, and for each member inside it that names no run of
   its own, it must be that of the upstream run. This finds a copied model that does not say where it came from. It does not
   find a forged manifest.
4. **Load.** The scorer loads each predictor from the manifest that it checked. A manifest that changed since is refused before
   the predictor is imported.

A failed check returns `E_VALIDATION` with a fixed message. The message has no date, count or row ID.
Promotion repeats checks 1 to 3 and also refuses unless each upstream member is the champion of its task.

### 1.3 Report

```python
class Metric(BaseModel):          # one value with its exact counts and interval
    num: int; den: int; value: float; lower: float | None; upper: float | None   # None only for a unit bootstrap with too few units
    interval: Literal["wilson", "unit_bootstrap"]  # section 1.7 adds "widest" (S-M3-21)
class Automation(BaseModel):      # one rung at its frozen dev threshold
    threshold: float | None
    n: int; n_accepted: int; n_review: int; accepted_errors: int
    achieved_coverage: Metric; accepted_error_rate: Metric
    reviews_saved_per_100: float; accepted_errors_per_100: float; reviews_per_100: float
class RungRow(BaseModel):         # the candidate or one comparator, scored on the SAME holdout rows
    rung: str                     # candidate: "tfidf_logreg"; comparators: "majority", "keyword_rules", "payee_lookup"
    metrics: dict[str, Metric]    # accuracy, macro_f1, accuracy_at_coverage
    automation: Automation
class Delta(BaseModel):  value: float; lower: float | None; upper: float | None
class Increment(BaseModel):       # candidate minus the payee_lookup comparator on the same rows (D16)
    versus: Literal["payee_lookup", "reference"]               # "reference" in a Comparison only
    reviews_saved_per_100: Delta; accepted_errors_per_100: Delta
    interval: Literal["unit_bootstrap"]; sufficient: bool       # False when n_units < gate.min_units; the deltas then carry no interval
    by_novelty: dict[Literal["repeat", "new"], Delta] | None   # repeat = payee key seen in train; present only when each group holds at least gate.min_units units (reviews_saved_per_100 only)
class ComparedModel(BaseModel):  accuracy: Metric; coverage: Metric; accuracy_when_filed: Metric    # M1, REQ-007-47
class ComparedRows(BaseModel):   n_rows: int; candidate: ComparedModel; reference: ComparedModel
class Comparison(BaseModel):      # schema name `comparison`
    run_id: str; task: str; rung: str; split: Literal["dev", "holdout"]; evidence: Literal["dev", "smoke", "real"]
    beats_reference: bool; all_rows: ComparedRows
    by_payee: dict[Literal["repeat", "new"], ComparedRows] | None
    difference: Increment         # the run minus the other model
class GateInputs(BaseModel):      # everything the verdict depends on, so replay_gate needs nothing else
    primary: str; floors: dict[str, float]; baseline_margin: float; coverage: float
    max_accepted_error: float; min_holdout_rows: int; min_units: int
    candidate: str; comparators: list[str]
class GateReason(BaseModel):
    metric: str; required: float; observed: float | None
    code: Literal["below_floor", "not_above_baseline", "metric_missing", "holdout_too_small", "comparator_missing",
                  "coverage_below_minimum", "no_automation", "evidence_insufficient"]
class GateResult(BaseModel):    passed: bool; reasons: list[GateReason]
class Lineage(BaseModel):
    task: str; task_version: int; task_spec_hash: str
    dataset_hash: str
    recipe_id: str; backend: str; method: str
    artifact_manifest_sha256: str
    library_versions: dict[str, str] = {}          # M1: recorded at training time (REQ-007-46)
    gpu_name: str | None = None; driver_version: str | None = None   # None for a job that used no GPU
    seeds: dict[str, int] = {}
    # No run_id, job_id, absolute path or timestamp: report_id is computed over a body without them (REQ-007-15).

class Report(BaseModel):                           # extra="forbid"
    report_id: str                                 # content_id("rep", body); body = every field below except run_id and generated_at
    run_id: str; generated_at: str                 # outside the body
    task: str; scorer_version: Literal["3"]
    tier: Literal["T0", "T1", "T2"]; scorer_hash: str    # sha256 over the scorer code (REQ-007-29)
    evidence: Literal["real", "smoke"]
    evidence_note: str                             # smoke: "synthetic holdout; smoke test only"; real: "real holdout"
    split: dict[str, JsonValue]                    # method, percents, cutoffs, evaluation_kind (from the frozen controls); random splits say so
    n_holdout: int; holdout_hash: str
    sampling_unit: Literal["payee_key"]; n_units: int
    candidate: RungRow                             # tfidf_logreg; the serving rung chosen at run start
    baselines: list[RungRow]                       # the comparators only; best baseline = highest primary value among them
    increment: Increment                           # candidate versus the recurring-payee lookup
    n_unscored_classes: int
    gate_inputs: GateInputs
    gate: GateResult
    promotable: bool                               # gate.passed and evidence == "real"
    teacher_margin: float | None                   # M1; None in M0
    lineage: Lineage
    # M1 fields: per_class (min_cell_size applies), suppressed_classes, checks (SPEC-005)

def replay_gate(inputs: GateInputs, candidate: RungRow, comparators: list[RungRow], n_holdout: int, n_units: int) -> GateResult   # pure; REQ-007-36
```

Files: `runs/<run_id>/metrics.json` (`candidate`, `baselines`, `increment`, `n_holdout`, `evidence`, `tier`),
`report.json` (the full `Report`), `report.md`. `report.md` has, in order: a first line with the
tier (`Tier T1 (sealed): ...`, and when the tier is below T2 the words "an agent in the loop
is not isolated from the holdout"); for smoke evidence the line
`**SMOKE TEST ONLY.** Synthetic holdout. This score is not evidence of real-world performance.`;
the `Gate: PASSED` or `Gate: FAILED` line; a metrics table with the interval for the candidate and the
comparators; the incremental-automation block (reviews saved and accepted errors per 100 transactions
against the payee lookup, or `evidence_insufficient`); the lineage block. The report holds no class name
and no row content, so `report.json` is itself the copy that may be attached to a hand-back.

### 1.4 Gate

The gate is relative to the best **comparator** plus absolute floors, judged on the **lower bound** of
each interval (ADR-019). The candidate is `tfidf_logreg`; the comparators are `majority`, `keyword_rules`
and `payee_lookup`. The candidate never competes with itself: `best_baseline` is the highest primary-metric
value among the comparators only (R-03 F-03-01), and every rung stays in the report for display. Comparisons
use values rounded to 9 decimal places, so float noise cannot flip a tie.

- for each `(metric, floor)` in the frozen `gate.floors`: pass when `metrics[metric].lower >= floor`, else `below_floor`;
- for the primary metric: pass when `candidate.metrics[primary].lower >= best_baseline.value + gate.baseline_margin`, else `not_above_baseline`. **Tie semantics: equality passes** (`>=`);
- a comparator listed in `gate_inputs.comparators` that has no row, or a required metric that was not computed, fails with `comparator_missing` or `metric_missing`;
- `n_holdout < gate.min_holdout_rows` fails with `holdout_too_small`;
- `n_units < gate.min_units` fails with `evidence_insufficient`;
- `candidate.automation.n_accepted == 0` fails with `no_automation`, and `achieved_coverage.value < gate.coverage` fails with `coverage_below_minimum`.

`passed` is true when `reasons` is empty. A small holdout gives a wide interval, and the gate fails honestly.
`gate.max_accepted_error` is not re-judged here: it selects the dev threshold, and the accuracy floor
judges the result. The report carries `gate_inputs`, so `replay_gate` recomputes the verdict from the report alone
(REQ-007-36). The teacher margin applies only where the teacher may see the data (M1, REQ-007-28).

### 1.5 Operations

| Operation | Request | Response | Mutating | Costly | Errors |
|---|---|---|---|---|---|
| `eval.run` | `{task, run}` | `Report` (the CLI returns a `ReportRef` for a `local_only` task, SPEC-013 REQ-013-35) | yes (writes report, charges quota) | no | `E_HOLDOUT_NOT_LOCKED`, `E_HOLDOUT_QUOTA`, `E_RUN_NOT_FOUND`, `E_PRIVACY_REFUSED`, `E_VALIDATION`, `E_GATE_FAILED` (data = report) |
| `eval.compare` (M1) | `{task, run, file, split: dev or holdout, label_column, accepted_column, mapping_file?}` | `Comparison`, totals only | yes (writes the comparison, charges quota for the holdout) | no | `E_APPROVAL_REQUIRED`, `E_HOLDOUT_QUOTA`, `E_RUN_NOT_FOUND`, `E_VALIDATION`, `E_GATE_FAILED` |
| `eval.report` | `{run, format: json or md}` | stored report | no | no | `E_RUN_NOT_FOUND` |
| `model.promote` | `{task, run}` | `Champion` | yes | no | `E_GATE_FAILED`, `E_GATE_EVIDENCE_NOT_REAL`, `E_APPROVAL_REQUIRED` |
| `model.champion` (M1) | `{task}` | `Champion` or none | no | no | none |

`eval.run` with a failed gate returns `ok: false` with `E_GATE_FAILED`, exit 4,
and the report in `data`. A passed gate on smoke evidence returns `ok: true` with
warning `smoke_evidence` and `promotable: false` in the report; a failed gate on smoke evidence carries the same warning in its failed envelope. `eval.report` is
the same data as `report.json`; the M0 CLI has no separate command for it.

### 1.6 Promotion and the single approval design (M0 refusals, M1 build)

`model promote` (ADR-017) is **one human-only step**: the process opens `/dev/tty` itself (not stdin),
shows the gate summary and the spec hash, reads a typed confirmation `promote <run_id>`, and promotes
**in the same process**. No approval token ever exists. A hashed `approvals` row is kept only as an
audit record. A budget increase uses the same mechanism. Without a terminal the command refuses with
`E_APPROVAL_REQUIRED` (exit 6). The pseudo-terminal bypass (an agent with `script` or a pty) is an
accepted risk at T0 and T1 and is closed at T2, where the agent cannot reach the user's terminal and only the human-side process may commit a promotion.

```python
class Champion(BaseModel): task: str; run_id: str; report_id: str; spec_hash: str; promoted_at: str
def promote(project: Project, task: str, run_id: str, *, tty: TextIO | None = None) -> Champion   # tty opens /dev/tty when None
```

`promote` applies one precedence table and stops at the first failure (R-03 F-03-11):

| Order | Check | Failure | Exit |
|---|---|---|---|
| 1 | a report exists for the run | `E_RUN_NOT_FOUND` | 2 |
| 2 | `evidence == "real"` (smoke is checked first, even when the gate also failed) | `E_GATE_EVIDENCE_NOT_REAL` | 4 |
| 3 | `gate.passed` | `E_GATE_FAILED` | 4 |
| 4 | the report's `spec_hash` equals the frozen spec hash | `E_GATE_FAILED`, message "report is stale" | 4 |
| 5 | M0: always | `E_APPROVAL_REQUIRED` (the human step is not built) | 6 |
| 5 | M1: a human confirms on the terminal and the receipt revalidates (REQ-007-39) | `E_APPROVAL_REQUIRED` | 6 |

Then in one transaction it inserts the `champions` row and the audit row. Every failed envelope carries the
report's warnings, including `smoke_evidence`. **M0 builds rows 1 to 5 (M0 form) only** (REQ-007-33) and never
writes a champion or reads a token or a terminal. The `tty` parameter is a private test seam and is not
reachable from the CLI or the API surface.

**Promotion receipt (M1, REQ-007-39).** At `eval.run` the scorer writes a protected receipt binding the project, task, holdout hash,
scorer hash, report body hash, serving artifact digest (`manifest.json` SHA-256) and decision threshold. Promotion
revalidates all of them against the current files before it inserts the champion row and before the registry loads
it, so an edited report or a swapped artifact is refused. At T2 only the human-side process holds promotion authority;
an agent principal cannot commit even with a terminal.

Identical runs share a `report_id` (REQ-007-15), so receipts are keyed by `(report_id, run_id)`. Each
fresh `eval.run` score replaces the receipt for its key. A report returned from the store by the
REQ-007-03 replay never writes one. Serving the champion (REQ-007-45) checks every receipt binding
except the scorer hash, so a scorer upgrade does not stop serving; promoting a new candidate still
needs a report under the current scorer.

M1 tables in `protected.sqlite` (S-M1-01 adds them, REQ-001-43):

```sql
CREATE TABLE approvals(seq INTEGER PRIMARY KEY AUTOINCREMENT, record_sha256 TEXT NOT NULL,
  task TEXT NOT NULL, run_id TEXT NOT NULL, report_id TEXT NOT NULL, confirmed_at TEXT NOT NULL);
CREATE TABLE receipts(report_id TEXT NOT NULL, task TEXT NOT NULL, run_id TEXT NOT NULL,
  project_id TEXT NOT NULL, holdout_hash TEXT NOT NULL, scorer_hash TEXT NOT NULL,
  report_sha256 TEXT NOT NULL, artifact_sha256 TEXT NOT NULL, threshold TEXT,
  created_at TEXT NOT NULL, PRIMARY KEY(report_id, run_id));
```

`threshold` holds the canonical JSON of the decision threshold, or NULL when there is none.

### 1.7 Wider intervals and the comparison outcome (M3, ADR-031)

**Intervals.** For the Classify proportions of section 1.2 (`accuracy`, `accuracy_at_coverage`, `achieved_coverage`,
`accepted_error_rate`), `lower` is the lower of the Wilson bound and the unit-bootstrap bound, and `upper` is the higher. `interval` is
`"widest"`. A resample with an empty denominator is left out. With `m` samples left,
sorted, the bounds are the samples at positions `floor(0.025 * m)` and `ceil(0.975 * m) - 1`, counted from 0. With `m` 0, Wilson is used alone. When `n_units < gate.min_units`, `lower` and `upper` are `None` and the gate
fails `evidence_insufficient`, as today. On dev, `eval.compare` uses the same rule. Match metrics do not change.

Why both: Wilson is too narrow when payees repeat (`2411.00640`, `2606.03656`). The bootstrap has zero width when there are no errors.

**Outcome.** `Comparison` gains `outcome: Literal["better", "worse", "cannot_tell"]` and `smallest_gain_per_100: float | None`.

- `better`: `beats_reference` is true, and the lower bound of the difference in reviews saved per 100 rows is above zero.
- `worse`: the reference would be `better` if the two sides were swapped. Compute it by running the `better` rule on the swapped sides, not
  from the upper bound. The two bounds are not exact mirror images.
- `cannot_tell`: every other case, and always when there are too few units.

`better` shows more filed rows. It does not prove fewer errors: the interval of the error difference is reported beside it.

On dev the outcome favours the run, because dev chose its threshold. So `eval.compare` on dev returns the warning `dev_outcome_optimistic`.

`smallest_gain_per_100` is 2.80 times the standard deviation of the bootstrap samples of the difference in reviews saved. For a real gain of this
size, the interval would lie above zero in about 80% of comparisons like this one (1.96 + 0.84 = 2.80; `2010.06595`). `better` is rarer, because
it also needs accuracy among filed rows that is not lower.

## 2 Requirements

- **REQ-007-01** `[M0 · S-M0-07]` Files under `src/subledger/` other than `scoring/evaluator.py` MUST NOT contain a call to `holdout_read`.
- **REQ-007-02** `[M0 · S-M0-07]` `eval.run` MUST fail with `E_HOLDOUT_NOT_LOCKED` when the holdout for the task is not locked, and MUST NOT write any file.
- **REQ-007-03** `[M0 · S-M0-07]` `eval.run` MUST charge the quota atomically before it releases any metric: in one transaction it checks that the count in `holdout_evals` for the task and current `holdout_hash` is below `holdout_eval_quota` (protected `controls` table) and inserts the row, for every evaluation that computes a new report, including one whose gate fails or that errors after reading the holdout; it MUST fail with `E_HOLDOUT_QUOTA` before reading any holdout row when the count has reached the quota; and a call whose (task, run, `holdout_hash`, `spec_hash`, `scorer_hash`) matches an existing row MUST return the stored report and insert nothing.
- **REQ-007-04** `[withdrawn]` Withdrawn, merged into REQ-007-05. The ID stays so links and tests keep resolving.
- **REQ-007-05** `[M0 · S-M0-07]` `Report` MUST NOT contain any holdout input text, class name or per-row field, predictions on holdout inputs MUST be written only under the protected store, and `report.json`, `report.md` and every message of `eval.run` MUST pass `subledger.testing.leakscan` with sentinel strings (including a class name) planted in the holdout (REQ-001-33).
- **REQ-007-06** `[M0 · S-M0-07]` The Classify metrics MUST equal the worked vector in section 1.2 (`macro_f1` 50/63, `accuracy` 8/10, with the Wilson interval given there) and the exact counts MUST be stored beside each value. The scorer MUST project the predictor's `label` onto the `label_field` key and compare it with the truth, MUST never compare `confidence`, and MUST count a value outside `labels` as a miss; tests MUST cover a wrong label, a missing label, and a `label_field` whose name is not `label`. `macro_f1` MUST average only classes with support above zero and report their count as `n_unscored_classes`.
- **REQ-007-07** `[withdrawn]` Withdrawn, merged into REQ-007-06. The ID stays so links and tests keep resolving.
- **REQ-007-08** `[withdrawn]` Withdrawn, merged into REQ-007-06. The ID stays so links and tests keep resolving.
- **REQ-007-09** `[withdrawn]` Withdrawn, merged into REQ-003-20. The ID stays so links and tests keep resolving.
- **REQ-007-10** `[M1]` `eval.run` MUST run the task's `output` checks on every prediction, MUST report `checks_pass_rate`, MUST emit an `unchecked_field` warning when `uncovered_fields` is not empty, and MUST still score a prediction that failed a check. Trigger: the first output check on a task (SPEC-005).
- **REQ-007-11** `[M1]` `per_class` MUST omit every class with fewer than `min_cell_size` holdout rows and `suppressed_classes` MUST count them, with a `suppressed_classes` warning when the count is above zero. Trigger: the first report shown to a person other than the owner.
- **REQ-007-12** `[M0 · S-M0-07]` The gate MUST be computed by `replay_gate` as in section 1.4: the candidate is excluded from the comparators, pass requires every floor met on the interval lower bound and the primary lower bound at least the best comparator's value plus `gate.baseline_margin` (equality passes); a missing comparator or metric MUST fail with `comparator_missing` or `metric_missing`; `n_holdout < gate.min_holdout_rows` MUST fail with `holdout_too_small`; and a failed gate MUST make `eval.run` return `E_GATE_FAILED` (exit 4) with the report in `data`. Predetermined cases MUST be tested before the generator runs: candidate 90/100 against comparators 60 and 70 passes, a loss fails, an exact tie passes, and a missing comparator fails.
- **REQ-007-13** `[withdrawn]` Withdrawn, merged into REQ-007-12. The ID stays so links and tests keep resolving.
- **REQ-007-14** `[M0 · S-M0-07]` `Report.evidence` MUST be `smoke` when any holdout row has provenance `synthetic`, `promotable` MUST be false whenever `evidence` is `smoke` or the gate failed, a smoke report MUST carry the `smoke_evidence` warning, and `report.md` MUST have the line order in section 1.3.
- **REQ-007-15** `[M0 · S-M0-07]` `report_id` MUST be computed over a body that holds no `run_id`, `job_id`, `generated_at` or absolute path, so two `eval.run` calls on the same holdout and the same trained artifacts MUST give the same `report_id` and the same metrics. Replaying a stored protected score MUST NOT charge the quota again (REQ-007-03).
- **REQ-007-16** `[withdrawn]` Withdrawn, merged into REQ-007-14. The ID stays so links and tests keep resolving.
- **REQ-007-17** `[M1 · S-M1-05]` `Lineage` MUST be complete: every field set, with `library_versions`, `gpu_name`, `driver_version` and `seeds` copied from the candidate's artifact manifest, except `gpu_name` and `driver_version`, which are `None` only for a job that used no GPU. Trigger: the first report shown to a person other than the owner, or the first promotion.
- **REQ-007-18** `[withdrawn]` Withdrawn, merged into ADR-019 (metrics may be floats). The ID stays so links and tests keep resolving.
- **REQ-007-19** `[M1 · S-M1-05]` `promote` MUST read the confirmation from `/dev/tty`, MUST refuse with `E_APPROVAL_REQUIRED` when `/dev/tty` cannot be opened or when the typed text is not exactly `promote <run_id>`, and MUST NOT read stdin for the confirmation. Trigger: the first real gate pass (ADR-017: one human-only step, no token).
- **REQ-007-20** `[M1 · S-M1-05]` The audit row in `approvals` MUST hold the SHA-256 of a random record id, `(task, run_id, report_id)` and `confirmed_at` only, and no value from it MUST ever be accepted as authority by any command. Trigger: the first real gate pass (ADR-017).
- **REQ-007-21** `[M1 · S-M1-05]` `promote` MUST apply the checks in the order in section 1.6 and MUST insert nothing when an earlier check fails. Trigger: the first real gate pass (ADR-017: one human-only step, no token).
- **REQ-007-22** `[withdrawn]` Withdrawn, merged into REQ-007-19 (no token exists, ADR-017). The ID stays so links and tests keep resolving.
- **REQ-007-23** `[M1 · S-M1-05]` A successful `promote` MUST insert exactly one `champions` row and one audit row in the same transaction, and `model.champion` MUST return that row. Trigger: the first real gate pass (ADR-017).
- **REQ-007-24** `[M1 · S-M1-05]` `promote` MUST refuse a report whose `spec_hash` differs from the frozen spec hash. Trigger: the first real gate pass (ADR-017).
- **REQ-007-25** `[withdrawn]` Withdrawn, merged into REQ-004-04. The ID stays so links and tests keep resolving.
- **REQ-007-26** `[withdrawn]` Withdrawn, merged into REQ-001-33. The ID stays so links and tests keep resolving.
- **REQ-007-27** `[M1]` An explicit `designated` evidence class MUST exist, MUST require the single human step of ADR-017 to set, and MUST make a gate-passing report promotable.
- **REQ-007-28** `[M1]` `Report.teacher_margin` MUST be computed only when the task has a teacher and the teacher may see the data (privacy class not `local_only`), MUST gate on `gate.teacher_margin` when set, and MUST be absent for `local_only` tasks. OUT-01 is stated as beating the baselines on a real holdout; the teacher line is extra (ADR-019).
- **REQ-007-29** `[M0 · S-M0-07]` Every `Report` MUST carry `tier` (`T1` after a carve, `T0` otherwise) and `scorer_hash` (SHA-256 over the bytes of `src/subledger/scoring/*.py` in name order, then of `backends/threshold.py`, `backends/links.py`, `backends/builtin_predictors.py`, `backends/installed.py`, `shapes/classify.py` and `shapes/match.py`, because they decide what is accepted, what may be scored and what a unit is), and the first line of `report.md` MUST name the tier. A `real` gate pass below T2 MUST say on that first line that an agent in the loop is not isolated from the holdout.
- **REQ-007-30** `[M0 · S-M0-07]` Every `Report` MUST list the three comparators (`majority`, `keyword_rules`, `payee_lookup`) in `baselines` and the serving rung `tfidf_logreg` separately as `candidate`, each scored on the same holdout rows with its metrics, intervals and `automation` block, and `gate_inputs.comparators` MUST list the comparator IDs. From M1 the candidate is the one of REQ-007-42.
- **REQ-007-31** `[M0 · S-M0-07]` `accuracy_at_coverage` MUST be computed at the frozen dev threshold as in section 1.2 (accuracy among accepted rows), MUST report `n_accepted`, `n_review`, `achieved_coverage` and `accepted_errors`, MUST NOT count a review row as an error, and a run with all-equal confidences and one with shifted confidences MUST give the counts the same `decide` function gives `predict run`.
- **REQ-007-32** `[M0 · S-M0-07]` `eval.run` MUST score against the gate, metric and split frozen at carve, and MUST fail with `E_GATE_FAILED` and the message "gate changed since lock" when the current `task.yaml` hashes differently from the frozen `spec_hash`, or when the run's `task_spec_hash` differs from it (message "run trained under another spec", R-09 F-09-09), without reading any holdout row or using quota.
- **REQ-007-33** `[M0 · S-M0-07]` `model.promote` MUST apply the precedence table of section 1.6 rows 1 to 5 (M0 form): no report gives `E_RUN_NOT_FOUND`; smoke evidence gives `E_GATE_EVIDENCE_NOT_REAL` (exit 4) even when the gate also failed; a failed real gate gives `E_GATE_FAILED` (exit 4); a stale report gives `E_GATE_FAILED`; any other run gives `E_APPROVAL_REQUIRED` (exit 6). It MUST carry the report's warnings (including `smoke_evidence`) in every failed envelope, MUST NEVER insert a `champions` row or read a token or terminal in M0, and each case MUST have a test with a fixed expected code.
- **REQ-007-34** `[M0 · S-M0-07]` The Wilson interval MUST equal the vectors in section 1.2, the bootstrap interval for `macro_f1` MUST be identical on two runs with the same holdout and predictions, and an interval MUST satisfy `lower <= value <= upper` and lie in [0, 1].
- **REQ-007-35** `[M1 · S-M1-05]` A promote on real, gate-passing evidence MUST open `/dev/tty`, require the typed text `promote <run_id>`, insert exactly one `champions` row and one audit row in one transaction, and refuse with `E_APPROVAL_REQUIRED` when no terminal is available. Trigger: the first real gate pass (ADR-017). Budget increases use the same mechanism.
- **REQ-007-36** `[M0 · S-M0-07]` `replay_gate(gate_inputs, candidate, comparators, n_holdout, n_units)` MUST be pure, MUST exclude the candidate from the best-comparator maximum, MUST equal `Report.gate` for every report `eval.run` writes, and `Report` MUST carry `candidate`, `baselines` (comparators only), `gate_inputs` and the comparator IDs, so that SPEC-004's e2e test recomputes the verdict from the report alone.
- **REQ-007-37** `[M0 · S-M0-07]` `eval.run` MUST read each rung's `decision_threshold` from its `decision.json`, listed in the artifact manifest, through `load_decision` (a changed file fails `verify_manifest`), MUST accept rows only through `backends.threshold.decide`, MUST report `Automation` for the candidate and every comparator, MUST fail the gate with `no_automation` when the candidate accepts no row and with `coverage_below_minimum` when `achieved_coverage < gate.coverage`, and MUST NOT order any row by a value derived from the true label.
- **REQ-007-38** `[M0 · S-M0-07]` `Report.increment` MUST hold the candidate's minus the `payee_lookup` comparator's `reviews_saved_per_100` and `accepted_errors_per_100` on the same holdout rows, each with a paired unit-bootstrap interval, MUST add `by_novelty` (repeat and new payees) only when each group holds at least `gate.min_units` units, and a negative or zero increment MUST be reported as it is and MUST NOT by itself fail `eval.run`.
- **REQ-007-39** `[M1 · S-M1-05]` Promotion MUST revalidate a protected evaluation receipt that binds project, task, holdout hash, scorer hash, report body hash, serving artifact digest and decision threshold, MUST refuse a report or artifact that no longer matches, and at T2 MUST be committed only by the human-side process; an agent principal MUST fail even with a terminal. Trigger: the first real gate pass (ADR-017). The receipt inputs are fixed here so M0 reports already carry them.
- **REQ-007-40** `[M0 · S-M0-07]` The scorer MUST name the sampling unit (`payee_key`) and `n_units` in the report, MUST resample units, not rows, for the `macro_f1` bootstrap and every increment, MUST NOT compute an interval and MUST fail the gate with `evidence_insufficient` when `n_units < gate.min_units`, and the tests MUST cover date ties, a tiny sample, one dominant payee, and a holdout with one supported class refused before lock (REQ-006-16).

M1 consolidation (ADR-021, `plans/M1-consolidated/INPUT.md`):

- **REQ-007-41** `[M1 · S-M1-05]` On Windows, `promote` MUST open `CONIN$` and `CONOUT$` where REQ-007-19 and REQ-007-35 say `/dev/tty`, with the same typed text, MUST NOT read stdin, and MUST refuse with `E_APPROVAL_REQUIRED` when either cannot be opened (ADR-023).
- **REQ-007-42** `[M1 · S-M1-05]` The report `candidate` MUST be the `serving_rung` recorded in the run config (any implemented rung, `tfidf_logreg` by default), scored through its registered predictor with its dev threshold, against the same three comparators; this replaces the fixed candidate of REQ-007-30.
- **REQ-007-43** `[M1 · S-M1-05]` `eval run` MUST stamp `T2` only when all of these hold at run time: the protected store records an agent user whose identity differs from the process user; the store is owned by the process user with mode 0700; the agent uid is in none of the groups `admin`, `sudo` and `wheel` and cannot write the resolved `sys.executable` of the stamping process, any `sys.path` entry (directory or file, with `''` meaning the working directory, symlinks resolved) or any parent directory of these; and, on WSL, there is no `WSLInterop*` binfmt_misc entry and no Windows drive mount (type `drvfs`, or `9p` or `virtiofs` that names `drvfs`). A fact that cannot be read MUST count against `T2`, and native Windows MUST never be stamped `T2` (ADR-024). Write access is judged from owner, group and mode bits; ACLs are not read.
- **REQ-007-44** `[M1 · S-M1-05]` With `SUBLEDGER_AGENT=1`, `promote` MUST refuse with `E_APPROVAL_REQUIRED` even when a console opens. Row 5 of the M0 precedence table (REQ-007-33) is replaced by the M1 promotion of REQ-007-35.
- **REQ-007-45** `[M1 · S-M1-05]` `predict run` without `--run` MUST use the champion, MUST verify the receipt of REQ-007-39 first (every binding except the scorer hash), MUST return `E_CHAMPION_NOT_FOUND` when there is none, and MUST send every output that fails a check or falls below the threshold to review.
- **REQ-007-46** `[M1 · S-M1-01]` `Lineage` and `ArtifactManifest` MUST each have the fields `library_versions` (name to version), `gpu_name`, `driver_version` and `seeds` (name to integer), with empty or `None` defaults so that an M0 artifact still loads.
- **REQ-007-47** `[M1 · S-M1-05]` `eval.compare` MUST score a finished run and the answers of another model on every row of one split (`dev` or `holdout`) and return a `Comparison`: exact counts of accuracy, coverage and accuracy among filed rows for both, the same for repeat and new payees when each group has `gate.min_units` payees, and the paired unit-bootstrap difference of REQ-007-38. `beats_reference` MUST be true only when the run files more rows and its accuracy among filed rows is not lower, decided on integers. It is a statement about these rows: the interval, not `beats_reference`, says how sure it is, and it is no gate and never enters a report. It is for a Classify task: for a Match task or run it MUST refuse with `E_SHAPE_NOT_IMPLEMENTED` before a holdout row or a stored answer is read and before an evaluation is charged. Trigger: the first model to replace.
- **REQ-007-48** `[M1 · S-M1-05]` A comparison on the holdout MUST require the run's recorded report from the current scorer, MUST charge one holdout evaluation before a holdout row is read, MUST use the answers that `eval.run` stored, and MUST refuse with `E_VALIDATION` a file that leaves any row of the split unanswered, without saying which. `Comparison` and `runs/<run_id>/comparison_<split>.json` MUST hold no row, row id or class name. Only `scoring/evaluator.py` MUST call `holdout_read_predictions`, and only `scoring/compare.py` MUST import `holdout_evidence`.
- **REQ-007-60** `[M3 · S-M3-21]` Each Classify proportion MUST have the interval of section 1.7, so it is never narrower than the Wilson interval, and the gate MUST use it.
- **REQ-007-61** `[M3 · S-M3-21]` `eval.compare` MUST return `outcome` by the rule of section 1.7, swapping the two sides MUST swap `better` and `worse`, and a comparison on dev MUST carry the warning of section 1.7.
- **REQ-007-62** `[M3 · S-M3-21]` On 1,000 seeded synthetic comparisons with repeat payees and no real difference, `better` MUST occur in at most 5% of them.
- **REQ-007-63** `[M3 · S-M3-21]` `eval.compare` MUST return `smallest_gain_per_100` as in section 1.7, and `None` when there are too few units.
- **REQ-007-64** `[M3 · S-M3-21]` The report version MUST go up by one, a report of an earlier version MUST still load with a valid `report_id`, and a champion promoted from one MUST still predict. For the new version this replaces the interval part of REQ-007-50.

- **REQ-007-49** `[M3 · S-M3-06]` `eval.run` MUST score a Match run against `no_link` and `exact_rule`, and MUST refuse before the quota charge an artifact whose `output_kind` does not fit the task's shape.
- **REQ-007-50** `[M3 · S-M3-06]` A Classify report MUST keep the metrics, increment and verdict it had in version 3, and a stored version 3 report MUST still load with a valid `report_id`.
- **REQ-007-51** `[M3 · S-M3-06]` A report MUST state `n_prior_evaluations`, and a Match report MUST state `n_cases` and `n_distinct_unit_values`. No field may hold a record ID.
- **REQ-007-52** `[M3 · S-M3-13]` `eval.run` MUST refuse, before the quota charge, a real holdout when the predictor of the artifact, a comparator or any member does not ship with Subledger.
- **REQ-007-53** `[M3 · S-M3-13]` `eval.run` MUST refuse, before the quota charge, an artifact that fails check 2, 3 or 4 of section 1.2b, and the message MUST be the same for every date fault.
- **REQ-007-54** `[M3 · S-M3-13]` Promotion MUST refuse a chain unless each upstream member is the current champion of its task.
- **REQ-007-55** `[M3 · S-M3-13]` A champion promoted from a version 3 report MUST still predict.
- **REQ-007-56** `[M3 · S-M3-06]` The scorer MUST compute the Match metrics and automation counts of section 1.2a exactly as its worked example shows, with the same result for any order of cases, records and links.
- **REQ-007-57** `[M3 · S-M3-06]` `accept_links` MUST be the only code that accepts a link, and `select_link_threshold` MUST choose the threshold on dev cases only.

## 3 Acceptance

- **AC-007-01** `[REQ-007-01]` `tests/scoring/test_boundary.py::test_req_007_01_only_evaluator_reads_holdout`
- **AC-007-02** `[REQ-007-02]` `tests/scoring/test_evaluator.py::test_req_007_02_requires_locked_holdout`
- **AC-007-03** `[REQ-007-03]` `tests/scoring/test_evaluator.py::test_req_007_03_quota_enforced_and_recorded` and `tests/scoring/test_joined_checks.py::test_req_007_03_both_callers_check_before_the_charge`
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
- **AC-007-31** `[REQ-007-31]` `tests/scoring/test_metrics.py::test_req_007_31_accuracy_at_frozen_threshold`
- **AC-007-32** `[REQ-007-32]` `tests/scoring/test_evaluator.py::test_req_007_32_gate_changed_since_lock_refused`
- **AC-007-33** `[REQ-007-33]` `tests/scoring/test_promote.py::test_req_007_33_promote_refusals_and_no_champion`
- **AC-007-34** `[REQ-007-34]` `tests/scoring/test_metrics.py::test_req_007_34_wilson_and_bootstrap_intervals`
- **AC-007-35** `[REQ-007-35]` `tests/scoring/test_promote.py::test_req_007_35_promote_on_tty_single_process`
- **AC-007-36** `[REQ-007-36]` `tests/scoring/test_gate.py::test_req_007_36_replay_gate_pure_and_excludes_candidate`
- **AC-007-37** `[REQ-007-37]` `tests/scoring/test_evaluator.py::test_req_007_37_frozen_threshold_and_automation_reasons`
- **AC-007-38** `[REQ-007-38]` `tests/scoring/test_report.py::test_req_007_38_increment_over_payee_lookup`
- **AC-007-39** `[REQ-007-39]` `tests/scoring/test_promote.py::test_req_007_39_receipt_binds_report_artifact_threshold` and `tests/scoring/test_joined_checks.py::test_req_007_39_only_the_verified_manifest_is_named`
- **AC-007-40** `[REQ-007-40]` `tests/scoring/test_metrics.py::test_req_007_40_unit_bootstrap_and_insufficient_evidence`
- **AC-007-41** `[REQ-007-41]` `tests/scoring/test_console.py::test_req_007_41_windows_console_only`
- **AC-007-42** `[REQ-007-42]` `tests/scoring/test_candidate.py::test_req_007_42_candidate_is_serving_rung`
- **AC-007-43** `[REQ-007-43]` `tests/scoring/test_tier.py::test_req_007_43_t2_stamp_rules`
- **AC-007-44** `[REQ-007-44]` `tests/scoring/test_promote.py::test_req_007_44_agent_refused_with_console`
- **AC-007-45** `[REQ-007-45]` `tests/scoring/test_champion_predict.py::test_req_007_45_predict_uses_verified_champion`
- **AC-007-46** `[REQ-007-46]` `tests/core/test_contracts.py::test_req_007_46_environment_fields`
- **AC-007-47** `[REQ-007-47]` `tests/scoring/test_compare.py::test_req_007_47_beats_reference_rule`, `tests/scoring/test_match_evaluator.py::test_req_007_47_match_run_is_not_compared` and `tests/pipelines/test_match_run.py::test_req_007_47_match_task_is_not_compared` and `tests/scoring/test_compare.py::test_req_007_47_a_changed_artifact_is_refused_uncharged`
- **AC-007-48** `[REQ-007-48]` `tests/scoring/test_compare.py::test_req_007_48_comparison_guards`
- **AC-007-60** `[REQ-007-60]` `tests/scoring/test_intervals.py::test_req_007_60_widest_interval_and_gate`
- **AC-007-61** `[REQ-007-61]` `tests/scoring/test_compare.py::test_req_007_61_outcome_rule_is_symmetric`
- **AC-007-62** `[REQ-007-62]` `tests/scoring/test_compare.py::test_req_007_62_no_difference_is_rarely_better`
- **AC-007-63** `[REQ-007-63]` `tests/scoring/test_compare.py::test_req_007_63_smallest_gain`
- **AC-007-64** `[REQ-007-64]` `tests/scoring/test_report.py::test_req_007_64_earlier_reports_load`

- **AC-007-49** `[REQ-007-49]` `tests/scoring/test_match_evaluator.py::test_req_007_49_scores_and_refuses_wrong_kind`
- **AC-007-50** `[REQ-007-50]` `tests/scoring/test_report.py::test_req_007_50_version_3_report_loads`
- **AC-007-51** `[REQ-007-51]` `tests/scoring/test_match_evaluator.py::test_req_007_51_report_counts`
- **AC-007-52** `[REQ-007-52]` `tests/scoring/test_chain_checks.py::test_req_007_52_foreign_predictor_is_refused_uncharged` and `tests/scoring/test_joined_checks.py::test_req_007_52_every_sibling_and_member_has_a_built_in_predictor`
- **AC-007-53** `[REQ-007-53]` `tests/scoring/test_chain_checks.py::test_req_007_53_upstream_dates_are_checked` and `tests/scoring/test_joined_checks.py::test_req_007_53_every_sibling_was_trained_on_the_rows_of_its_run`, `tests/scoring/test_joined_checks.py::test_req_007_53_each_sibling_is_the_one_its_parent_lists`, `tests/scoring/test_joined_checks.py::test_req_007_53_a_joined_loader_takes_only_what_was_checked`
- **AC-007-54** `[REQ-007-54]` `tests/scoring/test_chain_checks.py::test_req_007_54_upstream_must_be_champion`
- **AC-007-55** `[REQ-007-55]` `tests/scoring/test_chain_checks.py::test_req_007_55_version_3_champion_predicts`
- **AC-007-56** `[REQ-007-56]` `tests/scoring/test_match_metrics.py::test_req_007_56_worked_examples` and `::test_req_007_56_order_does_not_matter`
- **AC-007-57** `[REQ-007-57]` `tests/backends/test_links.py::test_req_007_57_accept_and_threshold`

## 4 Failure modes

- [RISK-02](../risks.md#risk-02) Holdout leakage and eval overfitting by the engineer agent. Controls: single read site (REQ-007-01), aggregate-only reports (REQ-007-05), evaluation quota in the protected store (REQ-007-03), gate frozen at carve (REQ-007-32), tier and scorer hash on every report (REQ-007-29). **Residual risk.** An agent can still tune toward the holdout through repeated aggregate scores up to the quota. The quota reduces this. A same-OS-user process can read the protected files at T0 and T1; only T2 (M1) closes that, and an autonomous engineer loop runs only at T2 (ADR-017).
- [RISK-01](../risks.md#risk-01) Synthetic-to-real gap. Smoke evidence cannot be promoted (REQ-007-14, REQ-007-33), and its report says so on line two (section 1.3). The M0 gate also needs one real export, judged against the recurring-payee lookup (REQ-004-22, REQ-007-38).
- [RISK-15](../risks.md#risk-15) Gates that do not predict production. The gate is relative to the best comparator, never the candidate itself, and judged on interval lower bounds (REQ-007-12, REQ-007-34); threshold and coverage match production (REQ-007-37), and the split is time-based by default (SPEC-006).
- [RISK-01](../risks.md#risk-01) A scorer that ignores a field (the old scorer ignored sign). `accuracy` compares the label field the loader requires to be scored (REQ-003-20, REQ-007-06).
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
- **Q-007-3** Should `eval.run` on smoke evidence exit non-zero instead of exit 0 with a `smoke_evidence` warning? Resolved (2026-12-22, coordinator decision): keep exit 0 with the `smoke_evidence` warning; exit 4 is reserved for the gate result. Owner: coordinator. Due: before S-M0-07 starts (done).
- **Q-007-4** Wilson intervals treat rows as independent; a recurring payee makes that optimistic. M0 guards with `min_units` and unit-bootstrap for `macro_f1` and the increments. Should M1 move every interval to the unit bootstrap? Owner: coordinator. Due: after the first real report. Answer: use the wider of the two (ADR-031, REQ-007-60). Resolved.
- **Q-007-5** Should `eval.run` warn or refuse when `scorer_hash()` differs from the frozen `scorer_hash` (R-09 F-09-10)? M0 answer: neither; the report stamps the current hash and the frozen one stays in the store. M1 answer: promotion refuses a receipt whose scorer hash differs (REQ-007-39); serving the champion does not compare it (REQ-007-45). Resolved.
