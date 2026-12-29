"""Match metrics on the worked example of SPEC-007 section 1.2a. All data is synthetic."""

import random

from subledger.backends.links import LinkCase, LinkOutput, select_link_threshold
from subledger.scoring.match_metrics import (
    MatchRung,
    count_distinct_unit_values,
    count_records,
    count_true_link_units,
    match_increment,
    score_match_rung,
)

# The case of ADR-027: A -100, B +100, C -100, D +40, and the true link A-B.
CASE = LinkCase("case", truth=[("A", "B")], units=[["A", "B", "C"], ["D"]])


def _output(*links: tuple[str, str, float]) -> LinkOutput:
    return LinkOutput(
        links=tuple((first, second) for first, second, _ in links),
        confidences=tuple(confidence for *_, confidence in links),
    )


def test_req_007_56_worked_examples() -> None:
    """REQ-007-56: the Match metrics and automation counts of section 1.2a."""
    ab, bc = ("A", "B", 0.9), ("B", "C", 0.9)
    # links; then (num, den) of unit precision, unit recall, coverage, false link rate,
    # link precision, link recall; then accepted units, wrong units, units in review.
    table = [
        ([ab], (1, 1), (1, 1), (2, 2), (0, 1), (1, 1), (1, 1), (1, 0, 0)),
        ([bc], (0, 1), (0, 1), (2, 2), (0, 1), (0, 1), (0, 1), (1, 1, 0)),
        ([ab, ("C", "D", 0.85)], (0, 2), (0, 1), (2, 2), (1, 1), (1, 2), (1, 1), (2, 2, 0)),
        ([("A", "B", 0.5)], (0, 0), (0, 1), (1, 2), (0, 1), (0, 0), (0, 1), (0, 0, 1)),
        ([ab, ("C", "D", 0.5)], (1, 1), (1, 1), (0, 2), (0, 1), (1, 1), (1, 1), (1, 0, 2)),
        ([], (0, 0), (0, 1), (2, 2), (0, 1), (0, 0), (0, 1), (0, 0, 0)),
    ]
    for links, *expected, counts in table:
        row = score_match_rung([CASE], MatchRung("candidate", 0.8, [_output(*links)]))
        automation = row.automation
        found = [
            row.metrics["unit_precision"],
            row.metrics["unit_recall"],
            automation.achieved_coverage,
            row.metrics["false_link_rate"],
            row.metrics["link_precision"],
            row.metrics["link_recall"],
        ]
        assert [(metric.num, metric.den) for metric in found] == expected, links
        assert (automation.n_accepted, automation.accepted_errors, automation.n_review) == counts
        assert automation.n == 2
        assert automation.reviews_saved_per_100 == 100 * (2 - counts[2]) / 2
        assert "candidate_recall" not in row.metrics
        assert all(metric.interval == "wilson" for metric in found)

    listed = LinkOutput(links=(), confidences=(), candidates=(("B", "A"), ("B", "C")))
    recall = score_match_rung([CASE], MatchRung("candidate", 0.8, [listed])).metrics
    assert (recall["candidate_recall"].num, recall["candidate_recall"].den) == (1, 1)

    assert (count_records([CASE]), count_true_link_units([CASE])) == (4, 1)
    amounts = {"case": {"A": 100, "B": 100, "C": 100, "D": 40}}
    assert count_distinct_unit_values([CASE], amounts) == 1

    # One unit with two true links is recalled only when both are accepted.
    two = LinkCase("two", truth=[("A", "B"), ("C", "D")], units=[["A", "B", "C", "D"]])
    for links, recall in (([ab], (0, 1)), ([ab, ("C", "D", 0.9)], (1, 1))):
        metrics = score_match_rung([two], MatchRung("candidate", 0.8, [_output(*links)])).metrics
        assert (metrics["unit_recall"].num, metrics["unit_recall"].den) == recall
        assert (metrics["link_recall"].num, metrics["link_recall"].den) == (len(links), 2)

    # `candidate_recall` is absent when any one case lacks `candidates`.
    mixed = MatchRung("candidate", 0.8, [listed, _output()])
    assert "candidate_recall" not in score_match_rung([CASE, two], mixed).metrics

    # A wrong accepted link in one unit of two, against a rule that proposes nothing.
    wrong = MatchRung("candidate", 0.8, [_output(bc)])
    nothing = MatchRung("exact_rule", 0.8, [_output()])
    delta = match_increment([CASE], wrong, nothing, seed=1, min_units=1)
    assert delta.accepted_errors_per_100.value == 50.0
    assert delta.reviews_saved_per_100.value == 0.0
    # Two units, but only one holds a true link: not sufficient for two.
    short = match_increment([CASE], wrong, nothing, seed=1, min_units=2)
    assert (short.sufficient, short.accepted_errors_per_100.lower) == (False, None)

    # Both units go to review, where the rule saved both.
    in_review = MatchRung("candidate", 0.8, [_output(ab, ("C", "D", 0.5))])
    rule = MatchRung("exact_rule", 0.8, [_output()])
    delta = match_increment([CASE], in_review, rule, seed=1, min_units=1)
    assert (delta.versus, delta.sufficient, delta.by_novelty) == ("exact_rule", True, None)
    assert delta.reviews_saved_per_100.value == -100.0
    assert delta.accepted_errors_per_100.value == 0.0


def test_req_007_56_order_does_not_matter() -> None:
    """REQ-007-56: no order of cases, records, units or links changes a result."""
    cases: list[LinkCase] = []
    outputs: list[LinkOutput] = []
    rules: list[LinkOutput] = []
    for i in range(12):
        cases.append(LinkCase(f"case_{i:02d}", [("A", "B")], [["A", "B", "C"], ["D"], ["E", "F"]]))
        second = ("C", "D", 0.9) if i % 3 == 0 else ("E", "F", 0.6)
        outputs.append(_output(("A", "B", 0.9 if i % 4 else 0.7), second))
        rules.append(_output(("A", "B", 1.0)) if i % 2 else _output())
    values = {
        case.case_id: {"A": 1, "B": 1, "C": 1, "D": 2, "E": i} for i, case in enumerate(cases)
    }

    def results(
        cases: list[LinkCase], outputs: list[LinkOutput], rules: list[LinkOutput]
    ) -> tuple[object, ...]:
        candidate = MatchRung("candidate", 0.8, outputs)
        rule = MatchRung("exact_rule", 0.8, rules)
        return (
            score_match_rung(cases, candidate),
            match_increment(cases, candidate, rule, seed=7, min_units=2),
            count_distinct_unit_values(cases, values),
            select_link_threshold(list(zip(cases, outputs, strict=True)), "0.2"),
        )

    expected = results(cases, outputs, rules)
    rng = random.Random(3)  # noqa: S311 - a reproducible shuffle, not a secret
    order = rng.sample(range(len(cases)), len(cases))

    def shuffled(output: LinkOutput) -> LinkOutput:
        links = list(zip(output.links, output.confidences, strict=True))
        rng.shuffle(links)
        return _output(*((second, first, confidence) for (first, second), confidence in links))

    assert (
        results(
            [
                LinkCase(
                    cases[i].case_id,
                    [(second, first) for first, second in cases[i].truth],
                    [rng.sample(list(unit), len(unit)) for unit in reversed(cases[i].units)],
                )
                for i in order
            ],
            [shuffled(outputs[i]) for i in order],
            [shuffled(rules[i]) for i in order],
        )
        == expected
    )
