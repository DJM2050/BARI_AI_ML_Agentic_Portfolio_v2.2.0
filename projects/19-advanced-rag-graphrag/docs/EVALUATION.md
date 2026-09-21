# Evaluation Plan — Advanced Hybrid RAG + GraphRAG Lab

## Objective
Demonstrate **hybrid retrieval, graph boost, reranking, citations, abstention** with executable, bounded evidence rather than narrative claims.

## Primary evaluation dimensions

- retrieval recall/precision, graph contribution, citations and abstention
- correctness of documented failure paths
- deterministic regression checks before promotion
- separation of measured local results from estimates or deployment assumptions

## Acceptance gate

1. Unit tests pass.
2. Standalone CLI demo exits successfully and returns a JSON evidence envelope.
3. Project validator passes.
4. No real customer, production, or confidential data is required.
5. Any external-provider/GPU/cluster claim is labeled as an integration path until measured in that environment.
