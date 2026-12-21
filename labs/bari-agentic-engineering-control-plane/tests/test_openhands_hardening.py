import json
from urllib.request import Request

import pytest

from bari_agentic_lab.adapters.openhands_client import (
    OpenHandsAgentServerClient,
    OpenHandsConfig,
    OpenHandsStartError,
    OpenHandsTransportError,
    _NoRedirect,
)


CONVERSATION_ID = "12345678-abcd-4abc-8def-1234567890ab"


def approve(approval_id, action, scope):
    return approval_id == "APPROVAL-123" and action.startswith("openhands.") and bool(scope)


class FakeTransport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, request: Request, timeout: float):
        self.requests.append(request)
        return self.responses.pop(0)


def client(transport, **overrides):
    config = OpenHandsConfig(
        base_url="http://127.0.0.1:8000",
        session_api_key="s" * 32,
        workspace_root="/srv/bari/workspaces",
        **overrides,
    )
    return OpenHandsAgentServerClient(config, transport, approval_verifier=approve)


def start_args(**overrides):
    values = {
        "task_id": "task-09",
        "conversation_id": CONVERSATION_ID,
        "objective": "Prepare a bounded documentation proposal",
        "workspace_relative": "task-09",
        "agent": {
            "kind": "Agent",
            "llm": {"model": "mock-provider/mock-model"},
            "tools": [{"name": "file_editor"}],
        },
        "approval_id": "APPROVAL-123",
    }
    values.update(overrides)
    return values


def response(status, body):
    return status, json.dumps(body).encode("utf-8")


def test_conversation_id_mismatch_stops_before_run_trigger():
    transport = FakeTransport([response(201, {"id": "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"})])
    with pytest.raises(OpenHandsTransportError, match="different from the persisted"):
        client(transport).start_conversation(**start_args())
    assert len(transport.requests) == 1


def test_failed_run_trigger_is_reported_without_retry():
    transport = FakeTransport([
        response(201, {"id": CONVERSATION_ID}),
        response(503, {"detail": "sensitive upstream detail"}),
    ])
    with pytest.raises(OpenHandsStartError) as error:
        client(transport).start_conversation(**start_args())
    assert error.value.conversation_id == CONVERSATION_ID
    assert "sensitive upstream detail" not in str(error.value)
    assert len(transport.requests) == 2


def test_oversized_response_is_rejected_before_json_parsing():
    class OversizedTransport:
        def __call__(self, request, timeout):
            return 200, b"x" * 1025

    cfg = OpenHandsConfig(
        base_url="http://127.0.0.1:8000",
        session_api_key="s" * 32,
        workspace_root="/srv/bari/workspaces",
        max_response_bytes=1024,
    )
    instance = OpenHandsAgentServerClient(cfg, OversizedTransport(), approval_verifier=approve)
    with pytest.raises(OpenHandsTransportError, match="size limit"):
        instance.health()


def test_invalid_json_response_is_sanitized():
    class InvalidJsonTransport:
        def __call__(self, request, timeout):
            return 200, b"not-json"

    with pytest.raises(OpenHandsTransportError, match="invalid JSON"):
        client(InvalidJsonTransport()).health()


def test_run_conversation_requires_exact_bari_approval_before_post():
    transport = FakeTransport([])
    instance = client(transport)
    with pytest.raises(PermissionError):
        instance.run_conversation(CONVERSATION_ID, approval_id=None)
    assert transport.requests == []


def test_redirects_are_never_followed():
    handler = _NoRedirect()
    assert handler.redirect_request(
        None, None, 302, "Found", {}, "https://other.example.net/api/conversations"
    ) is None
