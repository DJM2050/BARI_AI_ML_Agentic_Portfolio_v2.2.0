# 08 — Secure MCP-Style Tool Gateway

Policy-controlled tool execution with workspace confinement, explicitly denied capabilities, risk classification, audit records and human approval requirements for high-risk actions.

The local implementation performs safe file reads and simulates other permitted tools without granting arbitrary shell access.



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
cd projects/08-secure-tool-gateway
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
08-secure-tool-gateway/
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

### Toolchain alignment

Primary interoperability target: [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) for exposing approved tools and context through a governed boundary. Candidate coding agents and workflow platforms must call through explicit allowlists, scopes, approvals and audit events. A protocol connection does not itself provide authorization. See the [toolchain ecosystem](../../docs/AGENTIC_AI_TOOLCHAIN_ECOSYSTEM.md).

### Engineering evidence

Primary signal: **sandbox/policy/approval boundaries**.

This project reports local/reference measurements only. External model-provider, GPU, database, cluster, or production-SLO claims require validation in the target environment.
