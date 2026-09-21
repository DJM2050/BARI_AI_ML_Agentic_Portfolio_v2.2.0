# 13 — BARI Digital Workforce & AgentOps Control Tower

A capacity and authority control plane for assigning work across human and AI workers.

Work can be assigned only when the worker has the required skill, country scope, side-effect authority and available capacity. The same model supports utilization, override and workload telemetry without treating an agent as an ungoverned background process.

## Engineering signals

- human/agent workforce registry
- skill and jurisdiction matching
- side-effect authority
- capacity-aware assignment
- utilization telemetry
- explicit unassigned/blocked states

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
cd projects/13-digital-workforce-control-tower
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
13-digital-workforce-control-tower/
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

Primary signal: **human/agent capacity, skill and authority**.

This project reports local/reference measurements only. External model-provider, GPU, database, cluster, or production-SLO claims require validation in the target environment.
