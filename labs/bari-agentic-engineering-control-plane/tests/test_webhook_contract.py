import json

import pytest

from bari_agentic_lab.adapters.webhook import parse_webhook_request


def payload(capabilities=("read_workspace",)):
    return json.dumps({
        "schema_version": "1.0",
        "request_id": "n8n-0001",
        "task_id": "task-001",
        "objective": "Review a local runbook",
        "constraints": ["Read only"],
        "requested_capabilities": list(capabilities),
    })


def test_webhook_risk_is_derived_from_capabilities_and_tenant():
    read = parse_webhook_request(payload(), "tenant-a", authorized_capabilities={"read_workspace", "propose_changes", "run_tests"})
    assert read.derived_risk == "read"
    assert read.approval_required is False
    write = parse_webhook_request(payload(("read_workspace", "propose_changes")), "tenant-a", authorized_capabilities={"read_workspace", "propose_changes", "run_tests"})
    assert write.derived_risk == "write"
    assert write.approval_required is True
    assert read.idempotency_key == write.idempotency_key
    assert read.request_fingerprint != write.request_fingerprint


def test_idempotency_is_tenant_scoped():
    a = parse_webhook_request(payload(), "tenant-a", authorized_capabilities={"read_workspace", "propose_changes", "run_tests"})
    b = parse_webhook_request(payload(), "tenant-b", authorized_capabilities={"read_workspace"})
    assert a.idempotency_key != b.idempotency_key


def test_client_cannot_set_tenant_or_risk():
    data = json.loads(payload())
    data["tenant_id"] = "attacker"
    with pytest.raises(ValueError):
        parse_webhook_request(json.dumps(data), "trusted-tenant", authorized_capabilities={"read_workspace", "propose_changes", "run_tests"})
    data = json.loads(payload())
    data["risk"] = "read"
    with pytest.raises(ValueError):
        parse_webhook_request(json.dumps(data), "trusted-tenant", authorized_capabilities={"read_workspace", "propose_changes", "run_tests"})


def test_high_risk_capability_requires_approval():
    request = parse_webhook_request(payload(("run_tests",)), "tenant-a", authorized_capabilities={"read_workspace", "propose_changes", "run_tests"})
    assert request.derived_risk == "high"
    assert request.approval_required is True


def test_reject_unknown_capabilities_and_oversized_payload():
    with pytest.raises(ValueError):
        parse_webhook_request(payload(("shell",)), "tenant-a", authorized_capabilities={"read_workspace", "propose_changes", "run_tests"})
    with pytest.raises(ValueError):
        parse_webhook_request(b"x" * 16385, "tenant-a", authorized_capabilities={"read_workspace"})


def test_request_fingerprint_detects_same_id_different_payload():
    first = parse_webhook_request(payload(), "tenant-a", authorized_capabilities={"read_workspace"})
    changed = json.loads(payload())
    changed["objective"] = "Different request body"
    second = parse_webhook_request(json.dumps(changed), "tenant-a", authorized_capabilities={"read_workspace"})
    assert first.idempotency_key == second.idempotency_key
    assert first.request_fingerprint != second.request_fingerprint


def test_server_side_authorization_rejects_capability_escalation():
    with pytest.raises(PermissionError):
        parse_webhook_request(
            payload(("read_workspace", "propose_changes")),
            "tenant-a",
            authorized_capabilities={"read_workspace"},
        )
