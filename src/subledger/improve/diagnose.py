"""Put the check, the symptoms and the ranked options together (SPEC-018 section 1.2)."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final

from pydantic import JsonValue

from subledger.improve.menu import Menu, MenuOption, load_menu
from subledger.improve.models import Improve, NextOption, State, Symptom
from subledger.improve.symptoms import DevRow, find_symptoms
from subledger.improve.target import check_target
from subledger.scoring.models import DevMetrics
from subledger.taskspec.models import GateSpec

__all__ = ["RunFacts", "diagnose"]

_MODEL: Final = "tfidf_logreg"
_ADDED: Final = ("char_ngram_min", "char_ngram_max", "money_field", "date_field")
_RANK: Final = {"available": 0, "needs_person": 1, "not_built": 2, "blocked": 3, "tried": 4}
_NEXT: Final[dict[State, str]] = {
    "meets_target": "The dev target is met. Only the final test decides.",
    "below_target": (
        "Try the first available option, then compare the fix with `replay run` before the "
        "final test is used."
    ),
    "too_few_rows": "Dev has too few different group keys to judge. A person adds labelled rows.",
}
_STUCK: Final = (
    "No untried option is left for an agent. A person takes the first step that needs a person; "
    "compare any fix with `replay run` before the final test is used."
)


@dataclass(frozen=True, slots=True)
class RunFacts:
    """What the check reads of one run. Rows are used for counting and never returned."""

    task: str
    dataset_ids: Sequence[str]
    gate: GateSpec
    primary: str
    rungs: Sequence[DevMetrics]
    served: str
    model: str  # the method of the run's model, for example `tfidf_logreg`
    ladder_model: bool  # `model` is a ladder method, which `run start --rung` takes
    params: Mapping[str, JsonValue]
    lookup_first: bool
    blend: bool
    money_fields: Sequence[str]  # input fields of type money
    date_fields: Sequence[str]
    dev: Sequence[DevRow]
    train_keys: frozenset[str]
    train_labels: Mapping[str, int]
    plateau: bool


def _tried(name: str, facts: RunFacts) -> bool:
    neighbours = facts.params.get("head") == "neighbours"
    return {
        "lookup_first": facts.lookup_first,
        "try_settings": "c_milli" in facts.params,
        "add_inputs": any(key in facts.params for key in _ADDED),
        "embedding_head": facts.model == "embedding_head" and not neighbours,
        "neighbours": neighbours,
        "combine_scores": facts.blend,
    }.get(name, False)


def _call(name: str, option: MenuOption, facts: RunFacts) -> dict[str, JsonValue]:
    arguments: dict[str, JsonValue] = {"task": facts.task, "dataset": list(facts.dataset_ids)}
    params: dict[str, int | str] = dict(option.params)
    arguments.update(option.arguments)
    if name == "lookup_first":
        arguments["rung"] = facts.model
    if name == "add_inputs":
        for key, fields in (("money_field", facts.money_fields), ("date_field", facts.date_fields)):
            if len(fields) == 1:
                params[key] = fields[0]
    for key, (low, high) in option.ranges.items():
        params[key] = min(high, max(low, 10_000))
    if params:
        arguments["param"] = [f"{key}={value}" for key, value in params.items()]
    return {"operation": option.operation, "arguments": arguments}


def _option(name: str, menu: Menu, facts: RunFacts) -> NextOption:
    option = menu.options[name]
    status, reason = "available", ""
    if not option.built:
        status, reason = "not_built", "This step is not built yet."
    elif _tried(name, facts):
        status, reason = "tried", "This run already used this setting."
    elif option.who == "person":
        status, reason = "needs_person", "Only a person can do this step."
    elif name == "try_settings" and facts.model != _MODEL:
        status, reason = "blocked", "Only tfidf_logreg has a settings range."
    elif name == "lookup_first" and not facts.ladder_model:  # a baseline or a pipeline run
        status, reason = "blocked", "The run has no model to put behind the lookup."
    elif name == "replay":
        reason = "The caller writes the candidate file and passes it as `file`."
    return NextOption.model_validate(
        {
            "id": name,
            "summary": option.summary,
            "who": option.who,
            "status": status,
            "reason": reason,
            "cost": option.cost,
            "call": _call(name, option, facts) if status == "available" else None,
        }
    )


def diagnose(facts: RunFacts, menu: Menu | None = None) -> Improve:
    """The same facts give the same result, in the same order (REQ-018-07)."""
    menu = menu or load_menu()
    units = len({row.key for row in facts.dev} - {""})
    state, checks = check_target(facts.gate, facts.primary, facts.rungs, facts.served, units)
    symptoms: list[Symptom] = []
    names: list[str] = []
    if state == "below_target":
        symptoms = find_symptoms(
            menu, facts.dev, facts.train_keys, facts.train_labels, plateau=facts.plateau
        )
        listed = [name for symptom in symptoms for name in symptom.options]
        names = list(dict.fromkeys(listed or menu.fallback))
    elif state == "too_few_rows":
        names = ["label_more"]
    # `sorted` is stable: the order of the first symptom that lists an option stays.
    first = {name: index for index, name in enumerate(names)}
    built = [_option(name, menu, facts) for name in names]
    options = sorted(built, key=lambda o: (_owner(o.id, symptoms), _RANK[o.status], first[o.id]))
    stuck = state == "below_target" and not any(o.status == "available" for o in options[:5])
    return Improve(
        state=state,
        checks=checks,
        symptoms=symptoms,
        options=options[:5],
        next=_STUCK if stuck else _NEXT[state],
    )


def _owner(name: str, symptoms: Sequence[Symptom]) -> int:
    """The rank of the first symptom that lists the option."""
    for index, symptom in enumerate(symptoms):
        if name in symptom.options:
            return index
    return 0
