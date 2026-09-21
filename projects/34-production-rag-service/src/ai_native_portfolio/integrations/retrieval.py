from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Callable, Iterable, Protocol
import json
import os

from .transport import HttpTransport, UrllibTransport, TransportError


@dataclass(frozen=True)
class VectorRecord:
    record_id: str | int
    vector: tuple[float, ...]
    text: str
    metadata: dict[str, Any]


@dataclass(frozen=True)
class SearchHit:
    record_id: str
    score: float
    text: str
    metadata: dict[str, Any]

    def to_dict(self) -> dict:
        return asdict(self)


class VectorStore(Protocol):
    def upsert(self, records: Iterable[VectorRecord]) -> None: ...
    def search(self, vector: list[float], *, limit: int = 5, filters: dict[str, Any] | None = None) -> list[SearchHit]: ...




class InMemoryVectorStore:
    """Deterministic cosine-similarity store for tests/local development."""

    def __init__(self) -> None:
        self.records: list[VectorRecord] = []

    def upsert(self, records: Iterable[VectorRecord]) -> None:
        incoming = list(records)
        by_id = {str(r.record_id): r for r in self.records}
        for record in incoming:
            by_id[str(record.record_id)] = record
        self.records = list(by_id.values())

    @staticmethod
    def _cosine(a: Iterable[float], b: Iterable[float]) -> float:
        from math import sqrt
        av = list(a); bv = list(b)
        dot = sum(x*y for x,y in zip(av,bv))
        na = sqrt(sum(x*x for x in av)); nb = sqrt(sum(y*y for y in bv))
        return dot/(na*nb) if na and nb else 0.0

    def search(self, vector: list[float], *, limit: int = 5, filters: dict[str, Any] | None = None) -> list[SearchHit]:
        hits: list[SearchHit] = []
        for r in self.records:
            if filters and any(str(r.metadata.get(k)) != str(v) for k,v in filters.items()):
                continue
            hits.append(SearchHit(str(r.record_id), self._cosine(vector, r.vector), r.text, dict(r.metadata)))
        return sorted(hits, key=lambda h: (-h.score, h.record_id))[:limit]


class QdrantVectorStore:
    def __init__(self, base_url: str, collection: str, *, transport: HttpTransport | None = None, api_key_env: str = "QDRANT_API_KEY", timeout_s: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.collection = collection
        self.transport = transport or UrllibTransport()
        self.api_key_env = api_key_env
        self.timeout_s = timeout_s

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if key := os.getenv(self.api_key_env, "").strip():
            headers["api-key"] = key
        return headers

    def ensure_collection(self, dimensions: int, *, distance: str = "Cosine") -> None:
        self.transport.request(
            "PUT",
            f"{self.base_url}/collections/{self.collection}",
            headers=self._headers(),
            json_body={"vectors": {"size": dimensions, "distance": distance}},
            timeout_s=self.timeout_s,
        )

    def upsert(self, records: Iterable[VectorRecord]) -> None:
        points = [
            {"id": r.record_id, "vector": list(r.vector), "payload": {"text": r.text, **r.metadata}}
            for r in records
        ]
        if not points:
            return
        self.transport.request(
            "PUT",
            f"{self.base_url}/collections/{self.collection}/points?wait=true",
            headers=self._headers(),
            json_body={"points": points},
            timeout_s=self.timeout_s,
        )

    def search(self, vector: list[float], *, limit: int = 5, filters: dict[str, Any] | None = None) -> list[SearchHit]:
        body: dict[str, Any] = {"query": vector, "limit": limit, "with_payload": True}
        if filters:
            body["filter"] = {"must": [{"key": k, "match": {"value": v}} for k, v in filters.items()]}
        try:
            response = self.transport.request(
                "POST",
                f"{self.base_url}/collections/{self.collection}/points/query",
                headers=self._headers(),
                json_body=body,
                timeout_s=self.timeout_s,
            )
        except TransportError as exc:
            raise RuntimeError(f"qdrant query failed: {exc}") from exc
        payload = response.data or {}
        rows = payload.get("result", {}).get("points", payload.get("result", []))
        hits = []
        for row in rows or []:
            p = dict(row.get("payload") or {})
            text = str(p.pop("text", ""))
            hits.append(SearchHit(str(row.get("id")), float(row.get("score", 0.0)), text, p))
        return hits


class PgVectorStore:
    """pgvector adapter with injectable connection factory for deterministic tests."""

    def __init__(self, *, dsn_env: str = "PGVECTOR_DSN", table: str = "knowledge_chunks", dimensions: int = 384, connection_factory: Callable[[str], Any] | None = None) -> None:
        if not table.replace("_", "").isalnum():
            raise ValueError("table name must be alphanumeric/underscore")
        self.dsn_env = dsn_env
        self.table = table
        self.dimensions = dimensions
        self.connection_factory = connection_factory

    def _connect(self):
        dsn = os.getenv(self.dsn_env, "").strip()
        if not dsn:
            raise RuntimeError(f"missing PostgreSQL DSN environment variable: {self.dsn_env}")
        if self.connection_factory:
            return self.connection_factory(dsn)
        try:
            import psycopg
        except ImportError as exc:  # pragma: no cover - optional production dependency
            raise RuntimeError("Install the 'rag' optional dependencies to use pgvector") from exc
        return psycopg.connect(dsn)

    def ensure_schema_sql(self) -> tuple[str, ...]:
        return (
            "CREATE EXTENSION IF NOT EXISTS vector;",
            f"CREATE TABLE IF NOT EXISTS {self.table} (id TEXT PRIMARY KEY, text TEXT NOT NULL, metadata JSONB NOT NULL DEFAULT '{{}}'::jsonb, embedding vector({self.dimensions}) NOT NULL);",
            f"CREATE INDEX IF NOT EXISTS {self.table}_embedding_hnsw ON {self.table} USING hnsw (embedding vector_cosine_ops);",
        )

    def ensure_schema(self) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                for stmt in self.ensure_schema_sql():
                    cur.execute(stmt)
            conn.commit()

    @staticmethod
    def _vector_literal(values: Iterable[float]) -> str:
        return "[" + ",".join(f"{float(x):.10g}" for x in values) + "]"

    def upsert(self, records: Iterable[VectorRecord]) -> None:
        rows = list(records)
        if not rows:
            return
        sql = f"INSERT INTO {self.table} (id,text,metadata,embedding) VALUES (%s,%s,%s,%s::vector) ON CONFLICT (id) DO UPDATE SET text=EXCLUDED.text, metadata=EXCLUDED.metadata, embedding=EXCLUDED.embedding"
        with self._connect() as conn:
            with conn.cursor() as cur:
                for r in rows:
                    cur.execute(sql, (str(r.record_id), r.text, json.dumps(r.metadata), self._vector_literal(r.vector)))
            conn.commit()

    def search(self, vector: list[float], *, limit: int = 5, filters: dict[str, Any] | None = None) -> list[SearchHit]:
        where = ""
        params: list[Any] = [self._vector_literal(vector)]
        if filters:
            where = " WHERE " + " AND ".join("metadata ->> %s = %s" for _ in filters)
            for k, v in filters.items():
                params.extend([k, str(v)])
        params.extend([self._vector_literal(vector), limit])
        sql = f"SELECT id,text,metadata,1-(embedding <=> %s::vector) AS score FROM {self.table}{where} ORDER BY embedding <=> %s::vector LIMIT %s"
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, tuple(params))
                rows = cur.fetchall()
        return [SearchHit(str(r[0]), float(r[3]), str(r[1]), dict(r[2] or {})) for r in rows]


class Neo4jGraphStore:
    def __init__(self, uri: str, *, user_env: str = "NEO4J_USER", password_env: str = "NEO4J_PASSWORD", driver_factory: Callable[..., Any] | None = None) -> None:
        self.uri = uri
        self.user_env = user_env
        self.password_env = password_env
        self.driver_factory = driver_factory

    def _driver(self):
        user = os.getenv(self.user_env, "").strip()
        password = os.getenv(self.password_env, "").strip()
        if not user or not password:
            raise RuntimeError("missing Neo4j credentials")
        if self.driver_factory:
            return self.driver_factory(self.uri, auth=(user, password))
        try:
            from neo4j import GraphDatabase
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Install the 'rag' optional dependencies to use Neo4j") from exc
        return GraphDatabase.driver(self.uri, auth=(user, password))

    def merge_document(self, doc_id: str, metadata: dict[str, Any] | None = None) -> None:
        with self._driver() as driver:
            driver.execute_query(
                "MERGE (d:Document {id:$id}) SET d += $metadata",
                id=doc_id,
                metadata=metadata or {},
            )

    def link_documents(self, source: str, target: str, relation: str = "RELATED") -> None:
        if not relation.replace("_", "").isalnum():
            raise ValueError("relation must be alphanumeric/underscore")
        cypher = f"MERGE (a:Document {{id:$source}}) MERGE (b:Document {{id:$target}}) MERGE (a)-[:{relation}]->(b)"
        with self._driver() as driver:
            driver.execute_query(cypher, source=source, target=target)

    def neighbors(self, doc_ids: list[str], *, limit: int = 25) -> list[str]:
        with self._driver() as driver:
            records, _, _ = driver.execute_query(
                "MATCH (d:Document)-[]-(n:Document) WHERE d.id IN $ids RETURN DISTINCT n.id AS id LIMIT $limit",
                ids=doc_ids,
                limit=limit,
            )
        return [str(r["id"]) for r in records]

    def neighbor_context(self, doc_ids: list[str], *, limit: int = 25) -> list[dict[str, Any]]:
        with self._driver() as driver:
            records, _, _ = driver.execute_query(
                "MATCH (d:Document)-[]-(n:Document) WHERE d.id IN $ids RETURN DISTINCT n.id AS id, coalesce(n.text,'') AS text, properties(n) AS metadata LIMIT $limit",
                ids=doc_ids,
                limit=limit,
            )
        return [{"id": str(r["id"]), "text": str(r.get("text", "")), "metadata": dict(r.get("metadata") or {})} for r in records]
