# BARI Workflow Automation Packs

Version-controlled workflow assets and implementation contracts for BARI Technologies.

- [Workflow Automation Portfolio](../docs/WORKFLOW_AUTOMATION_PORTFOLIO.md)
- [n8n governed task intake template](n8n/bari-governed-task-intake.json)
- [Agent orchestration adapter contracts](../docs/AGENT_ORCHESTRATION_ADAPTER_CONTRACTS.md)

## Status

The n8n workflow is a configurable template, not a live integration. It expects a separately deployed BARI intake gateway at `BARI_CONTROL_PLANE_URL`, plus n8n credentials configured in the target instance. Do not activate it until the gateway endpoint, authentication, persistent idempotency, tenant policy and approval lifecycle have passed integration tests.

UiPath and A2A adapters currently have local mocked contract tests. No external tenant or peer agent is connected.

## Workflow design rules

- Keep secrets in the target platform's credential store.
- Never accept tenant identity, risk classification or approval status from an untrusted payload.
- Use a stable request ID and durable idempotency store.
- Route writes and high-impact actions through BARI approval.
- Do not blindly retry side-effecting HTTP POST requests.
- Keep workflow logs free of secrets and sensitive business/health data.
