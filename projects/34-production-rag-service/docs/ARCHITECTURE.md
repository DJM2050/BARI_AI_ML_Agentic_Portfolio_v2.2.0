# Architecture — 34 — Production RAG Service

## Scope
This project is packaged as an independently reviewable slice of the BARI AI/ML/Agentic Engineering Portfolio.

## Code boundary
Primary module: `ai_native_portfolio.integrations.rag_service`

Included internal modules:
- `__init__`
- `integrations`
- `integrations.agentops`
- `integrations.config`
- `integrations.embeddings`
- `integrations.hf_peft`
- `integrations.model_gateway`
- `integrations.rag_service`
- `integrations.readiness`
- `integrations.retrieval`
- `integrations.service_factory`
- `integrations.telemetry`
- `integrations.tracking`
- `integrations.transport`

## Trust boundary
Default examples use synthetic/reference data. External infrastructure and model-provider behavior must be validated in the target environment before production claims are made.


## Standalone runtime topology

```text
config + synthetic sample
        |
        v
project-specific core (grounded query service with pluggable embeddings/vector stores, model gateway, citations and tracing)
        |
        +--> evaluation / policy / evidence
        |
        v
standalone CLI -> JSON run evidence -> optional artifact/audit output
        |
        +--> tests / CI / container execution
```

The core implementation lives inside this project under `src/ai_native_portfolio/`; it does not require the repository root package to execute.
