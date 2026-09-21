# v2.1 Production Integrations Architecture

## Scope

v2.1 converts the v2.0 algorithm/reference portfolio into an integration-ready AI platform. It adds real adapter boundaries and deployment artifacts for:

- OpenAI-compatible model serving and **vLLM**
- **Hugging Face Transformers + PEFT + TRL** supervised fine-tuning
- **Qdrant** vector retrieval
- **PostgreSQL + pgvector** durable vector retrieval
- **Neo4j** graph context
- **MLflow** experiment/model tracking
- **OpenTelemetry** traces and metrics export
- **FastAPI/Uvicorn** serving
- **Docker Compose** local/private-cloud integration
- **Kubernetes/Kustomize** deployment patterns

The local QA environment validates adapter behavior, configuration, failure handling, orchestration and static deployment artifacts. It does **not** claim that external databases, GPU images, model weights or Kubernetes clusters were deployed from this sandbox.

## Reference architecture

```mermaid
flowchart LR
    U[Client / Engineer] --> API[FastAPI AI Platform API]
    API --> RAG[Grounded RAG Service]
    RAG --> EMB[Embedding Provider]
    RAG --> VG[Vector Gateway]
    VG --> Q[Qdrant]
    VG --> P[PostgreSQL + pgvector]
    RAG --> G[Neo4j Graph Context]
    RAG --> MG[Model Gateway]
    MG --> V[vLLM / OpenAI-compatible Endpoint]
    TRAIN[HF PEFT / TRL Training] --> REG[MLflow Tracking / Registry]
    REG --> V
    API --> OTEL[OpenTelemetry]
    RAG --> OTEL
    MG --> OTEL
    OTEL --> OBS[Collector / Prometheus / Grafana]
```

## 1. Model gateway

`ai_native_portfolio.integrations.model_gateway`

The gateway provides:

- OpenAI-compatible `/v1/chat/completions` request/response mapping
- vLLM specialization
- ordered provider failover
- trace/correlation IDs
- token-usage capture
- API keys read only from environment variables
- injectable HTTP transport for deterministic testing

The portfolio does not hard-code commercial provider secrets or couple application logic to a single vendor SDK.

## 2. Embeddings and retrieval

`ai_native_portfolio.integrations.embeddings` provides:

- deterministic local hash embeddings for offline QA
- optional Sentence Transformers embeddings for production evaluation

`ai_native_portfolio.integrations.retrieval` provides:

- deterministic in-memory vector store for QA
- Qdrant REST adapter
- pgvector SQL adapter with HNSW schema
- Neo4j document-graph adapter

Production deployments should benchmark retrieval quality and latency on domain data before selecting one vector backend.

## 3. Production RAG service

`ai_native_portfolio.integrations.rag_service` implements:

1. embed query;
2. retrieve bounded vector evidence;
3. optionally expand related evidence through Neo4j graph neighbors;
4. preserve vector `[C#]` and graph `[G#]` citation IDs;
5. construct a grounded prompt;
6. invoke the model gateway;
7. return answer, citations, retrieval/graph evidence and trace ID.

When no evidence is found, the service abstains instead of invoking a model with ungrounded context.

## 4. PEFT/TRL fine-tuning

`ai_native_portfolio.integrations.hf_peft`

The training integration loads heavy dependencies only in a GPU-capable environment and implements a real LoRA SFT path using:

- `datasets`
- `transformers`
- `peft.LoraConfig`
- `trl.SFTConfig`
- `trl.SFTTrainer`

Training is deliberately separate from promotion. A model should pass the portfolio's dataset audit, safety evaluation, regression suite and quality gates before deployment.

## 5. MLflow

`ai_native_portfolio.integrations.tracking` includes:

- a JSON tracker for reproducible offline QA;
- an MLflow tracker for production experiments, metrics, parameters, tags and artifact logging.

The v2.0 model-registry quality gates remain the decision layer; MLflow becomes the durable evidence store rather than the source of policy.

## 6. OpenTelemetry

`ai_native_portfolio.integrations.telemetry` configures OTLP/HTTP tracing with service/environment resource attributes. The RAG pipeline emits trace IDs and span attributes for retrieval/model operations. The Compose stack includes an OpenTelemetry Collector and Prometheus exporter.

Recommended production signals:

| Layer | Signals |
|---|---|
| API | request rate, p50/p95/p99 latency, 4xx/5xx, saturation |
| Retrieval | query latency, hit count, score distribution, empty retrieval, filters |
| LLM | tokens, time-to-first-token, completion latency, failure/fallback, model route |
| RAG | citation coverage, abstention, grounded-eval score, context bytes |
| Agent | steps, retries, tool calls, policy denials, human overrides |
| Economics | cost/request, cost/successful outcome, GPU utilization, cache hit |

## 7. AgentOps tracing

`ai_native_portfolio.integrations.agentops.AgentOpsRecorder` maps agent mission/agent/step/tool execution into OpenTelemetry-style spans while retaining local step evidence for QA and incident analysis. It records bounded step duration, success/error status and error type without exposing prompt or secret payloads by default.

## 8. FastAPI service

Endpoints:

- `GET /healthz` — process liveness
- `GET /readyz` — configuration/readiness evidence
- `POST /v1/rag/query` — grounded RAG query; production mode requires a bearer token or `X-API-Key` matching the secret referenced by `SERVICE_API_KEY_ENV`

Production readiness fails closed when the service API key is absent, when the production vector backend is still `memory`, when backend-specific secrets are absent, or when `DRY_RUN=true`. The runtime factory selects the configured vector/graph/telemetry implementations; local development retains deterministic in-memory defaults.

## 9. Containers and Kubernetes

### Docker Compose local integration stack

`docker-compose.integration.yml` is a **local/private integration stack** that composes the API, Qdrant, pgvector, Neo4j, MLflow, OpenTelemetry Collector, Prometheus, Grafana and an optional GPU vLLM profile. Host-facing ports are bound to loopback for local validation. It is not presented as a complete internet-facing production topology.

All mutable state is on named volumes. The API container runs non-root, read-only, without Linux capabilities and with `no-new-privileges`.

### Kubernetes

`k8s/base/` contains:

- Namespace
- ConfigMap
- Secret template
- Deployment
- Service
- HPA
- PodDisruptionBudget
- NetworkPolicy
- Kustomization

The application pod runs non-root with a read-only filesystem, dropped capabilities and no service-account token by default.

## 10. Production acceptance gate

Before a real environment is called production-ready, verify:

1. approved model and embedding weights are pinned by immutable digest/revision;
2. container images are pinned and vulnerability-scanned;
3. secrets come from an approved secret manager, not Kubernetes plaintext manifests or `.env` files;
4. vector/graph/database backups and restore tests pass;
5. model and retrieval evals pass on representative data;
6. prompt-injection/tool-abuse tests pass;
7. SLOs and alerts are defined and exercised;
8. load/soak testing validates target p95 and concurrency;
9. data classification/residency and retention rules are validated;
10. rollback, model fallback and kill-switch drills pass;
11. SBOM/provenance/signing controls are enabled in CI/CD;
12. human approval remains enforced for material or privileged actions.

## 11. What QA proves vs what requires deployment validation

| Evidence | v2.1 local QA | External environment required |
|---|---:|---:|
| adapter request/response behavior | yes | no |
| failover/error paths | yes | no |
| RAG orchestration | yes | no |
| deterministic retrieval fallback | yes | no |
| deployment manifests exist/parse structurally | yes | no |
| Qdrant/pgvector/Neo4j live performance | no | yes |
| GPU vLLM throughput | no | yes |
| HF fine-tuning execution | no | yes, GPU/model access |
| Kubernetes scheduling/network policy behavior | no | yes |
| real production SLOs | no | yes |

This distinction keeps the public portfolio technically credible and avoids claiming deployment evidence that the repository does not contain.
