from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Callable, Any


class AutonomyLevel(IntEnum):
    A0 = 0  # assist only
    A1 = 1  # retrieve/summarize
    A2 = 2  # recommend
    A3 = 3  # bounded reversible action
    A4 = 4  # tightly-governed autonomous action


SIDE_EFFECT_ORDER = {
    "none": 0,
    "case_metadata": 1,
    "operational_reversible": 2,
    "material_financial": 3,
    "security_privileged": 4,
}


@dataclass(slots=True)
class AuthorityEnvelope:
    allowed_tools: set[str] = field(default_factory=set)
    max_side_effect: str = "none"
    max_cost_units: float = 0.0
    countries: set[str] = field(default_factory=set)


@dataclass(slots=True)
class DigitalWorker:
    worker_id: str
    worker_type: str  # human | agent
    skills: set[str]
    autonomy: AutonomyLevel
    authority: AuthorityEnvelope
    active: bool = True


@dataclass(slots=True)
class WorkRequest:
    task_id: str
    required_skill: str
    country: str
    tool: str
    side_effect: str = "none"
    estimated_cost_units: float = 0.0


@dataclass(slots=True)
class AuthorityDecision:
    allowed: bool
    reason: str
    requires_human_approval: bool = False


class AgenticEnterpriseOS:
    """Public-safe BARI Technologies reference control plane for human + agent work."""

    def __init__(self) -> None:
        self.workers: dict[str, DigitalWorker] = {}
        self.audit: list[dict[str, Any]] = []

    def register(self, worker: DigitalWorker) -> None:
        if worker.worker_type not in {"human", "agent"}:
            raise ValueError("worker_type must be human or agent")
        self.workers[worker.worker_id] = worker

    def authorize(self, worker_id: str, work: WorkRequest) -> AuthorityDecision:
        worker = self.workers.get(worker_id)
        if worker is None or not worker.active:
            return AuthorityDecision(False, "worker_not_active")
        if work.required_skill not in worker.skills:
            return AuthorityDecision(False, "skill_not_authorized")
        if worker.authority.countries and work.country not in worker.authority.countries:
            return AuthorityDecision(False, "country_not_authorized")
        if work.tool not in worker.authority.allowed_tools:
            return AuthorityDecision(False, "tool_not_authorized")
        if work.side_effect not in SIDE_EFFECT_ORDER:
            return AuthorityDecision(False, "unknown_side_effect")
        if SIDE_EFFECT_ORDER[work.side_effect] > SIDE_EFFECT_ORDER[worker.authority.max_side_effect]:
            return AuthorityDecision(False, "side_effect_exceeds_authority")
        if work.estimated_cost_units > worker.authority.max_cost_units:
            return AuthorityDecision(False, "cost_budget_exceeded")
        requires_approval = worker.worker_type == "agent" and work.side_effect in {
            "material_financial", "security_privileged"
        }
        if requires_approval and worker.autonomy < AutonomyLevel.A3:
            return AuthorityDecision(False, "autonomy_too_low_for_material_action", True)
        return AuthorityDecision(True, "within_authority", requires_approval)

    def run_cycle(
        self,
        worker_id: str,
        work: WorkRequest,
        sense: Callable[[WorkRequest], Any],
        understand: Callable[[Any], Any],
        decide: Callable[[Any], Any],
        act: Callable[[Any], Any],
        verify: Callable[[Any], bool],
        human_approved: bool = False,
    ) -> dict[str, Any]:
        authority = self.authorize(worker_id, work)
        if not authority.allowed:
            return {"status": "blocked", "reason": authority.reason}
        if authority.requires_human_approval and not human_approved:
            return {"status": "approval_required", "reason": "human_control_boundary"}

        sensed = sense(work)
        understood = understand(sensed)
        decision = decide(understood)
        result = act(decision)
        verified = verify(result)
        status = "verified" if verified else "verification_failed"
        self.audit.append({
            "task_id": work.task_id,
            "worker_id": worker_id,
            "side_effect": work.side_effect,
            "status": status,
        })
        return {
            "status": status,
            "decision": decision,
            "result": result,
            "verified": verified,
        }
