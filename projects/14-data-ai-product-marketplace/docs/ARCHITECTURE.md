# Architecture — 14 — BARI Data/AI Product Marketplace & Self-Service Platform

## Scope
This project is packaged as an independently reviewable slice of the BARI AI/ML/Agentic Engineering Portfolio.

## Code boundary
Primary module: `ai_native_portfolio.product_marketplace`

Included internal modules:
- `__init__`
- `product_marketplace`

## Trust boundary
Default examples use synthetic/reference data. External infrastructure and model-provider behavior must be validated in the target environment before production claims are made.


## Standalone runtime topology

```text
config + synthetic sample
        |
        v
project-specific core (governed APIs/data/models/agents/tools/workflows)
        |
        +--> evaluation / policy / evidence
        |
        v
standalone CLI -> JSON run evidence -> optional artifact/audit output
        |
        +--> tests / CI / container execution
```

The core implementation lives inside this project under `src/ai_native_portfolio/`; it does not require the repository root package to execute.
