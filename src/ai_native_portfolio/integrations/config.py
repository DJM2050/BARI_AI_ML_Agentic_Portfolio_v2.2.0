from __future__ import annotations

from dataclasses import dataclass, asdict
from importlib.util import find_spec
import os
from urllib.parse import urlparse


@dataclass(frozen=True)
class ProductionSettings:
    environment: str = "development"
    service_name: str = "bari-ai-platform"
    service_api_key_env: str = "BARI_API_KEY"
    model_base_url: str = "http://vllm:8000"
    model_name: str = "local-model"
    model_api_key_env: str = "MODEL_API_KEY"
    vector_backend: str = "memory"  # memory | qdrant | pgvector
    qdrant_url: str = "http://qdrant:6333"
    qdrant_collection: str = "bari_knowledge"
    pg_dsn_env: str = "PGVECTOR_DSN"
    graph_enabled: bool = False
    neo4j_uri: str = "bolt://neo4j:7687"
    neo4j_user_env: str = "NEO4J_USER"
    neo4j_password_env: str = "NEO4J_PASSWORD"
    embedding_provider: str = "hash"  # hash | sentence-transformers
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    mlflow_tracking_uri: str = "http://mlflow:5000"
    telemetry_enabled: bool = False
    otlp_endpoint: str = "http://otel-collector:4318"
    request_timeout_s: float = 30.0
    embedding_dimensions: int = 384
    dry_run: bool = True

    @classmethod
    def from_env(cls) -> "ProductionSettings":
        def get_int(name: str, default: int) -> int:
            return int(os.getenv(name, str(default)))

        def get_float(name: str, default: float) -> float:
            return float(os.getenv(name, str(default)))

        def get_bool(name: str, default: bool) -> bool:
            raw = os.getenv(name)
            return default if raw is None else raw.strip().lower() in {"1", "true", "yes", "on"}

        return cls(
            environment=os.getenv("APP_ENV", cls.environment),
            service_name=os.getenv("SERVICE_NAME", cls.service_name),
            service_api_key_env=os.getenv("SERVICE_API_KEY_ENV", cls.service_api_key_env),
            model_base_url=os.getenv("MODEL_BASE_URL", cls.model_base_url),
            model_name=os.getenv("MODEL_NAME", cls.model_name),
            model_api_key_env=os.getenv("MODEL_API_KEY_ENV", cls.model_api_key_env),
            vector_backend=os.getenv("VECTOR_BACKEND", cls.vector_backend).strip().lower(),
            qdrant_url=os.getenv("QDRANT_URL", cls.qdrant_url),
            qdrant_collection=os.getenv("QDRANT_COLLECTION", cls.qdrant_collection),
            pg_dsn_env=os.getenv("PG_DSN_ENV", cls.pg_dsn_env),
            graph_enabled=get_bool("GRAPH_ENABLED", cls.graph_enabled),
            neo4j_uri=os.getenv("NEO4J_URI", cls.neo4j_uri),
            neo4j_user_env=os.getenv("NEO4J_USER_ENV", cls.neo4j_user_env),
            neo4j_password_env=os.getenv("NEO4J_PASSWORD_ENV", cls.neo4j_password_env),
            embedding_provider=os.getenv("EMBEDDING_PROVIDER", cls.embedding_provider).strip().lower(),
            embedding_model=os.getenv("EMBEDDING_MODEL", cls.embedding_model),
            mlflow_tracking_uri=os.getenv("MLFLOW_TRACKING_URI", cls.mlflow_tracking_uri),
            telemetry_enabled=get_bool("TELEMETRY_ENABLED", cls.telemetry_enabled),
            otlp_endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", cls.otlp_endpoint),
            request_timeout_s=get_float("REQUEST_TIMEOUT_S", cls.request_timeout_s),
            embedding_dimensions=get_int("EMBEDDING_DIMENSIONS", cls.embedding_dimensions),
            dry_run=get_bool("DRY_RUN", cls.dry_run),
        )

    def public_dict(self) -> dict:
        """Return non-secret settings; secret values are intentionally never read here."""
        return asdict(self)


@dataclass(frozen=True)
class ReadinessCheck:
    name: str
    status: str
    detail: str
    required: bool = True


@dataclass(frozen=True)
class ReadinessReport:
    ready: bool
    checks: tuple[ReadinessCheck, ...]

    def to_dict(self) -> dict:
        return {"ready": self.ready, "checks": [asdict(c) for c in self.checks]}


def _valid_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https", "bolt", "neo4j"} and bool(parsed.hostname)


def build_readiness_report(settings: ProductionSettings, environ: dict[str, str] | None = None) -> ReadinessReport:
    env = os.environ if environ is None else environ
    checks: list[ReadinessCheck] = []

    for name, value in (
        ("model_base_url", settings.model_base_url),
        ("mlflow_tracking_uri", settings.mlflow_tracking_uri),
        ("otlp_endpoint", settings.otlp_endpoint),
    ):
        ok = _valid_url(value)
        checks.append(ReadinessCheck(name, "pass" if ok else "fail", value if ok else "invalid URL"))

    if settings.vector_backend not in {"memory", "qdrant", "pgvector"}:
        checks.append(ReadinessCheck("vector_backend", "fail", f"unsupported backend: {settings.vector_backend}"))
    else:
        checks.append(ReadinessCheck("vector_backend", "pass", settings.vector_backend))

    if settings.vector_backend == "qdrant":
        ok = _valid_url(settings.qdrant_url)
        checks.append(ReadinessCheck("qdrant_url", "pass" if ok else "fail", settings.qdrant_url if ok else "invalid URL"))
    if settings.graph_enabled:
        ok = _valid_url(settings.neo4j_uri)
        checks.append(ReadinessCheck("neo4j_uri", "pass" if ok else "fail", settings.neo4j_uri if ok else "invalid URL"))

    if settings.embedding_provider not in {"hash", "sentence-transformers"}:
        checks.append(ReadinessCheck("embedding_provider", "fail", f"unsupported provider: {settings.embedding_provider}"))
    else:
        checks.append(ReadinessCheck("embedding_provider", "pass", settings.embedding_provider))

    if settings.environment.lower() in {"production", "prod"}:
        required_secret_names = [settings.service_api_key_env]
        if settings.vector_backend == "pgvector":
            required_secret_names.append(settings.pg_dsn_env)
        if settings.graph_enabled:
            required_secret_names.extend([settings.neo4j_user_env, settings.neo4j_password_env])
        for secret_name in required_secret_names:
            present = bool(env.get(secret_name, "").strip())
            checks.append(ReadinessCheck(f"secret:{secret_name}", "pass" if present else "fail", "present" if present else "missing"))
        if settings.vector_backend == "memory":
            checks.append(ReadinessCheck("production_vector_backend", "fail", "memory backend is not allowed in production"))
        else:
            checks.append(ReadinessCheck("production_vector_backend", "pass", settings.vector_backend))
        if settings.dry_run:
            checks.append(ReadinessCheck("dry_run", "fail", "must be false in production"))
        else:
            checks.append(ReadinessCheck("dry_run", "pass", "disabled"))
    else:
        checks.append(ReadinessCheck("production_secrets", "skip", "not required outside production", required=False))

    optional_packages = {
        "fastapi": "fastapi",
        "opentelemetry": "opentelemetry.sdk",
        "mlflow": "mlflow",
        "psycopg": "psycopg",
        "neo4j": "neo4j",
        "sentence_transformers": "sentence_transformers",
        "peft": "peft",
        "trl": "trl",
    }
    for label, module in optional_packages.items():
        try:
            present = find_spec(module) is not None
        except (ModuleNotFoundError, ValueError):
            present = False
        checks.append(ReadinessCheck(f"optional:{label}", "pass" if present else "warn", "installed" if present else "not installed", required=False))

    ready = all(c.status == "pass" for c in checks if c.required)
    return ReadinessReport(ready, tuple(checks))
