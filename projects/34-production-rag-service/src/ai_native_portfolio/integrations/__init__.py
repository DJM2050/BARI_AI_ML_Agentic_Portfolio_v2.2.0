"""Production integration adapters for the AI/ML portfolio.

All adapters are dependency-light at import time. Heavy production dependencies
are loaded lazily so the core portfolio remains runnable in constrained/offline
QA environments.
"""

from .config import ProductionSettings, ReadinessReport, build_readiness_report
from .embeddings import HashEmbeddingProvider, SentenceTransformerEmbeddingProvider
from .model_gateway import (
    ChatMessage,
    ModelRequest,
    ModelResponse,
    OpenAICompatibleProvider,
    VLLMProvider,
    ModelGateway,
)
from .retrieval import QdrantVectorStore, PgVectorStore, Neo4jGraphStore, InMemoryVectorStore, SearchHit, VectorRecord
from .tracking import JsonExperimentTracker, MLflowExperimentTracker
from .rag_service import ProductionRAGService, RAGAnswer
from .agentops import AgentOpsRecorder, AgentStepEvidence

__all__ = [
    "ProductionSettings", "ReadinessReport", "build_readiness_report",
    "HashEmbeddingProvider", "SentenceTransformerEmbeddingProvider",
    "ChatMessage", "ModelRequest", "ModelResponse", "OpenAICompatibleProvider",
    "VLLMProvider", "ModelGateway", "QdrantVectorStore", "PgVectorStore",
    "Neo4jGraphStore", "InMemoryVectorStore", "SearchHit", "VectorRecord", "JsonExperimentTracker",
    "MLflowExperimentTracker", "ProductionRAGService", "RAGAnswer", "AgentOpsRecorder", "AgentStepEvidence",
]
