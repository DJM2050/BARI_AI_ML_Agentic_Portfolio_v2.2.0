# 14 — BARI Data/AI Product Marketplace & Self-Service Platform

A governed catalog for reusable **APIs, data products, models, agents, tools and workflows**.

Key design rule: **self-service does not mean self-approval**.

## Controls

- lifecycle: Draft → Review → Published → Deprecated → Retired
- contract, security, operability and documentation publication gates
- evaluation evidence for models/agents
- country and classification-based access checks
- dependency/retirement impact analysis
- usage and success metering

This makes safe reuse easier than creating shadow APIs, agents or data products.

## Complete standalone build — v2.2.0

This directory is a **complete executable project**. It does not depend on the repository-root `src/` tree.

### What is included

- project-specific core implementation under `src/ai_native_portfolio/`
- working package entry point: `python -m ai_native_portfolio`
- installable command: `bari-demo`
- executable unit/contract/CLI tests
- `configs/default.json` and synthetic `data/sample.json`
- architecture, evaluation plan, threat model and operational runbook
- Dockerfile and per-project GitHub Actions CI
- project validator and Makefile QA gate
- public-safe BARI Technologies / synthetic-reference evidence only

### Run locally

```bash
cd projects/14-data-ai-product-marketplace
python -m pip install -e .[test]
make qa
```

Or without installing:

```bash
PYTHONPATH=src python -m ai_native_portfolio
PYTHONPATH=src python -m pytest -q
```

### Directory contract

```text
14-data-ai-product-marketplace/
├── src/ai_native_portfolio/      # actual project logic + standalone CLI/runtime
├── tests/                        # core + contract + CLI tests
├── configs/default.json          # local/reference configuration
├── data/sample.json              # synthetic sample data
├── examples/                     # smoke/example scripts
├── docs/                         # architecture, evaluation, threat model, runbook, evidence
├── scripts/                      # validation and demo helpers
├── .github/workflows/ci.yml      # independent CI
├── Dockerfile                    # standalone container target
├── pyproject.toml                # independent package/build metadata
├── project.yaml                  # portfolio metadata
└── Makefile                      # test/demo/validate/coverage/qa
```

### Engineering evidence

Primary signal: **governed APIs/data/models/agents/tools/workflows**.

This project reports local/reference measurements only. External model-provider, GPU, database, cluster, or production-SLO claims require validation in the target environment.
