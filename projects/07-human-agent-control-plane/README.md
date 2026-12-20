# 07 — Human-Agent Engineering Control Plane

Reference mission flow: **Planner → Coder → Tester → Critic → Verifier**.

A failed test or critic/verifier decision halts promotion. This demonstrates separation between generation and acceptance, making independent verification a system property rather than a prompt suggestion.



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
cd projects/07-human-agent-control-plane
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
07-human-agent-control-plane/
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

Candidate orchestration frameworks: [LangGraph](https://langchain-ai.github.io/langgraph/), [CrewAI](https://docs.crewai.com/), [Mastra](https://mastra.ai/docs/) and [A2A](https://a2a-protocol.org/) for agent delegation. The BARI implementation remains framework-neutral; no vendor runtime adapter is implied. See the [toolchain ecosystem and adoption gates](../../docs/AGENTIC_AI_TOOLCHAIN_ECOSYSTEM.md).

### Engineering evidence

Primary signal: **planner → coder → tester → critic → verifier**.

This project reports local/reference measurements only. External model-provider, GPU, database, cluster, or production-SLO claims require validation in the target environment.
