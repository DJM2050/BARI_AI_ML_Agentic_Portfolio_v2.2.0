"""WF-02: change governance preflight; never deploys or executes a change."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ChangeRequest:
    request_id: str
    environment: str
    impact: str
    planned_start: str
    planned_end: str
    owner: str
    rollback_plan: str
    test_evidence: tuple[str, ...]
    customer_impact: bool = False


@dataclass(frozen=True)
class ChangeAssessment:
    request_id: str
    risk: str
    status: str
    missing_controls: tuple[str, ...]
    approval_required: bool
    execution_allowed: bool
    rationale: tuple[str, ...]


def assess_change(request: ChangeRequest) -> ChangeAssessment:
    if not isinstance(request.request_id, str) or not request.request_id.strip() or len(request.request_id) > 80:
        raise ValueError("request_id must contain 1-80 characters")
    if request.environment not in {"development", "staging", "production"}:
        raise ValueError("environment must be development, staging or production")
    if request.impact not in {"low", "medium", "high", "critical"}:
        raise ValueError("impact must be low, medium, high or critical")
    if not isinstance(request.owner, str) or not request.owner.strip() or len(request.owner) > 120:
        raise ValueError("owner must be a non-empty bounded identifier")
    try:
        start = datetime.fromisoformat(request.planned_start.replace("Z", "+00:00"))
        end = datetime.fromisoformat(request.planned_end.replace("Z", "+00:00"))
    except (AttributeError, ValueError) as exc:
        raise ValueError("planned window must use ISO-8601 timestamps") from exc
    if start.tzinfo is None or end.tzinfo is None or end <= start:
        raise ValueError("planned window must be timezone-aware and end after start")
    if type(request.customer_impact) is not bool:
        raise ValueError("customer_impact must be boolean")
    if not isinstance(request.test_evidence, tuple) or any(not isinstance(x, str) or not x.strip() or len(x) > 256 for x in request.test_evidence):
        raise ValueError("test_evidence must be a tuple of bounded non-empty references")
    missing: list[str] = []
    if not isinstance(request.rollback_plan, str) or len(request.rollback_plan.strip()) < 20:
        missing.append("rollback_plan")
    if not request.test_evidence:
        missing.append("test_evidence")
    high_impact = request.environment == "production" or request.impact in {"high", "critical"} or request.customer_impact
    risk = "high" if high_impact else "standard"
    approval_required = high_impact or bool(missing)
    status = "blocked_missing_controls" if missing else ("pending_human_approval" if approval_required else "ready_for_change_review")
    return ChangeAssessment(
        request_id=request.request_id,
        risk=risk,
        status=status,
        missing_controls=tuple(missing),
        approval_required=approval_required,
        execution_allowed=False,
        rationale=(
            "This is a preflight assessment, not a change approval.",
            "Production or high-impact changes require an independent human approval.",
            "No deployment, configuration change or external ticket update was performed.",
        ),
    )
