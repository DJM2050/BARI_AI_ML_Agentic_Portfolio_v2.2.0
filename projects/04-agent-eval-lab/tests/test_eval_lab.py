from ai_native_portfolio.eval_lab import run_eval, summarize, regression
from ai_native_portfolio.models import EvalCase


def eq(a,b): return a == b


def test_eval_summary_and_regression():
    cases = [EvalCase("a", "x", "X", eq), EvalCase("b", "y", "Y", eq)]
    before = run_eval(str.upper, cases)
    after = run_eval(lambda x: x if x == "x" else x.upper(), cases)
    assert summarize(before)["pass_rate"] == 1.0
    assert regression(before, after) == ["a"]

def test_empty_summary_is_safe():
    assert summarize([]) == {"pass_rate": 0.0, "avg_latency_ms": 0.0, "cost_usd": 0.0}
