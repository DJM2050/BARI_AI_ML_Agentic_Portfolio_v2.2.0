# 27 — Long-Horizon Agent Orchestrator

Dependency-aware plans, bounded retries, checkpoints, resumability and blocked-state propagation for agents operating across many steps. Reliability comes from explicit state and budgets rather than unbounded reasoning loops.


All demonstration data are synthetic/reference data and contain no confidential organization information.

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
cd projects/27-long-horizon-agents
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
27-long-horizon-agents/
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

Candidate runtime patterns include [LangGraph](https://langchain-ai.github.io/langgraph/) for stateful orchestration, [Inngest AgentKit](https://www.inngest.com/docs/agent-kit) for durable event-driven execution, and [A2A](https://a2a-protocol.org/) for cross-agent delegation. The current project demonstrates local reference behavior; these are evaluation targets, not installed runtime dependencies. See the [toolchain ecosystem](../../docs/AGENTIC_AI_TOOLCHAIN_ECOSYSTEM.md).

### Engineering evidence

Primary signal: **DAG plans, retries, checkpoints and blocked-state propagation**.

This project reports local/reference measurements only. External model-provider, GPU, database, cluster, or production-SLO claims require validation in the target environment.
