import json
from urllib.request import Request

import pytest

from bari_agentic_lab.adapters.openhands_client import (
    OpenHandsAgentServerClient,
    OpenHandsAuthenticationError,
    OpenHandsConfig,
    OpenHandsHTTPError,
    OpenHandsStartError,
    OpenHandsNotFoundError,
    OpenHandsTransportError,
    _NoRedirect,
)


def allow_approval(approval_id, action, scope):
    return approval_id.startswith("APPROVAL-") and bool(action) and bool(scope)


def config(**overrides):
    values = {
        "base_url": "http://127.0.0.1:8000",
        "session_api_key": "s" * 32,
        "workspace_root": "/srv/bari/workspaces",
    }
    values.update(overrides)
    return OpenHandsConfig(**values)


class FakeTransport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, request: Request, timeout: float):
        self.requests.append((request, timeout))
        status, body = self.responses.pop(0)
        return status, json.dumps(body).encode()


def test_health_uses_session_key_and_does_not_log_it():
    transport = FakeTransport([(200, {"status": "ok"})])
    client = OpenHandsAgentServerClient(config(), transport, approval_verifier=allow_approval)
    assert client.health() == {"status": "ok"}
    request, timeout = transport.requests[0]
    assert request.get_header("X-session-api-key") == "s" * 32
    assert timeout == 10
    assert "s" * 32 not in repr(client)


def test_start_requires_bari_approval_before_any_http_call():
    transport = FakeTransport([])
    client = OpenHandsAgentServerClient(config(), transport, approval_verifier=allow_approval)
    with pytest.raises(PermissionError, match="approval reference"):
        client.start_conversation(
            task_id="task-1",
            conversation_id="12345678-abcd-4abc-8def-1234567890ab",
            objective="Prepare a bounded documentation change",
            workspace_relative="task-1",
            agent={"kind": "Agent", "llm": {"model": "mock-provider/mock-model"}, "tools": [{"name": "file_editor"}]},
            approval_id=None,
        )
    assert transport.requests == []


def test_start_restricts_workspace_and_tools_and_sends_approved_request():
    transport = FakeTransport([(201, {"id": "12345678-abcd-4abc-8def-1234567890ab"}), (200, {"success": True})])
    client = OpenHandsAgentServerClient(config(), transport, approval_verifier=allow_approval)
    result = client.start_conversation(
        task_id="task-1",
        conversation_id="12345678-abcd-4abc-8def-1234567890ab",
        objective="Prepare a documentation proposal",
        workspace_relative="task-1",
        agent={"kind": "Agent", "llm": {"model": "mock-provider/mock-model"}, "tools": [{"name": "file_editor"}]},
        approval_id="APPROVAL-123",
    )
    assert result["id"] == "12345678-abcd-4abc-8def-1234567890ab"
    request, _ = transport.requests[0]
    payload = json.loads(request.data)
    assert payload["workspace"] == {"kind": "LocalWorkspace", "working_dir": "/srv/bari/workspaces/task-1"}
    assert payload["agent"]["kind"] == "Agent"
    assert payload["agent"]["tools"] == [{"name": "file_editor", "params": {}}]
    assert payload["initial_message"]["run"] is False
    assert result["run_started"] is True
    assert len(transport.requests) == 2
    run_request, _ = transport.requests[1]
    assert run_request.get_method() == "POST"
    assert run_request.full_url.endswith("/api/conversations/12345678-abcd-4abc-8def-1234567890ab/run")
    assert payload["conversation_id"] == "12345678-abcd-4abc-8def-1234567890ab"
    assert payload["tags"]["bari_task_id"] == "task-1"
    assert "APPROVAL-123" not in request.data.decode()


@pytest.mark.parametrize("relative", ["../escape", "/etc", "task/../escape", "task//nested"])
def test_rejects_workspace_traversal(relative):
    client = OpenHandsAgentServerClient(config(), FakeTransport([]), approval_verifier=allow_approval)
    with pytest.raises(ValueError):
        client.start_conversation(
            task_id="task-1",
            conversation_id="12345678-abcd-4abc-8def-1234567890ab",
            objective="Inspect safely",
            workspace_relative=relative,
            agent={"kind": "Agent", "llm": {"model": "mock-provider/mock-model"}, "tools": [{"name": "file_editor"}]},
            approval_id="APPROVAL-123",
        )


def test_shell_and_unknown_tools_are_denied():
    client = OpenHandsAgentServerClient(config(), FakeTransport([]), approval_verifier=allow_approval)
    with pytest.raises(PermissionError, match="allowlist"):
        client.start_conversation(
            task_id="task-1",
            conversation_id="12345678-abcd-4abc-8def-1234567890ab",
            objective="Run a command",
            workspace_relative="task-1",
            agent={"kind": "Agent", "llm": {"model": "mock-provider/mock-model"}, "tools": [{"name": "terminal"}]},
            approval_id="APPROVAL-123",
        )


def test_send_message_requires_approval_and_post_is_not_retried():
    transport = FakeTransport([(503, {"detail": "do not expose"})])
    client = OpenHandsAgentServerClient(config(), transport, approval_verifier=allow_approval)
    with pytest.raises(PermissionError):
        client.send_message("12345678-abcd-4abc-8def-1234567890ab", "Do the work", approval_id=None)
    with pytest.raises(OpenHandsHTTPError) as error:
        client.send_message("12345678-abcd-4abc-8def-1234567890ab", "Do the work", approval_id="APPROVAL-123")
    assert error.value.status == 503
    assert len(transport.requests) == 1


@pytest.mark.parametrize(
    "status,expected",
    [(401, OpenHandsAuthenticationError), (403, OpenHandsAuthenticationError),
     (404, OpenHandsNotFoundError), (502, OpenHandsHTTPError)],
)
def test_maps_http_errors_without_exposing_response_body(status, expected):
    transport = FakeTransport([(status, {"detail": "secret provider response"})])
    client = OpenHandsAgentServerClient(config(), transport, approval_verifier=allow_approval)
    with pytest.raises(expected) as error:
        client.health()
    assert "secret provider response" not in str(error.value)


def test_rejects_non_https_remote_endpoint_and_missing_credentials():
    with pytest.raises(ValueError, match="HTTPS"):
        config(base_url="http://agent.internal:8000")
    with pytest.raises(ValueError, match="session API key"):
        config(session_api_key="")


def test_rejects_oversized_and_invalid_json_responses():
    client = OpenHandsAgentServerClient(config(), lambda _r, _t: (200, b"x" * 2_000_001), approval_verifier=allow_approval)
    with pytest.raises(OpenHandsTransportError, match="size limit"):
        client.health()
    client = OpenHandsAgentServerClient(config(), lambda _r, _t: (200, b"not-json"), approval_verifier=allow_approval)
    with pytest.raises(OpenHandsTransportError, match="invalid JSON"):
        client.health()


def test_get_conversation_validates_id_and_uses_authenticated_get():
    transport = FakeTransport([(200, {"id": "12345678-abcd-4abc-8def-1234567890ab", "execution_status": "finished"})])
    client = OpenHandsAgentServerClient(config(), transport, approval_verifier=allow_approval)
    result = client.get_conversation("12345678-abcd-4abc-8def-1234567890ab")
    assert result["execution_status"] == "finished"
    assert transport.requests[0][0].get_method() == "GET"
    with pytest.raises(ValueError):
        client.get_conversation("../escape")



def test_message_is_staged_without_run_and_execution_trigger_requires_fresh_approval():
    transport = FakeTransport([(200, {"success": True}), (204, {})])
    client = OpenHandsAgentServerClient(config(), transport, approval_verifier=allow_approval)
    client.send_message("12345678-abcd-4abc-8def-1234567890ab", "Prepare the bounded change", approval_id="APPROVAL-123")
    message_request, _ = transport.requests[0]
    assert json.loads(message_request.data)["run"] is False
    with pytest.raises(PermissionError, match="approval reference"):
        client.run_conversation("12345678-abcd-4abc-8def-1234567890ab", approval_id=None)
    assert len(transport.requests) == 1
    result = client.run_conversation("12345678-abcd-4abc-8def-1234567890ab", approval_id="APPROVAL-456")
    assert result == {}
    run_request, _ = transport.requests[1]
    assert run_request.get_method() == "POST"
    assert run_request.full_url.endswith("/api/conversations/12345678-abcd-4abc-8def-1234567890ab/run")


def test_workspace_root_rejects_traversal_components():
    with pytest.raises(ValueError, match="traversal"):
        config(workspace_root="/srv/bari/../shared")


def test_start_rejects_agent_without_llm_or_with_nonempty_tool_params():
    client = OpenHandsAgentServerClient(config(), FakeTransport([]), approval_verifier=allow_approval)
    with pytest.raises(ValueError, match="LLM model"):
        client.start_conversation(
            task_id="task-1", conversation_id="12345678-abcd-4abc-8def-1234567890ab", objective="Review a change", workspace_relative="task-1",
            agent={"kind": "Agent", "tools": [{"name": "file_editor"}]},
            approval_id="APPROVAL-123",
        )
    with pytest.raises(PermissionError, match="empty tool parameters"):
        client.start_conversation(
            task_id="task-1", conversation_id="12345678-abcd-4abc-8def-1234567890ab", objective="Review a change", workspace_relative="task-1",
            agent={"kind": "Agent", "llm": {"model": "mock/model"}, "tools": [{"name": "file_editor", "params": {"path": "/"}}]},
            approval_id="APPROVAL-123",
        )


def test_start_rejects_non_uuid_conversation_response():
    transport = FakeTransport([(201, {"id": "not-a-uuid"})])
    client = OpenHandsAgentServerClient(config(), transport, approval_verifier=allow_approval)
    with pytest.raises(OpenHandsTransportError, match="invalid ID"):
        client.start_conversation(
            task_id="task-1", conversation_id="12345678-abcd-4abc-8def-1234567890ab", objective="Review a change", workspace_relative="task-1",
            agent={"kind": "Agent", "llm": {"model": "mock/model"}, "tools": [{"name": "file_editor"}]},
            approval_id="APPROVAL-123",
        )


def test_openhands_denies_when_trusted_approval_verifier_is_missing():
    transport = FakeTransport([])
    client = OpenHandsAgentServerClient(config(), transport)
    with pytest.raises(PermissionError, match="verifier is not configured"):
        client.start_conversation(
            task_id="task-1", conversation_id="12345678-abcd-4abc-8def-1234567890ab", objective="Approved-looking but unverifiable", workspace_relative="task-1",
            agent={"kind": "Agent", "llm": {"model": "mock/model"}, "tools": [{"name": "file_editor"}]},
            approval_id="APPROVAL-123",
        )
    assert transport.requests == []


def test_openhands_final_response_is_read_only_and_uuid_scoped():
    transport = FakeTransport([(200, {"response": "Completed bounded task"})])
    client = OpenHandsAgentServerClient(config(), transport, approval_verifier=allow_approval)
    result = client.get_final_response("12345678-abcd-4abc-8def-1234567890ab")
    assert result["response"] == "Completed bounded task"
    request, _ = transport.requests[0]
    assert request.get_method() == "GET"
    assert request.full_url.endswith("/api/conversations/12345678-abcd-4abc-8def-1234567890ab/agent_final_response")


def test_openhands_start_failure_exposes_persisted_conversation_id_without_retry():
    conversation_id = "12345678-abcd-4abc-8def-1234567890ab"
    transport = FakeTransport([(201, {"id": conversation_id}), (503, {"detail": "temporary failure"})])
    client = OpenHandsAgentServerClient(config(), transport, approval_verifier=allow_approval)
    with pytest.raises(OpenHandsStartError) as error:
        client.start_conversation(
            task_id="task-1",
            conversation_id=conversation_id,
            objective="Run a bounded task",
            workspace_relative="task-1",
            agent={"kind": "Agent", "llm": {"model": "mock/model"}, "tools": [{"name": "file_editor"}]},
            approval_id="APPROVAL-123",
        )
    assert error.value.conversation_id == conversation_id
    assert len(transport.requests) == 2
    assert transport.requests[1][0].full_url.endswith(f"/api/conversations/{conversation_id}/run")


def test_openhands_transport_refuses_automatic_redirects():
    handler = _NoRedirect()
    assert handler.redirect_request(None, None, 302, "Found", {}, "https://other.example.net/") is None
