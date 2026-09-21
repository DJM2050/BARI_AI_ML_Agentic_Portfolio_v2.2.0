from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .models import AgentDirective, DecisionRecord, QualitySignal


@dataclass(slots=True)
class QualityProblem:
    name: str
    user_impact: int
    maintenance_effort: int
    operating_cost: int
    description: str

    @property
    def priority(self) -> int:
        # User impact is intentionally weighted highest.
        return self.user_impact * 3 + self.maintenance_effort * 2 + self.operating_cost


def choose_problem(problems: list[QualityProblem]) -> QualityProblem:
    if len(problems) < 3:
        raise ValueError("Compare at least three quality problems")
    return max(problems, key=lambda p: p.priority)


def build_directive(problem: QualityProblem) -> AgentDirective:
    return AgentDirective(
        objective=f"Improve {problem.name} without expanding scope beyond the selected flow.",
        context=[problem.description, "Quality is judged by user impact, maintenance effort, and operating cost."],
        boundaries=["Do not redesign unrelated modules", "Do not change public behavior except defect correction"],
        acceptance_criteria=[
            "Selected defect is covered by an automated test",
            "Existing tests remain green",
            "Diff is focused and readable",
            "Before/after metric is recorded",
        ],
        tests=["unit", "regression", "before/after benchmark"],
        review_responsibilities=["Human reviews diff", "Human validates metric claim", "Human accepts or rejects AI output"],
    )


class ExpensiveUserLookup:
    """Tiny demonstrator with an intentionally repeated datastore query."""

    def __init__(self, store: dict[str, dict[str, str]]):
        self.store = store
        self.query_count = 0

    def _query(self, user_id: str) -> dict[str, str]:
        self.query_count += 1
        return self.store[user_id]

    def defective_profile(self, user_id: str) -> str:
        name = self._query(user_id)["name"]
        email = self._query(user_id)["email"]
        return f"{name} <{email}>"

    def improved_profile(self, user_id: str) -> str:
        user = self._query(user_id)
        return f"{user['name']} <{user['email']}>"


def measure_query_improvement() -> tuple[list[QualitySignal], DecisionRecord]:
    store = {"u1": {"name": "Ada", "email": "ada@example.com"}}
    defective = ExpensiveUserLookup(store)
    defective.defective_profile("u1")
    before = defective.query_count

    improved = ExpensiveUserLookup(store)
    improved.improved_profile("u1")
    after = improved.query_count

    signals = [
        QualitySignal("queries_per_operation_before", before, "queries"),
        QualitySignal("queries_per_operation_after", after, "queries", target=1),
        QualitySignal("query_reduction", (before - after) / before * 100, "%"),
    ]
    record = DecisionRecord(
        title="Eliminate repeated user lookup in profile flow",
        decision="Load the user once and reuse the result within the request.",
        alternatives=["Add request cache", "Add global cache", "Keep repeated queries"],
        tradeoffs=["Small local change", "No cache invalidation complexity", "Does not optimize cross-request reads"],
    )
    return signals, record
