"""WF-03: site readiness evidence and handover gate reference workflow."""
from __future__ import annotations

from dataclasses import dataclass
import re


REQUIRED_SITE_GATES = (
    "power",
    "grounding",
    "transmission",
    "access",
    "security",
    "permits",
    "as_built_documents",
    "safety",
)


@dataclass(frozen=True)
class SiteReadiness:
    site_id: str
    completed_gates: tuple[str, ...]
    evidence_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class SiteReadinessResult:
    site_id: str
    missing_gates: tuple[str, ...]
    status: str
    human_acceptance_required: bool
    evidence_count: int


def assess_site_readiness(record: SiteReadiness) -> SiteReadinessResult:
    if not isinstance(record.site_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", record.site_id):
        raise ValueError("site_id is invalid")
    if not isinstance(record.completed_gates, tuple) or not all(isinstance(x, str) for x in record.completed_gates):
        raise ValueError("completed_gates must be a tuple of gate identifiers")
    if len(set(record.completed_gates)) != len(record.completed_gates):
        raise ValueError("completed_gates contains duplicates")
    if not set(record.completed_gates) <= set(REQUIRED_SITE_GATES):
        raise ValueError("completed_gates contains unsupported gates")
    if not isinstance(record.evidence_refs, tuple) or len(record.evidence_refs) > 100 or any(not isinstance(x, str) or not x.strip() or len(x) > 256 for x in record.evidence_refs):
        raise ValueError("evidence_refs must contain at most 100 bounded non-empty references")
    missing = tuple(gate for gate in REQUIRED_SITE_GATES if gate not in set(record.completed_gates))
    return SiteReadinessResult(
        site_id=record.site_id,
        missing_gates=missing,
        status="blocked_missing_evidence" if missing else "ready_for_human_acceptance",
        human_acceptance_required=True,
        evidence_count=len(record.evidence_refs),
    )
