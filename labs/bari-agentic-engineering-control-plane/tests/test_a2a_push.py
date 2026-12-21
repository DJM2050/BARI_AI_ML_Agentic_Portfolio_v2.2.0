import json

import pytest

from bari_agentic_lab.adapters.a2a_callbacks import SQLiteCallbackReplayStore
from bari_agentic_lab.adapters.a2a_push import (
    A2APushVerificationError,
    verify_a2a_push_notification,
)

TOKEN = "t" * 40
NOW = 1_800_000_000


def task_event(**overrides):
    task = {
        "id": "remote-001",
        "status": {"state": "TASK_STATE_WORKING"},
        "metadata": {"bari/taskId": "bari-001"},
    }
    task.update(overrides)
    return json.dumps({"task": task}, separators=(",", ":")).encode()


def verify(body=None, *, store=None, authorization=None, content_type="application/a2a+json"):
    return verify_a2a_push_notification(
        task_event() if body is None else body,
        authorization_header=f"Bearer {TOKEN}" if authorization is None else authorization,
        content_type=content_type,
        expected_bearer_token=TOKEN,
        replay_store=SQLiteCallbackReplayStore(str(store)) if isinstance(store, str) else store,
        expected_remote_task_id="remote-001",
        expected_bari_task_id="bari-001",
        now=NOW,
    )


def test_valid_standard_a2a_task_push_is_authenticated_and_correlated(tmp_path):
    result = verify(store=str(tmp_path / "replay.sqlite3"))
    assert result.event.kind == "task"
    assert result.event.remote_task_id == "remote-001"
    assert result.event.bari_task_id == "bari-001"
    assert result.event.bari_status == "running"
    assert result.event_id.startswith("push-")


def test_push_requires_bearer_authentication(tmp_path):
    with pytest.raises(A2APushVerificationError, match="Bearer"):
        verify(store=str(tmp_path / "replay.sqlite3"), authorization="Basic abc")


def test_push_rejects_invalid_bearer_token(tmp_path):
    with pytest.raises(A2APushVerificationError, match="authentication failed"):
        verify(store=str(tmp_path / "replay.sqlite3"), authorization="Bearer " + "x" * 40)


def test_push_requires_a2a_json_content_type(tmp_path):
    with pytest.raises(A2APushVerificationError, match="content type"):
        verify(store=str(tmp_path / "replay.sqlite3"), content_type="application/json")


def test_push_rejects_task_id_mismatch(tmp_path):
    body = task_event(id="remote-other")
    with pytest.raises(A2APushVerificationError, match="correlated"):
        verify(body, store=str(tmp_path / "replay.sqlite3"))


def test_push_rejects_bari_task_correlation_mismatch(tmp_path):
    body = task_event(metadata={"bari/taskId": "bari-other"})
    with pytest.raises(A2APushVerificationError, match="correlated"):
        verify(body, store=str(tmp_path / "replay.sqlite3"))


def test_push_duplicate_delivery_is_rejected_across_store_instances(tmp_path):
    database = str(tmp_path / "replay.sqlite3")
    verify(store=database)
    with pytest.raises(A2APushVerificationError, match="already processed"):
        verify(store=database)


def test_push_rejects_unbound_message_event(tmp_path):
    body = json.dumps({"message": {"messageId": "msg-1"}}).encode()
    with pytest.raises(A2APushVerificationError, match="cannot be bound"):
        verify(body, store=str(tmp_path / "replay.sqlite3"))


def test_push_rejects_multiple_stream_response_variants(tmp_path):
    body = json.dumps({
        "task": {"id": "remote-001", "status": {"state": "TASK_STATE_WORKING"}},
        "message": {"messageId": "msg-1"},
    }).encode()
    with pytest.raises(A2APushVerificationError, match="correlated"):
        verify(body, store=str(tmp_path / "replay.sqlite3"))


def test_push_rejects_duplicate_json_keys(tmp_path):
    body = b'{"task":{"id":"remote-001","id":"remote-evil","status":{"state":"TASK_STATE_WORKING"}}}'
    with pytest.raises(A2APushVerificationError, match="correlated"):
        verify(body, store=str(tmp_path / "replay.sqlite3"))


def test_push_rejects_undersized_expected_secret(tmp_path):
    with pytest.raises(A2APushVerificationError, match="securely"):
        verify_a2a_push_notification(
            task_event(), authorization_header="Bearer short",
            content_type="application/a2a+json", expected_bearer_token="short",
            replay_store=SQLiteCallbackReplayStore(str(tmp_path / "replay.sqlite3")),
            expected_remote_task_id="remote-001", expected_bari_task_id="bari-001",
        )


def test_push_authorization_required_state_remains_local_hold(tmp_path):
    body = task_event(status={"state": "TASK_STATE_AUTH_REQUIRED"})
    result = verify(body, store=str(tmp_path / "replay.sqlite3"))
    assert result.event.requires_local_authorization is True
    assert result.event.bari_status == "blocked_pending_approval"


def test_push_rejects_non_ascii_authorization_header(tmp_path):
    with pytest.raises(A2APushVerificationError, match="missing or malformed"):
        verify(store=str(tmp_path / "replay.sqlite3"), authorization="Bearer " + "é" * 40)


def test_push_rejects_non_ascii_configured_bearer_secret(tmp_path):
    with pytest.raises(A2APushVerificationError, match="securely"):
        verify_a2a_push_notification(
            task_event(), authorization_header="Bearer " + TOKEN,
            content_type="application/a2a+json", expected_bearer_token="é" * 40,
            replay_store=SQLiteCallbackReplayStore(str(tmp_path / "replay.sqlite3")),
            expected_remote_task_id="remote-001", expected_bari_task_id="bari-001",
        )


def test_push_replay_identity_ignores_json_whitespace_and_key_order(tmp_path):
    database = str(tmp_path / "replay.sqlite3")
    first = task_event()
    reordered = (b'{ "task" : { "metadata" : { "bari/taskId" : "bari-001" }, '
                 b'"status" : { "state" : "TASK_STATE_WORKING" }, "id" : "remote-001" } }')
    verify(first, store=database)
    with pytest.raises(A2APushVerificationError, match="already processed"):
        verify(reordered, store=database)


def test_push_accepts_message_only_when_task_id_is_explicit(tmp_path):
    body = json.dumps({
        "message": {"messageId": "msg-1", "taskId": "remote-001", "role": "agent", "parts": []}
    }).encode()
    result = verify(body, store=str(tmp_path / "replay.sqlite3"))
    assert result.event.kind == "message"
    assert result.event.remote_task_id == "remote-001"


def test_push_accepts_correlated_status_update(tmp_path):
    body = json.dumps({
        "statusUpdate": {
            "taskId": "remote-001",
            "status": {"state": "TASK_STATE_COMPLETED"},
            "final": True,
        }
    }).encode()
    result = verify(body, store=str(tmp_path / "replay.sqlite3"))
    assert result.event.kind == "statusUpdate"
    assert result.event.terminal is True
    assert result.event.bari_status == "completed"


def test_push_accepts_correlated_artifact_update(tmp_path):
    body = json.dumps({
        "artifactUpdate": {
            "taskId": "remote-001",
            "artifact": {"artifactId": "artifact-1", "parts": []},
        }
    }).encode()
    result = verify(body, store=str(tmp_path / "replay.sqlite3"))
    assert result.event.kind == "artifactUpdate"
    assert result.event.remote_task_id == "remote-001"


def test_push_rejects_message_without_explicit_task_binding(tmp_path):
    body = json.dumps({"message": {"messageId": "msg-1", "role": "agent", "parts": []}}).encode()
    with pytest.raises(A2APushVerificationError, match="message cannot be bound"):
        verify(body, store=str(tmp_path / "replay.sqlite3"))
