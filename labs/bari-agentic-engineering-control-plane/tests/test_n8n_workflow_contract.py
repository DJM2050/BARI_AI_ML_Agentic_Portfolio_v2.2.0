import json
from pathlib import Path


WORKFLOW_PATH = (
    Path(__file__).resolve().parents[3]
    / "workflows"
    / "n8n"
    / "bari-governed-task-intake.json"
)


def workflow():
    return json.loads(WORKFLOW_PATH.read_text(encoding="utf-8"))


def nodes_by_name(document):
    return {node["name"]: node for node in document["nodes"]}


def test_n8n_template_is_importable_inactive_and_credential_backed():
    document = workflow()
    nodes = nodes_by_name(document)
    assert document["active"] is False
    assert document["meta"]["templateCredsSetupCompleted"] is False
    assert nodes["Authenticated Intake Webhook"]["parameters"]["authentication"] == "headerAuth"
    assert "httpHeaderAuth" in nodes["Authenticated Intake Webhook"]["credentials"]
    gateway = nodes["Submit to BARI Policy Gateway"]
    assert gateway["parameters"]["authentication"] == "genericCredentialType"
    assert "httpHeaderAuth" in gateway["credentials"]
    assert "BARI_CONTROL_PLANE_URL" in gateway["parameters"]["url"]


def test_n8n_graph_routes_only_through_validation_and_bari_gateway():
    document = workflow()
    connections = document["connections"]
    assert connections["Authenticated Intake Webhook"]["main"][0][0]["node"] == "Validate Intake Shape"
    assert connections["Validate Intake Shape"]["main"][0][0]["node"] == "Submit to BARI Policy Gateway"
    assert connections["Submit to BARI Policy Gateway"]["main"][0][0]["node"] == "Return Accepted Response"


def test_n8n_intake_validator_rejects_extra_trust_fields_and_bounds_payload():
    code = nodes_by_name(workflow())["Validate Intake Shape"]["parameters"]["jsCode"]
    assert "Object.keys(body).sort()" in code
    assert "tenant_id" not in code
    assert "risk_classification" not in code
    assert "approval_status" not in code
    assert "body.request_id.length > 96" in code
    assert "body.objective.length > 4000" in code
    assert "body.constraints.length > 40" in code
    assert "body.requested_capabilities.length > 3" in code


def test_n8n_response_preserves_gateway_idempotency_disposition():
    response = nodes_by_name(workflow())["Return Accepted Response"]["parameters"]
    assert response["respondWith"] == "json"
    assert response["responseBody"] == "={{$json}}"
    assert response["options"]["responseCode"] == "={{$json.idempotency_disposition === 'replay' ? 200 : 202}}"


def test_n8n_gateway_request_disables_redirects_and_has_bounded_timeout():
    options = nodes_by_name(workflow())["Submit to BARI Policy Gateway"]["parameters"]["options"]
    assert options["timeout"] == 15000
    assert options["redirect"]["redirect"]["followRedirects"] is False
