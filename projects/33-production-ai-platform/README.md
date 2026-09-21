# 33 — Production AI Platform Integration Stack

A deployable integration layer that connects model serving, vector/graph retrieval, experiment tracking, telemetry and secure runtime packaging. The implementation includes OpenAI-compatible/vLLM model adapters, Qdrant, pgvector, Neo4j, MLflow, OpenTelemetry + AgentOps tracing, FastAPI, Docker Compose and Kubernetes manifests.

The repository intentionally separates **locally verified code paths** from **environment-dependent infrastructure validation**. Container images, GPU model serving and external databases require an operator-controlled deployment environment before they can be called production deployed.

**Demos:**

```bash
PYTHONPATH=src python -m ai_native_portfolio production-readiness
PYTHONPATH=src python -m ai_native_portfolio production-model-gateway
```

All default evidence is synthetic/reference evidence and contains no confidential organization data.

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
cd projects/33-production-ai-platform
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
33-production-ai-platform/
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

Primary signal: **real adapter boundaries for model serving, retrieval, tracking, telemetry and deployment**.

This project reports local/reference measurements only. External model-provider, GPU, database, cluster, or production-SLO claims require validation in the target environment.
