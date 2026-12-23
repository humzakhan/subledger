# SPEC-011 Planner and engineer agent

- ID: SPEC-011
- Status: draft
- Serves: [OUT-01](../01-outcomes.md#out-01), [OUT-02](../01-outcomes.md#out-02), [OUT-03](../01-outcomes.md#out-03), [OUT-06](../01-outcomes.md#out-06)
- Milestone: M1 (planner), M6 (engineer agent)
- Built by: none in M0. This spec is an outline: contracts are sketched and requirements are marked with their milestone.

The planner is rule-based code that picks the next rung of a shape's ladder from
the task, the data profile and the hardware. Presets need only the planner. The
engineer agent is a big model that drafts specs, runs experiments and diagnoses
failures inside a permissions and budget sandbox. It is optional and is needed
only for custom tasks.

Decisions behind this spec: [ADR-005](../adr/ADR-005-six-shapes-custom-plugin.md),
[ADR-006](../adr/ADR-006-code-decides.md).

## 1 Contract (outline)

### 1.1 Planner (M1)

```python
class DataProfile(BaseModel):            # from SPEC-006 profile_dataset, train and val only
    n_train: int; n_val: int; label_counts: dict[str, int]; provenance: Literal["real", "synthetic", "mixed"]

class RunSummary(BaseModel):             # one finished run, from its DEV results (`runs/<run_id>/dev_metrics.json`, SPEC-013). Never from a holdout report
    run_id: str; rung_order: int; primary_metric: str; dev_primary: float; cost_micro_usd: int

class PlannerRule(BaseModel):            # in task.yaml under `planner`, defaults set in M1 (Q-011-1)
    window: int; min_gain: float         # saturation: when to climb (REQ-011-03)
    plateau_rungs: int                   # plateau: when to stop (REQ-011-15)

class PlanRung(BaseModel):
    rung: RungDescriptor                 # SPEC-004
    backend: str | None
    est_quote_micro_usd: int | None
    fit: FitResult | None                # SPEC-010
    status: Literal["next", "later", "blocked"]
    reason: str                          # for blocked: not_implemented, unverified_model, does_not_fit, over_budget, privacy, backend_missing, not_available

class Plan(BaseModel):
    task: str; task_spec_hash: str; hardware: HardwareProfile
    rungs: list[PlanRung]; next_order: int | None; plateau_reached: bool

def plan(task: TaskSpec, data: DataProfile, hardware: HardwareProfile, registry: Registry,
         history: Sequence[RunSummary], backends: Mapping[str, Capabilities]) -> Plan    # pure
```

Teacher choice (M1): a cloud teacher only when `privacy.class == cloud_allowed` and its name is in `privacy.allow`;
otherwise the largest local model that fits the hardware and the 9B cap; otherwise human review with active
learning (items go to `E_NEEDS_REVIEW` queues).

### 1.2 Engineer agent (M6)

```python
class AgentPolicy(BaseModel):
    allowed_operations: list[str]        # subset of OPERATIONS: task.new/validate/show, data.profile, run.start, job.*, eval.run, eval.report, check.list
    forbidden_operations: list[str]      # always includes model.promote, ledger.*, anything that reads the protected store
    max_runs: int
    agent_budget_micro_usd: int          # the agent's own model calls, reserved and settled in the same ledger
    protected_fields: list[str]          # task.yaml blocks the agent cannot change without a human-approved diff: gate, privacy, limits, budget_usd, teacher, checks
```

Every agent action is appended to `agent.jsonl` in the run directory. The agent runs under an OS-level
sandbox (separate user or filesystem sandbox) with write access to the project directory only.

## 2 Requirements

- **REQ-011-01** `[M1 · S-M1-09]` `plan` MUST be a pure function: equal inputs give an equal `Plan`, with no clock, randomness, network or filesystem access.
- **REQ-011-02** `[M1 · S-M1-09]` `plan` MUST start at the lowest rung that is implemented, has a verified model and fits the hardware, and MUST mark every rung it cannot use `blocked` with a reason from the list in section 1.1.
- **REQ-011-03** `[M1 · S-M1-09]` `plan` MUST move to the next rung only when the current rung is saturated, that is when its last `window` runs gained less than `min_gain` on the primary DEV metric. The planner MUST NOT read any holdout report: the holdout is scored once per final candidate (ADR-019, R-01 F-01-10).
- **REQ-011-04** `[M1 · S-M1-09]` `plan` MUST block every rung whose backend has `data_leaves_machine` true when the task is `local_only`, with reason `privacy`.
- **REQ-011-05** `[M1 · S-M1-09]` `plan` MUST block a rung whose model is unverified or above 9,000,000,000 total parameters.
- **REQ-011-06** `[M1]` `plan` MUST block a rung whose reserve (SPEC-008) does not fit the task's remaining budget, with reason `over_budget`.
- **REQ-011-07** `[M1]` Teacher selection MUST follow the order in section 1.1 and MUST NOT choose a cloud teacher for a `local_only` task.
- **REQ-011-08** `[M6]` The engineer agent MUST call only operations in `allowed_operations`, and each call MUST be appended to `agent.jsonl` with its envelope.
- **REQ-011-09** `[M6]` The engineer agent MUST NOT be able to call `model.promote`, any `ledger` operation, or `holdout_read`, and a change to a protected field of `task.yaml` MUST need a human-approved diff.
- **REQ-011-10** `[M6]` The agent's own model-call cost MUST be reserved and settled in the ledger with a hard cap `agent_budget_micro_usd`, and a call that would exceed it MUST be refused with `E_BUDGET_WOULD_EXCEED`.
- **REQ-011-11** `[M6]` For a `local_only` task, no row content MUST be sent to the agent's model; the agent sees aggregate profiles, reports and error-code counts only, and an attempt to send row text MUST return `E_PRIVACY_REFUSED`.
- **REQ-011-12** `[M6]` The agent MUST run in an OS-level sandbox that denies read and write access to the protected store, and an autonomous engineer loop MUST run only at isolation tier T2 (ADR-017).
- **REQ-011-13** `[M6]` Document text MUST reach the agent only in a delimited data field (SPEC-013 section 1.9) and never in instruction position.
- **REQ-011-14** `[M1]` A teacher prompt MUST put document text only in a delimited data field with a fresh nonce per prompt, MUST never put it in instruction position, and teacher output MUST be accepted only after the label checks pass; a planted-injection fixture (a document that says to ignore the instructions and output a chosen label) MUST NOT change the accepted labels. Trigger: the first cloud or local teacher.

M1 consolidation (ADR-021, `plans/M1-consolidated/INPUT.md`):

- **REQ-011-15** `[M1 · S-M1-09]` The planner MUST try rungs cheapest first and MUST stop (no `next` rung) when a rung's DEV metrics meet every `gate.floors` value and its comparator margin, or on a plateau: the best primary DEV metric gained less than `min_gain` over the last `plateau_rungs` rungs (`plateau_reached` true). It MUST NOT read a holdout report; the chosen candidate is then scored on the holdout once.
- **REQ-011-16** `[M1 · S-M1-09]` The plan MUST accept `auto` or one pinned family (`classic`, `embedding_head`, `encoder_finetune`, `reranker`, `lora`); a pinned family with no backend on this machine MUST be `blocked` with reason `not_available`, never replaced by another family.

## 3 Acceptance

- **AC-011-01** `[REQ-011-01]` `tests/planner/test_plan.py::test_req_011_01_plan_is_pure`
- **AC-011-02** `[REQ-011-02]` `tests/planner/test_plan.py::test_req_011_02_starts_at_lowest_usable_rung`
- **AC-011-03** `[REQ-011-03]` `tests/planner/test_plan.py::test_req_011_03_climbs_only_when_saturated`
- **AC-011-04** `[REQ-011-04]` `tests/planner/test_plan.py::test_req_011_04_privacy_blocks_cloud_rungs`
- **AC-011-05** `[REQ-011-05]` `tests/planner/test_plan.py::test_req_011_05_unverified_and_oversize_blocked`
- **AC-011-06** `[REQ-011-06]` `tests/planner/test_plan.py::test_req_011_06_over_budget_blocked`
- **AC-011-07** `[REQ-011-07]` `tests/planner/test_teacher.py::test_req_011_07_teacher_order`
- **AC-011-08** `[REQ-011-08]` `tests/agent/test_policy.py::test_req_011_08_allow_list_and_audit_log`
- **AC-011-09** `[REQ-011-09]` `tests/agent/test_policy.py::test_req_011_09_forbidden_operations_and_protected_fields`
- **AC-011-10** `[REQ-011-10]` `tests/agent/test_budget.py::test_req_011_10_agent_budget_cap`
- **AC-011-11** `[REQ-011-11]` `tests/agent/test_privacy.py::test_req_011_11_no_row_content_for_local_only`
- **AC-011-12** `[REQ-011-12]` `tests/agent/test_sandbox.py::test_req_011_12_protected_store_denied`
- **AC-011-13** `[REQ-011-13]` `tests/agent/test_privacy.py::test_req_011_13_document_text_in_data_position`
- **AC-011-14** `[REQ-011-14]` `tests/planner/test_teacher_prompt.py::test_req_011_14_injection_fixture_does_not_change_labels`
- **AC-011-15** `[REQ-011-15]` `tests/planner/test_plan.py::test_req_011_15_stop_on_dev_only`
- **AC-011-16** `[REQ-011-16]` `tests/planner/test_plan.py::test_req_011_16_pinned_family`

## 4 Failure modes

- [RISK-02](../risks.md#risk-02) Holdout leakage and eval overfitting by the engineer agent. REQ-011-09, REQ-011-11 and REQ-011-12 limit what it can read and change. The evaluation quota and class suppression in SPEC-007 limit what it can learn from aggregates.
- [RISK-03](../risks.md#risk-03) Spend. The agent's own model calls use the same ledger and cap logic (REQ-011-10).
- [RISK-04](../risks.md#risk-04) Real data leaks to a cloud model. REQ-011-11.
- [RISK-05](../risks.md#risk-05) Prompt injection through documents. REQ-011-13.
- [RISK-06](../risks.md#risk-06) Scope sprawl. The agent is M6, after presets work without it.
- [RISK-07](../risks.md#risk-07) Shapes do not fit. The planner reports `blocked` reasons so a shape gap shows as data.
- Planner climbs too early on noisy runs. Saturation uses a window of several runs, not one (REQ-011-03).

## 5 Out of scope

- Authoring task specs from plain English, prompt design for the agent, and the BYO API key flow (M6 milestone plan).
- Training recipes themselves (SPEC-004, SPEC-009).
- Hyperparameter search inside a rung.

## 6 Open questions

- **Q-011-1** What default `window`, `min_gain` and `plateau_rungs`? Placeholders 2, 0.01 and 2; set from the first M1 runs. Owner: coordinator. Due: M1.
- **Q-011-2** How does a human approve a protected-field diff in the CLI and in the desktop? Owner: coordinator. Due: M6 planning.
