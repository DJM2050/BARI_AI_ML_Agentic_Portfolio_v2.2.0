.PHONY: test qa demo report production-readiness

DEMOS := quality-harness code-review-sentinel self-healing eval-lab context-memory finops-router control-plane secure-tool-gateway incident-copilot legacy-refactor bari-agentic-os process-mining workforce-control-tower data-ai-marketplace sovereign-factory financial-ops-os virtual-office-os harness-engineering advanced-rag fine-tuning ml-drift mlops-registry multimodal-rag inference-optimizer synthetic-privacy redteam-lab long-horizon-agent research-agent time-series-ml distillation-lab reward-optimization autonomous-ml-engineer production-model-gateway production-rag production-readiness

test:
	PYTHONPATH=src pytest -q

qa:
	bash scripts/qa.sh

report:
	PYTHONPATH=src python scripts/generate_report.py

production-readiness:
	PYTHONPATH=src python -m ai_native_portfolio.cli production-readiness

demo:
	@for d in $(DEMOS); do \
		echo "=== $$d ==="; PYTHONPATH=src python -m ai_native_portfolio.cli $$d; \
	done
