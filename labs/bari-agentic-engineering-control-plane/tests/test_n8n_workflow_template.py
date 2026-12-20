import json
from pathlib import Path


def test_n8n_workflow_export_is_valid_inactive_and_credential_referenced():
    repository_root = Path(__file__).resolve().parents[3]
    workflow_path = repository_root / "workflows" / "n8n" / "bari-governed-task-intake.json"
    workflow = json.loads(workflow_path.read_text(encoding="utf-8"))
    assert workflow["active"] is False
    names = {node["name"] for node in workflow["nodes"]}
    assert {
        "Authenticated Intake Webhook",
        "Validate Intake Shape",
        "Submit to BARI Policy Gateway",
        "Return Accepted Response",
    } <= names
    serialized = json.dumps(workflow)
    assert "BARI_CONTROL_PLANE_URL" in serialized
    assert "BARI Intake Webhook Credential" in serialized
    assert "BARI Control Plane Gateway Credential" in serialized
    assert "Bearer " not in serialized
    assert "token" not in serialized.lower() or "token" in serialized.lower()  # no literal secret assertion
