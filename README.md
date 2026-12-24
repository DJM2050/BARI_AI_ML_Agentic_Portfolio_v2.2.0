<p align="center"><img src="assets/brand/bari-corporate-banner.svg" alt="BARI Technologies corporate identity: Technology That Moves Business Forward, connecting AI engineering, enterprise architecture, digital transformation, cybersecurity, telecom, digital health and intelligent infrastructure" width="100%"/></p>

> **BARI Technologies** is the public-facing master brand. This portfolio is its canonical broad AI/ML and agentic engineering showcase. See the [brand guidelines](docs/BRAND_GUIDELINES.md), [brand architecture](docs/BRAND_ARCHITECTURE.md), [design tokens](assets/brand/design-tokens.json) and [asset register](ASSET_REGISTER_BRAND.md).

# BARI Technologies — AI Engineering, ML Engineering & Agentic Systems Portfolio

<p align="center"><img src="assets/bari-agentic-ai-banner.svg" alt="BARI AI ML and agentic engineering portfolio banner" width="100%"/></p>

**Dereje Mitiku — AI Engineering · ML Engineering · Agent Harnesses · RAG · Fine-Tuning · Agentic Systems · AI Research · Enterprise AI Architecture**

This repository is a QA-gated portfolio of **34 engineering projects with 35 runnable demos** spanning the modern AI stack: software/agent harness engineering, retrieval and knowledge systems, post-training and fine-tuning controls, ML/MLOps, inference optimization, safety evaluation, long-horizon agents, research workflows and BARI Technologies enterprise Agentic OS patterns.

> **Privacy/NDA boundary:** all enterprise examples are anonymized as **BARI Technologies** and use synthetic/reference data. No confidential source code, telemetry, customer data or proprietary implementation details from another organization are included. See [`docs/PRIVACY_NDA.md`](docs/PRIVACY_NDA.md).


## Canonical portfolio governance

This repository is the **canonical source of truth for BARI Technologies' broad AI/ML and enterprise agentic engineering portfolio**. The [`ai-native-engineering-portfoliov1.0`](https://github.com/DJM2050/ai-native-engineering-portfoliov1.0) repository is now an active specialist portfolio for AI-native software delivery: SDLC orchestration, repository intelligence, bounded candidate-workspace controls, signed release attestations, CycloneDX SBOM/dependency policy checks, and fail-closed release admission. Its 34 inherited AI/ML reference packages overlap substantially with this BARI catalogue and are not counted as additional unique capabilities; its specialist Projects 35–40 are distinct specialist work. See [`docs/PORTFOLIO_GOVERNANCE.md`](docs/PORTFOLIO_GOVERNANCE.md) for repository ownership and cross-portfolio boundaries, and [`docs/LEGACY_CONSOLIDATION_AUDIT.md`](docs/LEGACY_CONSOLIDATION_AUDIT.md) for the historical file comparison.

## Governed Workflow Automation & Interoperability

The BARI Agentic Engineering Control Plane extends agent orchestration into enterprise workflow automation while keeping policy, approval and audit authority inside BARI.

- **OpenHands:** Agent Server HTTP client with caller-persisted conversation IDs, explicit create-then-run sequence and bounded tool allowlist.
- **n8n:** inactive governed intake workflow template, strict webhook contract, SQLite idempotency and authenticated WSGI intake gateway with an injected tenant/capability resolver.
- **UiPath:** approval-verified Orchestrator queue submission and read-only status polling adapter.
- **A2A 1.0:** Agent Card discovery, HTTP+JSON task delegation and task-state interoperability.
- **Workflow packs:** eight deterministic reference workflows spanning ITSM, change governance, infrastructure readiness, telecom analytics, cybersecurity, digital health, FinOps and AI-native SDLC assurance.

Every external write/delegation path requires a trusted, fail-closed BARI `ApprovalVerifier` for the exact action and scope. These adapters and workflow packs have mocked/local test evidence; no live vendor tenant, external agent or production workflow is connected.

[Explore the Workflow Automation Portfolio](docs/WORKFLOW_AUTOMATION_PORTFOLIO.md) · [Agent orchestration adapter contracts](docs/AGENT_ORCHESTRATION_ADAPTER_CONTRACTS.md) · [Control Plane lab](labs/bari-agentic-engineering-control-plane/)


## BARI corporate visual system

The following diagrams establish the corporate-level architecture and portfolio taxonomy. They are reference views, not deployment claims; engagement-specific designs must be validated against actual requirements, controls and operating constraints.

### Solution portfolio map

<p align="center"><img src="assets/brand/bari-solution-portfolio-map.svg" alt="BARI Technologies portfolio map showing BARI AI and Digital, Telecom, Cybersecurity, Health and Infrastructure under one master brand, supported by shared enterprise architecture, governance, security, data, quality and operational assurance" width="100%"/></p>

### Enterprise AI reference architecture

<p align="center"><img src="assets/brand/bari-enterprise-ai-reference-architecture.svg" alt="Conceptual BARI enterprise AI reference architecture connecting experience channels, orchestration, intelligence, data, trust and governance, platform engineering, enterprise systems, integration and operational assurance" width="100%"/></p>

### Cybersecurity engineering reference architecture

<p align="center"><img src="assets/brand/bari-cybersecurity-reference-architecture.svg" alt="Cybersecurity reference architecture connecting identity, endpoints, cloud, network and application telemetry to detection, AI-assisted investigation and human-authorized security response" width="100%"/></p>

Cybersecurity is a distinct BARI domain covering security architecture, Zero Trust, detection engineering, AI security, cloud/platform assurance and cyber resilience. Its capability taxonomy and staged roadmap are documented in the [Cybersecurity Engineering domain brief](docs/CYBERSECURITY_PORTFOLIO.md). A dedicated specialist repository is not yet established; this page does not imply a deployed SOC or production XDR service.

### Engineering lifecycle

<p align="center"><img src="assets/brand/bari-engineering-lifecycle.svg" alt="Six-stage BARI engineering lifecycle: discover, architect, engineer, validate, operate and improve, supported by evidence, security, governance, human accountability and measurable value" width="100%"/></p>

[Brand guidelines](docs/BRAND_GUIDELINES.md) · [Portfolio architecture](docs/BRAND_ARCHITECTURE.md) · [Design tokens](assets/brand/design-tokens.json) · [Asset register](ASSET_REGISTER_BRAND.md) · [Brand implementation QA](docs/BRAND_IMPLEMENTATION_QA.md)

## Physical AI & Intelligent Infrastructure

BARI's simulation-first Physical AI initiative connects robotics, telecom infrastructure and data-center/industrial operations through shared perception, event intelligence, digital twins, governed orchestration and safety controls.

- [BARI Physical Intelligence platform lab](labs/bari-physical-intelligence/) — FastAPI, SQLAlchemy/Alembic, cross-domain digital-twin scenarios, A* robot planning, vision finding evaluation, MQTT validation/forwarding, and a ROS 2 Lyrical/Nav2 mission queue with a Gazebo Jetty TurtleBot simulation launch profile. The lab also includes bounded twin-history replay, robust baseline anomaly review, UTC time-series export, authenticated Prometheus metrics and an importable Grafana fleet dashboard. Its edge data path now includes exact-content idempotent writes, atomic batch ingest and a durable SQLite outbox with bounded retry and dead-letter recovery. The ROS 2 simulation launcher now requires explicit simulation opt-in and a dedicated domain ID, with a non-launching preflight check. The project now includes a canonical site-scoped asset registry with parent-child hierarchy, soft retirement and optional observation/inspection links. The optional Ultralytics vision adapter is experimental and blocked from proprietary/commercial use pending legal licensing approval.
- The ROS worker dispatches bounded `NavigateToPose` goals through an isolated simulation profile and records mission results. Protocol/API tests are automated; full Gazebo runtime execution remains a local acceptance step. No physical-device integration or production OT readiness is claimed.

## Portfolio tracks

| Track | What it demonstrates |
|---|---|
| **AI Engineering & Harnesses** | task contracts, feedback loops, deterministic graders, sandboxing, observability, regression gates |
| **RAG & Knowledge Systems** | hybrid retrieval, GraphRAG-style graph context, provenance, citations, multimodal evidence |
| **Fine-Tuning & Post-Training** | dataset quality, PEFT/LoRA configuration, preferences, reward models, distillation and model promotion |
| **ML Engineering & MLOps** | experiment design, cross-validation, drift, model registry, forecasting, reproducibility |
| **AI Systems & Inference** | model routing, cost/latency budgets, batching, quantization metadata, privacy, synthetic data |
| **Agentic & Multi-Agent Systems** | long-horizon orchestration, bounded tools, human approval, evaluator/critic/verifier patterns |
| **Enterprise AI / BARI OS** | process intelligence, digital workforce, governed AI marketplace, sovereign deployment, financial controls |
| **Production AI Platform** | vLLM/model gateway, Qdrant/pgvector/Neo4j, MLflow, OpenTelemetry, FastAPI, Docker and Kubernetes |
| **Cybersecurity Engineering (domain)** | Security architecture, Zero Trust, detection engineering, AI security, cloud/platform assurance and governed incident response; see [domain brief](docs/CYBERSECURITY_PORTFOLIO.md) |
| **AI-Native Software Delivery (specialist)** | Cross-repository SDLC control, repository intelligence and bounded agent workspaces; developed in the [AI-Native Engineering Portfolio](https://github.com/DJM2050/ai-native-engineering-portfoliov1.0) |

## System architecture

```mermaid
flowchart TB
    INTENT[Human Intent / Task Contract] --> HARNESS[Agent Harness + Evals]
    HARNESS --> AGENTS[Agents / Multi-Agent Orchestration]
    HARNESS --> ML[ML / Post-Training / Registry]
    AGENTS --> RAG[Hybrid RAG / GraphRAG / Multimodal Context]
    AGENTS --> TOOLS[Secure Tool Gateway / Sandbox]
    AGENTS --> ROUTER[Inference + FinOps Router]
    ML --> ROUTER
    RAG --> AGENTS
    ROUTER --> MODELS[Foundation / Fine-Tuned / Distilled Models]
    SAFETY[Red Team / Policy / Privacy] --> HARNESS
    OBS[Metrics / Drift / Cost / QA] --> HARNESS
    BARI[BARI Agentic Enterprise OS] --> AGENTS
    BARI --> OBS
    API[FastAPI Production API] --> RAG
    RAG --> VDB[Qdrant / pgvector]
    RAG --> GRAPH[Neo4j]
    ROUTER --> VLLM[vLLM / Compatible Model API]
    TRAIN[PEFT / TRL Training] --> MLFLOW[MLflow]
    API --> OTEL[OpenTelemetry]
    RAG --> OTEL
```

## 34 portfolio projects

| # | Project | Engineering signal |
|---|---|---|
| 01 | [AI-Native Quality Harness](projects/01-quality-harness/) | quality yardstick, focused diff, measured before/after evidence |
| 02 | [Agentic Code Review Sentinel](projects/02-code-review-sentinel/) | security, maintainability and technical-debt review |
| 03 | [Self-Healing API Reliability Agent](projects/03-self-healing-api/) | bounded remediation, retry and escalation |
| 04 | [Agent Evaluation & Regression Lab](projects/04-agent-eval-lab/) | behavioral evals and regression detection |
| 05 | [Repository Context Memory](projects/05-context-memory/) | durable ADR/design-context retrieval |
| 06 | [AI FinOps Model Router](projects/06-finops-router/) | quality/latency/budget constrained routing |
| 07 | [Human-Agent Engineering Control Plane](projects/07-human-agent-control-plane/) | planner → coder → tester → critic → verifier |
| 08 | [Secure Tool Gateway](projects/08-secure-tool-gateway/) | sandbox/policy/approval boundaries |
| 09 | [AI Incident Investigation Copilot](projects/09-incident-copilot/) | evidence-based root-cause hypotheses |
| 10 | [Legacy Refactoring Factory](projects/10-legacy-refactor-factory/) | bounded modernization and duplicate discovery |
| 11 | [BARI Agentic Enterprise OS](projects/11-bari-agentic-enterprise-os/) | A0–A4 autonomy, authority envelopes and verified action |
| 12 | [BARI Process Mining & Value-Stream Intelligence](projects/12-process-mining-value-stream/) | variants, SLA, rework and bottleneck evidence |
| 13 | [BARI Digital Workforce & AgentOps Control Tower](projects/13-digital-workforce-control-tower/) | human/agent capacity, skill and authority |
| 14 | [BARI Data/AI Product Marketplace](projects/14-data-ai-product-marketplace/) | governed APIs/data/models/agents/tools/workflows |
| 15 | [BARI Sovereign Deployment Factory](projects/15-sovereign-deployment-factory/) | common core + jurisdiction policy cells |
| 16 | [BARI AI-Native Financial Operations OS](projects/16-financial-operations-os/) | financial recommendation with material-action approval |
| 17 | [BARI AI-Native Virtual Office OS](projects/17-virtual-office-os/) | risk-aware human/agent routing and handoff |
| 18 | [AI Agent Harness Engineering Lab](projects/18-harness-engineering-lab/) | task contracts, graders, budgets and promotion gates |
| 19 | [Advanced Hybrid RAG + GraphRAG Lab](projects/19-advanced-rag-graphrag/) | hybrid retrieval, graph boost, reranking, citations, abstention |
| 20 | [PEFT / LoRA Fine-Tuning Workbench](projects/20-fine-tuning-workbench/) | dataset QA, LoRA config, preferences and model gates |
| 21 | [ML Feature Drift Monitor](projects/21-ml-drift-monitoring/) | PSI, mean shift and training-serving skew |
| 22 | [MLOps Experiment Tracker & Model Registry](projects/22-mlops-model-registry/) | lineage, immutable versions and promotion gates |
| 23 | [Multimodal Document Intelligence & RAG](projects/23-multimodal-rag/) | layout-aware text/table/image retrieval with citations |
| 24 | [LLM Inference Optimizer & Serving Router](projects/24-llm-inference-optimizer/) | cost/latency/privacy/context routing and batching |
| 25 | [Synthetic Data & Privacy Engineering Lab](projects/25-synthetic-data-privacy/) | synthetic data, PII redaction and leakage checks |
| 26 | [AI Red-Team & Prompt-Injection Benchmark](projects/26-ai-redteam-safety/) | attack-block rate, false-block rate and adversarial cases |
| 27 | [Long-Horizon Agent Orchestrator](projects/27-long-horizon-agents/) | DAG plans, retries, checkpoints and blocked-state propagation |
| 28 | [AI Research Scientist & Reproducibility Lab](projects/28-ai-research-lab/) | hypothesis/evidence/contradiction and replication readiness |
| 29 | [Time-Series ML Lab](projects/29-time-series-ml/) | forecasting, anomaly detection and backtesting |
| 30 | [Model Distillation & SLM Routing Lab](projects/30-model-distillation-slm/) | teacher signals, compression and confidence fallback |
| 31 | [Preference Learning & Reward Optimization Lab](projects/31-reward-preference-optimization/) | pairwise reward learning and policy selection |
| 32 | [Autonomous ML Engineer Experiment Lab](projects/32-autonomous-ml-engineer/) | cross-validation, experiment logging and model selection |
| 33 | [Production AI Platform Integration Stack](projects/33-production-ai-platform/) | real adapter boundaries for model serving, retrieval, tracking, telemetry and deployment |
| 34 | [Production RAG Service](projects/34-production-rag-service/) | grounded query service with pluggable embeddings/vector stores, model gateway, citations and tracing |

## Why these projects are current

The portfolio emphasizes **harness engineering and executable evals** because reliable agents require task specification, environments, tools and feedback loops around the model—not only a stronger model. OpenAI has described this shift as harness engineering, while Anthropic emphasizes multi-turn agent evaluations with deterministic and model-based graders. Google’s current agent ecosystem also makes interoperable tool/agent protocols such as MCP and A2A relevant, and Microsoft’s GraphRAG work demonstrates graph-augmented retrieval for complex private corpora.

Current reference reading:

- OpenAI — Harness engineering: https://openai.com/index/harness-engineering/
- Anthropic — Demystifying evals for AI agents: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
- Google — Developer’s Guide to AI Agent Protocols: https://developers.googleblog.com/developers-guide-to-ai-agent-protocols/
- Microsoft Research — GraphRAG: https://www.microsoft.com/en-us/research/project/graphrag/
- OpenAI Evals — MLE-bench / PaperBench / SWE-bench Verified: https://evals.openai.com/

## v2.1 production integrations

v2.1 implements the first production-integration layer rather than leaving it only on the roadmap:

- OpenAI-compatible/vLLM model gateway with failover and usage evidence
- Qdrant REST, PostgreSQL/pgvector and Neo4j adapters
- deterministic offline embeddings plus optional Sentence Transformers
- Hugging Face Transformers + PEFT + TRL LoRA SFT runner
- MLflow experiment tracking adapter plus offline JSON tracking
- OpenTelemetry tracing hooks and collector configuration
- FastAPI health/readiness/RAG endpoints with production API-key enforcement
- hardened container pattern, localhost-bound Docker Compose integration stack and Kubernetes/Kustomize manifests

See [`docs/PRODUCTION_INTEGRATIONS_V2_1.md`](docs/PRODUCTION_INTEGRATIONS_V2_1.md), [`docs/PRODUCTION_RUNBOOK.md`](docs/PRODUCTION_RUNBOOK.md), and [`docs/PRODUCTION_SECURITY_CHECKLIST.md`](docs/PRODUCTION_SECURITY_CHECKLIST.md).

The runtime factory now selects configured Qdrant/pgvector, optional Neo4j graph context and OpenTelemetry paths rather than silently using the local in-memory backend in production. The deployment artifacts are real integration code, but this repository does not claim that external databases, GPU models or a Kubernetes environment were deployed from the local QA sandbox. Environment-specific load, security and operational validation remains required before a real deployment is called production-ready.

See [`docs/AI_ENGINEERING_RESEARCH_ROADMAP.md`](docs/AI_ENGINEERING_RESEARCH_ROADMAP.md) for the remaining research and scale roadmap.

## Agentic AI toolchain ecosystem

The portfolio now includes a curated toolchain and interoperability catalogue covering developer frameworks, coding agents, visual automation, enterprise agent platforms and protocols. It maps each candidate to existing BARI projects and defines an adoption scorecard, phased integration roadmap and minimum security/QA gates.

- [Agentic AI Toolchain & Platform Ecosystem](docs/AGENTIC_AI_TOOLCHAIN_ECOSYSTEM.md) — capability comparison, project mapping, reference stack, decision criteria and implementation roadmap.
- [Machine-readable toolchain registry](config/agentic-toolchain-registry.yaml) — structured catalogue for future tooling dashboards and automated checks.

The catalogue distinguishes **priority evaluation**, **prototype candidates**, **customer-context-dependent platforms**, and **legacy/compatibility review**. It does not claim that every listed product has been installed or integrated. The immediate engineering priorities are a LangGraph/MCP proof of concept against the secure tool gateway, durable workflow comparison, and a coding-agent bake-off using the existing test and release-evidence controls. MCP is treated as the agent-to-tool/context boundary; A2A is the agent-to-agent delegation boundary.

## BARI enterprise architecture documents

- [`docs/BARI_AGENTIC_ENTERPRISE_OS.md`](docs/BARI_AGENTIC_ENTERPRISE_OS.md)
- [`docs/BARI_USE_CASE_CATALOG.md`](docs/BARI_USE_CASE_CATALOG.md)
- [`docs/END_TO_END_WORKFLOWS.md`](docs/END_TO_END_WORKFLOWS.md)
- [`docs/PRIVACY_NDA.md`](docs/PRIVACY_NDA.md)

## Core engineering principles

**Model output is a candidate, not an accepted result.** Generated work is evaluated against executable criteria, safety boundaries and measurable quality signals.

**Evals are part of the product.** Every prompt/model/tool/context change should be regression-tested before promotion.

**Retrieval must preserve provenance.** RAG without citations, abstention and evidence boundaries is difficult to debug and govern.

**Fine-tuning starts with data engineering.** Dataset leakage, duplication, privacy and evaluation design are checked before expensive training.

**Autonomy is bounded by authority.** Agents may act only through explicit identity, tool, budget, side-effect and human-approval boundaries.

**ML systems are operated, not merely trained.** Drift, lineage, latency, cost, reproducibility and rollback are first-class concerns.

## QA gate

```bash
make qa
```

The gate compiles the source, runs the automated suite with coverage, executes all **35 demos across 34 projects**, regenerates evidence and performs Git whitespace validation when the repository is available.

## Governed Multi-Agent Engineering Control Plane

A new local integration lab connects the portfolio's Human-Agent Control Plane, Secure Tool Gateway, Harness Engineering Lab and Long-Horizon Agent patterns in one executable workflow.

- [Explore the BARI Multi-Agent Engineering Control Plane](labs/bari-agentic-engineering-control-plane/)
- [LangGraph adapter](labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/adapters/langgraph_adapter.py) — optional state-graph orchestration.
- [MCP server adapter](labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/adapters/mcp_server.py) — read-only local portfolio tool.
- [Durable checkpoint and recovery](labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/durable.py) — sequential local recovery at the human-approval boundary.
- [OpenTelemetry observability](labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/observability.py) — opt-in in-memory tracing with sensitive-content exclusion.
- [Agent adapter contract](labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/adapters/contracts.py) — bounded task/result validation for external coding agents.
- [n8n webhook contract](labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/adapters/webhook.py) — authenticated tenant context, server-side capability authorization and idempotency fingerprints.
- [A2A 1.0 state translator](labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/adapters/a2a.py) — explicit task-state mapping with a non-authorizing approval hold.
- [OpenHands Agent Server client](labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/adapters/openhands_client.py) — session-key HTTP client, persisted conversation ID, bounded tool set and explicit approved run trigger.
- [UiPath Orchestrator adapter](labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/adapters/uipath.py) — scoped, approval-verified queue-item submission and read-only status polling.
- [A2A 1.0 HTTP+JSON client](labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/adapters/a2a_client.py) — Agent Card discovery, approved task delegation and status polling.
- [Shared BARI approval verifier](labs/bari-agentic-engineering-control-plane/src/bari_agentic_lab/adapters/approval.py) — deny-by-default action/scope verification contract.
- [Workflow Automation Portfolio](docs/WORKFLOW_AUTOMATION_PORTFOLIO.md) — WF-01–WF-12 catalogue, eight implemented local packs and n8n workflow template.
- [External adapter contracts](docs/AGENT_ORCHESTRATION_ADAPTER_CONTRACTS.md) — API contracts, security boundaries and live integration acceptance gates; no live external connection is claimed.
- [Automated CI workflow](.github/workflows/agentic-engineering-control-plane.yml) — tests approval, staging, recovery, adapter validation and optional tracing.

The default workflow blocks at the approval boundary and performs no write. The approved demo stages a bounded artifact in a local workspace and records a SHA-256 digest. This is a local reference prototype: it does not call an LLM, execute shell commands, modify GitHub, or connect to production systems.

## Run examples

```bash
PYTHONPATH=src python -m ai_native_portfolio.cli harness-engineering
PYTHONPATH=src python -m ai_native_portfolio.cli advanced-rag
PYTHONPATH=src python -m ai_native_portfolio.cli fine-tuning
PYTHONPATH=src python -m ai_native_portfolio.cli mlops-registry
PYTHONPATH=src python -m ai_native_portfolio.cli redteam-lab
PYTHONPATH=src python -m ai_native_portfolio.cli long-horizon-agent
PYTHONPATH=src python -m ai_native_portfolio.cli distillation-lab
PYTHONPATH=src python -m ai_native_portfolio.cli reward-optimization
PYTHONPATH=src python -m ai_native_portfolio.cli autonomous-ml-engineer
PYTHONPATH=src python -m ai_native_portfolio.cli bari-agentic-os
PYTHONPATH=src python -m ai_native_portfolio.cli production-model-gateway
PYTHONPATH=src python -m ai_native_portfolio.cli production-rag
PYTHONPATH=src python -m ai_native_portfolio.cli production-readiness
```

Run `make demo` to execute all 35 demonstrations across the 34 projects.

## Measured demonstration

The quality-harness sample reduces a deliberately duplicated datastore lookup from **2 to 1 request per operation (50%)** while preserving behavior. This is a controlled local measurement, not a production-wide claim.

## Quest-ready evidence

- [`docs/quest/intent.md`](docs/quest/intent.md)
- [`docs/quest/directive.md`](docs/quest/directive.md)
- [`docs/quality-yardstick.md`](docs/quality-yardstick.md)
- [`docs/ai-review-example.md`](docs/ai-review-example.md)
- [`docs/code-review-example.md`](docs/code-review-example.md)
- [`docs/handoff.md`](docs/handoff.md)
- [`reports/QA_REPORT.md`](reports/QA_REPORT.md)
- [`dashboard/index.html`](dashboard/index.html)

## Repository status

**Phase:** QA-gated production-integration release v2.2.0

**License:** MIT


## Complete standalone projects (v2.2.0)

All `projects/01-*` through `projects/34-*` directories now contain their actual source code, executable tests, architecture/evidence notes, project metadata, and independent run instructions. The root `src/` package remains the integrated implementation used by the full QA suite. This corrects the earlier portfolio-card layout where project folders primarily contained README files.


## v2.2.0 complete-project contract

Every `projects/NN-*` directory is now a **self-contained executable project**, not a README card or source-code slice. Each project includes its own project-specific implementation, package entry point, executable CLI demonstration, automated tests, configuration, synthetic sample data, architecture/evaluation/threat-model/runbook documentation, Dockerfile, CI workflow, Makefile QA targets and project metadata.

The root package remains an integrated cross-project reference implementation; project folders can be copied into independent repositories without depending on root source files.
