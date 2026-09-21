# v2.2.0 — Full 34-Project Resolution

- Rebuilt every project 01–34 as a self-contained executable project.
- Fixed broken standalone README commands and added missing per-project CLI entry points.
- Added configuration, synthetic sample data, project runtime evidence, project validators, Dockerfiles, independent CI, threat models, evaluation plans and runbooks to all projects.
- Replaced brittle absolute/versioned project references with repository-relative links in the root project index.
- Preserved the integrated root implementation and production integration stack.

# v2.2.0 — Full Project Packaging Correction

- Converted all 34 `projects/*` folders from thin project cards into independently reviewable project packages.
- Added actual source code and transitive internal dependencies to each project.
- Added executable project-level tests, architecture/evidence docs, metadata, Makefiles and smoke examples.
- Preserved the root integrated package and production integration assets.
- Removed generated `*.egg-info`, cache and transient coverage state from the publishable tree.
- No change to the public/NDA rule: BARI Technologies is the only enterprise example identity and demonstrations use synthetic/reference data.

# Release Notes

## v2.2.0 — Public Release Hardening

- production-mode API authentication for `/v1/rag/query` using bearer or `X-API-Key`;
- runtime factory now selects configured Qdrant/pgvector, optional Neo4j and OpenTelemetry paths instead of silently defaulting to in-memory storage in production;
- production readiness rejects the in-memory vector backend and missing service/backend secrets;
- Docker Compose renamed/positioned as a localhost-bound integration stack rather than a complete production topology;
- Kubernetes network policy tightened and deployment prerequisites documented;
- CI installs the dependencies required by its own service/telemetry tests, runs `pip check`, and builds a wheel;
- dependency major-version bounds added to reduce accidental breaking upgrades;
- public-release/IP-history review checklist added.

## v2.1.0 — Production Integration Layer

v2.1 moves the portfolio from deterministic reference systems into a production-integration architecture while preserving offline QA.

### New project 33 — Production AI Platform Integration Stack
- OpenAI-compatible model gateway with vLLM adapter and provider failover
- Qdrant vector-store REST adapter
- PostgreSQL/pgvector persistence adapter with HNSW schema
- Neo4j graph-context adapter
- deterministic hash embeddings plus optional Sentence Transformers
- MLflow experiment tracking adapter plus local JSON tracker
- OpenTelemetry OTLP tracing configuration
- AgentOps step tracing with mission/agent/tool/error evidence
- Hugging Face Transformers + PEFT + TRL LoRA SFT runner
- FastAPI health/readiness service factory
- Docker Compose local integration environment
- Kubernetes/Kustomize deployment manifests with HPA, PDB and NetworkPolicy

### New project 34 — Production RAG Service
- citation-preserving grounded context construction
- Neo4j graph-neighbor enrichment with separate graph citations
- pluggable embeddings and vector stores
- trace IDs and telemetry hooks
- abstention when no grounded evidence is found
- environment-independent orchestration tests

### Production operations
- production runbook
- production security checklist
- readiness checks that fail closed for production secrets/dry-run state
- non-root/read-only application container pattern
- OpenTelemetry Collector + Prometheus configuration

### Evidence boundary
The local QA suite validates code paths, adapters, orchestration, failure handling and deployment artifacts. It does not claim live Qdrant/pgvector/Neo4j performance, GPU vLLM throughput, Kubernetes scheduling behavior or real production SLOs. Those require an operator-controlled environment.

## v2.0.0 — AI Engineering & ML Engineering Expansion

The portfolio expanded from 17 to 32 runnable systems across harness engineering, RAG, post-training, MLOps, inference, safety, agentic systems and AI research.
