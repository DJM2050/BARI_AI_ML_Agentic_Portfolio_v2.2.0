# BARI Workflow Automation Portfolio

**Owner:** BARI Technologies — AI Engineering & Enterprise Automation  
**Status:** workflow architecture and adapter prototypes; no live customer tenant or production workflow is connected.

This portfolio defines reusable workflow automation patterns across enterprise IT, infrastructure, telecommunications, cybersecurity, digital health, software delivery and business operations. Thirteen deterministic local workflow packs are implemented: ITSM incident triage (WF-01), change governance preflight (WF-02), infrastructure site readiness (WF-03), telecom KPI anomaly investigation (WF-04), cybersecurity alert triage (WF-05), digital-health data-quality triage (WF-06), FinOps variance review (WF-07), AI-native SDLC release assurance (WF-08), metadata-only enterprise document intake preflight (WF-09), read-only UiPath queue lifecycle assessment (WF-10), backup/DR assurance (WF-11), identity/access request governance (WF-12), and A2A specialist-agent delegation preflight (WF-13). The BARI control plane remains the policy and approval authority; n8n, UiPath and A2A are integration/execution options, not sources of authorization.

## Reference architecture

```mermaid
flowchart LR
  A[Business event / API / schedule] --> B[n8n workflow orchestration]
  B --> C[BARI authenticated intake gateway]
  C --> D[Identity + tenant + capability policy]
  D --> E{Risk and approval}
  E -->|Read-only| F[Bounded agent / service]
  E -->|Write or high impact| G[Human approval]
  G -->|Approved| H[OpenHands / UiPath / A2A adapter]
  G -->|Rejected / expired| I[Stop and audit]
  F --> J[Evidence validation + audit]
  H --> J
  J --> K[ITSM / CMDB / enterprise API / data platform]
  J --> L[Status, trace and exception queue]
```

**Separation of duties:** n8n coordinates business workflow; BARI authenticates, authorizes, classifies risk and records approval; OpenHands performs bounded engineering work; UiPath performs approved RPA/queue work; A2A delegates bounded tasks between independently operated agents. No platform may grant itself BARI approval; external adapters require a trusted verifier to validate approval identity, expiry and exact action/resource scope.

## Workflow catalogue

| ID | Workflow | Business value | Automation pattern | Guardrail |
|---|---|---|---|---|
| WF-01 | ITSM incident intake and triage | Faster classification, routing and SLA visibility | n8n intake → BARI enrichment → ITSM ticket | Human escalation for P1/P2 and customer-impacting actions |
| WF-02 | Change request and release approval | Traceable change evidence and controlled release | Change form → risk checks → approval → release evidence | No production change without named approver and change window |
| WF-03 | Infrastructure site readiness and handover | Reduce incomplete handovers and asset mismatches | Checklist + BOQ/asset validation → exception workflow | Site acceptance remains accountable human sign-off |
| WF-04 | Telecom network anomaly investigation | Correlate KPI/site/energy signals and prioritize investigation | Telemetry trigger → analytics → evidence pack → NOC case | Read-only analysis; network actions require separate approval |
| WF-05 | Cybersecurity alert triage | Enrich alerts, assemble evidence and route response | SIEM/XDR event → enrichment → case → response authorization | No autonomous isolation, blocking or account disablement |
| WF-06 | Digital-health data quality and referral follow-up | Improve completeness, timeliness and operational visibility | Data-quality event → validation → authorized follow-up queue | No autonomous diagnosis, treatment or clinical decision |
| WF-07 | FinOps and technology investment review | Surface cost variance and strengthen CAPEX/OPEX governance | Cost/inventory extract → threshold checks → review task | No purchase, payment or budget transfer without approval |
| WF-08 | AI-native SDLC assurance | Standardize tests, security evidence and release admission | Repository event → test/evidence gates → reviewer approval | Deployment authorization remains a separate protected control |
| WF-09 | Enterprise document and record processing | Automate repetitive data entry and document routing | n8n business event → UiPath queue → robot transaction | Queue item is approved and idempotent; exception queue for uncertainty |
| WF-10 | UiPath queue lifecycle and exception handling | Improve RPA transaction visibility and route exceptions consistently | Queue status poll → identity/reference validation → lifecycle assessment → exception review | Read-only polling; no automatic retry, Robot mutation or output exposure |
| WF-11 | Backup/DR assurance and recovery evidence | Identify missing restore evidence, RPO/RTO breaches and overdue restore tests | Schedule → metadata validation → RPO/RTO and resilience-control checks → owner review | Metadata-only assessment; never initiate backup, restore or failover |
| WF-13 | A2A specialist-agent delegation preflight | Safely scope specialist-agent work and remote data sharing | Data-classification and capability preflight → BARI approval → A2A task correlation → evidence review | No personal/confidential/restricted data; trusted data-policy attestation required; internal data also requires data-owner verification; remote mutation remains BARI-approval-gated |
| WF-12 | Identity/access request lifecycle | Improve access request completeness and review evidence | Request → policy checks → owner approval → IAM ticket | Approval evidence is structural only; enterprise identity and expiry verification required before IAM action |

**Workflow registry:** [workflow_catalog.py](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/workflow_catalog.py) exposes stable WF-01–WF-13 identifiers, domain filters, module entrypoints and explicit execution boundaries. It is discovery metadata only; it does not dynamically dispatch or execute workflows.

**Implemented local workflow packs:** [WF-01 incident triage](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/incident_triage.py), [WF-02 change governance](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/change_governance.py), [WF-03 site readiness](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/site_readiness.py), [WF-04 telecom anomaly triage](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/telecom_anomaly.py), [WF-05 cybersecurity alert triage](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/security_alert_triage.py), [WF-06 health data quality](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/health_data_quality.py), [WF-07 FinOps review](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/finops_review.py), [WF-08 SDLC assurance](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/sdlc_assurance.py) and [WF-09 document intake](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/document_intake.py), [WF-10 UiPath lifecycle assessment](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/uipath_lifecycle.py), [WF-11 backup/DR assurance](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/backup_dr_assurance.py), [WF-12 access request governance](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/access_request_governance.py) and [WF-13 A2A delegation preflight](../labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/workflows/a2a_delegation.py) have deterministic source and automated tests. WF-09 validates bounded metadata, content type, size and SHA-256; restricted, confidential and personal-data records are held for privacy/data-owner review. Eligible records are only candidates for a separately approved UiPath queue item; this preflight never opens, parses, OCRs, transmits or archives file content. WF-07 calculates actual/forecast variances and flags review thresholds; it never purchases, pays or reallocates budget. WF-08 checks test, security, SBOM, provenance, reviewer and production change-ticket evidence; even a clean result is only ready for release review and never authorizes deployment. WF-02 never approves or executes a change; it blocks missing controls and holds high-impact changes for independent approval. WF-11 compares backup freshness with RPO, restore-test age with policy, observed restore duration with RTO, and backup integrity/encryption/immutability/offsite controls; it never triggers recovery actions. WF-12 checks role allowlists, access duration and the shape of independent manager/resource-owner approval evidence, plus security approval evidence for privileged roles; enterprise identity-backed approver verification and expiry validation remain mandatory downstream, and the pack never provisions access. WF-05 is read-only and never contains threats; WF-06 assesses operational data quality and makes no clinical decisions. They produce recommendations/evidence only; they do not create tickets, accept sites or change network configurations. WF-01 through WF-13 have deterministic local assessment source and automated tests. WF-13 additionally provides a guarded dispatch helper that runs the data-sharing preflight, requires a trusted data-policy attestation for all remote data and external data-owner verification for internal data, checks the assessed peer origin and then invokes either the A2A task-submission or SSE-streaming client path; both independently enforce BARI approval. A workflow becomes “live” only after connection to a real tenant/system and operational validation.

## Current adapter implementation status

| Integration | Implemented locally | Not yet established |
|---|---|---|
| OpenHands Agent Server | Standard-library HTTP client, session-key header, HTTPS/loopback boundary, caller-persisted conversation UUID, workspace-root scoping, tool allowlist, explicit create-then-run sequence and scoped approval verification, mocked transport tests | Real pinned Agent Server deployment, container isolation, server-side OpenAPI compatibility and end-to-end execution |
| n8n | Strict webhook parser, inactive intake workflow template, SQLite idempotency ledger, local intake service and authenticated WSGI gateway with injected tenant/capability resolver | Live n8n instance, deployed TLS/reverse proxy, production identity resolver, shared multi-host persistence, credentials and execution-history verification |
| UiPath Orchestrator | HTTPS bearer-token adapter for approved queue-item submission and read-only queue status polling, folder scoping, bounded primitive payloads, redirect refusal and mocked transport tests | Real tenant OAuth, folder permissions, queue configuration, Robot execution and business-process UAT |
| A2A 1.0 | Public Agent Card discovery, HTTP+JSON task submission/polling and SSE task streaming, A2A-Version header, Bearer/OAuth2/OIDC scheme checks, same-origin enforcement, WF-13 data-sharing preflight and guarded dispatch, fail-closed BARI approval verification, injected Agent Card JWS verifier contract, standard push-notification verifier (Bearer auth, strict StreamResponse validation, task binding and bounded replay suppression), durable SQLite task correlation and BARI-specific HMAC callback verifier/replay ledger | Real peer agent, deployed HTTPS webhook, production JWS verifier/trusted key store, shared multi-host persistence, external auth integration and peer conformance testing |

## Control requirements

1. **Identity:** caller and tenant identity come from verified credentials, never request-body fields.
2. **Capability authorization:** server-side allowlists; no caller-controlled risk labels or capability escalation.
3. **Approval:** writes, production actions, financial transactions, clinical actions, security containment and customer-impacting changes require explicit BARI approval.
4. **Idempotency:** persist tenant + request ID + canonical fingerprint; reject same key with a different body.
5. **Retries:** GET may use bounded retries; side-effecting POST operations are never blindly retried.
6. **Isolation:** task-specific workspaces, least-privilege tokens, restricted egress, resource limits and disposable execution environments.
7. **Evidence:** correlation IDs, source references, hashes, test results, approval identity and audit events.
8. **Observability:** redact credentials, prompts, clinical data, personal data and sensitive tool output.
9. **Recovery:** cancellation, timeout, dead-letter routing, compensation and human escalation.
10. **Release:** workflow exports and configuration are version-controlled; secrets are provisioned at deployment, not embedded in exports.

## Suggested delivery sequence

1. Complete OpenHands Agent Server compatibility tests against a pinned isolated server release; retain the new mocked regressions for response-size limits, malformed responses, conversation identity mismatch, redirect refusal and failed run-trigger handling.
2. Deploy the WSGI intake gateway behind a private TLS reverse proxy with a production identity/token resolver, replace local SQLite with managed shared persistence for multi-host use, then import and test the n8n workflow.
3. Validate UiPath queue submission in a non-production tenant, including OAuth, unique-reference behavior, folder scoping and Robot exception handling.
4. Validate A2A 1.0 against a local reference peer; implement production signed Agent Card verification/key management, deploy the now-tested standard push request verifier behind an HTTPS webhook, and run streaming/push conformance tests. The current HMAC callback envelope is a BARI-specific extension, not A2A-standard signature verification.
5. Connect the eight local packs to a non-production event source only after the gateway identity resolver, approval service, shared persistence and system-owner acceptance criteria are ready.

## Evidence and integrity

Local mock tests establish request construction, input validation, approval gating, sanitized error handling, durable single-host SQLite idempotency and concurrency-safe intake decisions. They do not establish live vendor interoperability, deployed gateway availability, production multi-host persistence, production security, business-process performance, operational savings or customer deployment. Maintain a separate validation report for every real tenant integration.
