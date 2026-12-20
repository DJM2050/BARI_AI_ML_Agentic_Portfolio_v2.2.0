# 18 — AI Agent Harness Engineering Lab

A production-style harness for task specifications, artifact contracts, executable graders, step/cost/latency budgets and regression-gated promotion. It demonstrates that model capability alone is insufficient: reliable agents need environments, feedback loops and measurable acceptance gates.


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
cd projects/18-harness-engineering-lab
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
18-harness-engineering-lab/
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

This project is the common evaluation harness for [LangGraph](https://langchain-ai.github.io/langgraph/), [CrewAI](https://docs.crewai.com/), [Mastra](https://mastra.ai/docs/), [Vercel AI SDK](https://ai-sdk.dev/docs/introduction), [Inngest AgentKit](https://www.inngest.com/docs/agent-kit) and coding-agent candidates. Compare them on the same task contract, graders, budgets, policy events and trace evidence. No comparative benchmark is claimed until a reproducible run is recorded. See the [toolchain ecosystem](../../docs/AGENTIC_AI_TOOLCHAIN_ECOSYSTEM.md).

### Engineering evidence

Primary signal: **task contracts, graders, budgets and promotion gates**.

This project reports local/reference measurements only. External model-provider, GPU, database, cluster, or production-SLO claims require validation in the target environment.
