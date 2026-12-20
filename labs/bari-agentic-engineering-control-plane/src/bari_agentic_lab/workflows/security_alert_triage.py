"""WF-05: read-only cybersecurity alert enrichment and triage."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class SecurityAlert:
    alert_id: str
    source: str
    severity: str
    confidence: float
    asset_criticality: int
    observed_at: str
    evidence_refs: tuple[str, ...]


@dataclass(frozen=True)
class SecurityTriage:
    alert_id: str
    disposition: str
    review_required: bool
    evidence_refs: tuple[str, ...]
    rationale: tuple[str, ...]
    action_boundary: str


def triage_security_alert(alert: SecurityAlert) -> SecurityTriage:
    if not isinstance(alert.alert_id, str) or not alert.alert_id.strip() or len(alert.alert_id) > 96:
        raise ValueError("alert_id must contain 1-96 characters")
    if not isinstance(alert.source, str) or not alert.source.strip() or len(alert.source) > 80:
        raise ValueError("source must be a non-empty bounded identifier")
    if alert.severity not in {"critical", "high", "medium", "low"}:
        raise ValueError("severity must be critical, high, medium or low")
    if type(alert.confidence) not in (int, float) or not 0 <= alert.confidence <= 1:
        raise ValueError("confidence must be between 0 and 1")
    if type(alert.asset_criticality) is not int or not 1 <= alert.asset_criticality <= 4:
        raise ValueError("asset_criticality must be an integer from 1 to 4")
    try:
        observed = datetime.fromisoformat(alert.observed_at.replace("Z", "+00:00"))
    except (AttributeError, ValueError) as exc:
        raise ValueError("observed_at must be an ISO-8601 timestamp") from exc
    if observed.tzinfo is None:
        raise ValueError("observed_at must include a timezone")
    if not isinstance(alert.evidence_refs, tuple) or len(alert.evidence_refs) > 50 or any(not isinstance(x, str) or not x.strip() or len(x) > 256 for x in alert.evidence_refs):
        raise ValueError("evidence_refs must contain at most 50 bounded references")
    review = alert.severity in {"critical", "high"} or (alert.asset_criticality >= 3 and alert.confidence >= 0.7)
    disposition = "requires_security_analyst_review" if review else "ready_for_security_queue_review"
    return SecurityTriage(
        alert_id=alert.alert_id,
        disposition=disposition,
        review_required=review,
        evidence_refs=alert.evidence_refs,
        rationale=(
            f"Source: {alert.source}; declared severity: {alert.severity}; confidence: {alert.confidence:.2f}.",
            f"Asset criticality: {alert.asset_criticality}/4; evidence references: {len(alert.evidence_refs)}.",
            "Disposition is advisory and requires analyst validation.",
        ),
        action_boundary="read_only_enrichment_only; no endpoint isolation, blocking, account disablement or containment action was executed",
    )
