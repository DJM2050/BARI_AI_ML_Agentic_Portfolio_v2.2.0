# 24 — LLM Inference Optimizer & Serving Router

Constraint-based routing across quality, context, latency, cost and privacy with batching and quantization metadata plus deterministic semantic-cache keys. It demonstrates the systems layer behind efficient production inference.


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
cd projects/24-llm-inference-optimizer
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
24-llm-inference-optimizer/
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

Primary signal: **cost/latency/privacy/context routing and batching**.

This project reports local/reference measurements only. External model-provider, GPU, database, cluster, or production-SLO claims require validation in the target environment.
