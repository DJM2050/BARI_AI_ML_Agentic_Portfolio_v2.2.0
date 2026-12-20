# BARI Agent Orchestration Adapter Contracts

**Status:** interface and integration design; external runtime connections are not enabled.

This document defines the boundary between the BARI control plane and external agent/workflow systems. The local code validates task/result metadata; it does not start an OpenHands service, create a container sandbox, connect to n8n, or implement the A2A wire protocol.

## 1. OpenHands-compatible coding-agent boundary

The Python contract is in `bari_agentic_lab.adapters.contracts`:

- `AgentTask`: bounded objective, constraints, declared capabilities and output limits.
- `AgentRuntimeAdapter`: provider-neutral execution interface.
- `AgentResult`: explicit terminal status and reported changed files.
- `validate_result`: verifies task identity, safe relative paths, no symlink evidence, file existence, count/size limits and SHA-256 evidence.

**Required deployment pattern:** provision a disposable workspace through an independently managed container/VM sandbox; give the agent only that workspace; restrict network and credentials; capture output; validate the returned files; then route changes through the existing human approval and staging controls. The adapter contract is not itself a sandbox and must not be treated as one.

No OpenHands SDK/API binding is claimed. A concrete adapter should be implemented only against a pinned, tested OpenHands deployment/API contract.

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
  "requested_capabilities": ["read_workspace"],
  "risk": "read"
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
- Map requested capabilities to server-side policy; reject escalation.
- Use asynchronous job status for long-running work; do not keep webhook requests open.
- Do not return secrets, prompts, raw tool output or sensitive file content to workflow logs.
- Treat retries as at-least-once delivery; deduplicate by authenticated tenant + request ID.
- Route every write/high-risk action through the BARI approval mechanism.

No live n8n workflow or webhook endpoint is configured.

## 3. A2A interoperability boundary

The future A2A adapter should translate BARI task state to and from the published Agent2Agent protocol while keeping BARI policy authoritative. Required mapping:

| BARI control-plane concept | A2A-facing concept |
|---|---|
| Task ID | Task identifier / correlation ID |
| Objective and constraints | Task message and parts |
| Agent capability profile | Agent Card capabilities |
| Pending approval | BARI policy hold; do not signal task completion |
| Completed/failed/needs approval | Explicit task-state mapping |
| Evidence digests | BARI-side evidence references; share only authorized metadata |

The adapter must verify agent identity, authenticate transport, validate message/task state transitions, enforce tenant boundaries, prevent replay, and treat remote agent output as untrusted. A2A support must not bypass the BARI tool gateway or approval gates.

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
- **A2A:** the current released protocol specification is **1.0.0**. It defines Agent Cards, messages, parts, tasks, artifacts, streaming and push notifications. Use the [A2A 1.0.0 specification](https://a2a-protocol.org/v1.0.0/specification/). The BARI mapping above is conceptual until protocol-level conformance tests are implemented.

These references describe upstream capabilities; they do not imply that BARI has connected to or validated those external systems.
