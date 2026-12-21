"""WF-12: identity and access request governance preflight.

This workflow evaluates request metadata and approval-evidence shape only. It does
not provision, modify or revoke identities, credentials, groups or privileges.
"""
from __future__ import annotations

from dataclasses import dataclass
import re


_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_ALLOWED_ROLES = {"read_only", "operator", "administrator", "security_admin", "billing_admin"}
_PRIVILEGED_ROLES = {"administrator", "security_admin"}
_REQUIRED_APPROVALS = {"manager", "resource_owner"}


@dataclass(frozen=True)
class AccessApproval:
    request_id: str
    resource_id: str
    approver_id: str
    approver_role: str
    decision: str


@dataclass(frozen=True)
class AccessRequest:
    request_id: str
    requester_id: str
    subject_id: str
    resource_id: str
    requested_roles: tuple[str, ...]
    business_justification: str
    duration_days: int
    approvals: tuple[AccessApproval, ...] = ()


@dataclass(frozen=True)
class AccessRequestAssessment:
    request_id: str
    status: str
    risk: str
    missing_approvals: tuple[str, ...]
    rejection_roles: tuple[str, ...]
    human_review_required: bool
    provisioning_authorized: bool = False
    enterprise_identity_verification_required: bool = True


def assess_access_request(request: AccessRequest) -> AccessRequestAssessment:
    """Require independent, request-scoped approvals before IAM ticket readiness."""
    for name in ("request_id", "requester_id", "subject_id", "resource_id"):
        value = getattr(request, name)
        if not isinstance(value, str) or not _ID.fullmatch(value):
            raise ValueError(f"{name} is invalid")
    if not isinstance(request.requested_roles, tuple) or not request.requested_roles or not all(isinstance(role, str) for role in request.requested_roles):
        raise ValueError("requested_roles must be a non-empty tuple of role strings")
    if len(set(request.requested_roles)) != len(request.requested_roles):
        raise ValueError("requested_roles contains duplicates")
    if not set(request.requested_roles) <= _ALLOWED_ROLES:
        raise ValueError("requested_roles contains unsupported roles")
    if not isinstance(request.business_justification, str) or not 10 <= len(request.business_justification.strip()) <= 2000:
        raise ValueError("business_justification must contain 10-2000 characters")
    if type(request.duration_days) is not int or request.duration_days < 1:
        raise ValueError("duration_days must be a positive integer")
    privileged = bool(set(request.requested_roles) & _PRIVILEGED_ROLES)
    maximum_duration = 30 if privileged else 90
    if request.duration_days > maximum_duration:
        raise ValueError(f"duration_days exceeds the {maximum_duration}-day policy limit")
    if not isinstance(request.approvals, tuple) or len(request.approvals) > 10:
        raise ValueError("approvals must be a tuple containing at most 10 entries")

    required = set(_REQUIRED_APPROVALS)
    if privileged:
        required.add("security")
    seen_roles: set[str] = set()
    seen_approvers: set[str] = set()
    rejected: list[str] = []
    for approval in request.approvals:
        if not isinstance(approval, AccessApproval):
            raise ValueError("each approval must be an AccessApproval")
        if approval.request_id != request.request_id or approval.resource_id != request.resource_id:
            raise ValueError("approval is not bound to this request and resource")
        if not isinstance(approval.approver_role, str) or approval.approver_role not in required:
            raise ValueError("approval role is not required or permitted for this request")
        if not isinstance(approval.approver_id, str) or not _ID.fullmatch(approval.approver_id):
            raise ValueError("approver_id is invalid")
        if approval.approver_id in {request.requester_id, request.subject_id}:
            raise ValueError("requester or access subject cannot approve the request")
        if approval.approver_role in seen_roles or approval.approver_id in seen_approvers:
            raise ValueError("approval roles and approver identities must be unique")
        if not isinstance(approval.decision, str) or approval.decision not in {"approved", "rejected"}:
            raise ValueError("approval decision must be approved or rejected")
        seen_roles.add(approval.approver_role)
        seen_approvers.add(approval.approver_id)
        if approval.decision == "rejected":
            rejected.append(approval.approver_role)

    missing = tuple(sorted(required - seen_roles))
    if rejected:
        status = "rejected"
    elif missing:
        status = "blocked_pending_approval"
    else:
        status = "ready_for_iam_ticket"

    return AccessRequestAssessment(
        request_id=request.request_id,
        status=status,
        risk="privileged" if privileged else "standard",
        missing_approvals=missing,
        rejection_roles=tuple(sorted(rejected)),
        human_review_required=True,
        provisioning_authorized=False,
        enterprise_identity_verification_required=True,
    )
