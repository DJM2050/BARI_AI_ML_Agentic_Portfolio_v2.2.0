# BARI Workflow Automation Packs

Version-controlled workflow assets and implementation contracts for BARI Technologies.

- [Workflow Automation Portfolio](../docs/WORKFLOW_AUTOMATION_PORTFOLIO.md)
- [n8n governed task intake template](n8n/bari-governed-task-intake.json)
- [Authenticated WSGI intake gateway](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/adapters/workflow_gateway.py)
- [Agent orchestration adapter contracts](../docs/AGENT_ORCHESTRATION_ADAPTER_CONTRACTS.md)
- [WF-01 incident triage source](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/incident_triage.py)
- [WF-02 change governance source](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/change_governance.py)
- [WF-03 site readiness source](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/site_readiness.py)
- [WF-04 telecom anomaly triage source](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/telecom_anomaly.py)
- [WF-05 cybersecurity alert triage source](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/security_alert_triage.py)
- [WF-06 digital-health data-quality source](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/health_data_quality.py)
- [WF-07 FinOps review source](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/finops_review.py)
- [WF-08 SDLC assurance source](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/sdlc_assurance.py)
- [WF-09 document intake preflight source](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/document_intake.py)

## Status

The n8n workflow is a configurable template, not a live integration. Its target route is implemented by the local WSGI app at `/v1/workflows/intake`; deploy it behind a private TLS reverse proxy and inject a production token-to-principal resolver before connecting n8n. Configure n8n credentials in the target instance. Do not activate the template until shared persistence, tenant policy and the end-to-end approval lifecycle have passed integration tests.

The exported n8n template now returns HTTP 200 for an exact idempotent replay and HTTP 202 for a newly accepted or approval-held intake. The workflow remains inactive and uses separately configured webhook and gateway credentials. The new `test_n8n_workflow_contract.py` suite checks the exported workflow structure, validation bounds, credential-backed authentication, redirect policy and response-code mapping. Existing WSGI gateway tests exercise authentication, tenant derivation, capability denial, approval holds, duplicate replay and same-key/different-payload conflicts. These are mocked/local acceptance tests; they do not constitute a live n8n deployment test.

WF-01 through WF-09 have deterministic local implementations and automated tests. WF-07 is a read-only budget/forecast variance review; WF-08 is a release-evidence preflight that never authorizes deployment. WF-09 validates document metadata only, blocks restricted, confidential and personal-data cases for review, and marks eligible records as candidates for a separately approved UiPath queue submission. It does not open, parse, OCR, transmit or archive document content. UiPath and A2A adapters have local mocked contract tests. No external tenant or peer agent is connected.

## Workflow design rules

- Keep secrets in the target platform's credential store.
- Never accept tenant identity, risk classification or approval status from an untrusted payload.
- Use a stable request ID and durable idempotency store.
- Route writes and high-impact actions through BARI approval.
- Do not blindly retry side-effecting HTTP POST requests.
- Keep workflow logs free of secrets and sensitive business/health data.
