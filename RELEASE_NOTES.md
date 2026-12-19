# Release Notes

## v2.2.0 — Canonical BARI Portfolio and Public Release Hardening

This release establishes the BARI Technologies AI/ML and Agentic Engineering repository as the single canonical portfolio and consolidates the public engineering baseline.

### Portfolio structure and governance
- Packaged all 34 projects as independently reviewable project directories with source, tests, metadata, examples and engineering documentation.
- Retained 35 runnable demos across the portfolio.
- Renamed the root Python distribution to `bari-ai-engineering-portfolio` while preserving the `ai_native_portfolio` import namespace for compatibility.
- Added repository ownership, issue and pull-request templates, Dependabot configuration, contribution guidance and security disclosure policy.
- Added project-layout and release-consistency checks to the full QA gate.
- Added explicit version-contract tests and aligned FastAPI/health endpoint metadata with package version 2.2.0.
- Documented BARI as the canonical repository and the earlier AI-Native repository as a legacy companion; preserved its Git history.

### Production integration and security
- Added production-mode API authentication for `/v1/rag/query` using bearer or `X-API-Key`.
- Runtime factory selects configured Qdrant/pgvector, optional Neo4j and OpenTelemetry paths rather than silently defaulting to in-memory storage in production.
- Production readiness rejects the in-memory vector backend and missing service/backend secrets.
- Docker Compose is positioned as a localhost-bound integration stack rather than a complete production topology.
- Kubernetes network policy and deployment prerequisites are documented.
- CI installs the dependencies required by service/telemetry tests, runs `pip check`, executes the full QA gate and builds a wheel.
- Added end-to-end agent, RAG, ML lifecycle and production operations workflow diagrams.

### Evidence boundary
The local QA suite validates code paths, adapters, orchestration, failure handling, project structure, release consistency and deployment artifacts. It does not claim live Qdrant/pgvector/Neo4j performance, GPU vLLM throughput, Kubernetes scheduling behavior or real production SLOs. Those require an operator-controlled environment.

## v2.1.0 — Production Integration Layer

v2.1 moved the portfolio from deterministic reference systems into a production-integration architecture while preserving offline QA.

### Project 33 — Production AI Platform Integration Stack
- OpenAI-compatible model gateway with vLLM adapter and provider failover.
- Qdrant vector-store REST adapter.
- PostgreSQL/pgvector persistence adapter with HNSW schema.
- Neo4j graph-context adapter.
- Deterministic hash embeddings plus optional Sentence Transformers.
- MLflow experiment tracking adapter plus local JSON tracker.
- OpenTelemetry OTLP tracing configuration.
- AgentOps step tracing with mission/agent/tool/error evidence.
- Hugging Face Transformers + PEFT + TRL LoRA SFT runner.
- FastAPI health/readiness service factory.
- Docker Compose local integration environment.
- Kubernetes/Kustomize deployment manifests with HPA, PDB and NetworkPolicy.

### Project 34 — Production RAG Service
- Citation-preserving grounded context construction.
- Neo4j graph-neighbor enrichment with separate graph citations.
- Pluggable embeddings and vector stores.
- Trace IDs and telemetry hooks.
- Abstention when no grounded evidence is found.
- Environment-independent orchestration tests.

### Production operations
- Production runbook and security checklist.
- Readiness checks that fail closed for production secrets/dry-run state.
- Non-root/read-only application container pattern.
- OpenTelemetry Collector and Prometheus configuration.

## v2.0.0 — AI Engineering and ML Engineering Expansion

The portfolio expanded from 17 to 32 runnable systems across harness engineering, RAG, post-training, MLOps, inference, safety, agentic systems and AI research.
