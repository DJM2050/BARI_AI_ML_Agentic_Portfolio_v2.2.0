import json
from urllib.request import Request

import pytest

from bari_agentic_lab.adapters.a2a_client import A2AAuthenticationError, A2AHttpJsonClient, A2ATransportError
from bari_agentic_lab.adapters.a2a_correlations import SQLiteTaskCorrelationStore


def card():
    return {
        "name": "Streaming Agent",
        "version": "1.0.0",
        "securitySchemes": {"bearer": {"httpAuthSecurityScheme": {"scheme": "Bearer"}}},
        "capabilities": {"streaming": True},
        "supportedInterfaces": [{
            "url": "https://agent.example.com/a2a",
            "protocolBinding": "HTTP+JSON",
            "protocolVersion": "1.0",
        }],
    }


class JsonTransport:
    def __init__(self):
        self.requests = []
    def __call__(self, request: Request, timeout: float):
        self.requests.append(request)
        return 200, json.dumps(card()).encode()


class ClosableLines:
    def __init__(self, lines):
        self.lines = list(lines)
        self.closed = False
    def __iter__(self):
        return iter(self.lines)
    def close(self):
        self.closed = True


class StreamTransport:
    def __init__(self, lines, *, content_type="text/event-stream", status=200):
        self.lines = ClosableLines(lines)
        self.content_type = content_type
        self.status = status
        self.requests = []
    def __call__(self, request: Request, timeout: float):
        self.requests.append(request)
        return self.status, {"Content-Type": self.content_type}, self.lines


def event(value):
    return ("data: " + json.dumps(value, separators=(",", ":")) + "\n\n").encode()


def client(stream_transport, *, approval_verifier=None, store=None, card_transport=None):
    return A2AHttpJsonClient(
        "https://agent.example.com",
        lambda: "a" * 32,
        transport=card_transport or JsonTransport(),
        stream_transport=stream_transport,
        approval_verifier=approval_verifier or (lambda approval_id, action, scope: approval_id == "APPROVAL-123"),
        task_correlation_store=store,
    )


def test_stream_message_consumes_ordered_task_artifact_and_terminal_events(tmp_path):
    lines = [
        event({"task": {"id": "remote-stream-001", "status": {"state": "TASK_STATE_WORKING"}}}),
        event({"artifactUpdate": {"taskId": "remote-stream-001", "artifact": {"artifactId": "a1", "parts": [{"text": "draft"}]}}}),
        event({"statusUpdate": {"taskId": "remote-stream-001", "status": {"state": "TASK_STATE_COMPLETED"}, "final": True}}),
    ]
    stream = StreamTransport(lines)
    store = SQLiteTaskCorrelationStore(str(tmp_path / "stream-correlation.sqlite3"))
    agent = client(stream, store=store)
    agent.discover()
    events = list(agent.stream_message(
        "Review a bounded change",
        bari_task_id="bari-stream-001",
        approval_id="APPROVAL-123",
        message_id="message-stream-001",
    ))
    assert [item.kind for item in events] == ["task", "artifactUpdate", "statusUpdate"]
    assert events[-1].bari_status == "completed"
    assert events[-1].terminal is True
    assert events[0].remote_task_id == "remote-stream-001"
    assert store.resolve("remote-stream-001", "https://agent.example.com") == "bari-stream-001"
    request = stream.requests[0]
    assert request.full_url == "https://agent.example.com/a2a/message:stream"
    assert request.get_header("Accept") == "text/event-stream"
    assert request.get_header("Content-type") == "application/a2a+json"
    assert request.get_header("A2a-version") == "1.0"
    assert stream.lines.closed is True


def test_stream_message_requires_bari_approval_before_opening_stream():
    stream = StreamTransport([])
    agent = client(stream, approval_verifier=lambda *_args: False)
    agent.discover()
    with pytest.raises(PermissionError):
        list(agent.stream_message(
            "Do bounded work", bari_task_id="bari-001", approval_id="APPROVAL-123"
        ))
    assert stream.requests == []


def test_stream_message_rejects_agent_without_streaming_capability():
    value = card()
    value["capabilities"]["streaming"] = False
    class NoStreamingCardTransport:
        def __call__(self, request, timeout):
            return 200, json.dumps(value).encode()
    stream = StreamTransport([])
    agent = client(stream, card_transport=NoStreamingCardTransport())
    agent.discover()
    with pytest.raises(A2ATransportError, match="does not advertise streaming"):
        list(agent.stream_message(
            "Do bounded work", bari_task_id="bari-001", approval_id="APPROVAL-123"
        ))
    assert stream.requests == []


def test_stream_message_rejects_non_sse_content_type_and_closes_response():
    stream = StreamTransport([], content_type="application/json")
    agent = client(stream)
    agent.discover()
    with pytest.raises(A2ATransportError, match="text/event-stream"):
        list(agent.stream_message(
            "Do bounded work", bari_task_id="bari-001", approval_id="APPROVAL-123"
        ))
    assert stream.lines.closed is True


def test_stream_message_rejects_task_id_switch_and_closes_response():
    stream = StreamTransport([
        event({"task": {"id": "remote-1", "status": {"state": "TASK_STATE_WORKING"}}}),
        event({"statusUpdate": {"taskId": "remote-2", "status": {"state": "TASK_STATE_COMPLETED"}}}),
    ])
    agent = client(stream)
    agent.discover()
    with pytest.raises(A2ATransportError, match="event validation"):
        list(agent.stream_message(
            "Do bounded work", bari_task_id="bari-001", approval_id="APPROVAL-123"
        ))
    assert stream.lines.closed is True


def test_stream_message_reports_incomplete_stream_for_polling_recovery():
    stream = StreamTransport([
        event({"task": {"id": "remote-1", "status": {"state": "TASK_STATE_WORKING"}}}),
    ])
    agent = client(stream)
    agent.discover()
    with pytest.raises(A2ATransportError, match="closed before"):
        list(agent.stream_message(
            "Do bounded work", bari_task_id="bari-001", approval_id="APPROVAL-123"
        ))
    assert stream.lines.closed is True


def test_stream_message_stops_on_auth_required_and_preserves_local_hold():
    stream = StreamTransport([
        event({"task": {"id": "remote-1", "status": {"state": "TASK_STATE_AUTH_REQUIRED"}}}),
        event({"statusUpdate": {"taskId": "remote-1", "status": {"state": "TASK_STATE_COMPLETED"}}}),
    ])
    agent = client(stream)
    agent.discover()
    events = list(agent.stream_message(
        "Do bounded work", bari_task_id="bari-001", approval_id="APPROVAL-123"
    ))
    assert len(events) == 1
    assert events[0].bari_status == "blocked_pending_approval"
    assert events[0].requires_local_authorization is True
    assert stream.lines.closed is True


def test_stream_message_rejects_duplicate_json_keys_in_sse_payload():
    stream = StreamTransport([
        b'data: {"task":{"id":"remote-1","status":{"state":"TASK_STATE_WORKING"}},"task":{}}\n\n',
    ])
    agent = client(stream)
    agent.discover()
    with pytest.raises(A2ATransportError, match="event validation"):
        list(agent.stream_message(
            "Do bounded work", bari_task_id="bari-001", approval_id="APPROVAL-123"
        ))


def test_stream_message_requires_valid_bearer_token():
    stream = StreamTransport([])
    agent = A2AHttpJsonClient(
        "https://agent.example.com", lambda: "",
        transport=JsonTransport(), stream_transport=stream,
        approval_verifier=lambda *_args: True,
    )
    agent.discover()
    with pytest.raises(A2AAuthenticationError, match="token provider"):
        list(agent.stream_message(
            "Do bounded work", bari_task_id="bari-001", approval_id="APPROVAL-123"
        ))
    assert stream.requests == []


def test_stream_message_accepts_single_message_response():
    stream = StreamTransport([
        event({"message": {"messageId": "response-message-001", "role": "ROLE_AGENT", "parts": [{"text": "Summary"}]}})
    ])
    agent = client(stream)
    agent.discover()
    events = list(agent.stream_message(
        "Return a short summary", bari_task_id="bari-message-001", approval_id="APPROVAL-123"
    ))
    assert len(events) == 1
    assert events[0].kind == "message"
    assert events[0].remote_task_id is None
    assert events[0].terminal is True


def test_stream_message_accepts_terminal_initial_task_event():
    stream = StreamTransport([
        event({"task": {"id": "remote-complete-001", "status": {"state": "TASK_STATE_COMPLETED"}}})
    ])
    agent = client(stream)
    agent.discover()
    events = list(agent.stream_message(
        "Run a bounded read-only task", bari_task_id="bari-complete-001", approval_id="APPROVAL-123"
    ))
    assert len(events) == 1
    assert events[0].bari_status == "completed"
    assert events[0].terminal is True


def test_stream_message_stops_on_final_input_required_status_update():
    stream = StreamTransport([
        event({"task": {"id": "remote-input-001", "status": {"state": "TASK_STATE_WORKING"}}}),
        event({"statusUpdate": {
            "taskId": "remote-input-001",
            "status": {"state": "TASK_STATE_INPUT_REQUIRED"},
            "final": True,
        }}),
        event({"statusUpdate": {"taskId": "remote-input-001", "status": {"state": "TASK_STATE_COMPLETED"}}}),
    ])
    agent = client(stream)
    agent.discover()
    events = list(agent.stream_message(
        "Review the proposal", bari_task_id="bari-input-001", approval_id="APPROVAL-123"
    ))
    assert len(events) == 2
    assert events[-1].bari_status == "needs_input"
    assert events[-1].terminal is True
