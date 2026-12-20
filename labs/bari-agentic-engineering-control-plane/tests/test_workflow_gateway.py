import io
import json

from bari_agentic_lab.adapters.workflow_intake import WorkflowIntakeService
from bari_agentic_lab.adapters.workflow_gateway import GatewayPrincipal, create_wsgi_app


def payload(capabilities=("read_workspace",), request_id="wsgi-001", objective="Review a bounded workflow request"):
    return json.dumps({
        "schema_version": "1.0",
        "request_id": request_id,
        "task_id": "wsgi-task-001",
        "objective": objective,
        "constraints": ["No production changes"],
        "requested_capabilities": list(capabilities),
    }).encode()


def invoke(app, body=None, token="valid-token", path="/v1/workflows/intake", method="POST", content_type="application/json"):
    body = payload() if body is None else body
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "CONTENT_TYPE": content_type,
        "CONTENT_LENGTH": str(len(body)),
        "HTTP_AUTHORIZATION": f"Bearer {token}" if token is not None else "",
        "wsgi.input": io.BytesIO(body),
    }
    captured = {}
    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = dict(headers)
    result = b"".join(app(environ, start_response))
    return captured, json.loads(result)


def test_gateway_accepts_authenticated_read_only_request_and_derives_tenant(tmp_path):
    service = WorkflowIntakeService(tmp_path / "gateway.sqlite")
    app = create_wsgi_app(
        service,
        lambda token: GatewayPrincipal("tenant-from-token", frozenset({"read_workspace"}))
        if token == "valid-token" else None,
    )
    response, body = invoke(app)
    assert response["status"] == "202 Accepted"
    assert body["status"] == "accepted_pending_dispatch"
    assert body["idempotency_disposition"] == "created"


def test_gateway_holds_write_request_for_bari_approval(tmp_path):
    service = WorkflowIntakeService(tmp_path / "gateway.sqlite")
    app = create_wsgi_app(
        service,
        lambda _token: GatewayPrincipal("tenant-write", frozenset({"read_workspace", "propose_changes"})),
    )
    response, body = invoke(app, payload(("propose_changes",)))
    assert response["status"] == "202 Accepted"
    assert body["status"] == "blocked_pending_approval"
    assert body["approval_required"] is True


def test_gateway_rejects_missing_invalid_or_expired_credentials(tmp_path):
    service = WorkflowIntakeService(tmp_path / "gateway.sqlite")
    app = create_wsgi_app(service, lambda _token: None)
    response, body = invoke(app, token=None)
    assert response["status"] == "401 Unauthorized"
    assert body["error"] == "bearer_authentication_required"
    response, body = invoke(app, token="expired-token")
    assert response["status"] == "401 Unauthorized"
    assert body["error"] == "invalid_or_expired_credentials"


def test_gateway_denies_capability_escalation_and_never_trusts_body_tenant(tmp_path):
    service = WorkflowIntakeService(tmp_path / "gateway.sqlite")
    app = create_wsgi_app(service, lambda _token: GatewayPrincipal("tenant-read", frozenset({"read_workspace"})))
    response, body = invoke(app, payload(("propose_changes",)))
    assert response["status"] == "403 Forbidden"
    assert body["error"] == "capability_not_authorized"
    body_with_tenant = json.loads(payload())
    body_with_tenant["tenant_id"] = "attacker-tenant"
    response, result = invoke(app, json.dumps(body_with_tenant).encode())
    assert response["status"] == "400 Bad Request"
    assert result["error"] == "invalid_workflow_request"


def test_gateway_idempotency_replays_and_conflicting_body_returns_409(tmp_path):
    service = WorkflowIntakeService(tmp_path / "gateway.sqlite")
    app = create_wsgi_app(service, lambda _token: GatewayPrincipal("tenant-a", frozenset({"read_workspace"})))
    response, first = invoke(app, payload(request_id="same-id", objective="First objective"))
    assert response["status"] == "202 Accepted"
    response, replay = invoke(app, payload(request_id="same-id", objective="First objective"))
    assert response["status"] == "200 OK"
    assert replay["idempotency_disposition"] == "replay"
    response, conflict = invoke(app, payload(request_id="same-id", objective="Different objective"))
    assert response["status"] == "409 Conflict"
    assert conflict["error"] == "idempotency_conflict"


def test_gateway_validates_route_method_media_type_and_body_size(tmp_path):
    service = WorkflowIntakeService(tmp_path / "gateway.sqlite")
    app = create_wsgi_app(service, lambda _token: GatewayPrincipal("tenant-a", frozenset({"read_workspace"})))
    response, _ = invoke(app, method="GET")
    assert response["status"] == "404 Not Found"
    response, _ = invoke(app, content_type="text/plain")
    assert response["status"] == "415 Unsupported Media Type"
    response, _ = invoke(app, body=b"x" * 16_385)
    assert response["status"] == "413 Payload Too Large"


def test_gateway_sanitizes_principal_resolver_exception(tmp_path):
    service = WorkflowIntakeService(tmp_path / "gateway.sqlite")
    def broken(_token):
        raise RuntimeError("secret identity-provider diagnostic")
    app = create_wsgi_app(service, broken)
    response, body = invoke(app)
    assert response["status"] == "401 Unauthorized"
    assert body["error"] == "invalid_or_expired_credentials"
    assert "secret" not in json.dumps(body)


def test_gateway_rejects_invalid_content_length_without_calling_resolver(tmp_path):
    service = WorkflowIntakeService(tmp_path / "gateway.sqlite")
    calls = []
    app = create_wsgi_app(service, lambda token: calls.append(token) or GatewayPrincipal("tenant-a", frozenset({"read_workspace"})))
    body = payload()
    environ = {
        "REQUEST_METHOD": "POST",
        "PATH_INFO": "/v1/workflows/intake",
        "CONTENT_TYPE": "application/json",
        "CONTENT_LENGTH": "not-a-number",
        "HTTP_AUTHORIZATION": "Bearer valid-token",
        "wsgi.input": io.BytesIO(body),
    }
    captured = {}
    response_body = b"".join(app(environ, lambda status, headers: captured.update(status=status, headers=dict(headers))))
    assert captured["status"] == "400 Bad Request"
    assert json.loads(response_body)["error"] == "invalid_content_length"
    assert calls == []
