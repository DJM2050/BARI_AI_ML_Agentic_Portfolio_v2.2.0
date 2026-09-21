from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Action(str, Enum):
    RETRY = "retry"
    ROLLBACK = "rollback"
    RESTART = "restart"
    ESCALATE = "escalate"
    NONE = "none"


@dataclass(slots=True)
class ServiceSignal:
    error_rate: float
    p95_ms: float
    recent_deploy: bool
    retry_count: int


@dataclass(slots=True)
class Remediation:
    action: Action
    reason: str
    automatic: bool


def diagnose(signal: ServiceSignal) -> Remediation:
    if signal.error_rate >= 0.2 and signal.recent_deploy:
        return Remediation(Action.ROLLBACK, "High error rate immediately after deployment", False)
    if signal.error_rate >= 0.1 and signal.retry_count < 2:
        return Remediation(Action.RETRY, "Transient failure threshold exceeded", True)
    if signal.p95_ms > 2000 and signal.error_rate < 0.05:
        return Remediation(Action.RESTART, "Latency degradation without broad error spike", False)
    if signal.retry_count >= 2:
        return Remediation(Action.ESCALATE, "Retry budget exhausted", False)
    return Remediation(Action.NONE, "No remediation threshold reached", True)
