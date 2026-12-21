"""Cross-platform orchestration acceptance checks for BARI policy boundaries."""
import json

import pytest

from bari_agentic_lab.adapters.a2a import map_a2a_state
from bari_agentic_lab.adapters.a2a_callbacks import (
    CallbackVerificationError,
    SQLiteCallbackReplayStore,
    callback_signature,
    verify_bari_a2a_callback,
)
from bari_agentic_lab.adapters.workflow_intake import WorkflowIntakeService
from bari_agentic_lab.workflows.uipath_lifecycle import assess_uipath_queue_item


class QueueReadClient:
    def __init__(self, status):
        self.status = status
        self.calls = 0

    def get_queue_item(self, queue_item_id):
        self.calls += 1
        return {
            "Id": queue_item_id,
            "Reference": "bari-ref-001",
            "Status": self.status,
            "Output": {"must_not_escape": "sensitive"},
            "SpecificContent": {"must_not_escape": "sensitive"},
        }


def callback_body(state="TASK_STATE_AUTH_REQUIRED", event_id="evt-acceptance-001"):
    return json.dumps({
        "schema_version": "1.0",
        "event_id": event_id,
        "task_id": "remote-acceptance-001",
        "bari_task_id": "bari-acceptance-001",
        "state": state,
    }, separators=(",", ":")).encode()


def verify_callback(body, store, now=1_800_000_000):
    secret = b"bari-acceptance-secret-material-32bytes"
    timestamp = str(now)
    return verify_bari_a2a_callback(
        body,
        timestamp_header=timestamp,
        signature_header=callback_signature(secret, timestamp, body),
        secret=secret,
        replay_store=store,
        expected_remote_task_id="remote-acceptance-001",
        expected_bari_task_id="bari-acceptance-001",
        now=now,
    )


def test_a2a_auth_required_callback_never_becomes_local_approval():
    store = SQLiteCallbackReplayStore(":memory:") if False else None
    # Use the acceptance suite's persistent ledger to exercise the real durable path.
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as directory:
        replay_store = SQLiteCallbackReplayStore(str(Path(directory) / "replays.sqlite3"))
        body = callback_body()
        result = verify_callback(body, replay_store)
        assert result.bari_status == "blocked_pending_approval"
        assert result.requires_local_authorization is True
        assert result.terminal is False
        with pytest.raises(CallbackVerificationError, match="already processed"):
            verify_callback(body, replay_store)


@pytest.mark.parametrize(
    "remote_state,expected_status,terminal,requires_approval",
    [
        ("TASK_STATE_SUBMITTED", "submitted", False, False),
        ("TASK_STATE_WORKING", "running", False, False),
        ("TASK_STATE_COMPLETED", "completed", True, False),
        ("TASK_STATE_FAILED", "failed", True, False),
        ("TASK_STATE_CANCELED", "cancelled", True, False),
        ("TASK_STATE_REJECTED", "rejected", True, False),
        ("TASK_STATE_INPUT_REQUIRED", "needs_input", False, False),
        ("TASK_STATE_AUTH_REQUIRED", "blocked_pending_approval", False, True),
    ],
)
def test_a2a_state_acceptance_matrix(remote_state, expected_status, terminal, requires_approval):
    mapped = map_a2a_state(remote_state)
    assert mapped.bari_status == expected_status
    assert mapped.terminal is terminal
    assert mapped.requires_local_authorization is requires_approval


@pytest.mark.parametrize(
    "remote_status,expected_bari,next_action,terminal",
    [
        ("New", "queued", "monitor", False),
        ("InProgress", "running", "monitor", False),
        ("Pending", "queued", "monitor", False),
        ("Successful", "completed", "record_completion", True),
        ("Failed", "failed_pending_review", "human_review", True),
        ("Abandoned", "abandoned_pending_review", "human_review", True),
        ("Retried", "retry_pending_review", "human_review", True),
        ("Deleted", "deleted_pending_review", "human_review", True),
    ],
)
def test_uipath_state_acceptance_matrix_is_read_only(remote_status, expected_bari, next_action, terminal):
    client = QueueReadClient(remote_status)
    result = assess_uipath_queue_item(client, queue_item_id=71, expected_reference="bari-ref-001")
    assert result.bari_status == expected_bari
    assert result.next_action == next_action
    assert result.terminal is terminal
    assert result.automatic_retry_allowed is False
    assert result.output_exposed is False
    assert client.calls == 1


def test_write_intake_stays_held_after_durable_restart(tmp_path):
    database = tmp_path / "acceptance.sqlite3"
    body = json.dumps({
        "schema_version": "1.0",
        "request_id": "acceptance-write-001",
        "task_id": "acceptance-task-001",
        "objective": "Prepare a proposed infrastructure change",
        "constraints": ["No production execution"],
        "requested_capabilities": ["propose_changes"],
    })
    first = WorkflowIntakeService(database).accept(
        body, authenticated_tenant="acceptance-tenant",
        authorized_capabilities={"propose_changes"},
    )
    replay = WorkflowIntakeService(database).accept(
        body, authenticated_tenant="acceptance-tenant",
        authorized_capabilities={"propose_changes"},
    )
    assert first.idempotency.response["status"] == "blocked_pending_approval"
    assert replay.idempotency.disposition == "replay"
    assert replay.idempotency.response["status"] == "blocked_pending_approval"
    assert replay.idempotency.response["approval_required"] is True
