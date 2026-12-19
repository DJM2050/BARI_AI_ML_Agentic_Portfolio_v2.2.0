# End-to-End Engineering Workflows

This document connects the portfolio's runnable engineering components into reviewable system workflows. These are reference designs grounded in the repository's current code and deployment artifacts. External services, GPU execution, Kubernetes operations and production outcomes still require environment-specific validation.

## 1. Governed agent execution

**Purpose:** execute a bounded task without allowing model output to bypass identity, policy, evaluation or human authority.

```mermaid
sequenceDiagram
    autonumber
    actor Human
    participant API as Task/API Entry
    participant Harness as Agent Harness
    participant Policy as Secure Tool Gateway
    participant Agent as Planner / Worker
    participant Tool as Approved Tool
    participant Eval as Grader / Verifier
    participant Trace as AgentOps / Telemetry

    Human->>API: Submit task and constraints
    API->>Harness: Create task contract + budget
    Harness->>Policy: Resolve identity, tools and authority
    Policy-->>Harness: Allowed capabilities + approval rules
    Harness->>Agent: Plan within task contract
    Agent->>Policy: Request tool invocation
    Policy->>Policy: Validate schema, scope, side effects and budget
    alt Approval required
        Policy-->>Human: Request explicit approval
        Human-->>Policy: Approve / reject
    end
    alt Authorized
        Policy->>Tool: Execute bounded operation
        Tool-->>Policy: Result + operation evidence
        Policy-->>Agent: Sanitized tool result
    else Denied
        Policy-->>Agent: Policy denial
    end
    Agent->>Eval: Submit candidate result + evidence
    Eval->>Eval: Run deterministic checks and quality criteria
    Eval-->>Harness: Pass / fail / abstain + findings
    Harness->>Trace: Record steps, decisions and timings
    Harness-->>Human: Result, evidence and required next action
```

**Control invariants**

- Tool execution is mediated by an explicit policy boundary.
- Approval is separate from discovery, planning and recommendation.
- A denial or missing approval must not be bypassed by retrying with a different agent.
- Budgets, timeouts, step limits and tool scopes apply to the whole run.
- Failed verification returns a blocked/failed state, not a success-shaped answer.

**Relevant implementation areas:** projects 01, 04, 07, 08, 11, 18, 26 and 27; root package AgentOps and secure integration modules.

## 2. Grounded RAG query

**Purpose:** return an answer tied to retrieved evidence, preserving citation provenance and abstaining when support is insufficient.

```mermaid
flowchart TD
    Q[User query + access context] --> API[FastAPI query endpoint]
    API --> V[Input validation / auth]
    V --> E[Embedding provider]
    E --> R[Vector retrieval]
    R -->|Optional graph context| G[Neo4j graph expansion]
    R --> C[Evidence + citation IDs]
    G --> C
    C --> S{Sufficient evidence?}
    S -->|No| A[Abstain / request better source]
    S -->|Yes| P[Grounded prompt assembly]
    P --> M[Model gateway / approved route]
    M --> O[Answer + citations + trace ID]
    A --> O
    O --> T[Telemetry / evaluation evidence]
```

**Data path and trust boundaries**

1. Authenticate and validate the request; enforce query and retrieval limits.
2. Generate embeddings using the configured provider.
3. Retrieve bounded evidence from the selected vector backend.
4. Optionally expand graph context; retain distinct citation identifiers.
5. Abstain when evidence is empty or below the configured support threshold.
6. Invoke the model gateway only with the assembled evidence context.
7. Return the answer, citations and trace identifier; record operational signals.

Retrieved documents are untrusted data. They must not become system instructions or grant tool authority. The application should apply tenant, classification and source-access filters before returning evidence.

**Relevant implementation areas:** projects 19, 23, 33 and 34; `integrations/embeddings.py`, `retrieval.py`, `rag_service.py`, `model_gateway.py` and `service_factory.py`.

## 3. ML experiment-to-release lifecycle

**Purpose:** separate experimentation and model creation from promotion into a serving route.

```mermaid
flowchart TD
    D[Approved / synthetic dataset] --> Q[Data quality, leakage and PII checks]
    Q --> F[Feature / preprocessing pipeline]
    F --> X[Experiment design + baseline]
    X --> T[Train / PEFT / fine-tune]
    T --> E[Offline evaluation + safety tests]
    E --> G{Release gates pass?}
    G -->|No| R[Reject, revise or retrain]
    G -->|Yes| L[Register immutable model + lineage]
    L --> C[Canary / shadow evaluation]
    C --> M{Operational checks pass?}
    M -->|No| B[Rollback / retain prior model]
    M -->|Yes| P[Promote approved model route]
    P --> O[Monitor quality, drift, latency and cost]
    O -->|Drift / regression| B
```

**Promotion evidence**

- Dataset provenance, licensing, privacy and leakage checks.
- Reproducible experiment configuration and baseline comparison.
- Task quality and safety evaluations on held-out data.
- Immutable model identifier, training lineage and evaluation artifact.
- Canary/shadow evidence before changing the production route.
- Drift, latency, cost and incident monitoring after promotion.

A successful training run is not equivalent to a production-approved model. Model registry metadata is evidence; promotion remains a governed decision.

**Relevant implementation areas:** projects 20–22, 25–26, 28–32 and the MLflow/PEFT integration adapters.

## 4. Production service operations

```mermaid
flowchart LR
    CI[CI: tests + QA + wheel] --> IMG[Versioned application artifact]
    IMG --> DEP[Deployment target]
    DEP --> API[FastAPI service]
    API --> RAG[RAG runtime]
    RAG --> VDB[Vector store]
    RAG --> GRAPH[Optional graph store]
    RAG --> GW[Model gateway]
    API --> OTEL[OpenTelemetry]
    RAG --> OTEL
    GW --> OTEL
    OTEL --> OBS[Collector / Prometheus / dashboards]
    OBS --> SRE[Alerting / incident response]
    SRE --> RB[Rollback / route fallback / kill switch]
    RB --> DEP
```

The current repository contains Docker, Compose and Kubernetes/Kustomize patterns, health/readiness endpoints, and telemetry adapters. A real deployment still needs pinned images/models, managed secrets, environment-specific network controls, backup/restore evidence, load tests, SLOs and rollback drills. See the [production integration architecture](PRODUCTION_INTEGRATIONS_V2_1.md), [runbook](PRODUCTION_RUNBOOK.md) and [security checklist](PRODUCTION_SECURITY_CHECKLIST.md).

## 5. Evaluation and observability contract

| Workflow | Quality signal | Operational signal | Governance signal |
|---|---|---|---|
| Agent execution | task pass rate, verifier result, regression rate | steps, retries, latency, cost | policy denials, approval rate, override rate |
| RAG | citation support, groundedness, abstention quality | retrieval latency, empty-hit rate, tokens | source access, tenant isolation, prompt-injection resilience |
| ML lifecycle | held-out quality, calibration, safety | training cost, inference latency, drift | data provenance, model lineage, release approval |
| Production service | API contract and integration tests | availability, p95/p99, errors, saturation | change approval, incident evidence, rollback readiness |

Signals should be segmented by model, version, tenant, environment and use case where policy permits. Avoid logging raw prompts, sensitive source documents, secrets or personal data by default.

## Evidence maturity

- **Implemented:** source code or configuration exists.
- **Tested prototype:** automated tests validate behavior in the repository's test environment.
- **Integrated:** multiple components are composed through explicit adapters.
- **Operationally validated:** tested in a representative target environment with retained evidence.
- **Production operated:** supported by live operational ownership and measured service outcomes.

This repository's CI demonstrates tested prototype and integration evidence. It does not, by itself, establish operationally validated or production-operated status.
