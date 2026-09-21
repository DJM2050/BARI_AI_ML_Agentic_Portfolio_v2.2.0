from __future__ import annotations

from time import perf_counter
from typing import Callable, Any

from .metrics import rate
from .models import EvalCase, EvalResult


def run_eval(agent: Callable[[Any], Any], cases: list[EvalCase], cost_per_case: float = 0.0) -> list[EvalResult]:
    results: list[EvalResult] = []
    for case in cases:
        start = perf_counter()
        output = agent(case.input)
        latency = (perf_counter() - start) * 1000
        results.append(EvalResult(case.name, case.grader(output, case.expected), output, case.expected, latency, cost_per_case))
    return results


def summarize(results: list[EvalResult]) -> dict[str, float]:
    if not results:
        return {"pass_rate": 0.0, "avg_latency_ms": 0.0, "cost_usd": 0.0}
    return {
        "pass_rate": rate(r.passed for r in results),
        "avg_latency_ms": sum(r.latency_ms for r in results) / len(results),
        "cost_usd": sum(r.cost_usd for r in results),
    }


def regression(previous: list[EvalResult], current: list[EvalResult]) -> list[str]:
    before = {r.case: r.passed for r in previous}
    return [r.case for r in current if before.get(r.case, False) and not r.passed]
