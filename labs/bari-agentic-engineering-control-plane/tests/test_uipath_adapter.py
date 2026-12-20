import json
from urllib.request import Request

import pytest

from bari_agentic_lab.adapters.uipath import (
    _NoRedirect,
    UiPathAuthenticationError,
    UiPathConfig,
    UiPathHTTPError,
    UiPathOrchestratorClient,
)


def allow_approval(approval_id, action, scope):
    return approval_id.startswith("APPROVAL-") and bool(action) and bool(scope)


def cfg():
    return UiPathConfig(
        "https://cloud.uipath.com/org/tenant/orchestrator_",
        organization_unit_id="12345",
    )


class FakeTransport:
    def __init__(self, status=201, body=None):
        self.status = status
        self.body = body or {"Id": 42, "Status": "New"}
        self.requests = []

    def __call__(self, request: Request, timeout: float):
        self.requests.append((request, timeout))
        return self.status, json.dumps(self.body).encode()


def call(client, approval="APPROVAL-123"):
    return client.add_queue_item(
        queue_name="BARI-Review",
        reference="bari-task-001",
        specific_content={"taskId": "task-001", "risk": "write", "approved": True},
        approval_id=approval,
    )


def test_queue_submission_requires_bari_approval_before_network_call():
    transport = FakeTransport()
    client = UiPathOrchestratorClient(cfg(), lambda: "t" * 32, transport, approval_verifier=allow_approval)
    with pytest.raises(PermissionError, match="approval reference"):
        call(client, None)
    assert transport.requests == []


def test_queue_submission_uses_bearer_token_folder_and_idempotency_reference():
    transport = FakeTransport()
    client = UiPathOrchestratorClient(cfg(), lambda: "t" * 32, transport, approval_verifier=allow_approval)
    result = call(client)
    assert result["Id"] == 42
    request, timeout = transport.requests[0]
    assert request.get_method() == "POST"
    assert request.get_header("Authorization") == "Bearer " + "t" * 32
    assert request.get_header("X-uipath-organizationunitid") == "12345"
    payload = json.loads(request.data)
    assert payload["itemData"]["Reference"] == "bari-task-001"
    assert payload["itemData"]["SpecificContent"]["taskId"] == "task-001"
    assert timeout == 10


def test_invalid_payload_and_non_primitive_content_are_rejected():
    client = UiPathOrchestratorClient(cfg(), lambda: "t" * 32, FakeTransport(), approval_verifier=allow_approval)
    with pytest.raises(ValueError):
        client.add_queue_item(
            queue_name="bad/name", reference="ref-001",
            specific_content={"x": "y"}, approval_id="APPROVAL-123",
        )
    with pytest.raises(ValueError, match="primitive"):
        client.add_queue_item(
            queue_name="BARI", reference="ref-001",
            specific_content={"nested": {"not": "primitive"}},
            approval_id="APPROVAL-123",
        )


def test_authentication_and_http_errors_are_sanitized():
    transport = FakeTransport(status=401, body={"detail": "secret"})
    client = UiPathOrchestratorClient(cfg(), lambda: "t" * 32, transport, approval_verifier=allow_approval)
    with pytest.raises(UiPathAuthenticationError) as error:
        call(client)
    assert "secret" not in str(error.value)
    transport = FakeTransport(status=503)
    client = UiPathOrchestratorClient(cfg(), lambda: "t" * 32, transport, approval_verifier=allow_approval)
    with pytest.raises(UiPathHTTPError) as error:
        call(client)
    assert error.value.status == 503


def test_token_is_injected_and_never_returned_in_result_or_client_repr():
    transport = FakeTransport()
    secret = "x" * 40
    client = UiPathOrchestratorClient(cfg(), lambda: secret, transport, approval_verifier=allow_approval)
    result = call(client)
    assert secret not in repr(result)
    assert secret not in repr(client)


def test_requires_https_and_valid_folder_id():
    with pytest.raises(ValueError):
        UiPathConfig("http://cloud.uipath.com/org/tenant/orchestrator_", "123")
    with pytest.raises(ValueError):
        UiPathConfig("https://cloud.uipath.com/org/tenant/orchestrator_", "folder")


def test_uipath_denies_when_approval_verifier_is_missing():
    transport = FakeTransport()
    client = UiPathOrchestratorClient(cfg(), lambda: "t" * 32, transport)
    with pytest.raises(PermissionError, match="verifier is not configured"):
        call(client)
    assert transport.requests == []


def test_uipath_queue_status_polling_is_read_only_and_folder_scoped():
    transport = FakeTransport(status=200, body={"Id": 42, "Status": "Successful"})
    client = UiPathOrchestratorClient(cfg(), lambda: "t" * 32, transport, approval_verifier=allow_approval)
    result = client.get_queue_item(42)
    assert result["Status"] == "Successful"
    request, _ = transport.requests[0]
    assert request.get_method() == "GET"
    assert request.full_url.endswith("/odata/QueueItems(42)")
    assert request.get_header("X-uipath-organizationunitid") == "12345"


def test_uipath_queue_status_polling_validates_id_without_approval():
    transport = FakeTransport()
    client = UiPathOrchestratorClient(cfg(), lambda: "t" * 32, transport)
    with pytest.raises(ValueError):
        client.get_queue_item(0)
    assert transport.requests == []


def test_uipath_transport_refuses_automatic_redirects():
    handler = _NoRedirect()
    assert handler.redirect_request(None, None, 302, "Found", {}, "https://other.example.net/") is None
