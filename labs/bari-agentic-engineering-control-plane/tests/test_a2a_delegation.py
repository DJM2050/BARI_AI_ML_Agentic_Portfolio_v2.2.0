import pytest

from bari_agentic_lab.workflows.a2a_delegation import (
    A2ADelegationRequest,
    assess_a2a_delegation,
    execute_approved_a2a_delegation,
    stream_approved_a2a_delegation,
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


class FakeA2AClient:
    def __init__(self, origin="https://specialist.example.com"):
        self.origin = origin
        self.calls = []

    def send_message(self, message, *, bari_task_id, approval_id):
        self.calls.append((message, bari_task_id, approval_id))
        return {
            "kind": "task",
            "bari_task_id": bari_task_id,
            "task": {
                "id": "remote-task-001",
                "status": {"state": "TASK_STATE_SUBMITTED"},
            },
        }


def test_wf13_governed_dispatch_runs_preflight_then_approval_gated_client():
    client = FakeA2AClient()
    result = execute_approved_a2a_delegation(
        client, request(), approval_id="APPROVAL-123",
        data_policy_verifier=lambda *_args: True,
    )
    assert result.remote_task_id == "remote-task-001"
    assert result.remote_state == "TASK_STATE_SUBMITTED"
    assert result.bari_status == "submitted"
    assert result.terminal is False
    assert result.bari_task_id == "TASK-001"
    assert result.assessment.delegation_authorized is False
    assert client.calls == [(
        "Review a bounded infrastructure evidence package",
        "TASK-001",
        "APPROVAL-123",
    )]


def test_wf13_blocked_data_never_reaches_a2a_client():
    client = FakeA2AClient()
    with pytest.raises(PermissionError, match="data-sharing policy"):
        execute_approved_a2a_delegation(
            client, request(data_classification="confidential"),
            approval_id="APPROVAL-123",
        )
    assert client.calls == []


def test_wf13_internal_data_requires_verified_data_owner_review():
    client = FakeA2AClient()
    with pytest.raises(PermissionError, match="data-owner review"):
        execute_approved_a2a_delegation(
            client, request(data_classification="internal"),
            approval_id="APPROVAL-123",
            data_policy_verifier=lambda *_args: True,
        )
    assert client.calls == []


def test_wf13_internal_data_owner_review_must_be_exact_and_true():
    client = FakeA2AClient()
    calls = []
    def verifier(request_id, task_id, origin):
        calls.append((request_id, task_id, origin))
        return True
    result = execute_approved_a2a_delegation(
        client, request(data_classification="internal"),
        approval_id="APPROVAL-123",
        data_policy_verifier=lambda *_args: True,
        data_owner_review_verifier=verifier,
    )
    assert result.bari_task_id == "TASK-001"
    assert calls == [("DELEG-001", "TASK-001", "https://specialist.example.com")]


def test_wf13_data_owner_review_outage_fails_closed():
    client = FakeA2AClient()
    def broken(*_args):
        raise RuntimeError("private reviewer service detail")
    with pytest.raises(PermissionError, match="verification failed"):
        execute_approved_a2a_delegation(
            client, request(data_classification="internal"),
            approval_id="APPROVAL-123",
            data_policy_verifier=lambda *_args: True,
            data_owner_review_verifier=broken,
        )
    assert client.calls == []


def test_wf13_client_origin_must_match_preflight_peer():
    client = FakeA2AClient("https://untrusted.example.com")
    with pytest.raises(PermissionError, match="origin"):
        execute_approved_a2a_delegation(client, request(), approval_id="APPROVAL-123")
    assert client.calls == []


def test_wf13_rejects_remote_response_with_wrong_bari_correlation():
    class MismatchedClient(FakeA2AClient):
        def send_message(self, message, *, bari_task_id, approval_id):
            return {"bari_task_id": "another-task", "task": {"id": "remote-1", "status": {"state": "TASK_STATE_SUBMITTED"}}}
    with pytest.raises(RuntimeError, match="correlation"):
        execute_approved_a2a_delegation(
            MismatchedClient(), request(), approval_id="APPROVAL-123",
            data_policy_verifier=lambda *_args: True,
        )


@pytest.mark.parametrize(
    "task_id,state",
    [
        ("bad task id", "TASK_STATE_SUBMITTED"),
        ("remote-task-002", "TASK_STATE_UNKNOWN"),
    ],
)
def test_wf13_rejects_invalid_remote_task_identity_or_state(task_id, state):
    class InvalidRemoteClient(FakeA2AClient):
        def send_message(self, message, *, bari_task_id, approval_id):
            return {
                "kind": "task",
                "bari_task_id": bari_task_id,
                "task": {"id": task_id, "status": {"state": state}},
            }
    with pytest.raises(RuntimeError):
        execute_approved_a2a_delegation(
            InvalidRemoteClient(), request(), approval_id="APPROVAL-123",
            data_policy_verifier=lambda *_args: True,
        )


def test_wf13_personal_data_never_reaches_remote_peer():
    client = FakeA2AClient()
    with pytest.raises(PermissionError, match="data-sharing policy"):
        execute_approved_a2a_delegation(
            client, request(includes_personal_data=True),
            approval_id="APPROVAL-123",
        )
    assert client.calls == []


def test_wf13_false_data_owner_review_denies_internal_delegation():
    client = FakeA2AClient()
    with pytest.raises(PermissionError, match="absent or not scoped"):
        execute_approved_a2a_delegation(
            client, request(data_classification="internal"),
            approval_id="APPROVAL-123",
            data_policy_verifier=lambda *_args: True,
            data_owner_review_verifier=lambda *_args: False,
        )
    assert client.calls == []


def test_wf13_trusted_data_policy_verifier_is_mandatory():
    client = FakeA2AClient()
    with pytest.raises(PermissionError, match="trusted data-policy"):
        execute_approved_a2a_delegation(
            client, request(), approval_id="APPROVAL-123",
        )
    assert client.calls == []


def test_wf13_data_policy_verifier_false_or_outage_fails_closed():
    client = FakeA2AClient()
    with pytest.raises(PermissionError, match="absent or denied"):
        execute_approved_a2a_delegation(
            client, request(), approval_id="APPROVAL-123",
            data_policy_verifier=lambda *_args: False,
        )
    def broken(*_args):
        raise RuntimeError("DLP service secret")
    with pytest.raises(PermissionError, match="verification failed"):
        execute_approved_a2a_delegation(
            client, request(), approval_id="APPROVAL-123",
            data_policy_verifier=broken,
        )
    assert client.calls == []


class FakeStreamingA2AClient(FakeA2AClient):
    def stream_message(self, message, *, bari_task_id, approval_id):
        self.calls.append(("stream", message, bari_task_id, approval_id))
        from bari_agentic_lab.adapters.a2a_stream import A2AStreamEvent
        return iter([
            A2AStreamEvent(
                "task", "remote-stream-001", bari_task_id,
                "running", False, False,
                {"id": "remote-stream-001"},
            )
        ])


def test_wf13_stream_dispatch_requires_policy_and_bari_approval():
    client = FakeStreamingA2AClient()
    events = list(stream_approved_a2a_delegation(
        client, request(), approval_id="APPROVAL-123",
        data_policy_verifier=lambda *_args: True,
    ))
    assert len(events) == 1
    assert events[0].remote_task_id == "remote-stream-001"
    assert client.calls == [(
        "stream",
        "Review a bounded infrastructure evidence package",
        "TASK-001",
        "APPROVAL-123",
    )]


def test_wf13_stream_dispatch_blocks_sensitive_data_before_peer_call():
    client = FakeStreamingA2AClient()
    with pytest.raises(PermissionError, match="data-sharing policy"):
        list(stream_approved_a2a_delegation(
            client, request(data_classification="restricted"),
            approval_id="APPROVAL-123",
            data_policy_verifier=lambda *_args: True,
        ))
    assert client.calls == []


def test_wf13_stream_dispatch_requires_data_owner_review_for_internal_data():
    client = FakeStreamingA2AClient()
    with pytest.raises(PermissionError, match="data-owner review"):
        list(stream_approved_a2a_delegation(
            client, request(data_classification="internal"),
            approval_id="APPROVAL-123",
            data_policy_verifier=lambda *_args: True,
        ))
    assert client.calls == []


def test_wf13_stream_dispatch_denies_data_policy_verifier_outage():
    client = FakeStreamingA2AClient()
    def broken(*_args):
        raise RuntimeError("sensitive DLP service error")
    with pytest.raises(PermissionError, match="verification failed"):
        list(stream_approved_a2a_delegation(
            client, request(), approval_id="APPROVAL-123",
            data_policy_verifier=broken,
        ))
    assert client.calls == []
