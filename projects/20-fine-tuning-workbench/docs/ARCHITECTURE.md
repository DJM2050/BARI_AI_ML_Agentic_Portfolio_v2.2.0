# Architecture — 20 — PEFT / LoRA Fine-Tuning & Preference Optimization Workbench

## Scope
This project is packaged as an independently reviewable slice of the BARI AI/ML/Agentic Engineering Portfolio.

## Code boundary
Primary module: `ai_native_portfolio.fine_tuning_workbench`

Included internal modules:
- `__init__`
- `fine_tuning_workbench`

## Trust boundary
Default examples use synthetic/reference data. External infrastructure and model-provider behavior must be validated in the target environment before production claims are made.


## Standalone runtime topology

```text
config + synthetic sample
        |
        v
project-specific core (dataset QA, LoRA config, preferences and model gates)
        |
        +--> evaluation / policy / evidence
        |
        v
standalone CLI -> JSON run evidence -> optional artifact/audit output
        |
        +--> tests / CI / container execution
```

The core implementation lives inside this project under `src/ai_native_portfolio/`; it does not require the repository root package to execute.
