"""WF-01: deterministic ITSM incident intake and triage reference workflow."""
from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Incident:
    incident_id: str
    service: str
    summary: str
    impact: int
    urgency: int
    affected_sites: tuple[str, ...] = ()


@dataclass(frozen=True)
class IncidentTriage:
    incident_id: str
    priority: str
    resolver_group: str
    risk_score: int
    status: str
    escalation_required: bool
    rationale: tuple[str, ...]


_DEFAULT_ROUTES = {
    "core_network": "Network Operations",
    "radio_access": "RAN Operations",
    "retail_platform": "IT Applications",
    "identity": "Identity Operations",
    "digital_health": "Digital Health Support",
    "data_centre": "Infrastructure Operations",
}


def triage_incident(incident: Incident, routes: dict[str, str] | None = None) -> IncidentTriage:
    if not isinstance(incident.incident_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", incident.incident_id):
        raise ValueError("incident_id is invalid")
    if not isinstance(incident.service, str) or not re.fullmatch(r"[a-z][a-z0-9_]{1,63}", incident.service):
        raise ValueError("service must be a normalized service identifier")
    if not isinstance(incident.summary, str) or not incident.summary.strip() or len(incident.summary) > 2_000:
        raise ValueError("summary must contain 1-2000 characters")
    if type(incident.impact) is not int or not 1 <= incident.impact <= 4:
        raise ValueError("impact must be an integer from 1 to 4")
    if type(incident.urgency) is not int or not 1 <= incident.urgency <= 4:
        raise ValueError("urgency must be an integer from 1 to 4")
    if not isinstance(incident.affected_sites, tuple) or len(incident.affected_sites) > 100 or any(not isinstance(x, str) or not x.strip() or len(x) > 80 for x in incident.affected_sites):
        raise ValueError("affected_sites must contain at most 100 non-empty site identifiers")
    route_map = _DEFAULT_ROUTES if routes is None else routes
    if not isinstance(route_map, dict) or any(not isinstance(k, str) or not isinstance(v, str) or not v.strip() for k, v in route_map.items()):
        raise ValueError("routes must map service identifiers to non-empty resolver groups")
    score = incident.impact * incident.urgency
    if incident.impact == 4 and incident.urgency >= 3 or score >= 12:
        priority = "P1"
    elif score >= 8:
        priority = "P2"
    elif score >= 4:
        priority = "P3"
    else:
        priority = "P4"
    escalation = priority in {"P1", "P2"}
    return IncidentTriage(
        incident_id=incident.incident_id,
        priority=priority,
        resolver_group=route_map.get(incident.service, "Service Desk"),
        risk_score=score,
        status="requires_human_review" if escalation else "ready_for_itsm_submission",
        escalation_required=escalation,
        rationale=(
            f"Reference impact×urgency score: {score}",
            f"Resolver selected from declared service map: {route_map.get(incident.service, 'Service Desk')}",
            "No ticket was created and no remediation was executed.",
        ),
    )
