import pytest

from bari_agentic_lab.workflows.a2a_delegation import (
    A2ADelegationRequest,
    assess_a2a_delegation,
)


def request(**overrides):
    values = {
        "request_id": "DELEG-001",
        "task_id": "TASK-001",
        "agent_origin": "https://specialist.example.com",
        "objective": "Review a bounded infrastructure evidence package",
        "data_classification": "public",
        "includes_personal_data": False,
        "requested_capabilities": ("read_workspace",),
        "evidence_requirements": ("review-summary.md", "findings.json"),
        "max_remote_iterations": 8,
    }
    values.update(overrides)
    return A2ADelegationRequest(**values)


def test_wf13_public_read_only_delegation_is_eligible_but_not_authorized():
    result = assess_a2a_delegation(request())
    assert result.status == "eligible_for_approval_review"
    assert result.risk == "read"
    assert result.requires_bari_approval is True
    assert result.delegation_authorized is False
    assert result.human_review_required is True


def test_wf13_internal_data_requires_data_owner_review():
    result = assess_a2a_delegation(request(data_classification="internal"))
    assert result.status == "eligible_for_approval_review"
    assert result.data_owner_review_required is True
    assert result.findings == ("data_owner_review_required",)


@pytest.mark.parametrize("classification", ["confidential", "restricted"])
def test_wf13_confidential_or_restricted_data_is_blocked(classification):
    result = assess_a2a_delegation(request(data_classification=classification))
    assert result.status == "blocked_data_policy"
    assert result.delegation_authorized is False


def test_wf13_personal_data_is_blocked_from_remote_delegation():
    result = assess_a2a_delegation(request(includes_personal_data=True))
    assert result.status == "blocked_data_policy"
    assert "personal_data_requires_local_processing" in result.findings


def test_wf13_write_capability_requires_bari_approval_and_is_not_authorized():
    result = assess_a2a_delegation(request(requested_capabilities=("read_workspace", "propose_changes")))
    assert result.risk == "write"
    assert result.requires_bari_approval is True
    assert result.delegation_authorized is False


@pytest.mark.parametrize(
    "changes",
    [
        {"agent_origin": "http://specialist.example.com"},
        {"agent_origin": "https://user:password@specialist.example.com"},
        {"agent_origin": "https://specialist.example.com/a2a"},
        {"requested_capabilities": ("shell_exec",)},
        {"requested_capabilities": ("read_workspace", "read_workspace")},
        {"evidence_requirements": ()},
        {"max_remote_iterations": 21},
        {"includes_personal_data": "false"},
    ],
)
def test_wf13_rejects_unsafe_or_ambiguous_delegation_requests(changes):
    with pytest.raises(ValueError):
        assess_a2a_delegation(request(**changes))
