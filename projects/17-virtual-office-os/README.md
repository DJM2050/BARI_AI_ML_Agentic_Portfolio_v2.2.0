# 17 — BARI AI-Native Virtual Office OS

A human + agent operating layer for distributed knowledge work. It routes low-risk tasks to qualified agents, keeps higher-risk work with qualified humans, and produces explicit handoff packages containing objective, context and acceptance criteria.

## Portfolio focus

- AI-native work routing
- risk-aware human/agent allocation
- durable context transfer
- acceptance-criteria handoff
- explainable ownership boundaries

The project demonstrates how an AI-native organization can reduce context loss without turning every workflow into autonomous execution.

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
cd projects/17-virtual-office-os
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
17-virtual-office-os/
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

Primary signal: **risk-aware human/agent routing and handoff**.

This project reports local/reference measurements only. External model-provider, GPU, database, cluster, or production-SLO claims require validation in the target environment.
