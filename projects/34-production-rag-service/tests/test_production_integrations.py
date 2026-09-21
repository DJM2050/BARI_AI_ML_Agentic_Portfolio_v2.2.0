from __future__ import annotations

from pathlib import Path
import json
import os

import pytest

from ai_native_portfolio.integrations.config import ProductionSettings, build_readiness_report
from ai_native_portfolio.integrations.embeddings import HashEmbeddingProvider
from ai_native_portfolio.integrations.hf_peft import PEFTTrainingPlan, write_training_manifest
from ai_native_portfolio.integrations.model_gateway import (
    ChatMessage, ModelGateway, ModelProviderError, ModelRequest,
    OpenAICompatibleProvider, VLLMProvider,
)
from ai_native_portfolio.integrations.rag_service import ProductionRAGService
from ai_native_portfolio.integrations.readiness import validate_deployment_artifacts
from ai_native_portfolio.integrations.retrieval import InMemoryVectorStore, QdrantVectorStore, PgVectorStore, VectorRecord
from ai_native_portfolio.integrations.telemetry import NoopTracer
from ai_native_portfolio.integrations.tracking import JsonExperimentTracker
from ai_native_portfolio.integrations.transport import HttpResponse, TransportError


class FakeTransport:
    def __init__(self, responses=None, error: Exception | None = None):
        self.responses = list(responses or [])
        self.error = error
        self.calls = []

    def request(self, method, url, *, headers=None, json_body=None, timeout_s=30.0):
        self.calls.append({"method": method, "url": url, "headers": dict(headers or {}), "json": json_body, "timeout": timeout_s})
        if self.error:
            raise self.error
        return self.responses.pop(0)


def test_production_settings_dev_readiness():
    settings = ProductionSettings(environment="development")
    report = build_readiness_report(settings, {})
    assert report.ready is True
    assert any(c.name == "production_secrets" and c.status == "skip" for c in report.checks)


def test_production_readiness_fails_closed_without_secrets():
    settings = ProductionSettings(environment="production", dry_run=True)
    report = build_readiness_report(settings, {})
    assert report.ready is False
    assert any(c.name == "dry_run" and c.status == "fail" for c in report.checks)


def test_production_readiness_passes_required_config():
    settings = ProductionSettings(environment="production", dry_run=False, vector_backend="qdrant", graph_enabled=True)
    env = {settings.service_api_key_env: "service-secret", settings.neo4j_user_env: "user", settings.neo4j_password_env: "secret"}
    report = build_readiness_report(settings, env)
    assert report.ready is True


def test_hash_embeddings_are_deterministic_and_normalized():
    provider = HashEmbeddingProvider(32)
    a, b = provider.embed(["agent retrieval evidence", "agent retrieval evidence"])
    assert a == b
    assert len(a) == 32
    assert abs(sum(x*x for x in a) - 1.0) < 1e-9


def test_openai_compatible_provider_maps_payload(monkeypatch):
    monkeypatch.setenv("MODEL_API_KEY", "test-key")
    transport = FakeTransport([HttpResponse(200, {
        "model": "test-model",
        "choices": [{"message": {"content": "grounded answer"}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 4},
    })])
    provider = OpenAICompatibleProvider(base_url="http://models", model="test-model", transport=transport)
    response = provider.generate(ModelRequest((ChatMessage("user", "hello"),), max_tokens=20, trace_id="trace-1"))
    assert response.content == "grounded answer"
    assert response.prompt_tokens == 10
    call = transport.calls[0]
    assert call["url"] == "http://models/v1/chat/completions"
    assert call["headers"]["Authorization"] == "Bearer test-key"
    assert call["json"]["user"] == "trace-1"


def test_provider_requires_key(monkeypatch):
    monkeypatch.delenv("MODEL_API_KEY", raising=False)
    provider = OpenAICompatibleProvider(base_url="http://models", model="m", transport=FakeTransport())
    with pytest.raises(ModelProviderError, match="missing API key"):
        provider.generate(ModelRequest((ChatMessage("user", "x"),)))


def test_model_gateway_falls_back(monkeypatch):
    monkeypatch.setenv("MODEL_API_KEY", "x")
    failing = OpenAICompatibleProvider(base_url="http://bad", model="m", provider_name="bad", transport=FakeTransport(error=TransportError("boom")))
    good_transport = FakeTransport([HttpResponse(200, {"model": "local", "choices": [{"message": {"content": "ok"}}]})])
    good = VLLMProvider(base_url="http://vllm", model="local", transport=good_transport)
    response = ModelGateway([failing, good]).generate(ModelRequest((ChatMessage("user", "x"),)))
    assert response.provider == "vllm"
    assert response.content == "ok"


def test_in_memory_vector_store_upsert_search_and_filter():
    store = InMemoryVectorStore()
    store.upsert([
        VectorRecord("a", (1.0, 0.0), "alpha", {"country": "ET"}),
        VectorRecord("b", (0.0, 1.0), "beta", {"country": "KE"}),
    ])
    hits = store.search([1.0, 0.0], limit=2)
    assert hits[0].record_id == "a"
    assert store.search([1.0, 0.0], filters={"country": "KE"})[0].record_id == "b"


def test_qdrant_request_and_response_shape():
    transport = FakeTransport([
        HttpResponse(200, {"status": "ok"}),
        HttpResponse(200, {"status": "ok"}),
        HttpResponse(200, {"result": {"points": [{"id": "a", "score": 0.9, "payload": {"text": "evidence", "country": "ET"}}]}}),
    ])
    store = QdrantVectorStore("http://qdrant:6333", "knowledge", transport=transport)
    store.ensure_collection(3)
    store.upsert([VectorRecord("a", (1.0, 0.0, 0.0), "evidence", {"country": "ET"})])
    hits = store.search([1.0, 0.0, 0.0], filters={"country": "ET"})
    assert hits[0].text == "evidence"
    assert transport.calls[2]["json"]["filter"]["must"][0]["key"] == "country"


def test_pgvector_schema_and_vector_literal():
    store = PgVectorStore(table="knowledge_chunks", dimensions=8)
    sql = "\n".join(store.ensure_schema_sql())
    assert "vector(8)" in sql
    assert "hnsw" in sql.lower()
    assert store._vector_literal([1, 0.5, -2]) == "[1,0.5,-2]"
    with pytest.raises(ValueError):
        PgVectorStore(table="bad;drop")


class FakeProvider:
    provider_name = "fake"
    def generate(self, request):
        from ai_native_portfolio.integrations.model_gateway import ModelResponse
        assert "[C1]" in request.messages[0].content
        return ModelResponse("fake", "fake-model", "Answer [C1]", 20, 5, "stop")


def test_production_rag_orchestration_and_abstention():
    embeddings = HashEmbeddingProvider(32)
    store = InMemoryVectorStore()
    rag = ProductionRAGService(embeddings=embeddings, vector_store=store, model_gateway=ModelGateway([FakeProvider()]))
    empty = rag.answer("what is the policy?")
    assert "enough grounded evidence" in empty.answer
    assert empty.model == "none"
    rag.ingest([VectorRecord("doc-1", (), "The policy requires bounded agent authority.", {"domain": "ai"})])
    result = rag.answer("bounded agent authority", filters={"domain": "ai"})
    assert result.answer == "Answer [C1]"
    assert result.citations == ("[C1]",)
    assert result.trace_id


def test_json_experiment_tracker(tmp_path):
    tracker = JsonExperimentTracker(tmp_path / "runs.json")
    run = tracker.new_run("r1", "retrieval", params={"top_k": 5}, metrics={"recall": .92}, tags={"stage": "candidate"})
    tracker.log_run(run)
    rows = tracker.runs()
    assert rows[0]["run_id"] == "r1"
    assert rows[0]["metrics"]["recall"] == .92


def test_peft_plan_manifest_and_validation(tmp_path):
    plan = PEFTTrainingPlan("model", "train.jsonl", "out", rank=8)
    path = tmp_path / "plan.json"
    write_training_manifest(plan, path)
    assert json.loads(path.read_text())["rank"] == 8
    with pytest.raises(ValueError):
        PEFTTrainingPlan("m", "t", "o", rank=0).validate()


def test_noop_tracer_records_attributes():
    tracer = NoopTracer()
    with tracer.start_as_current_span("rag") as span:
        span.set_attribute("key", "value")
        span.record_exception(ValueError("x"))
        assert span.attributes["key"] == "value"
        assert span.attributes["exception.type"] == "ValueError"


def test_deployment_artifact_readiness():
    root = Path(__file__).resolve().parents[1]
    report = validate_deployment_artifacts(root)
    assert report.ready is True
    assert all(a.nonempty for a in report.artifacts)


def test_settings_from_env(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SERVICE_NAME", "test-service")
    monkeypatch.setenv("MODEL_BASE_URL", "https://models.example")
    monkeypatch.setenv("REQUEST_TIMEOUT_S", "12.5")
    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "256")
    monkeypatch.setenv("DRY_RUN", "false")
    monkeypatch.setenv("VECTOR_BACKEND", "qdrant")
    monkeypatch.setenv("GRAPH_ENABLED", "true")
    monkeypatch.setenv("TELEMETRY_ENABLED", "true")
    settings = ProductionSettings.from_env()
    assert settings.environment == "production"
    assert settings.service_name == "test-service"
    assert settings.request_timeout_s == 12.5
    assert settings.embedding_dimensions == 256
    assert settings.dry_run is False
    assert settings.vector_backend == "qdrant"
    assert settings.graph_enabled is True
    assert settings.telemetry_enabled is True
    assert settings.public_dict()["model_base_url"] == "https://models.example"


def test_model_provider_rejects_status_and_bad_payload(monkeypatch):
    monkeypatch.setenv("MODEL_API_KEY", "x")
    provider = OpenAICompatibleProvider(base_url="http://models", model="m", transport=FakeTransport([HttpResponse(500, {})]))
    with pytest.raises(ModelProviderError, match="unexpected HTTP status"):
        provider.generate(ModelRequest((ChatMessage("user", "x"),)))
    provider = OpenAICompatibleProvider(base_url="http://models", model="m", transport=FakeTransport([HttpResponse(200, {"choices": []})]))
    with pytest.raises(ModelProviderError, match="invalid chat-completions"):
        provider.generate(ModelRequest((ChatMessage("user", "x"),)))


def test_model_gateway_all_fail(monkeypatch):
    monkeypatch.setenv("MODEL_API_KEY", "x")
    p = OpenAICompatibleProvider(base_url="http://bad", model="m", provider_name="bad", transport=FakeTransport(error=TransportError("boom")))
    with pytest.raises(ModelProviderError, match="all providers failed"):
        ModelGateway([p]).generate(ModelRequest((ChatMessage("user", "x"),)))
    with pytest.raises(ValueError):
        ModelGateway([])


def test_qdrant_api_key_empty_upsert_and_transport_error(monkeypatch):
    monkeypatch.setenv("QDRANT_API_KEY", "q-key")
    transport = FakeTransport([HttpResponse(200, {})])
    store = QdrantVectorStore("http://q", "c", transport=transport)
    store.upsert([])
    assert transport.calls == []
    assert store._headers()["api-key"] == "q-key"
    broken = QdrantVectorStore("http://q", "c", transport=FakeTransport(error=TransportError("down")))
    with pytest.raises(RuntimeError, match="qdrant query failed"):
        broken.search([0.0])


class FakeCursor:
    def __init__(self, rows=None):
        self.rows = list(rows or [])
        self.calls = []
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def execute(self, sql, params=None): self.calls.append((sql, params))
    def fetchall(self): return self.rows


class FakeConnection:
    def __init__(self, rows=None):
        self.cursor_obj = FakeCursor(rows)
        self.commits = 0
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def cursor(self): return self.cursor_obj
    def commit(self): self.commits += 1


def test_pgvector_live_adapter_paths(monkeypatch):
    monkeypatch.setenv("PGVECTOR_DSN", "postgresql://unit-test")
    connections = []
    def factory(dsn):
        assert dsn == "postgresql://unit-test"
        rows = [("a", "alpha", {"country": "ET"}, .93)] if len(connections) >= 2 else []
        c = FakeConnection(rows)
        connections.append(c)
        return c
    store = PgVectorStore(connection_factory=factory, dimensions=3)
    store.ensure_schema()
    assert connections[0].commits == 1
    assert len(connections[0].cursor_obj.calls) == 3
    store.upsert([VectorRecord("a", (1,0,0), "alpha", {"country":"ET"})])
    assert connections[1].commits == 1
    hits = store.search([1,0,0], filters={"country":"ET"})
    assert hits[0].record_id == "a"
    assert hits[0].score == .93
    store.upsert([])


def test_pgvector_missing_dsn(monkeypatch):
    monkeypatch.delenv("PGVECTOR_DSN", raising=False)
    store = PgVectorStore(connection_factory=lambda dsn: None)
    with pytest.raises(RuntimeError, match="missing PostgreSQL DSN"):
        store.ensure_schema()


class FakeNeoDriver:
    def __init__(self): self.calls = []
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def execute_query(self, query, **params):
        self.calls.append((query, params))
        if "RETURN DISTINCT" in query:
            return ([{"id":"neighbor-1"}], None, None)
        return ([], None, None)


def test_neo4j_adapter_paths(monkeypatch):
    from ai_native_portfolio.integrations.retrieval import Neo4jGraphStore
    monkeypatch.setenv("NEO4J_USER", "neo4j")
    monkeypatch.setenv("NEO4J_PASSWORD", "pw")
    drivers = []
    def factory(uri, auth):
        assert auth == ("neo4j", "pw")
        d = FakeNeoDriver(); drivers.append(d); return d
    graph = Neo4jGraphStore("bolt://neo4j:7687", driver_factory=factory)
    graph.merge_document("a", {"kind":"adr"})
    graph.link_documents("a", "b", "SUPPORTS")
    assert graph.neighbors(["a"]) == ["neighbor-1"]
    with pytest.raises(ValueError):
        graph.link_documents("a", "b", "BAD-REL!")
    assert len(drivers) == 3


def test_neo4j_requires_credentials(monkeypatch):
    from ai_native_portfolio.integrations.retrieval import Neo4jGraphStore
    monkeypatch.delenv("NEO4J_USER", raising=False)
    monkeypatch.delenv("NEO4J_PASSWORD", raising=False)
    with pytest.raises(RuntimeError, match="missing Neo4j credentials"):
        Neo4jGraphStore("bolt://neo4j", driver_factory=lambda *a, **k: None).neighbors(["a"])


def test_rag_context_budget_truncates_hits():
    embeddings = HashEmbeddingProvider(16)
    store = InMemoryVectorStore()
    rag = ProductionRAGService(embeddings=embeddings, vector_store=store, model_gateway=ModelGateway([FakeProvider()]), max_context_chars=45)
    rag.ingest([
        VectorRecord("a", (), "bounded authority is required", {}),
        VectorRecord("b", (), "bounded authority verification evidence second", {}),
    ])
    result = rag.answer("bounded authority")
    assert len(result.citations) == 1


def test_urllib_transport_success_and_errors(monkeypatch):
    import io
    import urllib.error
    from ai_native_portfolio.integrations.transport import UrllibTransport

    class Resp:
        status = 200
        headers = {"X-Test":"yes"}
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"ok": true}'
    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=0: Resp())
    out = UrllibTransport().request("POST", "http://example", json_body={"x":1})
    assert out.data == {"ok": True}
    assert out.headers["X-Test"] == "yes"

    err = urllib.error.HTTPError("http://example", 400, "bad", {}, io.BytesIO(b'{"error":"bad"}'))
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: (_ for _ in ()).throw(err))
    with pytest.raises(TransportError, match="HTTP 400"):
        UrllibTransport().request("GET", "http://example")

    urlerr = urllib.error.URLError("offline")
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: (_ for _ in ()).throw(urlerr))
    with pytest.raises(TransportError, match="transport error"):
        UrllibTransport().request("GET", "http://example")


def test_sentence_transformer_adapter_with_fake_module(monkeypatch):
    import sys, types
    class FakeModel:
        def __init__(self, name): self.name=name
        def get_sentence_embedding_dimension(self): return 2
        def encode(self, texts, normalize_embeddings=True): return [[1.0,0.0] for _ in texts]
    mod = types.ModuleType("sentence_transformers")
    mod.SentenceTransformer = FakeModel
    monkeypatch.setitem(sys.modules, "sentence_transformers", mod)
    from ai_native_portfolio.integrations.embeddings import SentenceTransformerEmbeddingProvider
    p = SentenceTransformerEmbeddingProvider("fake")
    assert p.dimensions == 2
    assert p.embed(["x"]) == [[1.0,0.0]]


def test_mlflow_tracker_with_fake_module(monkeypatch):
    import sys, types
    events=[]
    class RunInfo: run_id="run-123"
    class Run:
        info=RunInfo()
        def __enter__(self): return self
        def __exit__(self,*a): return False
    mod=types.ModuleType("mlflow")
    mod.set_tracking_uri=lambda x: events.append(("uri",x))
    mod.set_experiment=lambda x: events.append(("experiment",x))
    mod.start_run=lambda : Run()
    mod.log_params=lambda x: events.append(("params",x))
    mod.log_metrics=lambda x: events.append(("metrics",x))
    mod.set_tags=lambda x: events.append(("tags",x))
    mod.log_artifact=lambda x: events.append(("artifact",x))
    mod.register_model=lambda uri,name: {"uri":uri,"name":name}
    monkeypatch.setitem(sys.modules,"mlflow",mod)
    from ai_native_portfolio.integrations.tracking import MLflowExperimentTracker
    t=MLflowExperimentTracker("http://mlflow","exp")
    assert t.log(params={"lr":1},metrics={"acc":.9},tags={"stage":"candidate"},artifacts=["a.txt"]) == "run-123"
    assert t.register_model("runs:/run-123/model","risk") == {"uri":"runs:/run-123/model","name":"risk"}
    assert ("tags", {"stage":"candidate"}) in events


def test_hf_peft_run_sft_with_fake_modules(monkeypatch, tmp_path):
    import sys, types
    events=[]
    datasets=types.ModuleType("datasets")
    datasets.load_dataset=lambda kind, data_files: {"train":[{"text":"x"}]}
    peft=types.ModuleType("peft")
    class LoraConfig:
        def __init__(self, **kw): events.append(("lora",kw))
    peft.LoraConfig=LoraConfig
    transformers=types.ModuleType("transformers")
    class AutoTokenizer:
        @staticmethod
        def from_pretrained(name,use_fast=True):
            class T:
                def save_pretrained(self,path): events.append(("tokenizer-save",path))
            return T()
    class AutoModelForCausalLM:
        @staticmethod
        def from_pretrained(name,device_map="auto"): return object()
    transformers.AutoTokenizer=AutoTokenizer
    transformers.AutoModelForCausalLM=AutoModelForCausalLM
    trl=types.ModuleType("trl")
    class SFTConfig:
        def __init__(self, **kw): events.append(("config",kw))
    class SFTTrainer:
        def __init__(self, **kw): events.append(("trainer",sorted(kw))); self.args=kw
        def train(self): return {"status":"trained"}
        def save_model(self,path): events.append(("model-save",path))
    trl.SFTConfig=SFTConfig; trl.SFTTrainer=SFTTrainer
    for name,mod in [("datasets",datasets),("peft",peft),("transformers",transformers),("trl",trl)]:
        monkeypatch.setitem(sys.modules,name,mod)
    from ai_native_portfolio.integrations.hf_peft import run_sft
    result=run_sft(PEFTTrainingPlan("fake-model",str(tmp_path/"train.jsonl"),str(tmp_path/"out")))
    assert result == {"status":"trained"}
    assert any(e[0]=="model-save" for e in events)


def test_service_factory_routes(monkeypatch):
    from fastapi.testclient import TestClient
    from ai_native_portfolio.integrations.service_factory import create_app, create_default_app
    dev = ProductionSettings(environment="development")
    client = TestClient(create_app(None, dev))
    assert client.get("/healthz").json()["status"] == "ok"
    assert client.get("/readyz").status_code == 200
    assert client.post("/v1/rag/query", json={"query":"x"}).status_code == 503

    class FakeRag:
        class Answer:
            def to_dict(self): return {"answer":"ok"}
        def answer(self, query, top_k=5, filters=None): return self.Answer()
    client = TestClient(create_app(FakeRag(), dev))
    assert client.post("/v1/rag/query", json={"query":"x","top_k":3}).json() == {"answer":"ok"}

    prod = ProductionSettings(environment="production", dry_run=True)
    prod_client = TestClient(create_app(FakeRag(), prod))
    assert prod_client.get("/readyz").status_code == 503
    assert prod_client.post("/v1/rag/query", json={"query":"x"}).status_code == 503

    secure_prod = ProductionSettings(environment="production", dry_run=False, vector_backend="qdrant")
    monkeypatch.setenv("BARI_API_KEY", "portfolio-test-secret")
    secure_client = TestClient(create_app(FakeRag(), secure_prod))
    assert secure_client.post("/v1/rag/query", json={"query":"x"}).status_code == 401
    assert secure_client.post("/v1/rag/query", json={"query":"x"}, headers={"Authorization":"Bearer portfolio-test-secret"}).status_code == 200
    assert secure_client.post("/v1/rag/query", json={"query":"x"}, headers={"X-API-Key":"portfolio-test-secret"}).status_code == 200
    assert create_default_app().title == "BARI AI Platform API"


def test_opentelemetry_configuration():
    from ai_native_portfolio.integrations.telemetry import TelemetryConfig, configure_opentelemetry
    tracer = configure_opentelemetry(TelemetryConfig("bari-test", "http://127.0.0.1:4318", "test"))
    assert tracer is not None


def test_neoj4_neighbor_context_and_graphrag_enrichment(monkeypatch):
    from ai_native_portfolio.integrations.retrieval import Neo4jGraphStore
    monkeypatch.setenv("NEO4J_USER", "neo4j")
    monkeypatch.setenv("NEO4J_PASSWORD", "pw")

    class Driver(FakeNeoDriver):
        def execute_query(self, query, **params):
            self.calls.append((query, params))
            if "coalesce(n.text" in query:
                return ([{"id":"g-1", "text":"Graph policy says verification is mandatory.", "metadata":{"kind":"policy"}}], None, None)
            return super().execute_query(query, **params)

    graph = Neo4jGraphStore("bolt://neo4j", driver_factory=lambda *a, **k: Driver())
    ctx = graph.neighbor_context(["doc-1"])
    assert ctx[0]["id"] == "g-1"

    class GraphStub:
        def neighbor_context(self, doc_ids, limit=5):
            assert doc_ids == ["doc-1"]
            return [{"id":"g-1", "text":"Graph policy says verification is mandatory.", "metadata":{}}]

    class GraphAwareProvider:
        provider_name="fake"
        def generate(self, request):
            from ai_native_portfolio.integrations.model_gateway import ModelResponse
            content=request.messages[0].content
            assert "[C1]" in content and "[G1]" in content
            return ModelResponse("fake","m","Grounded [C1] [G1]")

    embeddings=HashEmbeddingProvider(16)
    store=InMemoryVectorStore()
    rag=ProductionRAGService(embeddings=embeddings,vector_store=store,model_gateway=ModelGateway([GraphAwareProvider()]),graph_store=GraphStub())
    rag.ingest([VectorRecord("doc-1",(),"Bounded authority applies.",{})])
    result=rag.answer("authority")
    assert "[G1]" in result.citations
    assert result.graph_context[0]["id"] == "g-1"


def test_agentops_recorder_success_and_error():
    from ai_native_portfolio.integrations.agentops import AgentOpsRecorder
    recorder=AgentOpsRecorder()
    with recorder.step(mission_id="m1",agent_id="planner",step="plan") as step:
        assert step.status == "running"
    assert recorder.evidence[0].status == "ok"
    with pytest.raises(ValueError):
        with recorder.step(mission_id="m1",agent_id="worker",step="act",tool="file.write"):
            raise ValueError("boom")
    summary=recorder.summary()
    assert summary["steps"] == 2
    assert summary["errors"] == 1
    assert summary["error_rate"] == .5


def test_runtime_builder_uses_configured_vector_backend():
    from ai_native_portfolio.integrations.service_factory import build_runtime_rag
    from ai_native_portfolio.integrations.retrieval import QdrantVectorStore, InMemoryVectorStore
    dev = build_runtime_rag(ProductionSettings(environment="development", vector_backend="memory"))
    assert isinstance(dev.vector_store, InMemoryVectorStore)
    prod_like = build_runtime_rag(ProductionSettings(environment="development", vector_backend="qdrant"))
    assert isinstance(prod_like.vector_store, QdrantVectorStore)


def test_production_readiness_rejects_memory_backend():
    settings = ProductionSettings(environment="production", dry_run=False, vector_backend="memory")
    report = build_readiness_report(settings, {settings.service_api_key_env: "secret"})
    assert report.ready is False
    assert any(c.name == "production_vector_backend" and c.status == "fail" for c in report.checks)


def test_runtime_builder_production_component_branches(monkeypatch):
    import ai_native_portfolio.integrations.service_factory as sf
    from ai_native_portfolio.integrations.retrieval import PgVectorStore, Neo4jGraphStore

    class FakeSentenceEmbeddings:
        def __init__(self, model_name): self.model_name = model_name
        def embed(self, texts): return [[1.0, 0.0] for _ in texts]
    class FakeTracer:
        def start_as_current_span(self, name):
            from ai_native_portfolio.integrations.telemetry import NoopTracer
            return NoopTracer().start_as_current_span(name)

    monkeypatch.setattr(sf, "SentenceTransformerEmbeddingProvider", FakeSentenceEmbeddings)
    monkeypatch.setattr(sf, "configure_opentelemetry", lambda cfg: FakeTracer())
    settings = ProductionSettings(
        environment="development",
        embedding_provider="sentence-transformers",
        vector_backend="pgvector",
        graph_enabled=True,
        telemetry_enabled=True,
    )
    rag = sf.build_runtime_rag(settings)
    assert isinstance(rag.vector_store, PgVectorStore)
    assert isinstance(rag.graph_store, Neo4jGraphStore)
    assert rag.embeddings.model_name == settings.embedding_model

    with pytest.raises(RuntimeError, match="unsupported embedding provider"):
        sf.build_runtime_rag(ProductionSettings(embedding_provider="unknown"))
    with pytest.raises(RuntimeError, match="unsupported vector backend"):
        sf.build_runtime_rag(ProductionSettings(vector_backend="unknown"))


def test_service_query_validation_paths(monkeypatch):
    from fastapi.testclient import TestClient
    from ai_native_portfolio.integrations.service_factory import create_app

    class FakeRag:
        class Answer:
            def to_dict(self): return {"answer": "ok"}
        def answer(self, query, top_k=5, filters=None): return self.Answer()

    client = TestClient(create_app(FakeRag(), ProductionSettings(environment="development")))
    assert client.post("/v1/rag/query", json={"query": ""}).status_code == 422
    assert client.post("/v1/rag/query", json={"query": "x", "top_k": "bad"}).status_code == 422
    assert client.post("/v1/rag/query", json={"query": "x", "top_k": 0}).status_code == 422
    assert client.post("/v1/rag/query", json={"query": "x", "filters": ["bad"]}).status_code == 422


def test_readiness_invalid_and_conditional_paths(monkeypatch):
    invalid = ProductionSettings(
        environment="development",
        vector_backend="invalid",
        embedding_provider="invalid",
        model_base_url="not-a-url",
    )
    report = build_readiness_report(invalid, {})
    assert report.ready is False
    assert any(c.name == "vector_backend" and c.status == "fail" for c in report.checks)
    assert any(c.name == "embedding_provider" and c.status == "fail" for c in report.checks)

    pg = ProductionSettings(environment="production", dry_run=False, vector_backend="pgvector")
    pg_report = build_readiness_report(pg, {pg.service_api_key_env: "service", pg.pg_dsn_env: "postgresql://db"})
    assert pg_report.ready is True
