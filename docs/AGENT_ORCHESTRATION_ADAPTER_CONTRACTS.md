# BARI Agent Orchestration Adapter Contracts

**Status:** interface and integration design; external runtime connections are not enabled.

This document defines the boundary between the BARI control plane and external agent/workflow systems. The local code validates task/result metadata; it does not start an OpenHands service, create a container sandbox, connect to n8n, or implement the A2A wire protocol.

## 1. OpenHands-compatible coding-agent boundary

The Python contracts are in `bari_agentic_lab.adapters.contracts` and `bari_agentic_lab.adapters.webhook`:

- `AgentTask`: bounded objective, constraints, declared capabilities and output limits.
- `AgentRuntimeAdapter`: provider-neutral execution interface.
- `AgentResult`: explicit terminal status and reported changed files.
- `validate_result`: verifies task identity, safe relative paths, no symlink evidence, file existence, count/size limits and SHA-256 evidence.

**Required deployment pattern:** provision a disposable workspace through an independently managed container/VM sandbox; give the agent only that workspace; restrict network and credentials; capture output; validate the returned files; then route changes through the existing human approval and staging controls. The adapter contract is not itself a sandbox and must not be treated as one. The current Agent Server documentation states that API authentication is disabled by default; before exposing it to another process, container, host or user, configure indexed session API keys and the secret key, and send the session key in the `X-Session-API-Key` header. Keep local-only test servers bound to `127.0.0.1`; do not expose an unauthenticated server.

A concrete BARI adapter should use the supported SDK/Agent Server client interface, pin a tested release, configure a remote isolated workspace (for example, a container or Kubernetes sandbox), and verify API authentication, tenant isolation, resource limits and network egress. No live OpenHands SDK/API binding is claimed in this release.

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

The local parser enforces a 16 KiB body limit, strict field set, server-supplied tenant identity, caller capability authorization, server-derived risk, tenant-scoped idempotency key and canonical request fingerprint. It does not persist the deduplication store or expose an HTTP listener. No live n8n workflow or webhook endpoint is configured.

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

No A2A client/server implementation or external agent interoperability is claimed in this release.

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
