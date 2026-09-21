from ai_native_portfolio.cli import demo


def test_all_demos_return_payloads():
    names = [
        "quality-harness", "code-review-sentinel", "self-healing", "eval-lab", "context-memory",
        "finops-router", "control-plane", "secure-tool-gateway", "incident-copilot", "legacy-refactor",
        "bari-agentic-os", "process-mining", "workforce-control-tower", "data-ai-marketplace",
        "sovereign-factory", "financial-ops-os", "virtual-office-os", "harness-engineering",
        "advanced-rag", "fine-tuning", "ml-drift", "mlops-registry", "multimodal-rag",
        "inference-optimizer", "synthetic-privacy", "redteam-lab", "long-horizon-agent",
        "research-agent", "time-series-ml", "distillation-lab", "reward-optimization",
        "autonomous-ml-engineer", "production-model-gateway", "production-rag",
        "production-readiness"
    ]
    for name in names:
        assert demo(name)
