import json
from urllib.request import Request

import pytest

from bari_agentic_lab.adapters.a2a_client import (
    _NoRedirect,
    A2AAuthenticationError,
    A2AHttpJsonClient,
    A2ATransportError,
)
from bari_agentic_lab.adapters.a2a_correlations import SQLiteTaskCorrelationStore


def card(url="https://agent.example.com/a2a"):
    return {
        "name": "Example Agent",
        "description": "Mock agent",
        "version": "1.0.0",
        "securitySchemes": {"bearerAuth": {"httpAuthSecurityScheme": {"scheme": "Bearer"}}},
        "supportedInterfaces": [{
            "url": url,
            "protocolBinding": "HTTP+JSON",
            "protocolVersion": "1.0",
        }],
    }


class FakeTransport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, request: Request, timeout: float):
        self.requests.append((request, timeout))
        status, body = self.responses.pop(0)
        return status, json.dumps(body).encode()


def allow_approval(approval_id, action, scope):
    return approval_id.startswith("APPROVAL-") and bool(action) and bool(scope)


def make_client(transport):
    return A2AHttpJsonClient("https://agent.example.com", lambda: "a" * 32, transport=transport, approval_verifier=allow_approval)


def test_discovery_uses_well_known_agent_card_and_version_header():
    transport = FakeTransport([(200, card())])
    client = make_client(transport)
    result = client.discover()
    assert result["name"] == "Example Agent"
    assert client.agent_card_signature_status == "unsigned"
    request, _ = transport.requests[0]
    assert request.full_url == "https://agent.example.com/.well-known/agent-card.json"
    assert request.get_header("A2a-version") == "1.0"
    assert request.get_header("Authorization") is None


def test_send_message_requires_bari_approval_before_post():
    transport = FakeTransport([(200, card())])
    client = make_client(transport)
    client.discover()
    with pytest.raises(PermissionError, match="approval reference"):
        client.send_message("Do bounded work", bari_task_id="bari-001", approval_id=None)
    assert len(transport.requests) == 1


def test_send_message_posts_a2a_1_0_and_validates_task_state():
    task = {
        "id": "remote-task-001",
        "contextId": "ctx-001",
        "status": {"state": "TASK_STATE_WORKING"},
    }
    transport = FakeTransport([(200, card()), (200, {"task": task})])
    client = make_client(transport)
    client.discover()
    result = client.send_message(
        "Review a bounded change",
        bari_task_id="bari-001",
        approval_id="APPROVAL-123",
        message_id="bari-msg-001",
    )
    assert result["kind"] == "task"
    request, _ = transport.requests[1]
    assert request.get_method() == "POST"
    assert request.get_header("A2a-version") == "1.0"
    assert request.get_header("Content-type") == "application/json"
    assert request.get_header("Authorization") == "Bearer " + "a" * 32
    payload = json.loads(request.data)
    assert payload["message"]["messageId"] == "bari-msg-001"
    assert payload["message"]["role"] == "ROLE_USER"
    assert payload["message"]["metadata"]["bari/taskId"] == "bari-001"
    assert payload["message"]["parts"][0]["text"] == "Review a bounded change"
    assert "APPROVAL-123" not in request.data.decode()


def test_agent_card_rejects_wrong_protocol_and_cross_origin_interface():
    wrong = card()
    wrong["supportedInterfaces"][0]["protocolVersion"] = "0.3"
    client = make_client(FakeTransport([(200, wrong)]))
    with pytest.raises(A2ATransportError, match=r"HTTP\+JSON"):
        client.discover()
    cross = card("https://attacker.example.net/a2a")
    client = make_client(FakeTransport([(200, cross)]))
    with pytest.raises(A2ATransportError, match="trusted agent origin"):
        client.discover()


def test_agent_card_requires_declared_authentication_scheme():
    unauthenticated = card()
    unauthenticated.pop("securitySchemes")
    client = make_client(FakeTransport([(200, unauthenticated)]))
    with pytest.raises(A2ATransportError, match="Bearer, OAuth2 or OpenID Connect"):
        client.discover()


def test_task_polling_maps_auth_required_to_local_hold():
    task = {
        "id": "remote-task-002",
        "status": {"state": "TASK_STATE_AUTH_REQUIRED"},
    }
    transport = FakeTransport([(200, card()), (200, {"task": task})])
    client = make_client(transport)
    client.discover()
    result = client.get_task("remote-task-002")
    assert result["bari_status"] == "blocked_pending_approval"
    assert result["requires_local_authorization"] is True


def test_authentication_failure_is_sanitized():
    transport = FakeTransport([(401, {"detail": "secret token rejected"})])
    client = make_client(transport)
    with pytest.raises(A2AAuthenticationError) as error:
        client.discover()
    assert "secret token rejected" not in str(error.value)


def test_agent_origin_must_be_https_origin():
    with pytest.raises(ValueError):
        A2AHttpJsonClient("http://agent.example.com", lambda: "a" * 32)



def test_agent_card_rejects_non_bearer_authentication_scheme():
    api_key_card = card()
    api_key_card["securitySchemes"] = {
        "apiKey": {"apiKeySecurityScheme": {"location": "header", "name": "X-API-Key"}}
    }
    client = make_client(FakeTransport([(200, api_key_card)]))
    with pytest.raises(A2ATransportError, match="Bearer, OAuth2 or OpenID Connect"):
        client.discover()


def test_rejects_invalid_timeout():
    with pytest.raises(ValueError, match="timeout_seconds"):
        A2AHttpJsonClient("https://agent.example.com", lambda: "a" * 32, timeout_seconds=0)


def test_message_id_can_be_reused_by_durable_caller_and_is_validated():
    task = {"id": "remote-task-003", "status": {"state": "TASK_STATE_SUBMITTED"}}
    transport = FakeTransport([(200, card()), (200, {"task": task})])
    client = make_client(transport)
    client.discover()
    client.send_message(
        "Submit a bounded task",
        bari_task_id="bari-003",
        approval_id="APPROVAL-123",
        message_id="stable-message-003",
    )
    payload = json.loads(transport.requests[1][0].data)
    assert payload["message"]["messageId"] == "stable-message-003"
    with pytest.raises(ValueError, match="message_id"):
        client.send_message(
            "Invalid message ID",
            bari_task_id="bari-003",
            approval_id="APPROVAL-123",
            message_id="bad id with spaces",
        )


def test_agent_card_accepts_protocol_openid_connect_security_scheme():
    oidc_card = card()
    oidc_card["securitySchemes"] = {
        "oidc": {"openIdConnectSecurityScheme": {"openIdConnectUrl": "https://idp.example.com/.well-known/openid-configuration"}}
    }
    client = make_client(FakeTransport([(200, oidc_card)]))
    assert client.discover()["name"] == "Example Agent"


def test_a2a_denies_when_approval_verifier_is_missing():
    transport = FakeTransport([(200, card())])
    client = A2AHttpJsonClient("https://agent.example.com", lambda: "a" * 32, transport=transport)
    client.discover()
    with pytest.raises(PermissionError, match="verifier is not configured"):
        client.send_message("Delegate without trusted approval", bari_task_id="bari-999", approval_id="APPROVAL-123")
    assert len(transport.requests) == 1


def test_a2a_agent_origin_rejects_path_prefix():
    with pytest.raises(ValueError, match="without a path"):
        A2AHttpJsonClient("https://agent.example.com/a2a", lambda: "a" * 32)


def test_a2a_transport_refuses_automatic_redirects():
    handler = _NoRedirect()
    assert handler.redirect_request(None, None, 302, "Found", {}, "https://other.example.net/") is None


def test_send_message_binds_remote_task_to_bari_task_id():
    task = {
        "id": "remote-task-010",
        "status": {"state": "TASK_STATE_SUBMITTED"},
        "metadata": {"bari/taskId": "bari-010"},
    }
    polled = {
        "id": "remote-task-010",
        "status": {"state": "TASK_STATE_WORKING"},
    }
    client = make_client(FakeTransport([(200, card()), (200, {"task": task}), (200, {"task": polled})]))
    client.discover()
    submitted = client.send_message(
        "Run bounded work",
        bari_task_id="bari-010",
        approval_id="APPROVAL-123",
        message_id="message-010",
    )
    assert submitted["bari_task_id"] == "bari-010"
    observed = client.get_task("remote-task-010")
    assert observed["bari_task_id"] == "bari-010"
    assert observed["bari_status"] == "running"
    assert observed["terminal"] is False


def test_task_polling_rejects_cross_task_correlation():
    remote = {
        "id": "remote-task-011",
        "status": {"state": "TASK_STATE_COMPLETED"},
        "metadata": {"bari/taskId": "bari-other"},
    }
    client = make_client(FakeTransport([(200, card()), (200, {"task": remote})]))
    client.discover()
    with pytest.raises(PermissionError, match="correlation"):
        client.get_task("remote-task-011", expected_bari_task_id="bari-011")


def test_task_polling_rejects_remote_task_id_mismatch():
    remote = {"id": "somebody-elses-task", "status": {"state": "TASK_STATE_WORKING"}}
    client = make_client(FakeTransport([(200, card()), (200, {"task": remote})]))
    client.discover()
    with pytest.raises(A2ATransportError, match="identity"):
        client.get_task("remote-task-012", expected_bari_task_id="bari-012")


def test_task_polling_rejects_malformed_status_shape():
    remote = {"id": "remote-task-013", "status": "TASK_STATE_WORKING"}
    client = make_client(FakeTransport([(200, card()), (200, {"task": remote})]))
    client.discover()
    with pytest.raises(A2ATransportError, match="malformed"):
        client.get_task("remote-task-013", expected_bari_task_id="bari-013")


def test_task_polling_validates_persisted_correlation_argument():
    client = make_client(FakeTransport([(200, card())]))
    client.discover()
    with pytest.raises(ValueError, match="expected_bari_task_id"):
        client.get_task("remote-task-014", expected_bari_task_id="bad id")

def test_client_persists_remote_task_correlation_for_restart_polling(tmp_path):
    database = str(tmp_path / "correlations.sqlite3")
    store = SQLiteTaskCorrelationStore(database)
    store.bind("remote-persisted", "bari-persisted", "https://agent.example.com")
    transport = FakeTransport([
        (200, card()),
        (200, {"task": {"id": "remote-persisted", "status": {"state": "TASK_STATE_COMPLETED"}}}),
    ])
    client = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "a" * 32,
        transport=transport, approval_verifier=allow_approval,
        task_correlation_store=SQLiteTaskCorrelationStore(database),
    )
    client.discover()
    result = client.get_task("remote-persisted")
    assert result["bari_task_id"] == "bari-persisted"
    assert result["bari_status"] == "completed"


def test_client_durably_binds_task_after_submission(tmp_path):
    database = str(tmp_path / "correlations.sqlite3")
    store = SQLiteTaskCorrelationStore(database)
    task = {"id": "remote-new", "status": {"state": "TASK_STATE_SUBMITTED"}}
    transport = FakeTransport([(200, card()), (200, {"task": task})])
    client = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "a" * 32,
        transport=transport, approval_verifier=allow_approval,
        task_correlation_store=store,
    )
    client.discover()
    client.send_message("bounded task", bari_task_id="bari-new", approval_id="APPROVAL-123")
    assert SQLiteTaskCorrelationStore(database).resolve("remote-new", "https://agent.example.com") == "bari-new"


def test_client_denies_poll_when_durable_correlation_disagrees(tmp_path):
    database = str(tmp_path / "correlations.sqlite3")
    store = SQLiteTaskCorrelationStore(database)
    store.bind("remote-persisted", "bari-owner", "https://agent.example.com")
    transport = FakeTransport([(200, card())])
    client = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "a" * 32,
        transport=transport, approval_verifier=allow_approval,
        task_correlation_store=store,
    )
    client.discover()
    with pytest.raises(PermissionError, match="expected BARI task"):
        client.get_task("remote-persisted", expected_bari_task_id="bari-other")
    assert len(transport.requests) == 1


def signed_card():
    value = card()
    value["signatures"] = [{
        "protected": "eyJhbGciOiJFUzI1NiIsInR5cCI6IkpPU0UiLCJraWQiOiJ0ZXN0LWtleSJ9",
        "signature": "c2lnbmF0dXJl",
    }]
    return value


def test_signed_agent_card_requires_and_uses_trusted_verifier():
    transport = FakeTransport([(200, signed_card())])
    verified_cards = []
    def verify_card(origin, value):
        verified_cards.append((origin, value))
        return True
    client = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "a" * 32,
        transport=transport,
        agent_card_signature_verifier=verify_card,
    )
    client.discover()
    assert client.agent_card_signature_status == "verified"
    assert verified_cards[0][0] == "https://agent.example.com"
    assert verified_cards[0][1]["name"] == "Example Agent"


def test_signed_agent_card_fails_closed_without_verifier():
    client = make_client(FakeTransport([(200, signed_card())]))
    with pytest.raises(A2ATransportError, match="no trusted JWS verifier"):
        client.discover()
    assert client.agent_card_signature_status == "not_discovered"


def test_signed_agent_card_fails_closed_when_verifier_rejects_signature():
    client = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "a" * 32,
        transport=FakeTransport([(200, signed_card())]),
        agent_card_signature_verifier=lambda _origin, _card: False,
    )
    with pytest.raises(A2ATransportError, match="not trusted"):
        client.discover()


def test_signed_agent_card_verifier_exception_fails_closed():
    def broken(_origin, _card):
        raise RuntimeError("private key resolver detail")
    client = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "a" * 32,
        transport=FakeTransport([(200, signed_card())]),
        agent_card_signature_verifier=broken,
    )
    with pytest.raises(A2ATransportError, match="verification failed"):
        client.discover()


def test_local_policy_can_require_signed_agent_cards():
    client = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "a" * 32,
        transport=FakeTransport([(200, card())]),
        require_signed_agent_card=True,
    )
    with pytest.raises(A2ATransportError, match="signature is required"):
        client.discover()


def test_agent_card_rejects_malformed_signature_shape():
    value = card()
    value["signatures"] = [{"protected": "header-without-signature"}]
    client = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "a" * 32,
        transport=FakeTransport([(200, value)]),
        agent_card_signature_verifier=lambda _origin, _card: True,
    )
    with pytest.raises(A2ATransportError, match="invalid JWS shape"):
        client.discover()


def test_require_signed_agent_card_flag_must_be_boolean():
    with pytest.raises(ValueError, match="boolean"):
        A2AHttpJsonClient(
            "https://agent.example.com", lambda: "a" * 32,
            require_signed_agent_card="yes",
        )


def test_agent_card_verifier_requires_literal_true_not_truthy_value():
    client = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "a" * 32,
        transport=FakeTransport([(200, signed_card())]),
        agent_card_signature_verifier=lambda _origin, _card: 1,
    )
    with pytest.raises(A2ATransportError, match="not trusted"):
        client.discover()


def test_agent_card_rejects_explicit_null_signatures_field():
    value = card()
    value["signatures"] = None
    client = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "a" * 32,
        transport=FakeTransport([(200, value)]),
        agent_card_signature_verifier=lambda _origin, _card: True,
    )
    with pytest.raises(A2ATransportError, match="invalid JWS shape"):
        client.discover()


@pytest.mark.parametrize(
    "raw",
    [
        b'{"name":"Trusted Agent","name":"Attacker Agent"}',
        b'{"name":"Agent","numeric_claim":NaN}',
        b'{"name":"Agent","numeric_claim":Infinity}',
    ],
)
def test_a2a_client_rejects_ambiguous_or_nonfinite_json(raw):
    class RawTransport:
        def __call__(self, request, timeout):
            return 200, raw
    client = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "a" * 32,
        transport=RawTransport(),
    )
    with pytest.raises(A2ATransportError, match="strict JSON"):
        client.discover()
