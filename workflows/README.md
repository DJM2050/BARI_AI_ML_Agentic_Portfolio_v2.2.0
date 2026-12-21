# BARI Workflow Automation Packs

Version-controlled workflow assets and implementation contracts for BARI Technologies.

- [Workflow Automation Portfolio](../docs/WORKFLOW_AUTOMATION_PORTFOLIO.md)
- [Workflow registry and discovery metadata](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/workflow_catalog.py)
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
- [WF-10 UiPath queue lifecycle assessment](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/uipath_lifecycle.py)
- [WF-11 backup and disaster-recovery assurance](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/backup_dr_assurance.py)
- [WF-12 identity and access request governance](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/access_request_governance.py)
- [WF-13 A2A specialist-agent delegation preflight](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/a2a_delegation.py)

## Status

The n8n workflow is a configurable template, not a live integration. Its target route is implemented by the local WSGI app at `/v1/workflows/intake`; deploy it behind a private TLS reverse proxy and inject a production token-to-principal resolver before connecting n8n. Configure n8n credentials in the target instance. Do not activate the template until shared persistence, tenant policy and the end-to-end approval lifecycle have passed integration tests.

The exported n8n template returns HTTP 200 for an exact idempotent replay and HTTP 202 for a newly accepted or approval-held intake. It remains inactive and uses separately configured webhook and gateway credentials. The `test_n8n_workflow_contract.py` suite checks the exported workflow structure, validation bounds, credential-backed authentication, redirect policy and response-code mapping. Existing WSGI gateway tests exercise authentication, tenant derivation, capability denial, approval holds, duplicate replay and same-key/different-payload conflicts. Cross-platform acceptance tests also verify service-restart replay, tenant isolation, strict duplicate-key rejection, approval expiry/revocation and verifier-outage denial before mutation across OpenHands, UiPath and A2A. A2A task-state and callback replay controls and the read-only UiPath lifecycle are covered by a shared acceptance matrix. These are mocked/local acceptance tests, not a live n8n deployment test.

WF-01 through WF-13 have deterministic local implementations and automated tests. WF-07 is a read-only budget/forecast variance review; WF-08 is a release-evidence preflight that never authorizes deployment. WF-09 validates document metadata only and blocks restricted, confidential and personal-data cases for review. The new `enqueue_approved_document` handoff checks the assessment/document ID and digest match, rejects blocked or unapproved submissions before calling UiPath, and sends metadata plus SHA-256 only—not document bytes or extracted content. The UiPath adapter independently verifies BARI approval for the exact queue/reference scope before POST. Mock tests cover eligible submission, blocked-document denial, missing approval and digest mismatch. WF-10 polls one UiPath queue item read-only, verifies the expected queue-item ID and reference, classifies known states, and routes unknown/mismatched/failed outcomes to human review. It never starts, retries, abandons, deletes or requeues a Robot job, and does not expose remote output or SpecificContent. Mock tests cover state mapping and fail-closed identity checks. WF-11 compares backup freshness with RPO, restore-test age with policy, observed restore duration with RTO, and integrity/encryption/immutability/offsite controls. It reports evidence gaps and recovery-review findings only; it never initiates backups, restores or failovers. WF-12 validates access requests against role allowlists, duration limits, the structure of independent manager/resource-owner approval evidence and additional security approval evidence for privileged roles. Enterprise identity-backed approver verification and expiry validation remain mandatory downstream; the pack produces IAM-ticket readiness or a rejection/approval hold only and never provisions or revokes access. WF-13 checks the remote agent origin, data classification, personal-data flag, capability allowlist, evidence requirements and bounded remote iterations before a separate BARI approval-gated A2A client call. Confidential/restricted or personal data is blocked; all remote data requires a trusted data-policy verifier, and internal data additionally requires an external data-owner verifier. The guarded dispatch helper checks the client origin and then calls the A2A client, which independently requires exact-scope BARI approval; the preflight itself never authorizes delegation. No external UiPath tenant, n8n instance or A2A peer is connected. The A2A callback verifier uses a BARI-specific HMAC envelope and a single-host SQLite replay ledger; this is not A2A-standard signature verification. Shared transactional persistence and signed Agent Card verification remain production integration requirements.

## Workflow design rules

- Keep secrets in the target platform's credential store.
- Never accept tenant identity, risk classification or approval status from an untrusted payload.
- Use a stable request ID and durable idempotency store.
- Route writes and high-impact actions through BARI approval.
- Do not blindly retry side-effecting HTTP POST requests.
- Keep workflow logs free of secrets and sensitive business/health data.
