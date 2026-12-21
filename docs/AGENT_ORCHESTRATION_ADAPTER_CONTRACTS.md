# BARI Agent Orchestration Adapter Contracts

**Status:** interface and integration design; external runtime connections are not enabled.

This document defines the boundary between the BARI control plane and external agent/workflow systems. The local code validates task/result metadata and includes mock-tested HTTP adapters; it does not start an OpenHands service, create a container sandbox, connect to a live n8n tenant, or provide a production A2A deployment.

## 1. OpenHands-compatible coding-agent boundary

The Python contracts are in `bari_agentic_lab.adapters.contracts` and `bari_agentic_lab.adapters.webhook`:

- `AgentTask`: bounded objective, constraints, declared capabilities and output limits.
- `AgentRuntimeAdapter`: provider-neutral execution interface.
- `AgentResult`: explicit terminal status and reported changed files.
- `validate_result`: verifies task identity, safe relative paths, no symlink evidence, file existence, count/size limits and SHA-256 evidence.

**Required deployment pattern:** provision a disposable workspace through an independently managed container/VM sandbox; give the agent only that workspace; restrict network and credentials; capture output; validate the returned files; then route changes through the existing human approval and staging controls. The adapter contract is not itself a sandbox and must not be treated as one. The current Agent Server documentation states that API authentication is disabled by default; before exposing it to another process, container, host or user, configure indexed session API keys and the secret key, and send the session key in the `X-Session-API-Key` header. Keep local-only test servers bound to `127.0.0.1`; do not expose an unauthenticated server.

A concrete standard-library HTTP client for the self-hosted Agent Server REST API is implemented with mocked transport tests. It avoids adding the OpenHands SDK dependency to the core lab. Live server compatibility, isolated runtime provisioning and end-to-end execution remain unverified.

## 2. n8n webhook integration contract

A future n8n workflow may submit a task to a private BARI gateway. The gateway—not the workflow payload—must determine caller identity, authorization, allowed capabilities and approval requirements.

Example inbound payload:

```json
{
  "schema_version": "1.0",
  "request_id": "n8n-2026-000042",
  "task_id": "infra-doc-review-042",
  "objective": "Review a proposed infrastructure runbook change",
  "constraints": ["Read-only review", "Do not execute commands"],
  "requested_capabilities": ["read_workspace"]
}
```

Expected gateway response:

```json
{
  "schema_version": "1.0",
  "request_id": "n8n-2026-000042",
  "status": "accepted",
  "control_plane_run_id": "run-...",
  "approval_required": false
}
```

Contract requirements:
- HTTPS endpoint behind an authenticated gateway; no unauthenticated public webhook.
- Validate schema, request size, request ID and replay/idempotency key.
- Resolve caller identity from verified credentials, never from a user-supplied JSON field.
- Supply verified tenant identity and the caller's server-side authorized-capability set to the parser; reject capability escalation. The client cannot submit a trusted tenant or risk classification. Derive risk from the requested capability set (read, write, high) on the server.
- Use asynchronous job status for long-running work; do not keep webhook requests open.
- Do not return secrets, prompts, raw tool output or sensitive file content to workflow logs.
- Treat retries as at-least-once delivery; deduplicate by authenticated tenant + request ID. Persist the canonical request fingerprint beside the idempotency key: an exact retry may replay the prior response, but the same key with a different fingerprint must be rejected as a conflict.
- Route every write/high-risk action through the BARI approval mechanism.

The local parser enforces a 16 KiB body limit, strict field set, server-supplied tenant identity, caller capability authorization, server-derived risk, tenant-scoped idempotency key and canonical request fingerprint. A local WorkflowIntakeService persists intake decisions in SQLite, and an authenticated WSGI app exposes POST /v1/workflows/intake through an injected principal resolver. The gateway is not deployed, and no live n8n workflow or webhook endpoint is configured.

## 3. A2A interoperability boundary

The future A2A adapter should translate BARI task state to and from the published Agent2Agent protocol while keeping BARI policy authoritative. Required mapping:

| BARI control-plane concept | A2A-facing concept |
|---|---|
| Task ID | Task identifier / correlation ID |
| Objective and constraints | Task message and parts |
| Agent capability profile | Agent Card capabilities |
| BARI approval hold | A2A `TASK_STATE_AUTH_REQUIRED` only when the remote agent is explicitly requesting authorization; otherwise keep the BARI task pending locally |
| Awaiting user clarification | A2A `TASK_STATE_INPUT_REQUIRED` |
| Running | A2A `TASK_STATE_WORKING` |
| Completed / failed / cancelled / rejected | A2A `TASK_STATE_COMPLETED` / `TASK_STATE_FAILED` / `TASK_STATE_CANCELED` / `TASK_STATE_REJECTED` |
| Submitted | A2A `TASK_STATE_SUBMITTED` |
| Evidence digests | BARI-side evidence references; share only authorized metadata |

The adapter must send the `A2A-Version: 1.0` header, verify agent identity, authenticate every request, validate task-state transitions, enforce tenant boundaries, prevent replay, and treat remote agent output as untrusted. For push notifications, authenticate the callback, validate expected task IDs and process deliveries idempotently. A2A `TASK_STATE_AUTH_REQUIRED` is not itself proof of authorization: BARI must still validate the scope and issuer of any approval before a tool action. A2A support must not bypass the BARI tool gateway or approval gates.

A minimal A2A 1.0 HTTP+JSON client is implemented for Agent Card discovery, task submission and task polling, with mocked transport tests. Live peer interoperability, Agent Card signature verification, streaming and push callback validation remain unverified.

## 4. Acceptance gates before enabling external adapters

1. Pin provider/API versions and publish compatibility tests.
2. Threat-model workspace isolation, credentials, network egress and tenant separation.
3. Verify signed caller/agent identity and scoped authorization.
4. Test duplicate delivery, timeouts, retries, cancellation and recovery.
5. Prove that rejected/expired approvals cannot be replayed.
6. Run data-leakage tests across traces, workflow logs and error paths.
7. Require independent security review before production connection.


## 5. Current upstream integration references

The contract is intentionally version-neutral, but any concrete adapter must pin its upstream implementation and compatibility suite. Reference documentation checked 20 December 2026:

- **OpenHands Software Agent SDK / Agent Server:** the current SDK documents Python, TypeScript and REST interfaces; Agent Server exposes remote execution over HTTP/WebSocket and separates the client service from the runtime/workspace. Start with the [SDK architecture overview](https://docs.openhands.dev/sdk/arch/overview) and [Agent Server package](https://docs.openhands.dev/sdk/arch/agent-server). A concrete BARI adapter should target a pinned SDK/Agent Server release and its selected Docker/Kubernetes workspace implementation.
- **n8n Webhook node:** the current Webhook node supports Basic, Header, JWT and n8n User OAuth2 authentication, and can return an immediate or workflow-completion response. Use the [Webhook node documentation](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook/) and [workflow development guide](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook/workflow-development/). BARI should still authenticate callers at the gateway and apply its own authorization policy.
- **A2A:** the current released protocol specification is **1.0.0**. It defines Agent Cards, messages, parts, tasks, artifacts, streaming and push notifications. Use the [A2A 1.0.0 specification](https://a2a-protocol.org/v1.0.0/specification/). The local state translator is in `bari_agentic_lab.adapters.a2a`; it maps all eight A2A 1.0 task states and treats `TASK_STATE_AUTH_REQUIRED` as a local approval hold only. This is not a protocol client/server and does not establish A2A conformance.

These references describe upstream capabilities; they do not imply that BARI has connected to or validated those external systems.


### Additional implementation notes

- OpenHands Agent Server security reference: configure `OH_SESSION_API_KEYS_0` (and additional indexed keys for rotation) plus `OH_SECRET_KEY`; authenticate requests with `X-Session-API-Key`. The upstream server documentation notes that authentication is off by default unless configured.
- A2A 1.0 clients send `A2A-Version: 1.0`. Its task states include `SUBMITTED`, `WORKING`, `COMPLETED`, `FAILED`, `CANCELED`, `REJECTED`, `INPUT_REQUIRED` and `AUTH_REQUIRED`. A2A explicitly leaves authorization scope and revocation semantics to the implementation; BARI must therefore keep its own approval validation.
- A2A push notifications are at-least-once in the specification; consumers must validate task identity and handle duplicate deliveries idempotently.


## 6. Local adapter contract test coverage

The local suite now covers:
- Agent task/result identity, safe workspace-relative paths, symlink rejection, output count/size limits and SHA-256 evidence.
- Webhook strict schema, 16 KiB cap, authenticated tenant scoping, server-side capability authorization, derived risk and same-ID/different-payload fingerprint conflicts.
- All eight A2A 1.0 task states, including the non-authorizing local hold for `TASK_STATE_AUTH_REQUIRED`.
- Cross-adapter approval conformance: OpenHands, UiPath and A2A must request distinct action/resource-scoped BARI approvals, must not forward approval references to vendors, and must fail closed before external mutation when the verifier is absent.
- Cross-platform acceptance matrix: durable workflow-intake replay, write-request approval hold across restart, all eight A2A task states, authenticated A2A callback replay rejection, and read-only UiPath queue lifecycle classification.
- Approval expiry/revocation and approval-verifier outage are tested as deny-before-mutation conditions across OpenHands, UiPath and A2A.


## 7. Dependency isolation and deployment decision

The current upstream OpenHands SDK release line is not a drop-in dependency for this lab's optional MCP adapter environment:

- The current `openhands-sdk` package metadata requires Python 3.12+ and brings a newer FastMCP/MCP dependency line.
- This lab's standalone MCP fixture is intentionally pinned to the MCP Python SDK 1.x API (`mcp>=1.12,<2`).
- Installing both dependency sets into one Python environment can create an incompatible MCP major-version resolution.

**Decision:** run OpenHands Agent Server as a separate process/container with its own locked dependency set. Keep the BARI control plane on its current dependency set and communicate over an authenticated internal HTTP boundary. Do not add the OpenHands SDK to the core lab environment or combine the two MCP extras. Pin the Agent Server, SDK, tools and workspace packages from a compatible upstream release set; record image digest/package lock and API version in the adapter deployment manifest.

The OpenHands Agent Server documentation distinguishes its self-hosted Agent Server API from the OpenHands Cloud app API. The Cloud V1 app-conversation API has a different endpoint/authentication model; do not assume a Cloud API key can be used as a self-hosted session API key.

### OpenHands deployment preflight

- Bind to loopback for same-host use, or a private interface behind TLS/reverse proxy and firewall allowlists for remote use.
- Configure `OH_SESSION_API_KEYS_0` and `OH_SECRET_KEY`; rotate indexed session keys under a controlled change process.
- Send `X-Session-API-Key` on Agent Server API calls.
- Restrict workspace mount to a disposable task-specific directory; do not mount the BARI source tree or host home directory by default.
- Disable unnecessary tools and browser access; constrain network egress, CPU, memory, process count and execution time at the container/VM layer.
- Treat returned files and event streams as untrusted; run BARI result validation, static analysis, tests and human approval before staging or promotion.
- Ensure logs and traces exclude API keys, LLM credentials, prompts and sensitive workspace content.


## 8. Concrete adapter prototypes added

### OpenHands Agent Server client

`bari_agentic_lab.adapters.openhands_client` provides a standard-library HTTP client for the self-hosted Agent Server. It requires a session API key, sends `X-Session-API-Key`, requires HTTPS for non-loopback hosts, refuses redirects, scopes working directories beneath a configured workspace root and restricts tools to `file_editor` and `task_tracker`. The caller supplies and persists a conversation UUID; the client stores the initial message with execution disabled, then explicitly triggers `/run` only after BARI approval. If the run trigger fails after conversation creation, the error returns the persisted conversation ID for safe inspection/recovery. Conversation creation stores the initial message without running it, then the client issues the explicit `POST /run` trigger under the same task-scoped approval decision. Follow-on message submission and standalone run calls each require the injected `ApprovalVerifier` to authorize the exact conversation scope. Missing verifier or denied/expired scope fails closed. Mutating POST requests are not retried. Mock tests cover authentication, approval-before-network, path traversal, tool denial, sanitized errors, response limits and the separate run trigger.

The client is not a sandbox. The Agent Server must run separately with a disposable task workspace, container/VM isolation, restricted egress and resource limits. Pin a server release and verify its live OpenAPI schema before deployment.

### UiPath Orchestrator queue adapter

`bari_agentic_lab.adapters.uipath` provides an HTTPS queue-item submission and read-only queue-status polling adapter for the Orchestrator `AddQueueItem` API and queue-item OData resource. Redirects are not followed, preventing bearer-token forwarding to another origin. It injects a bearer token through a provider, scopes requests to an explicit folder ID, accepts bounded primitive `SpecificContent`, requires the injected `ApprovalVerifier` to authorize the exact queue/reference scope and uses a stable queue `Reference` for duplicate detection when the target queue is configured to enforce unique references. Mock tests cover the request contract, approval gate, folder header, payload validation and sanitized errors.

This is not a live UiPath tenant connection. OAuth token acquisition/refresh, tenant/folder permissions, unique-reference queue configuration, Robot processing and business-process UAT remain deployment gates. The adapter submits queue items only; it does not directly start or control a Robot job.

### A2A 1.0 HTTP+JSON client

`bari_agentic_lab.adapters.a2a_client` provides HTTPS-only Agent Card discovery, validation of the declared HTTP+JSON 1.0 interface and same-origin endpoint, `A2A-Version: 1.0` on each request, task delegation through the injected `ApprovalVerifier` and read-only task polling. All A2A responses use strict JSON parsing that rejects duplicate object keys and non-finite numeric values. Returned remote task IDs are validated and correlated to the originating BARI task; polling checks response identity and, when supplied by the peer, the `bari/taskId` metadata. An optional SQLite task-correlation ledger now durably binds remote task IDs to BARI task IDs and agent origins; a restarted client can resolve the BARI task automatically. The ledger is a single-host reference implementation; multi-host production requires shared transactional storage. Callers may still supply `expected_bari_task_id` as an explicit cross-check. Redirects are not followed on authenticated requests. It uses the existing eight-state translator; `TASK_STATE_AUTH_REQUIRED` creates a BARI local hold and never grants authority. The client also supports A2A 1.0 HTTP+JSON `POST /message:stream` with an `application/json` request and `text/event-stream` response when the Agent Card advertises `capabilities.streaming: true`. Streaming submissions use the same BARI approval action/scope as ordinary task submissions, require `text/event-stream`, parse bounded ordered SSE events, validate the initial task and every subsequent task ID, normalize task/status updates, and stop on terminal or interrupted authorization/input states. A stream that closes while the task is still active raises a recoverable transport error so the caller can resume with task polling. Duplicate JSON keys, non-finite numbers, malformed events and oversized streams are rejected. `bari_agentic_lab.adapters.a2a_push.verify_a2a_push_notification` separately validates A2A 1.0 push deliveries: HTTPS/Bearer authentication must be enforced by the deployment boundary, the request must use `application/a2a+json`, the StreamResponse is parsed strictly, remote and BARI task identities are checked, and semantically identical JSON deliveries (canonical payload digest) are suppressed through the replay-store contract. The verifier deliberately rejects standalone Message notifications because the standard Message shape does not provide a required task ID for unambiguous task binding; task, statusUpdate and artifactUpdate notifications are supported when they carry the expected task identity. The replay key is a canonical-payload/task digest with a bounded retention window, not a standard event ID.

Agent Card signature handling now validates the A2A JWS signature envelope. If a card is signed, discovery fails closed unless an injected trusted verifier receives the configured peer origin and complete Agent Card, and returns literal `True`; `require_signed_agent_card=True` also rejects unsigned cards. The verifier contract must implement A2A 1.0 JWS (RFC 7515), JSON Canonicalization Scheme (RFC 8785), origin-bound trusted key resolution by `kid`/configured trust store, an algorithm allowlist, and key expiry/revocation checks. Unsigned cards remain allowed by default because signatures are optional in A2A 1.0; the client exposes `agent_card_signature_status` as `unsigned` or `verified`. The repository supplies the verification boundary and mocked tests, not a production JWS/key-management implementation or trusted key store. See the [A2A 1.0 Agent Card signing specification](https://a2a-protocol.org/v1.0.0/specification/).

The verifier is a trusted BARI-side callback that must validate approval existence, expiry, actor and action/resource scope; the adapter does not accept a string token as proof. Mutating task submissions are not automatically retried. Mock tests cover discovery, origin/version validation, authentication, approval gating, request shape, authorization-hold mapping, remote task identity, BARI correlation, durable restart polling and malformed status responses. Production JWS verification/key management and live peer-agent conformance remain open. A BARI-specific callback verifier also validates a signed callback envelope, timestamp freshness, exact remote/BARI task binding and one-time event claims through an injected replay-store contract. This HMAC envelope is a BARI extension, not an A2A-standard signature format. Tests cover both a fake replay store and a persistent SQLite replay ledger with atomic claims across separate store instances. SQLite is a single-host reference implementation; production multi-host deployments require a shared transactional store and a deployed callback endpoint. Callback authentication does not authorize tools or replace BARI approval.

### WF-13 A2A delegation preflight

`bari_agentic_lab.workflows.a2a_delegation` validates the requested HTTPS peer origin, data classification, personal-data flag, capability allowlist, evidence requirements and bounded remote iteration count before delegation. Confidential/restricted classifications and personal-data requests are blocked. Internal data requires a separate data-owner review. The guarded dispatch helper also requires an injected trusted data-policy verifier for every remote request, an external data-owner verifier for internal data, and an exact match between the assessed peer origin and the configured A2A client. It then calls the A2A client, which independently enforces BARI approval for the exact task and agent scope and validates returned task identity/state. This preflight does not discover peers, authenticate data classification itself, or replace the trusted data-policy/identity services; those verifiers are integration contracts and are not connected to live services here. Tests cover blocked classifications, personal-data denial, missing/failed data-policy verification, data-owner approval, peer-origin mismatch, BARI task correlation and remote task-state validation.

### n8n workflow template

`workflows/n8n/bari-governed-task-intake.json` is an inactive importable workflow template. It validates the intake envelope and forwards it to `/v1/workflows/intake`. A local `WorkflowIntakeService`, SQLite-backed idempotency ledger and WSGI gateway are implemented with bearer authentication through an injected tenant/capability principal resolver, transactional duplicate handling and same-key/different-fingerprint conflict rejection. The gateway code is not deployed; production identity resolver, TLS/reverse proxy, shared multi-host persistence, n8n credentials and end-to-end execution verification remain deployment gates. Do not activate the workflow until those components and the approval lifecycle are deployed and tested.

See [Workflow Automation Portfolio](WORKFLOW_AUTOMATION_PORTFOLIO.md) for the cross-domain WF-01–WF-13 catalogue and integration maturity matrix.


### Persistent local workflow intake

`bari_agentic_lab.adapters.idempotency.SQLiteIdempotencyStore` uses SQLite WAL and an immediate transaction to serialize first writes across concurrent local workers. It stores a tenant-scoped idempotency key, canonical request fingerprint and sanitized response. An exact duplicate replays the original response; reuse of the same key with a different fingerprint raises a conflict.

`bari_agentic_lab.adapters.workflow_intake.WorkflowIntakeService` composes this store with the strict webhook parser. Read-only requests are recorded as `accepted_pending_dispatch`; write/high-risk requests are recorded as `blocked_pending_approval`. The service deliberately does not dispatch tasks or execute tools. SQLite is suitable for the local reference lab; multi-host production deployments require a managed transactional store and an authenticated gateway.


### Shared BARI approval verifier

`bari_agentic_lab.adapters.approval.require_bari_approval` is the common external-action gate. Every adapter defaults to deny when no verifier is injected. The trusted callback receives `(approval_id, action, scope)`; it must validate the issuing authority, approver identity, expiry/revocation, one-time or replay policy, and exact action/resource scope. Callback exceptions and any result other than literal `True` deny the action. Approval references are never forwarded to external vendors as proof of authorization.

This callback is an integration boundary, not a complete identity or approval service. The live BARI approval registry and identity provider are not connected in this repository. Unit tests prove fail-closed behavior and scope propagation; they do not prove the trustworthiness of a future verifier implementation.


### Authenticated WSGI workflow gateway

`bari_agentic_lab.adapters.workflow_gateway.create_wsgi_app` exposes the n8n target route `POST /v1/workflows/intake`. It:
- Requires Bearer authentication and delegates token validation to an injected trusted principal resolver.
- Derives tenant identity and authorized capabilities from the resolved principal; request-body tenant and risk fields are rejected by the strict parser.
- Enforces JSON content type and a 16 KiB request-body limit.
- Persists the intake decision through `WorkflowIntakeService` and the SQLite idempotency ledger.
- Returns 202 for a new accepted/approval-held request, 200 for an exact replay, 403 for capability escalation, 409 for same-key/different-body conflicts and sanitized error responses.

The resolver must validate issuer, audience, expiry, revocation and tenant/capability claims. The WSGI app does not terminate TLS or implement the identity provider; deploy it behind a private TLS reverse proxy. SQLite is single-host local persistence, not a multi-host production database. The n8n export remains inactive until deployment and end-to-end tests are complete.
