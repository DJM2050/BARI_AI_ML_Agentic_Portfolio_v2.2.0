from __future__ import annotations

from .integrations.embeddings import HashEmbeddingProvider
from .integrations.transport import HttpResponse
from .integrations.retrieval import InMemoryVectorStore, VectorRecord as ProductionVectorRecord
from .integrations.model_gateway import ChatMessage, ModelGateway, ModelRequest, VLLMProvider
from .integrations.rag_service import ProductionRAGService

from .project_runtime import run_with_evidence

def demo():

    class FakeTransport:

        def request(self, method, url, *, headers=None, json_body=None, timeout_s=30.0):
            return HttpResponse(200, {'model': 'bari-local-demo', 'choices': [{'message': {'content': 'Bounded agent authority is required [C1].'}, 'finish_reason': 'stop'}], 'usage': {'prompt_tokens': 40, 'completion_tokens': 8}})
    embeddings = HashEmbeddingProvider(64)
    store = InMemoryVectorStore()
    gateway = ModelGateway([VLLMProvider(base_url='http://vllm:8000', model='bari-local-demo', transport=FakeTransport())])
    rag = ProductionRAGService(embeddings=embeddings, vector_store=store, model_gateway=gateway)
    rag.ingest([ProductionVectorRecord('policy-1', (), 'BARI agent actions require bounded authority and verification.', {'domain': 'agent-governance'})])
    return rag.answer('What is required for agent actions?', filters={'domain': 'agent-governance'}).to_dict()

def main() -> None:
    import json
    payload = run_with_evidence('production-rag', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
