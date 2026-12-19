from __future__ import annotations

from hmac import compare_digest
import os
from typing import Any

from ai_native_portfolio import __version__

from .config import ProductionSettings, build_readiness_report
from .embeddings import HashEmbeddingProvider, SentenceTransformerEmbeddingProvider
from .model_gateway import ModelGateway, VLLMProvider
from .retrieval import InMemoryVectorStore, Neo4jGraphStore, PgVectorStore, QdrantVectorStore
from .telemetry import NoopTracer, TelemetryConfig, configure_opentelemetry


def build_runtime_rag(settings: ProductionSettings):
    """Build the configured runtime graph without silently falling back in production."""
    from .rag_service import ProductionRAGService

    if settings.embedding_provider == "hash":
        embeddings = HashEmbeddingProvider(settings.embedding_dimensions)
    elif settings.embedding_provider == "sentence-transformers":
        embeddings = SentenceTransformerEmbeddingProvider(settings.embedding_model)
    else:
        raise RuntimeError(f"unsupported embedding provider: {settings.embedding_provider}")

    if settings.vector_backend == "memory":
        vector_store = InMemoryVectorStore()
    elif settings.vector_backend == "qdrant":
        vector_store = QdrantVectorStore(
            settings.qdrant_url,
            settings.qdrant_collection,
            timeout_s=settings.request_timeout_s,
        )
    elif settings.vector_backend == "pgvector":
        vector_store = PgVectorStore(
            dsn_env=settings.pg_dsn_env,
            dimensions=settings.embedding_dimensions,
        )
    else:
        raise RuntimeError(f"unsupported vector backend: {settings.vector_backend}")

    graph_store = None
    if settings.graph_enabled:
        graph_store = Neo4jGraphStore(
            settings.neo4j_uri,
            user_env=settings.neo4j_user_env,
            password_env=settings.neo4j_password_env,
        )

    tracer: Any = NoopTracer()
    if settings.telemetry_enabled:
        tracer = configure_opentelemetry(
            TelemetryConfig(settings.service_name, settings.otlp_endpoint, settings.environment)
        )

    gateway = ModelGateway(
        [
            VLLMProvider(
                base_url=settings.model_base_url,
                model=settings.model_name,
                timeout_s=settings.request_timeout_s,
            )
        ]
    )
    return ProductionRAGService(
        embeddings=embeddings,
        vector_store=vector_store,
        model_gateway=gateway,
        graph_store=graph_store,
        tracer=tracer,
    )


def create_app(rag_service: Any | None = None, settings: ProductionSettings | None = None):
    try:
        from fastapi import FastAPI, HTTPException, Body, Header
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Install the 'service' optional dependencies to run FastAPI") from exc

    settings = settings or ProductionSettings.from_env()
    app = FastAPI(title="BARI AI Platform API", version=__version__)

    def authorize(authorization: str | None, x_api_key: str | None) -> None:
        if settings.environment.lower() not in {"prod", "production"}:
            return
        expected = os.getenv(settings.service_api_key_env, "").strip()
        if not expected:
            raise HTTPException(status_code=503, detail="service authentication is not configured")
        bearer = ""
        if authorization and authorization.lower().startswith("bearer "):
            bearer = authorization[7:].strip()
        provided = (x_api_key or bearer).strip()
        if not provided or not compare_digest(provided, expected):
            raise HTTPException(status_code=401, detail="unauthorized", headers={"WWW-Authenticate": "Bearer"})

    @app.get("/healthz")
    def healthz():
        return {"status": "ok", "service": settings.service_name, "version": __version__}

    @app.get("/readyz")
    def readyz():
        report = build_readiness_report(settings)
        if not report.ready and settings.environment.lower() in {"prod", "production"}:
            raise HTTPException(status_code=503, detail=report.to_dict())
        return report.to_dict()

    @app.post("/v1/rag/query")
    def query(
        req: dict = Body(...),
        authorization: str | None = Header(default=None),
        x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    ):
        authorize(authorization, x_api_key)
        query_text = str(req.get("query", "")).strip()
        if not query_text or len(query_text) > 8000:
            raise HTTPException(status_code=422, detail="query must contain 1-8000 characters")
        try:
            top_k = int(req.get("top_k", 5))
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail="top_k must be an integer") from exc
        if not 1 <= top_k <= 20:
            raise HTTPException(status_code=422, detail="top_k must be between 1 and 20")
        filters = req.get("filters")
        if filters is not None and not isinstance(filters, dict):
            raise HTTPException(status_code=422, detail="filters must be an object")
        if rag_service is None:
            raise HTTPException(status_code=503, detail="RAG service is not configured")
        return rag_service.answer(query_text, top_k=top_k, filters=filters).to_dict()

    return app


def create_default_app():
    """Uvicorn factory. Development defaults are local; production must pass readiness gates."""
    settings = ProductionSettings.from_env()
    rag = build_runtime_rag(settings)
    return create_app(rag, settings)
