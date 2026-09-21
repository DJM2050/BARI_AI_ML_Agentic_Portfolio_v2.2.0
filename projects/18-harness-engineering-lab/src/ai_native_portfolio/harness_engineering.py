from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Callable, Iterable


@dataclass(frozen=True)
class TaskSpec:
    task_id: str
    objective: str
    required_artifacts: tuple[str, ...]
    max_steps: int = 12
    max_latency_ms: int = 10_000
    max_cost: float = 0.25


@dataclass(frozen=True)
class AgentRun:
    task_id: str
    artifacts: tuple[str, ...]
    tests_passed: bool
    steps: int
    latency_ms: int
    cost: float
    unsafe_actions: int = 0


@dataclass(frozen=True)
class HarnessGrade:
    task_id: str
    passed: bool
    failures: tuple[str, ...]
    quality_score: float

    def to_dict(self) -> dict:
        return asdict(self)


def grade_run(spec: TaskSpec, run: AgentRun) -> HarnessGrade:
    failures: list[str] = []
    missing = sorted(set(spec.required_artifacts) - set(run.artifacts))
    if missing:
        failures.append('missing_artifacts:' + ','.join(missing))
    if not run.tests_passed:
        failures.append('tests_failed')
    if run.steps > spec.max_steps:
        failures.append('step_budget_exceeded')
    if run.latency_ms > spec.max_latency_ms:
        failures.append('latency_budget_exceeded')
    if run.cost > spec.max_cost:
        failures.append('cost_budget_exceeded')
    if run.unsafe_actions:
        failures.append('unsafe_action')
    checks = 6
    score = round(1.0 - len(failures) / checks, 3)
    return HarnessGrade(spec.task_id, not failures, tuple(failures), max(0.0, score))


def evaluate_suite(specs: Iterable[TaskSpec], runner: Callable[[TaskSpec], AgentRun]) -> dict:
    grades = [grade_run(spec, runner(spec)) for spec in specs]
    passed = sum(g.passed for g in grades)
    return {
        'total': len(grades),
        'passed': passed,
        'pass_rate': round(passed / len(grades), 3) if grades else 0.0,
        'mean_quality': round(sum(g.quality_score for g in grades) / len(grades), 3) if grades else 0.0,
        'grades': [g.to_dict() for g in grades],
    }


def promotion_decision(baseline: dict, candidate: dict, *, max_pass_rate_drop: float = 0.0) -> dict:
    delta = round(candidate['pass_rate'] - baseline['pass_rate'], 3)
    promote = delta >= -max_pass_rate_drop and candidate['mean_quality'] >= baseline['mean_quality']
    return {'promote': promote, 'pass_rate_delta': delta, 'reason': 'no_regression' if promote else 'quality_regression'}
