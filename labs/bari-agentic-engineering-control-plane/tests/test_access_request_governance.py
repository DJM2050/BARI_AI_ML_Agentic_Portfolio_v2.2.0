import pytest

from bari_agentic_lab.workflows.access_request_governance import (
    AccessApproval,
    AccessRequest,
    assess_access_request,
)


def approval(role, approver, decision="approved", **overrides):
    values = {
        "request_id": "AR-1001",
        "resource_id": "ERP-PROD",
        "approver_id": approver,
        "approver_role": role,
        "decision": decision,
    }
    values.update(overrides)
    return AccessApproval(**values)


def request(**overrides):
    values = {
        "request_id": "AR-1001",
        "requester_id": "employee-001",
        "subject_id": "employee-002",
        "resource_id": "ERP-PROD",
        "requested_roles": ("read_only",),
        "business_justification": "Required for assigned finance duties.",
        "duration_days": 60,
        "approvals": (
            approval("manager", "manager-001"),
            approval("resource_owner", "owner-001"),
        ),
    }
    values.update(overrides)
    return AccessRequest(**values)


def test_wf12_standard_request_becomes_iam_ticket_ready_not_provisioned():
    result = assess_access_request(request())
    assert result.status == "ready_for_iam_ticket"
    assert result.risk == "standard"
    assert result.missing_approvals == ()
    assert result.provisioning_authorized is False
    assert result.enterprise_identity_verification_required is True
    assert result.human_review_required is True


def test_wf12_privileged_request_requires_security_approval():
    result = assess_access_request(request(
        requested_roles=("administrator",),
        duration_days=30,
        approvals=(approval("manager", "manager-001"), approval("resource_owner", "owner-001")),
    ))
    assert result.status == "blocked_pending_approval"
    assert result.risk == "privileged"
    assert result.missing_approvals == ("security",)
    assert result.provisioning_authorized is False


def test_wf12_rejection_overrides_other_approvals():
    result = assess_access_request(request(
        approvals=(
            approval("manager", "manager-001", "rejected"),
            approval("resource_owner", "owner-001"),
        )
    ))
    assert result.status == "rejected"
    assert result.rejection_roles == ("manager",)


def test_wf12_requester_and_subject_cannot_approve():
    with pytest.raises(ValueError, match="cannot approve"):
        assess_access_request(request(
            approvals=(approval("manager", "employee-001"), approval("resource_owner", "owner-001"))
        ))
    with pytest.raises(ValueError, match="cannot approve"):
        assess_access_request(request(
            approvals=(approval("manager", "manager-001"), approval("resource_owner", "employee-002"))
        ))


def test_wf12_approvals_must_match_exact_request_and_resource():
    with pytest.raises(ValueError, match="not bound"):
        assess_access_request(request(approvals=(
            approval("manager", "manager-001", request_id="AR-OTHER"),
            approval("resource_owner", "owner-001"),
        )))


def test_wf12_privileged_duration_is_limited_to_30_days():
    with pytest.raises(ValueError, match="30-day"):
        assess_access_request(request(requested_roles=("security_admin",), duration_days=31))


def test_wf12_standard_duration_is_limited_to_90_days():
    with pytest.raises(ValueError, match="90-day"):
        assess_access_request(request(duration_days=91))


@pytest.mark.parametrize(
    "changes",
    [
        {"requested_roles": ("unknown_role",)},
        {"requested_roles": ("read_only", "read_only")},
        {"requested_roles": (["read_only"],)},
        {"duration_days": True},
        {"business_justification": "short"},
        {"approvals": (approval("manager", "manager-001"), approval("manager", "manager-002"))},
    ],
)
def test_wf12_rejects_ambiguous_or_invalid_requests(changes):
    with pytest.raises(ValueError):
        assess_access_request(request(**changes))
