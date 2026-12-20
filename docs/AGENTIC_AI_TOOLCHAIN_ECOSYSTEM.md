# Agentic AI Toolchain & Platform Ecosystem

**Status:** architecture and evaluation catalogue  
**Owner:** BARI Technologies — AI Engineering & Agentic Systems  
**Last reviewed:** 2026-12-20

This catalogue maps selected agentic frameworks, coding agents, visual automation tools, enterprise platforms and interoperability protocols to the existing BARI engineering portfolio. It is an engineering decision aid, not a claim that every listed vendor platform has been installed, licensed, integrated or production-validated.

## 1. Integration principles

1. **Keep the agent core portable.** Domain logic, task contracts, policies, evaluations and tool schemas should remain independent of a single vendor runtime.
2. **Separate orchestration from execution.** Frameworks plan and coordinate; coding agents operate in bounded development environments; workflow engines provide durable triggers and retries; enterprise platforms provide identity, audit, data and business-system controls.
3. **Make authority explicit.** Every tool call has an identity, scope, side-effect classification, budget, timeout, approval requirement and audit record.
4. **Test behavior, not vendor claims.** Run the same task/evaluation suite across candidate frameworks and agents. Compare task success, policy violations, recovery, latency, token/tool cost, trace completeness and operator effort.
5. **Use standards at boundaries.** Prefer MCP for tool/data context and A2A for agent-to-agent delegation where supported. Treat protocol compatibility as a tested integration, not an assumption.
6. **Keep human accountability.** High-impact financial, clinical, security, production and customer-facing actions require explicit approval and rollback or compensation design.

## 2. Frameworks and SDKs

| Tool | Primary fit | BARI portfolio mapping | Adoption posture |
|---|---|---|---|
| [LangGraph](https://langchain-ai.github.io/langgraph/) | Stateful, branching, checkpointed agent workflows | Projects 07, 18, 27, 33 | **Priority evaluation** for long-running, approval-aware orchestration |
| [CrewAI](https://docs.crewai.com/) | Role-based crews and structured multi-agent processes | Projects 07, 11, 13, 27 | **Prototype candidate** for role/team workflow patterns |
| [AutoGen](https://microsoft.github.io/autogen/) | Historical multi-agent collaboration and research workflows | Projects 07, 27 | **Legacy compatibility only**; verify current project status and migration path before new adoption. Evaluate Microsoft's Agent Framework or community-maintained alternatives for new work |
| [Mastra](https://mastra.ai/docs) | TypeScript agent applications, workflows and observability | Projects 11, 17, 33 | **Priority evaluation** for TypeScript-first application teams |
| [Vercel AI SDK](https://ai-sdk.dev/docs/introduction) | TypeScript model calls, streaming, UI and tool loops | Projects 08, 24, 33 | **Priority evaluation** as an application/model interface layer; pair with durable orchestration when required |
| [Inngest AgentKit](https://www.inngest.com/docs/agent-kit) | Durable, event-driven agent execution and multi-agent workflows | Projects 11, 13, 27, 33 | **Priority evaluation** for retries, event triggers and long-running workflows |

## 3. Coding and execution agents

These are developer-facing execution environments, not interchangeable backend orchestration frameworks. They should be evaluated against the same repository task pack and least-privilege policy.

| Tool | Primary fit | BARI mapping | Evaluation focus |
|---|---|---|---|
| [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) | Terminal/IDE coding agent | AI-Native Engineering; Projects 01, 02, 10, 18 | Repository comprehension, patch quality, test discipline, permissions |
| [OpenHands](https://docs.openhands.dev/) | Open-source coding agent and self-hosted automation environment | AI-Native Engineering; Projects 02, 07, 08, 18 | Sandboxing, task isolation, reproducibility, ACP-compatible agent support |
| [Augment Code](https://www.augmentcode.com/) | Enterprise repository-context coding assistant | AI-Native Engineering; Projects 05, 10 | Large-repository retrieval, access controls, code-review quality, data handling |
| [Kilo Code](https://kilocode.ai/) | Open-source, model-flexible IDE agent | Projects 01, 02, 08, 18 | Local development workflow, model configuration, permission boundaries |
| [Parade](https://parade.dev/) | Parallel agent workspaces (verify product availability and current project status before selection) | AI-Native Engineering; Projects 07, 10, 18 | Workspace isolation, merge conflicts, parallel-task coordination and auditability |

**Operational boundary:** do not grant coding agents unrestricted production credentials, shell access to sensitive hosts, or direct deployment authority. Use disposable workspaces, scoped tokens, branch protection, mandatory tests, code-owner review and signed release evidence.

## 4. Visual and low-code workflow builders

| Tool | Primary fit | BARI mapping | Adoption posture |
|---|---|---|---|
| [n8n](https://docs.n8n.io/) | Event-driven workflow automation with API integrations and AI nodes | Projects 11–17, 33; Infrastructure INF-12/17/18 | **Priority evaluation** for integration-heavy operational workflows |
| [Flowise](https://docs.flowiseai.com/) | Visual construction of LLM, RAG and agent flows | Projects 19, 23, 27, 34 | **Prototype/evaluation** for rapid flow design; apply versioning, secrets and deployment controls |

Visual workflow exports should be version-controlled, reviewed and promoted through environments. Credentials belong in a secrets manager, not exported workflow files. Include idempotency keys, retry limits, dead-letter handling and human escalation for side-effecting nodes.

## 5. Enterprise platforms and cloud runtimes

| Platform | Primary fit | BARI mapping | Selection considerations |
|---|---|---|---|
| [Google Cloud Vertex AI Agent Builder / Gemini ecosystem](https://cloud.google.com/products/agent-builder) | Managed agent development, grounding and Google Cloud integration | Projects 11, 15, 33 | IAM, data residency, grounding, observability, service limits and total cost |
| [Google Antigravity](https://antigravity.google/) | Agent-first developer environment | AI-Native Engineering; Projects 01, 02, 18 | Developer workflow, repository permissions, review controls and enterprise administration |
| [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/) | Managed runtime and operational services for agents across frameworks/models | Projects 11, 15, 27, 33 | Runtime isolation, identity, observability, memory, network boundaries and regional availability |
| [Microsoft Copilot Studio](https://learn.microsoft.com/en-us/microsoft-copilot-studio/) | Low-code enterprise agents and workflows across Microsoft business applications | Projects 11–17, 33 | Microsoft 365/Power Platform fit, tenant governance, connectors, licensing and DLP |
| [Salesforce Agentforce](https://developer.salesforce.com/docs/ai/agentforce/guide/get-started.html) | CRM-native customer and employee agents | Projects 11, 13, 14, 17 | Salesforce data permissions, action limits, audit, testing and CRM process fit |
| [UiPath Agentic Automation](https://www.uipath.com/product/agentic-automation) | Agentic orchestration alongside RPA, APIs and enterprise process automation | Projects 11–18; Infrastructure INF-12/17/18 | Human exception handling, process controls, audit, robot coexistence and ROI |

**Architecture rule:** a managed platform is an execution/deployment option, not the portfolio's canonical source of business logic. Keep reusable policy, schemas, test fixtures and evaluation datasets outside proprietary visual builders where practical.

## 6. Protocols and interoperability

| Protocol | Role | BARI use |
|---|---|---|
| [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) | Standardized connection from AI applications to tools, resources and prompts | Projects 08, 14, 18, 33; expose approved GitHub, database, documentation and operational tools |
| [Agent2Agent (A2A)](https://a2a-protocol.org/) | Agent discovery, task delegation and interoperable agent communication | Projects 07, 11, 13, 27; delegate bounded work between specialist agents |
| [Agent Communication Protocol (ACP)](https://agentcommunicationprotocol.dev/) | Earlier agent communication initiative; its relationship to A2A has evolved | Treat as historical/compatibility context and verify current implementation guidance before choosing it for a new integration |

MCP and A2A solve related but distinct problems: MCP connects an agent to tools and context; A2A coordinates work between agents. Do not conflate either protocol with authentication, authorization, policy enforcement or business workflow governance. Protocol adoption still requires identity binding, schema validation, trust boundaries, rate limits, replay protection where applicable, audit and human approval.

## 7. Recommended BARI reference stack

A pragmatic, portable starting point for the portfolio is:

- **Python agent orchestration:** LangGraph for stateful workflows; retain the existing BARI harness and evaluation contracts as the control plane.
- **TypeScript application layer:** Vercel AI SDK or Mastra where a TypeScript product surface is required.
- **Durable event execution:** evaluate Inngest AgentKit for resumable/event-driven workloads; compare against existing workflow/runtime needs before standardizing.
- **Tool connectivity:** MCP servers behind the existing secure tool gateway (Project 08).
- **Agent-to-agent:** A2A only where independently operated agents need explicit task delegation.
- **Visual automation:** n8n for cross-system workflows; Flowise for visual RAG/agent prototyping.
- **Coding-agent evaluation:** OpenHands plus one commercial coding agent in isolated, policy-controlled workspaces.
- **Enterprise deployment options:** Bedrock AgentCore, Google Cloud and Microsoft Copilot Studio according to customer cloud, identity, data and compliance constraints; Agentforce and UiPath where CRM/RPA ecosystems justify them.
- **Observability and assurance:** existing OpenTelemetry/MLflow patterns, policy events, deterministic evaluation, audit evidence and human approvals.

This is a **reference architecture recommendation**, not a claim that the complete stack is already deployed or that every platform has a working adapter in this repository.

## 8. Mapping to existing BARI projects

| Existing project | Toolchain capability to exercise |
|---|---|
| 02 — Code Review Sentinel | Claude Code, OpenHands, Kilo Code and Augment Code evaluation harness |
| 07 — Human-Agent Engineering Control Plane | LangGraph, CrewAI, Mastra and A2A orchestration patterns |
| 08 — Secure Tool Gateway | MCP server/client boundary, tool allowlists, approval and audit |
| 11 — BARI Agentic Enterprise OS | n8n, Copilot Studio, Agentforce and UiPath workflow integration patterns |
| 13 — Digital Workforce & AgentOps Control Tower | durable execution, worker identity, task lifecycle and escalation |
| 14 — Data/AI Product Marketplace | governed MCP tool/resource catalogue and API contracts |
| 18 — Agent Harness Engineering Lab | framework-neutral task/evaluation contract and comparative benchmarks |
| 19 / 23 / 34 — RAG projects | Flowise, LangGraph, Mastra and managed grounding integration candidates |
| 27 — Long-Horizon Agent Orchestrator | checkpointing, retries, resumability, A2A delegation and durable execution |
| 33 — Production AI Platform Integration Stack | runtime adapters, telemetry, model gateway and deployment profiles |
| AI-Native Engineering Projects 35–40 | coding-agent isolation, repository controls, SBOM, attestations and release admission |

## 9. Adoption scorecard

Every candidate integration should be scored from 1 (weak) to 5 (strong), with evidence attached.

| Dimension | What must be demonstrated |
|---|---|
| Task reliability | Success rate on a fixed, representative task suite |
| State and recovery | Checkpointing, retries, resume after interruption, idempotency |
| Tool safety | Least privilege, schema validation, approval and side-effect controls |
| Observability | Traceable model, tool, workflow and policy events |
| Evaluation | Repeatable tests, regression detection and failure analysis |
| Portability | Exportability, open interfaces and migration effort |
| Security and privacy | Tenant isolation, secrets handling, retention and data processing terms |
| Economics | Cost per successful task, latency and operator effort |
| Operability | Deployment, upgrades, support, backup and incident procedures |

No vendor should be selected solely on feature count or demo quality. Run a common benchmark with representative BARI tasks, synthetic data, fixed model settings and recorded versions.

## 10. Phased implementation roadmap

1. **Baseline (first):** preserve the framework-neutral BARI harness, task contracts, eval suite, tool gateway and OpenTelemetry evidence.
2. **Python interoperability — local vertical slice validated:** the control-plane lab combines the deterministic approval-gated runtime, optional LangGraph orchestration, read-only MCP fixture, durable local checkpoints, idempotent staging and opt-in in-memory OpenTelemetry. Hosted CI run [#19](https://github.com/DJM2050/BARI_AI_ML_Agentic_Portfolio_v2.2.0/actions/runs/50650685950) passed the local lab tests and fail-closed/approved staging checks. This remains a local reference implementation, not a production deployment.
3. **External adapter contracts — local suite validated:** the repository now has framework-neutral coding-agent task/result validation, an n8n webhook parser with verified-tenant context, server-side capability authorization, derived risk and request fingerprints, and an A2A 1.0 state translator covering all eight task states. CI run [#31](https://github.com/DJM2050/BARI_AI_ML_Agentic_Portfolio_v2.2.0/actions/runs/50650992496) passed the hardened adapter suite, including malformed-input, capability-escalation and idempotency tests. No OpenHands server, n8n endpoint or A2A peer is connected.
4. **OpenHands Agent Server client — local mock-tested:** a standard-library HTTP client now supports session-key authentication, workspace-root scoping, an explicit file-editor/task-tracker tool allowlist, bounded responses, and separate BARI approval gates for message submission and the execution trigger. Next gate: a pinned, authenticated Agent Server in a disposable container workspace.
5. **n8n workflow — template published:** strict intake parsing, an inactive importable workflow export, a SQLite WAL idempotency ledger and a local intake service with approval holds are implemented and mock-tested. Next gate: expose the service through a private authenticated BARI HTTP gateway, replace local SQLite with managed shared persistence for multi-host deployment, then test against a self-hosted n8n instance.
6. **UiPath Orchestrator — queue adapter mock-tested:** approved queue-item submission uses injected bearer credentials, folder scoping, primitive-only payloads and stable references. Next gate: non-production tenant OAuth, unique-reference queue configuration and Robot execution tests.
7. **A2A 1.0 client — local mock-tested:** Agent Card discovery, HTTP+JSON task submission, polling and A2A-Version headers are implemented; remote AUTH_REQUIRED maps to a BARI local approval hold. Next gate: live peer interoperability, signed Agent Card verification, streaming and authenticated push callbacks.
8. **Workflow automation portfolio:** WF-01–WF-12 catalogue covers ITSM, change governance, site handover, telecom anomaly triage, cybersecurity alert triage, digital-health data quality, FinOps, SDLC assurance, UiPath document processing, A2A delegation, backup/DR evidence and identity requests. WF-01 incident triage, WF-02 change governance preflight, WF-03 site readiness, WF-04 telecom KPI anomaly triage, WF-05 cybersecurity alert triage and WF-06 digital-health data-quality triage now have deterministic source and automated tests; the other packs remain design targets until executable assets and acceptance evidence are added.
9. **TypeScript and additional enterprise adapters:** consume the same versioned task/tool contract from Mastra or Vercel AI SDK, then add cloud/CRM/RPA integrations only when a customer use case, tenant, credentials, licensing and security review are available.

### Minimum acceptance gates

- Unit and contract tests for every adapter.
- No secrets in source, fixtures, workflow exports or logs.
- Deny-by-default tool permissions and explicit side-effect classification.
- Approval required for production, financial, clinical, security and customer-impacting actions.
- Timeouts, bounded retries, rate limits, idempotency and cancellation.
- Trace IDs across agent, tool and workflow boundaries.
- Deterministic regression suite and recorded benchmark report.
- Threat model, deployment runbook, rollback/compensation plan and operator ownership.

## 11. Source references

- IBM, [What is agentic AI?](https://www.ibm.com/think/topics/agentic-ai)
- Google Cloud, [What is agentic AI?](https://cloud.google.com/discover/what-is-agentic-ai)
- LangGraph, [Documentation](https://langchain-ai.github.io/langgraph/)
- CrewAI, [Documentation](https://docs.crewai.com/)
- Microsoft, [AutoGen documentation](https://microsoft.github.io/autogen/)
- Mastra, [Documentation](https://mastra.ai/docs)
- Vercel, [AI SDK documentation](https://ai-sdk.dev/docs/introduction)
- Inngest, [AgentKit documentation](https://www.inngest.com/docs/agent-kit)
- OpenHands, [Documentation](https://docs.openhands.dev/)
- AWS, [Bedrock AgentCore documentation](https://docs.aws.amazon.com/bedrock-agentcore/)
- Microsoft, [Copilot Studio documentation](https://learn.microsoft.com/en-us/microsoft-copilot-studio/)
- Salesforce, [Agentforce developer documentation](https://developer.salesforce.com/docs/ai/agentforce/guide/get-started.html)
- MCP, [Official specification](https://modelcontextprotocol.io/)
- A2A, [Official protocol site](https://a2a-protocol.org/)

---

**Integrity statement:** listing a tool here means it has been mapped as a candidate or architecture option. It does not mean BARI has an account, license, vendor certification, deployed connector, production integration or benchmark result for that product.
