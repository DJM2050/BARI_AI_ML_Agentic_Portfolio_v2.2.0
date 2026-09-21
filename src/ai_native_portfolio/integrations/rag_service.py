from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any
import uuid

from .embeddings import EmbeddingProvider
from .model_gateway import ChatMessage, ModelGateway, ModelRequest
from .retrieval import SearchHit, VectorStore
from .telemetry import NoopTracer


@dataclass(frozen=True)
class RAGAnswer:
    answer: str
    citations: tuple[str, ...]
    retrieval: tuple[SearchHit, ...]
    trace_id: str
    model: str
    graph_context: tuple[dict[str, Any], ...] = ()

    def to_dict(self) -> dict:
        return {
            "answer": self.answer,
            "citations": list(self.citations),
            "retrieval": [h.to_dict() for h in self.retrieval],
            "trace_id": self.trace_id,
            "model": self.model,
            "graph_context": list(self.graph_context),
        }


class ProductionRAGService:
    def __init__(self, *, embeddings: EmbeddingProvider, vector_store: VectorStore, model_gateway: ModelGateway, graph_store: Any | None = None, tracer: Any | None = None, max_context_chars: int = 12000) -> None:
        self.embeddings = embeddings
        self.vector_store = vector_store
        self.model_gateway = model_gateway
        self.graph_store = graph_store
        self.tracer = tracer or NoopTracer()
        self.max_context_chars = max_context_chars

    def ingest(self, records) -> None:
        rows = list(records)
        vectors = self.embeddings.embed([r.text for r in rows])
        from .retrieval import VectorRecord
        enriched = [VectorRecord(r.record_id, tuple(v), r.text, r.metadata) for r, v in zip(rows, vectors, strict=True)]
        self.vector_store.upsert(enriched)

    def answer(self, query: str, *, top_k: int = 5, filters: dict[str, Any] | None = None) -> RAGAnswer:
        trace_id = uuid.uuid4().hex
        with self.tracer.start_as_current_span("rag.answer") as span:
            span.set_attribute("rag.trace_id", trace_id)
            span.set_attribute("rag.top_k", top_k)
            vector = self.embeddings.embed([query])[0]
            hits = self.vector_store.search(vector, limit=top_k, filters=filters)
            if not hits:
                return RAGAnswer("I do not have enough grounded evidence to answer.", (), (), trace_id, "none")
            contexts = []
            citations = []
            graph_context: list[dict[str, Any]] = []
            consumed = 0
            for i, hit in enumerate(hits, start=1):
                citation = f"[C{i}]"
                chunk = f"{citation} {hit.text}"
                if consumed + len(chunk) > self.max_context_chars:
                    break
                contexts.append(chunk)
                citations.append(citation)
                consumed += len(chunk)
            if self.graph_store is not None and contexts:
                graph_context = list(self.graph_store.neighbor_context([h.record_id for h in hits], limit=top_k))
                for i, node in enumerate(graph_context, start=1):
                    text = str(node.get("text", "")).strip()
                    if not text:
                        continue
                    citation = f"[G{i}]"
                    chunk = f"{citation} {text}"
                    if consumed + len(chunk) > self.max_context_chars:
                        break
                    contexts.append(chunk)
                    citations.append(citation)
                    consumed += len(chunk)
            prompt = (
                "Answer only from the supplied evidence. Cite vector evidence using [C#] and graph evidence using [G#]. "
                "If evidence is insufficient, say so.\n\nEvidence:\n" + "\n".join(contexts) + f"\n\nQuestion: {query}"
            )
            response = self.model_gateway.generate(ModelRequest((ChatMessage("user", prompt),), temperature=0.0, trace_id=trace_id))
            span.set_attribute("llm.model", response.model)
            span.set_attribute("llm.prompt_tokens", response.prompt_tokens)
            span.set_attribute("llm.completion_tokens", response.completion_tokens)
            return RAGAnswer(response.content, tuple(citations), tuple(hits), trace_id, response.model, tuple(graph_context))
