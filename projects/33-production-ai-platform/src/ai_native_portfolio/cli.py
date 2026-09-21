from __future__ import annotations

from .integrations.model_gateway import ChatMessage, ModelGateway, ModelRequest, VLLMProvider
from .integrations.transport import HttpResponse
from pathlib import Path
from .integrations.config import ProductionSettings, build_readiness_report
from .integrations.readiness import validate_deployment_artifacts

from .project_runtime import run_with_evidence
def demo(name: str):
    if name == 'production-readiness':
        settings = ProductionSettings(environment='development', dry_run=True)
        config = build_readiness_report(settings, {}).to_dict()
        repo_root = Path(__file__).resolve().parents[2]
        artifacts = validate_deployment_artifacts(repo_root).to_dict()
        return {'config': config, 'deployment_artifacts': artifacts}
    if name == 'production-model-gateway':

        class FakeTransport:

            def request(self, method, url, *, headers=None, json_body=None, timeout_s=30.0):
                return HttpResponse(200, {'model': 'bari-local-demo', 'choices': [{'message': {'content': 'production adapter path verified'}, 'finish_reason': 'stop'}], 'usage': {'prompt_tokens': 7, 'completion_tokens': 4}})
        provider = VLLMProvider(base_url='http://vllm:8000', model='bari-local-demo', transport=FakeTransport())
        response = ModelGateway([provider]).generate(ModelRequest((ChatMessage('user', 'verify production adapter'),), trace_id='demo-trace'))
        return response.to_dict()
    raise SystemExit(f"Unknown demo: {name}")

def main() -> None:
    import argparse, json
    parser = argparse.ArgumentParser(description="Standalone project demonstrations")
    parser.add_argument("demo", nargs="?", default='production-readiness', choices=['production-readiness', 'production-model-gateway'])
    args = parser.parse_args()
    payload = run_with_evidence(args.demo, lambda: demo(args.demo))
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
