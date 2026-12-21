# BARI Multi-Agent Engineering Control Plane

**Status:** runnable local reference lab  
**Brand:** BARI Technologies — Technology That Moves Business Forward.

A small, executable reference implementation for a governed agent workflow:

**Plan → Observe → Propose → Human approval → Stage → Audit**

It connects the architecture of the existing BARI Projects 07, 08, 18 and 27 into one local vertical slice. The core is deterministic and uses only the Python standard library. Optional adapters demonstrate how LangGraph can orchestrate the workflow and how MCP can expose a read-only tool to compatible agent clients.

## What is implemented

- Deny-by-default tool policy and explicit read/write risk classification.
- Tool registry that rejects undeclared tools and risk escalation.
- Local portfolio metadata fixture as a read-only tool.
- Proposal generation with a mandatory approval boundary before file staging.
- Workspace-relative path validation, traversal rejection and 16 KiB artifact cap.
- SHA-256 digest for staged evidence.
- Structured lifecycle audit events and JSON run output.
- Atomic local checkpoints and sequential recovery at the approval boundary; completed runs are not re-executed.
- Idempotent artifact staging with conflict detection and SHA-256 evidence.
- Optional OpenTelemetry in-memory tracing that excludes prompts, objectives, tool arguments and artifact contents.
- Framework-neutral external agent task/result contract with workspace evidence validation.
- Mock-tested OpenHands Agent Server HTTP client with session-key authentication, caller-persisted conversation UUIDs, workspace-root scoping, explicit tool allowlist and a create-then-approved-run sequence.
- Strict n8n webhook parser (including duplicate-key rejection), inactive workflow template, SQLite-backed tenant-scoped idempotency ledger and authenticated WSGI intake gateway with an injected principal resolver; duplicate delivery survives service recreation, tenant keys are isolated, and write/high-risk requests remain held pending approval.
- Mock-tested UiPath Orchestrator queue adapter with injected bearer token, folder scoping, unique-reference support, approved queue submission, read-only status polling, redirect refusal and WF-10 queue lifecycle assessment with reference/identity checks, terminal-state mapping and no automatic retries.
- Mock-tested A2A 1.0 HTTP+JSON client for Agent Card discovery, task delegation through the fail-closed ApprovalVerifier, task polling, bounded SSE streaming and durable remote-to-BARI task correlation; a framework-neutral standard push-notification verifier adds Bearer authentication, strict StreamResponse validation, task binding and bounded replay suppression. The separate BARI HMAC callback remains a BARI-specific extension. Remote authorization requests remain local BARI approval holds.
- Discoverable immutable workflow registry (`workflows/workflow_catalog.py`) with stable WF-01–WF-13 IDs, domain filters, importable entrypoint references and explicit execution boundaries; registry tests verify coverage and uniqueness.
- Thirteen deterministic workflow packs: WF-01 ITSM incident triage, WF-02 change governance preflight, WF-03 infrastructure site readiness, WF-04 read-only telecom KPI anomaly triage, WF-05 cybersecurity alert triage, WF-06 digital-health data-quality triage, WF-07 FinOps variance review, WF-08 AI-native SDLC release assurance, WF-09 metadata-only document intake preflight, WF-10 read-only UiPath queue lifecycle assessment, WF-11 backup/DR assurance, WF-12 identity/access request governance, and WF-13 A2A specialist-agent delegation preflight.
- Cross-adapter acceptance tests verify action/resource-scoped approvals, expired/revoked approval denial, verifier-outage denial, and no external mutation before approval.
- Cross-platform acceptance matrix covers all eight A2A task states, UiPath lifecycle classification, callback replay rejection and durable approval holds.
- Optional LangGraph state-graph adapter and read-only MCP fixture server.

## What is not implemented

This is not an autonomous coding agent and does not call an LLM. It does not execute shell commands, clone or modify Git repositories, call GitHub APIs, connect to production systems, or provide an operating-system sandbox. The MCP tool returns a local synthetic fixture. The LangGraph adapter is optional and does not add model calls. OpenHands, UiPath and A2A clients have mocked HTTP contract tests, but no external runtime, tenant or peer is connected. A2A callback HMAC is a BARI-specific extension, not an A2A-standard signature format. A separate A2A 1.0 push verifier now validates standard Bearer-authenticated StreamResponse deliveries, task correlation and bounded duplicate suppression; it is a framework-neutral request verifier, not a deployed HTTP endpoint. Signed production JWS verification/key management, live push endpoint deployment and peer conformance remain open. Trusted data-policy and data-owner verifiers for WF-13 are contracts only and are not connected to live DLP/identity services. SQLite replay/correlation stores are single-host references; multi-host deployment needs shared transactional persistence. The n8n workflow is an inactive template. The matching WSGI gateway route `/v1/workflows/intake` is implemented and mock-tested with bearer authentication delegated to an injected tenant/capability resolver and SQLite idempotency. It is not deployed behind TLS or connected to a live n8n instance. The local demo runtime still uses a demonstration approval reference, not a verified enterprise identity assertion. External OpenHands, UiPath and A2A adapters default to deny unless a trusted BARI ApprovalVerifier callback validates the exact action and scope. Checkpoints are local and sequential, not distributed or multi-worker safe.

## Quick start

Requires Python 3.11+.

```bash
cd labs/bari-agentic-engineering-control-plane
python -m pip install -e '.[dev]'
pytest
bari-agentic-lab --objective "Prepare an infrastructure documentation change"
```

The default run stops in `blocked_pending_approval` and performs no write.

To demonstrate the approved staging path:

```bash
bari-agentic-lab --objective "Prepare an infrastructure documentation change" --approve APPROVAL-123
```

The approval value is a local demonstration token. Do not use it as an enterprise identity or approval mechanism.

### Discover the workflow catalogue

```bash
bari-agentic-lab --list-workflows
bari-agentic-lab --workflow-domain infrastructure
```

These commands print the WF-01–WF-13 catalogue as JSON, including domain, module entrypoint, purpose and execution boundary. They do not start an agent run or execute a workflow.

## Optional adapters

### LangGraph

```bash
python -m pip install -e '.[langgraph]'
python - <<'PY'
from bari_agentic_lab.adapters.langgraph_adapter import build_graph
graph = build_graph()
print(graph.invoke({"objective": "Review the tool boundary"}))
PY
```

### MCP

```bash
python -m pip install -e '.[mcp]'
python -m bari_agentic_lab.adapters.mcp_server
```

The MCP server exposes one read-only fixture tool. It deliberately does not expose filesystem writes, shell execution, GitHub mutation or production actions.

## Architecture

```mermaid
flowchart TD
    A[Mission / Task Contract] --> B[BARI Agent Control Plane]
    B --> C[Policy + Capability Gateway]
    C --> D[Read-only Tools / MCP]
    D --> E[Proposal + Evidence Validation]
    E --> F{Human Approval?}
    F -->|No| G[Blocked / Durable Checkpoint]
    F -->|Yes| H[Bounded Local Staging]
    H --> I[SHA-256 + Audit Ledger]
    B --> J[OpenTelemetry Summary]
    B --> K[LangGraph Orchestration]
    L[n8n Webhook Template] -. authenticated intake .-> B
    Q[SQLite Idempotency + Intake Ledger] -. dedupe / decision .-> B
    M[OpenHands HTTP Client] -. isolated runtime .-> E
    N[UiPath Queue Adapter] -. approved RPA work .-> E
    P[A2A 1.0 Client] -. approved delegation .-> B
    G --> O[Sequential Resume]
    O --> F
```

### External workflow execution boundary

```mermaid
flowchart TD
    A[Business Event / n8n] --> B[Authenticated BARI Intake]
    B --> C[Strict Schema + Tenant Capability Check]
    C --> D[Durable Idempotency]
    D --> E{Risk Classification}
    E -->|Read-only| F[Bounded Read-only Assessment]
    E -->|Write / privileged| G[BARI Approval Verification]
    G -->|Denied / expired / unavailable| H[Hold + Audit]
    G -->|Approved exact scope| I[OpenHands / UiPath / A2A Adapter]
    I --> J[Task Correlation + Status Validation]
    J --> K[Evidence + Audit Record]
    F --> K
    K --> L[Human Review / Downstream System]
    J -. BARI-specific signed callback .-> M[Timestamp + HMAC + Replay Check]
    M --> K
```

**Invariant:** vendor status, remote agent authorization and successful transport never constitute BARI approval. The gateway and approval verifier remain the authority; external adapters are bounded execution clients.

## Project integration map

| Existing BARI project | Role in the vertical slice |
|---|---|
| Project 07 — Human-Agent Engineering Control Plane | Mission lifecycle, planner/proposer, approval states |
| Project 08 — Secure Tool Gateway | Tool allowlist, risk policy and execution boundary |
| Project 18 — Agent Harness Engineering Lab | Task contracts, deterministic test cases and regression gates |
| Project 27 — Long-Horizon Agent Orchestrator | State transitions and local checkpoint/recovery reference |
| AI-Native Projects 35–40 | Bounded workspaces, signed evidence, SBOM, provenance and release admission remain downstream controls |

## CI evidence

The latest control-plane run [#257](https://github.com/DJM2050/BARI_AI_ML_Agentic_Portfolio_v2.2.0/actions/runs/50825074145) passed **347 automated tests**, including the 13-workflow registry and CLI, WF-11/12/13 policy boundaries, origin-bound A2A Agent Card JWS-verifier contract, strict A2A JSON parsing, bounded A2A 1.0 SSE task streaming, standard push-notification verification for task/status/artifact and explicitly task-bound message events, Bearer authentication, task-correlation checks, canonical-payload replay suppression, durable task correlation and cross-adapter approval denial. Full portfolio QA [#471](https://github.com/DJM2050/BARI_AI_ML_Agentic_Portfolio_v2.2.0/actions/runs/50825074330) and documentation-inclusive QA [#473](https://github.com/DJM2050/BARI_AI_ML_Agentic_Portfolio_v2.2.0/actions/runs/50825105914) also passed, including the package build. CI verifies that the default local run fails closed and the explicitly approved local staging path succeeds. These results validate local code and mocked contracts—not live vendor interoperability, tenant configuration, external identity verification or production readiness.

## Validation

```bash
python -m pip install -e '.[dev]'
pytest -q
```

The tests establish local prototype behavior only. Optional adapters should be tested separately with pinned dependency versions before adoption. No vendor benchmark, production readiness or external integration claim is made.

## Durable checkpoint and recovery extension

The `bari_agentic_lab.durable.DurableAgentControlPlane` wrapper adds sequential local recovery:

```python
from pathlib import Path
from bari_agentic_lab.durable import DurableAgentControlPlane

control = DurableAgentControlPlane(Path(".bari-agent-workspace"))
state = control.run("Prepare a governed documentation proposal", run_id="demo-001")
# A default run is blocked pending approval and saved under checkpoints/.
resumed = control.resume("demo-001", approval_id="APPROVAL-123")
print(resumed.status)  # staged
```

- Checkpoints are atomically replaced JSON files under `checkpoints/<run_id>.json`.
- Run IDs are constrained to safe letters, digits, underscores and hyphens.
- Recovery advances only from `blocked_pending_approval`; it does not repeat the completed observation step.
- A completed run is returned unchanged on subsequent resume calls.
- The logical proposal has a stable SHA-256 idempotency key.
- The staged artifact is scoped to `staged/<run_id>/`; conflicting pre-existing content is rejected by the underlying staging tool.

**Operational boundary:** this is a single-process/local-filesystem reference implementation. It does not provide multi-process locking, distributed leases, encrypted checkpoint storage, tamper-evident signatures, identity-backed approvals, or crash-consistent transactions across the checkpoint and artifact files. Do not share a workspace between concurrent workers or use the demo approval token as an enterprise authorization mechanism.


## OpenTelemetry observability (opt-in)

Install the optional SDK:

```bash
python -m pip install -e '.[observability]'
```

The lab provides `create_in_memory_tracer()` and `record_run_summary(tracer, state)`. The example uses an in-memory exporter only; it does not configure OTLP, HTTP, gRPC, or a vendor backend.

The summary span records run ID, status, event/observation counts, approval presence and event names. It intentionally excludes objectives, prompts, tool arguments, artifact contents and approval references. Production exporters, sampling, retention, access controls and redaction policy must be configured and reviewed by the adopting organization.

This is optional instrumentation, not a continuously running telemetry service.


## External agent and workflow adapter contracts

The provider-neutral contract in `bari_agentic_lab.adapters.contracts` defines bounded task metadata, a runtime protocol, and validation of returned workspace files (task identity, relative paths, symlinks, file count/size and SHA-256 evidence). It does not launch OpenHands or provision a sandbox.

- [Agent runtime adapter contract](src/bari_agentic_lab/adapters/contracts.py) — bounded tasks and returned-workspace evidence validation.
- [n8n webhook contract parser](src/bari_agentic_lab/adapters/webhook.py) — server-derived risk, authenticated tenant context, capability authorization and request fingerprinting.
- [A2A 1.0 state translator](src/bari_agentic_lab/adapters/a2a.py) — maps all eight protocol task states; remote authorization requests do not grant BARI approval.


See [Agent Orchestration Adapter Contracts](../../docs/AGENT_ORCHESTRATION_ADAPTER_CONTRACTS.md) for the OpenHands HTTP client, n8n intake contract, UiPath queue adapter, A2A 1.0 client, security requirements and acceptance gates. The [Workflow Automation Portfolio](../../docs/WORKFLOW_AUTOMATION_PORTFOLIO.md) defines WF-01–WF-13 across enterprise IT, infrastructure, telecom, cybersecurity, digital health and software delivery. These are mock-tested integration prototypes and workflow templates; no live vendor connection is enabled.


## Integration maturity

| Capability | Current status | Evidence boundary |
|---|---|---|
| Core policy, approval and local staging | Implemented and CI-tested | Deterministic local reference lab |
| Durable checkpoint/recovery | Implemented and CI-tested | Sequential local filesystem only |
| Idempotent staging | Implemented and CI-tested | Same-content replay accepted; conflicting content rejected |
| OpenTelemetry | Implemented and CI-tested | Opt-in in-memory exporter; no remote collector configured |
| OpenHands | HTTP client and mocked tests | No live Agent Server, sandbox or external execution |
| n8n | Strict parser, inactive workflow template, SQLite idempotency ledger, local intake service and WSGI gateway | No deployed TLS gateway, production identity resolver, shared multi-host database or live n8n instance |
| UiPath | Approved queue submission, read-only status client, WF-10 lifecycle assessment and mocked tests | No tenant OAuth, queue or Robot execution; no automatic retries or remote output exposure |
| A2A 1.0 | HTTP+JSON client, injected Agent Card JWS verifier contract, WF-13 data-sharing preflight and guarded dispatch, bounded SSE task streaming, standard push-notification verifier (Bearer auth, StreamResponse validation, task binding and bounded replay suppression), durable SQLite task correlation and BARI-specific HMAC callback verifier/replay ledger | No live peer, deployed webhook endpoint, trusted DLP/identity verifier, production JWS verifier/key store or peer conformance claim; SQLite is single-host only |
| MCP | Optional read-only local fixture server | No external client interoperability claim |


## Workflow automation portfolio

The cross-domain workflow catalogue is maintained in [Workflow Automation Portfolio](../../docs/WORKFLOW_AUTOMATION_PORTFOLIO.md). Thirteen packs have executable local source and automated tests: WF-01 incident triage, WF-02 change governance, WF-03 site readiness, WF-04 telecom KPI anomaly investigation, WF-05 cybersecurity alert triage, WF-06 health data-quality triage, WF-07 FinOps review, WF-08 SDLC assurance, WF-09 document intake preflight, WF-10 UiPath queue lifecycle assessment, WF-11 backup/DR assurance and WF-12 access request governance and WF-13 A2A delegation preflight with guarded dispatch. WF-09 validates metadata only; restricted, confidential and personal-data records are blocked pending review, and eligible records are candidates for separately approved UiPath queue submission. They generate triage decisions and evidence only; they do not create tickets, approve or execute changes, accept sites, contain threats, modify network state or make clinical decisions. The wider catalogue defines 13 reusable workflow patterns:
- ITSM incident triage and change approval.
- Infrastructure site readiness, backup/DR assurance and identity request lifecycle.
- Telecom anomaly investigation and cybersecurity alert triage.
- Digital-health data-quality/referral follow-up.
- FinOps/investment review and AI-native SDLC assurance.
- UiPath document processing and A2A specialist-agent delegation.

Implementation sources: [Workflow registry](src/bari_agentic_lab/workflows/workflow_catalog.py) · [WF-01](src/bari_agentic_lab/workflows/incident_triage.py) · [WF-02](src/bari_agentic_lab/workflows/change_governance.py) · [WF-03](src/bari_agentic_lab/workflows/site_readiness.py) · [WF-04](src/bari_agentic_lab/workflows/telecom_anomaly.py) · [WF-05](src/bari_agentic_lab/workflows/security_alert_triage.py) · [WF-06](src/bari_agentic_lab/workflows/health_data_quality.py) · [WF-07](src/bari_agentic_lab/workflows/finops_review.py) · [WF-08](src/bari_agentic_lab/workflows/sdlc_assurance.py) · [WF-09](src/bari_agentic_lab/workflows/document_intake.py) · [WF-10](src/bari_agentic_lab/workflows/uipath_lifecycle.py) · [WF-11](src/bari_agentic_lab/workflows/backup_dr_assurance.py) · [WF-12](src/bari_agentic_lab/workflows/access_request_governance.py) · [WF-13](src/bari_agentic_lab/workflows/a2a_delegation.py). The n8n export at [workflows/n8n/bari-governed-task-intake.json](../../workflows/n8n/bari-governed-task-intake.json) is inactive by design. The local WSGI gateway, intake service and SQLite idempotency ledger are implemented and tested, but no gateway deployment or n8n instance is connected. Do not activate the template until the production identity resolver, TLS/private deployment, shared persistence and approval lifecycle are deployed and verified.


WF-11 evaluates backup freshness against RPO, restore-test age against policy, observed restore duration against RTO, and backup integrity/encryption/immutability/offsite controls. It produces an evidence-based readiness or recovery-review outcome only; it never starts backup, restore or failover actions. WF-13 validates remote agent origin, data classification, personal-data flags, capability scope and evidence requirements before dispatch. Confidential/restricted or personal data is blocked; all remote data requires a trusted data-policy verifier, and internal data additionally requires an external data-owner verifier. Its guarded dispatch helper then invokes the A2A client, which independently checks the exact BARI approval. The preflight never self-authorizes. WF-12 validates access requests against an explicit role allowlist, standard/privileged duration limits, the structure of independent manager and resource-owner approval evidence, and additional security approval evidence for privileged roles. It can mark a request ready for an IAM ticket but never provisions or revokes access; enterprise identity-backed approver verification, approval expiry validation and IAM execution remain mandatory downstream controls.\n\nWF-10 is a read-only queue-state observer. It verifies the returned UiPath queue item ID and expected reference before classifying the state. Successful items are recorded as completed; failed, abandoned, retried, unknown or identity-mismatched states are routed to local human review. It does not trigger Robot jobs, retry side effects, mutate queue items or expose remote output.\n