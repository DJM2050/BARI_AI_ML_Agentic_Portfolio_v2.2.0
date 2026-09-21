import pytest
from ai_native_portfolio.quality_harness import QualityProblem, choose_problem, build_directive, ExpensiveUserLookup, measure_query_improvement


def test_compare_at_least_three_problems():
    with pytest.raises(ValueError):
        choose_problem([QualityProblem("a",1,1,1,"a")])


def test_selects_highest_priority():
    problems = [
        QualityProblem("a", 1, 1, 1, "a"),
        QualityProblem("b", 5, 1, 1, "b"),
        QualityProblem("c", 2, 3, 2, "c"),
    ]
    assert choose_problem(problems).name == "b"


def test_directive_has_boundaries_and_acceptance():
    p = QualityProblem("query", 5, 3, 5, "duplicate query")
    d = build_directive(p)
    assert d.boundaries and d.acceptance_criteria and d.tests


def test_improved_flow_reduces_queries_by_half():
    store = {"u1": {"name": "Ada", "email": "ada@example.com"}}
    bad = ExpensiveUserLookup(store)
    good = ExpensiveUserLookup(store)
    assert bad.defective_profile("u1") == good.improved_profile("u1")
    assert bad.query_count == 2
    assert good.query_count == 1


def test_measurement_is_measured_not_estimated():
    signals, record = measure_query_improvement()
    assert all(s.measured for s in signals)
    assert next(s.value for s in signals if s.name == "query_reduction") == 50.0
    assert record.status == "accepted"
