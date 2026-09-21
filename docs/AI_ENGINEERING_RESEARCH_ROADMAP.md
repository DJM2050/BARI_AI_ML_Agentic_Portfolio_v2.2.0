# AI Engineering & Research Roadmap

This roadmap separates the **offline, deterministic portfolio baseline**, the **v2.1 production-integration layer**, and the remaining scale/research work. The baseline stays runnable without network/model-provider dependencies so QA remains reproducible.

## 1. Harness engineering and evals

Current baseline: task contracts, deterministic graders, step/cost/latency budgets, regression gates, checkpoints and verifier stages.

v2.1 shipped: OpenTelemetry integration hooks and deployable service/container/Kubernetes patterns.

Remaining extensions:
- containerized task environments and sandbox snapshots;
- trajectory/transcript graders and model-based judges;
- golden task suites, failure clustering and canary model promotion;
- distributed long-running agent workers with resumable state;
- OpenTelemetry traces across model, tool, retrieval and workflow spans.

## 2. Advanced RAG / GraphRAG

Current baseline: lexical + vector-style scoring, graph-neighbor boost, reranking, citations and abstention.

v2.1 shipped: Qdrant, pgvector and Neo4j adapters plus optional Sentence Transformers and a production RAG service.

Remaining extensions:
- benchmark and choose real embeddings/vector databases on representative data;
- BM25 + dense retrieval + cross-encoder reranking;
- entity/relation extraction and Neo4j/GraphRAG backends;
- retrieval evals: recall@k, MRR, nDCG, answer faithfulness and citation precision;
- ACL-preserving retrieval and freshness/staleness controls.

## 3. Fine-tuning and post-training

Current baseline: dataset audit, train/eval leakage checks, PII detection, LoRA configuration, preference data validation, reward learning and promotion gates.

v2.1 shipped: a real Hugging Face Transformers + PEFT + TRL LoRA SFT integration path with lazy GPU dependencies.

Remaining extensions:
- QLoRA and larger distributed training patterns;
- TRL-style SFT/DPO/GRPO workflows where appropriate;
- checkpoint tracking, reproducible seeds and experiment lineage;
- safety/adversarial evals before and after tuning;
- distillation into smaller specialized models with teacher fallback.

## 4. ML engineering / MLOps

Current baseline: cross-validation, experiment selection, model lineage, registry promotion, PSI drift and time-series backtesting.

v2.1 shipped: MLflow experiment tracking adapter plus local JSON tracking.

Remaining extensions:
- feature store with offline/online parity tests;
- data quality and drift pipelines;
- shadow/canary deployment and automated rollback;
- model SLOs tied to business metrics rather than offline accuracy only.

## 5. Inference and AI systems

Current baseline: constraint-based routing over quality, latency, privacy, context and cost plus batching/quantization metadata and cache keys.

v2.1 shipped: OpenAI-compatible model gateway and vLLM adapter with failover.

Remaining extensions:
- TGI/TensorRT-LLM and multi-GPU serving;
- continuous batching, prefix/KV caching and speculative decoding;
- GPU scheduling and autoscaling;
- per-tenant rate limits and budget enforcement;
- cost per successful task, not only cost per token.

## 6. Safety, privacy and adversarial research

Current baseline: prompt-injection/tool-abuse benchmark, benign false-positive measurement, PII redaction and synthetic-data leakage checks.

Production extensions:
- indirect prompt injection corpora;
- tool authorization and privilege-escalation attacks;
- data-exfiltration and cross-tenant tests;
- model supply-chain and poisoning scenarios;
- automated red-team generation with independent graders.

## 7. Research-agent and benchmark track

Current baseline: hypothesis/evidence/contradiction accounting, reproducibility checklist and autonomous experiment search.

Production extensions:
- paper ingestion with source provenance;
- experiment code generation inside isolated GPU environments;
- benchmark adapters inspired by MLE-bench, PaperBench and software-engineering task suites;
- experiment replication scoring and artifact verification;
- research-memory graph connecting claims, datasets, code, runs and results.

## Release philosophy

A feature graduates from `reference` to `production-candidate` only when it has:
1. executable tests and regression cases;
2. measurable quality/safety/cost evidence;
3. reproducible configuration and lineage;
4. observability and rollback behavior;
5. explicit data/tool/authority boundaries;
6. documentation another engineer can operate without the original author.
