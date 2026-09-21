# 11 — BARI Agentic Enterprise OS

A reference control plane for **human + AI digital work** built around the loop:

`Sense → Understand → Decide → Act → Verify → Learn`

The implementation registers humans and agents as distinct identities, binds agent action to machine-readable authority envelopes, constrains tool/country/cost/side-effect scope, requires human approval at material boundaries, and records execution evidence.

## Engineering signals

- A0–A4 autonomy model
- Non-human identity and explicit authority
- Tool and side-effect governance
- Country and cost boundaries
- Human control for material financial/security actions
- Verification and audit trail

All examples use synthetic BARI Technologies data. See [`docs/PRIVACY_NDA.md`](../../docs/PRIVACY_NDA.md).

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
cd projects/11-bari-agentic-enterprise-os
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
11-bari-agentic-enterprise-os/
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

Primary signal: **A0–A4 autonomy, authority envelopes and verified action**.

This project reports local/reference measurements only. External model-provider, GPU, database, cluster, or production-SLO claims require validation in the target environment.
