import json
import pytest
from bari_agentic_lab.adapters.a2a_callbacks import (
    CallbackVerificationError, SQLiteCallbackReplayStore, callback_signature, verify_bari_a2a_callback,
)

SECRET = b"s" * 32
NOW = 1_800_000_000

class MemoryReplayStore:
    def __init__(self):
        self.claimed = set()
    def claim(self, event_id, expires_at):
        if event_id in self.claimed:
            return False
        self.claimed.add(event_id)
        return True

def envelope(**overrides):
    payload = {"schema_version":"1.0","event_id":"evt-001","task_id":"remote-001",
               "bari_task_id":"bari-001","state":"TASK_STATE_WORKING"}
    payload.update(overrides)
    return json.dumps(payload, separators=(",", ":")).encode()

def verify(body=None, *, store=None, timestamp=None, signature=None):
    body = envelope() if body is None else body
    timestamp = str(NOW) if timestamp is None else timestamp
    return verify_bari_a2a_callback(
        body, timestamp_header=timestamp,
        signature_header=callback_signature(SECRET, timestamp, body) if signature is None else signature,
        secret=SECRET, replay_store=MemoryReplayStore() if store is None else store,
        expected_remote_task_id="remote-001", expected_bari_task_id="bari-001", now=NOW,
    )

def test_valid_callback_verifies_and_maps_state():
    result = verify()
    assert result.event_id == "evt-001"
    assert result.remote_task_id == "remote-001"
    assert result.bari_task_id == "bari-001"
    assert result.bari_status == "running"
    assert result.terminal is False

def test_callback_requires_valid_hmac():
    with pytest.raises(CallbackVerificationError, match="signature verification"):
        verify(signature="sha256=" + "0" * 64)

def test_callback_rejects_stale_timestamp():
    body = envelope()
    timestamp = str(NOW - 301)
    with pytest.raises(CallbackVerificationError, match="outside"):
        verify(body, timestamp=timestamp)

def test_callback_rejects_task_correlation_mismatch():
    with pytest.raises(CallbackVerificationError, match="correlation"):
        verify(envelope(bari_task_id="bari-other"))

def test_callback_rejects_remote_task_mismatch():
    with pytest.raises(CallbackVerificationError, match="correlation"):
        verify(envelope(task_id="remote-other"))

def test_callback_replay_is_rejected_atomically():
    store = MemoryReplayStore()
    verify(store=store)
    with pytest.raises(CallbackVerificationError, match="already processed"):
        verify(store=store)

def test_callback_rejects_unknown_state():
    with pytest.raises(CallbackVerificationError, match="unsupported"):
        verify(envelope(state="TASK_STATE_UNKNOWN"))

def test_callback_rejects_extra_envelope_fields():
    with pytest.raises(CallbackVerificationError, match="schema"):
        verify(envelope(untrusted_tenant="tenant-a"))

def test_callback_rejects_unavailable_replay_store():
    class BrokenStore:
        def claim(self, event_id, expires_at):
            raise RuntimeError("database unavailable")
    with pytest.raises(CallbackVerificationError, match="replay store"):
        verify(store=BrokenStore())

def test_callback_auth_required_never_grants_local_authorization():
    result = verify(envelope(state="TASK_STATE_AUTH_REQUIRED"))
    assert result.requires_local_authorization is True
    assert result.bari_status == "blocked_pending_approval"

def test_sqlite_replay_store_persists_claims_across_instances(tmp_path):
    database = str(tmp_path / "callback-replays.sqlite3")
    first = SQLiteCallbackReplayStore(database)
    second = SQLiteCallbackReplayStore(database)
    assert first.claim("evt-persistent", NOW + 300) is True
    assert second.claim("evt-persistent", NOW + 300) is False

def test_sqlite_replay_store_rejects_memory_database():
    with pytest.raises(ValueError, match="persistent"):
        SQLiteCallbackReplayStore(":memory:")

def test_sqlite_replay_store_rejects_invalid_event_id(tmp_path):
    store = SQLiteCallbackReplayStore(str(tmp_path / "callback-replays.sqlite3"))
    with pytest.raises(ValueError, match="event_id"):
        store.claim("bad event id", NOW + 300)

def test_callback_rejects_duplicate_json_keys():
    body = (b'{"schema_version":"1.0","event_id":"evt-001","event_id":"evt-evil",'
            b'"task_id":"remote-001","bari_task_id":"bari-001","state":"TASK_STATE_WORKING"}')
    with pytest.raises(CallbackVerificationError, match="strict"):
        verify(body)
