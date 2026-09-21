# BARI Technologies — Agentic Enterprise OS Reference Architecture

This document is the public-safe architecture that connects the portfolio projects into one coherent AI-native operating system. All identities, data and use cases are synthetic/reference examples.

## Operating loop

`Sense → Understand → Decide → Act → Verify → Learn`

No stage bypasses identity, policy, authority, risk or human-accountability controls.

## Architecture layers

```mermaid
flowchart TB
    EX[Experience Layer\nVirtual Office / Developer / Operations Interfaces]
    WF[Workflow & Process Layer\nStateful Processes / Process Mining / Human Tasks]
    DW[Digital Workforce Layer\nHuman + Agent Registry / Skills / Capacity / Authority]
    AO[Agentic OS Control Plane\nA0-A4 Autonomy / Identity / State / Memory / Policy]
    MG[AI Gateway & Model Fabric\nRouting / Budget / Residency / Quality / Fallback]
    KF[Knowledge Fabric\nRepository Memory / RAG-ready Context / Decision Records]
    TG[Tool & Interop Fabric\nSecure Tools / MCP-style Contracts / API & Event Connectors]
    MK[Data & AI Product Marketplace\nAPIs / Data / Models / Agents / Tools / Workflows]
    DF[Data & Event Fabric\nGoverned Events / Process Evidence / Telemetry]
    TR[Trust Plane\nIdentity / Least Privilege / Authority / Audit / Human Approval]
    OP[AgentOps / Eval / Observability / FinOps\nQuality / Latency / Cost / SLO / Regression]
    SF[Sovereign Deployment Factory\nCommon Core + Country Cells]

    EX --> WF --> DW --> AO
    AO --> MG
    AO --> KF
    AO --> TG
    AO --> MK
    TG --> DF
    MK --> DF
    TR --> AO
    TR --> TG
    OP --> AO
    OP --> MG
    DF --> OP
    SF --> AO
    SF --> MG
    SF --> MK
```

## Autonomy model

| Level | Meaning | Example boundary |
|---|---|---|
| A0 | Assist only | drafting/explanation; no action |
| A1 | Retrieve/summarize | read-only enterprise knowledge |
| A2 | Recommend | recommendation with accountable human decision |
| A3 | Bounded reversible action | pre-authorized reversible operational action |
| A4 | Tightly governed autonomous action | narrow domain, hard limits, strong verification and kill switch |

Autonomy is attached to a declared agent capability, not inferred from model intelligence.

## Authority envelope

Every non-human worker should have a machine-readable envelope covering:

- allowed tools and APIs
- data/classification scope
- country/jurisdiction scope
- side-effect class
- financial/operational limits
- cost/token budget
- approved model route
- human-approval requirements
- expiry/version/owner

A reusable agent does not gain additional authority merely because another workflow can discover or invoke it.

## Side-effect classes

| Class | Example | Governance intent |
|---|---|---|
| none | query/read | data authorization still required |
| case_metadata | create note/case state | bounded A2/A3 depending on policy |
| operational_reversible | restart/retry/bounded update | typically A3 with rollback |
| material_financial | settlement/refund/ledger effect | explicit material authority + human control |
| security_privileged | account/endpoint/secret containment | separate privileged-security authority |

## Enterprise control principles

1. **Self-service does not mean self-approval.** Discovery and reuse are separate from access and authority.
2. **Standardize the platform; localize the obligation.** Country cells carry residency, regulatory, model-route and adapter differences.
3. **Process mining creates evidence; accountable owners decide.** Automation follows measured bottlenecks and risk review rather than enthusiasm for agents.
4. **AI output is a candidate contribution.** Tests, critics, verifiers and human review remain part of engineering quality.
5. **Measure useful work per cost.** Task success, latency, human override and cost per successful outcome are evaluated together.

## Mapping to runnable projects

- Agentic control plane: `11-bari-agentic-enterprise-os`
- Process intelligence: `12-process-mining-value-stream`
- Workforce/AgentOps: `13-digital-workforce-control-tower`
- Governed reuse: `14-data-ai-product-marketplace`
- Sovereign deployment: `15-sovereign-deployment-factory`
- Financial domain boundary: `16-financial-operations-os`
- Human/agent work interface: `17-virtual-office-os`
- Supporting primitives: projects 01–10
