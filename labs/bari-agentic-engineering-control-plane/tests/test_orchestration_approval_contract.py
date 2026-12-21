import json
from urllib.request import Request

from bari_agentic_lab.adapters.a2a_client import A2AHttpJsonClient
from bari_agentic_lab.adapters.openhands_client import OpenHandsAgentServerClient, OpenHandsConfig
from bari_agentic_lab.adapters.uipath import UiPathConfig, UiPathOrchestratorClient


class FakeTransport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, request: Request, timeout: float):
        self.requests.append(request)
        status, body = self.responses.pop(0)
        return status, json.dumps(body).encode()


def a2a_card():
    return {
        "name": "Approval Contract Test Agent",
        "version": "1.0",
        "securitySchemes": {
            "bearer": {"httpAuthSecurityScheme": {"scheme": "Bearer"}}
        },
        "supportedInterfaces": [{
            "url": "https://agent.example.com/a2a",
            "protocolBinding": "HTTP+JSON",
            "protocolVersion": "1.0",
        }],
    }


def test_openhands_uipath_and_a2a_share_exact_action_scoped_approval_contract():
    approvals = []

    def verifier(approval_id, action, scope):
        approvals.append((approval_id, action, scope))
        return approval_id == "APPROVAL-123"

    conversation_id = "12345678-abcd-4abc-8def-1234567890ab"
    openhands_transport = FakeTransport([
        (201, {"id": conversation_id}),
        (200, {"success": True}),
    ])
    openhands = OpenHandsAgentServerClient(
        OpenHandsConfig(
            base_url="http://127.0.0.1:8000",
            session_api_key="s" * 32,
            workspace_root="/srv/bari/workspaces",
        ),
        openhands_transport,
        approval_verifier=verifier,
    )
    openhands.start_conversation(
        task_id="task-123",
        conversation_id=conversation_id,
        objective="Prepare a bounded change",
        workspace_relative="task-123",
        agent={"kind": "Agent", "llm": {"model": "mock/model"}, "tools": [{"name": "file_editor"}]},
        approval_id="APPROVAL-123",
    )

    uipath_transport = FakeTransport([(201, {"Id": 42})])
    uipath = UiPathOrchestratorClient(
        UiPathConfig("https://tenant.example.com", "12345"),
        lambda: "u" * 32,
        uipath_transport,
        approval_verifier=verifier,
    )
    uipath.add_queue_item(
        queue_name="FinanceQueue",
        reference="ref-001",
        specific_content={"case_id": "case-001"},
        approval_id="APPROVAL-123",
    )

    a2a_transport = FakeTransport([
        (200, a2a_card()),
        (200, {"task": {"id": "remote-001", "status": {"state": "TASK_STATE_SUBMITTED"}}}),
    ])
    a2a = A2AHttpJsonClient(
        "https://agent.example.com",
        lambda: "a" * 32,
        transport=a2a_transport,
        approval_verifier=verifier,
    )
    a2a.discover()
    a2a.send_message("Perform a bounded review", bari_task_id="bari-task-001", approval_id="APPROVAL-123")

    assert approvals == [
        ("APPROVAL-123", "openhands.start_conversation", f"task-123:{conversation_id}"),
        ("APPROVAL-123", "uipath.add_queue_item", "FinanceQueue:ref-001"),
        ("APPROVAL-123", "a2a.send_message", "https://agent.example.com:bari-task-001"),
    ]
    for request in openhands_transport.requests + uipath_transport.requests + a2a_transport.requests[1:]:
        assert "APPROVAL-123" not in (request.data or b"").decode("utf-8")


def test_all_external_mutation_adapters_fail_closed_without_verifier():
    denied_calls = []

    def unused_transport(request, timeout):
        denied_calls.append(request)
        raise AssertionError("external request must not be made")

    conversation_id = "12345678-abcd-4abc-8def-1234567890ab"
    openhands = OpenHandsAgentServerClient(
        OpenHandsConfig("http://127.0.0.1:8000", "s" * 32, "/srv/bari/workspaces"),
        unused_transport,
    )
    try:
        openhands.start_conversation(
            task_id="task-123",
            conversation_id=conversation_id,
            objective="Bounded objective",
            workspace_relative="task-123",
            agent={"kind": "Agent", "llm": {"model": "mock/model"}, "tools": [{"name": "file_editor"}]},
            approval_id="APPROVAL-123",
        )
        raise AssertionError("OpenHands action should have been denied")
    except PermissionError:
        pass

    uipath = UiPathOrchestratorClient(
        UiPathConfig("https://tenant.example.com", "12345"),
        lambda: "u" * 32,
        unused_transport,
    )
    try:
        uipath.add_queue_item(
            queue_name="FinanceQueue", reference="ref-002",
            specific_content={}, approval_id="APPROVAL-123",
        )
        raise AssertionError("UiPath action should have been denied")
    except PermissionError:
        pass

    a2a_transport = FakeTransport([(200, a2a_card())])
    a2a = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "a" * 32,
        transport=a2a_transport,
    )
    a2a.discover()
    try:
        a2a.send_message("Bounded objective", bari_task_id="bari-task-002", approval_id="APPROVAL-123")
        raise AssertionError("A2A action should have been denied")
    except PermissionError:
        pass

    assert denied_calls == []
    assert len(a2a_transport.requests) == 1


def test_expired_or_revoked_approval_denies_all_three_adapters_before_mutation():
    def expired_verifier(_approval_id, _action, _scope):
        return False

    denied_calls = []
    def unused_transport(request, timeout):
        denied_calls.append(request)
        raise AssertionError("expired approval must block before transport")

    conversation_id = "12345678-abcd-4abc-8def-1234567890ab"
    openhands = OpenHandsAgentServerClient(
        OpenHandsConfig("http://127.0.0.1:8000", "s" * 32, "/srv/bari/workspaces"),
        unused_transport,
        approval_verifier=expired_verifier,
    )
    try:
        openhands.start_conversation(
            task_id="task-expired", conversation_id=conversation_id,
            objective="Bounded objective", workspace_relative="task-expired",
            agent={"kind": "Agent", "llm": {"model": "mock/model"}, "tools": [{"name": "file_editor"}]},
            approval_id="APPROVAL-EXPIRED",
        )
        raise AssertionError("expired OpenHands approval must be denied")
    except PermissionError:
        pass

    uipath = UiPathOrchestratorClient(
        UiPathConfig("https://tenant.example.com", "12345"),
        lambda: "u" * 32, unused_transport,
        approval_verifier=expired_verifier,
    )
    try:
        uipath.add_queue_item(
            queue_name="FinanceQueue", reference="expired-ref",
            specific_content={}, approval_id="APPROVAL-EXPIRED",
        )
        raise AssertionError("expired UiPath approval must be denied")
    except PermissionError:
        pass

    a2a_transport = FakeTransport([(200, a2a_card())])
    a2a = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "a" * 32,
        transport=a2a_transport, approval_verifier=expired_verifier,
    )
    a2a.discover()
    try:
        a2a.send_message("Bounded objective", bari_task_id="bari-expired", approval_id="APPROVAL-EXPIRED")
        raise AssertionError("expired A2A approval must be denied")
    except PermissionError:
        pass

    assert denied_calls == []
    assert len(a2a_transport.requests) == 1


def test_approval_verifier_outage_fails_closed_for_all_three_adapters():
    def broken_verifier(_approval_id, _action, _scope):
        raise RuntimeError("identity provider details must not escape")

    transport_calls = []
    def unused_transport(request, timeout):
        transport_calls.append(request)
        raise AssertionError("approval verifier outage must block transport")

    conversation_id = "12345678-abcd-4abc-8def-1234567890ab"
    openhands = OpenHandsAgentServerClient(
        OpenHandsConfig("http://127.0.0.1:8000", "s" * 32, "/srv/bari/workspaces"),
        unused_transport, approval_verifier=broken_verifier,
    )
    try:
        openhands.start_conversation(
            task_id="task-outage", conversation_id=conversation_id,
            objective="Bounded objective", workspace_relative="task-outage",
            agent={"kind": "Agent", "llm": {"model": "mock/model"}, "tools": [{"name": "file_editor"}]},
            approval_id="APPROVAL-OUTAGE",
        )
        raise AssertionError("verifier outage must deny OpenHands")
    except PermissionError:
        pass

    uipath = UiPathOrchestratorClient(
        UiPathConfig("https://tenant.example.com", "12345"),
        lambda: "u" * 32, unused_transport,
        approval_verifier=broken_verifier,
    )
    try:
        uipath.add_queue_item(
            queue_name="FinanceQueue", reference="outage-ref",
            specific_content={}, approval_id="APPROVAL-OUTAGE",
        )
        raise AssertionError("verifier outage must deny UiPath")
    except PermissionError:
        pass

    a2a_transport = FakeTransport([(200, a2a_card())])
    a2a = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "a" * 32,
        transport=a2a_transport, approval_verifier=broken_verifier,
    )
    a2a.discover()
    try:
        a2a.send_message("Bounded objective", bari_task_id="bari-outage", approval_id="APPROVAL-OUTAGE")
        raise AssertionError("verifier outage must deny A2A")
    except PermissionError:
        pass

    assert transport_calls == []
    assert len(a2a_transport.requests) == 1
