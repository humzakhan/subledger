"""Synthetic facts of a run that is below its target."""

from dataclasses import replace

from subledger.improve.diagnose import RunFacts
from subledger.improve.symptoms import DevRow
from subledger.scoring.metrics import Scored, score_rung
from subledger.scoring.models import DevMetrics
from subledger.taskspec.models import GateSpec

__all__ = ["PLANTED", "facts"]

PLANTED = "zzplanted"


def _metrics(rows: list[DevRow]) -> DevMetrics:
    scored = Scored.at_threshold(
        "tfidf_logreg",
        [row.predicted for row in rows],
        [float(row.filed) for row in rows],
        0.5,
    )
    row = score_rung([item.truth for item in rows], scored, ["a", "b", "c"])
    return DevMetrics(
        rung="tfidf_logreg",
        n_dev=len(rows),
        dev_correct=row.metrics["accuracy"].num,
        threshold=0.5,
        metrics=row.metrics,
        automation=row.automation,
    )


def facts(**changes: object) -> RunFacts:
    """New keys held, right guesses held, one confused pair and one rare label."""
    dev = [
        *(DevRow(f"{PLANTED} new {i % 9}", "a", "a", filed=False) for i in range(40)),
        *(DevRow(f"{PLANTED} old", "a", "b", filed=False) for _ in range(12)),
        *(DevRow(f"{PLANTED} old", "c", "a", filed=False) for _ in range(6)),
        *(DevRow(f"{PLANTED} old", "b", "b", filed=True) for _ in range(20)),
    ]
    base = RunFacts(
        task="synthetic",
        dataset_ids=["ds_0000000000000000"],
        gate=GateSpec(
            floors={"accuracy": 0.9},
            coverage=0.9,
            max_accepted_error=0.1,
            min_holdout_rows=5,
            min_units=3,
        ),
        primary="accuracy",
        rungs=[_metrics(dev)],
        served="tfidf_logreg",
        model="tfidf_logreg",
        ladder_model=True,
        params={},
        lookup_first=False,
        blend=False,
        money_fields=["amount"],
        date_fields=["date"],
        dev=dev,
        train_keys=frozenset({f"{PLANTED} old"}),
        train_labels={"a": 100, "b": 100, "c": 3},
        plateau=True,
    )
    return replace(base, **changes)
