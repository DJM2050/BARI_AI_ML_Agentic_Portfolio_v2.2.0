from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Callable


class Risk(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass(slots=True)
class QualitySignal:
    name: str
    value: float
    unit: str
    measured: bool = True
    target: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class AgentDirective:
    objective: str
    context: list[str]
    boundaries: list[str]
    acceptance_criteria: list[str]
    tests: list[str]
    review_responsibilities: list[str]


@dataclass(slots=True)
class DecisionRecord:
    title: str
    decision: str
    alternatives: list[str]
    tradeoffs: list[str]
    status: str = "accepted"


@dataclass(slots=True)
class ToolRequest:
    tool: str
    args: dict[str, Any]
    actor: str = "agent"
    risk: Risk = Risk.LOW


@dataclass(slots=True)
class ToolDecision:
    allowed: bool
    reason: str
    requires_human_approval: bool = False


@dataclass(slots=True)
class EvalCase:
    name: str
    input: Any
    expected: Any
    grader: Callable[[Any, Any], bool]


@dataclass(slots=True)
class EvalResult:
    case: str
    passed: bool
    output: Any
    expected: Any
    latency_ms: float
    cost_usd: float = 0.0


@dataclass(slots=True)
class TraceEvent:
    stage: str
    status: str
    detail: str
    metadata: dict[str, Any] = field(default_factory=dict)
