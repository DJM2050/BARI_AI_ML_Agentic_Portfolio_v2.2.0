import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from bari_agentic_lab.adapters.idempotency import IdempotencyConflict, SQLiteIdempotencyStore
from bari_agentic_lab.adapters.workflow_intake import WorkflowIntakeService


def test_sqlite_store_creates_replays_and_rejects_conflicts(tmp_path):
    store = SQLiteIdempotencyStore(tmp_path / "state" / "dedupe.sqlite")
    first = store.put_once("a" * 64, "b" * 64, {"status": "accepted"})
    replay = store.put_once("a" * 64, "b" * 64, {"status": "different response"})
    assert first.disposition == "created"
    assert replay.disposition == "replay"
    assert replay.response == {"status": "accepted"}
    with pytest.raises(IdempotencyConflict):
        store.put_once("a" * 64, "c" * 64, {"status": "conflict"})


def test_sqlite_store_serializes_concurrent_first_writes(tmp_path):
    path = tmp_path / "dedupe.sqlite"
    def submit(_):
        return SQLiteIdempotencyStore(path).put_once("d" * 64, "e" * 64, {"accepted": True}).disposition
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(submit, range(16)))
    assert results.count("created") == 1
    assert results.count("replay") == 15


def request_payload(capabilities):
    return json.dumps({
        "schema_version": "1.0",
        "request_id": "n8n-request-100",
        "task_id": "workflow-task-100",
        "objective": "Review the declared infrastructure change",
        "constraints": ["No production changes"],
        "requested_capabilities": capabilities,
    })


def test_workflow_intake_persists_read_only_acceptance_without_execution(tmp_path):
    service = WorkflowIntakeService(tmp_path / "intake.sqlite")
    body = request_payload(["read_workspace"])
    first = service.accept(body, authenticated_tenant="tenant-a", authorized_capabilities={"read_workspace"})
    replay = service.accept(body, authenticated_tenant="tenant-a", authorized_capabilities={"read_workspace"})
    assert first.idempotency.disposition == "created"
    assert replay.idempotency.disposition == "replay"
    assert first.idempotency.response["status"] == "accepted_pending_dispatch"
    assert first.idempotency.response["approval_required"] is False


def test_workflow_intake_write_is_held_for_human_approval(tmp_path):
    service = WorkflowIntakeService(tmp_path / "intake.sqlite")
    result = service.accept(
        request_payload(["propose_changes"]),
        authenticated_tenant="tenant-a",
        authorized_capabilities={"read_workspace", "propose_changes"},
    )
    assert result.idempotency.response["status"] == "blocked_pending_approval"
    assert result.idempotency.response["approval_required"] is True


def test_workflow_intake_rejects_same_request_id_with_different_body(tmp_path):
    service = WorkflowIntakeService(tmp_path / "intake.sqlite")
    service.accept(request_payload(["read_workspace"]), authenticated_tenant="tenant-a", authorized_capabilities={"read_workspace"})
    changed = request_payload(["read_workspace"]).replace("Review the declared infrastructure change", "Different request")
    with pytest.raises(IdempotencyConflict):
        service.accept(changed, authenticated_tenant="tenant-a", authorized_capabilities={"read_workspace"})


def test_idempotency_survives_service_recreation(tmp_path):
    database = tmp_path / "persistent.sqlite"
    first_service = WorkflowIntakeService(database)
    body = request_payload(["read_workspace"])
    first = first_service.accept(
        body,
        authenticated_tenant="tenant-persist",
        authorized_capabilities={"read_workspace"},
    )
    second_service = WorkflowIntakeService(database)
    replay = second_service.accept(
        body,
        authenticated_tenant="tenant-persist",
        authorized_capabilities={"read_workspace"},
    )
    assert first.idempotency.disposition == "created"
    assert replay.idempotency.disposition == "replay"
    assert replay.idempotency.response == first.idempotency.response

def test_same_request_id_isolated_between_authenticated_tenants(tmp_path):
    service = WorkflowIntakeService(tmp_path / "tenant-isolation.sqlite")
    body = request_payload(["read_workspace"])
    first = service.accept(body, authenticated_tenant="tenant-a", authorized_capabilities={"read_workspace"})
    second = service.accept(body, authenticated_tenant="tenant-b", authorized_capabilities={"read_workspace"})
    replay = service.accept(body, authenticated_tenant="tenant-a", authorized_capabilities={"read_workspace"})
    assert first.idempotency.disposition == "created"
    assert second.idempotency.disposition == "created"
    assert replay.idempotency.disposition == "replay"


def test_workflow_intake_rejects_duplicate_json_keys(tmp_path):
    service = WorkflowIntakeService(tmp_path / "strict-json.sqlite")
    body = (
        b'{"schema_version":"1.0","request_id":"safe-id","request_id":"attacker-id",'
        b'"task_id":"task-1","objective":"Review safely","constraints":[],'
        b'"requested_capabilities":["read_workspace"]}'
    )
    with pytest.raises(ValueError, match="duplicate keys"):
        service.accept(body, authenticated_tenant="tenant-a", authorized_capabilities={"read_workspace"})
