from __future__ import annotations

from .agentic_enterprise_os import AgenticEnterpriseOS, AutonomyLevel, AuthorityEnvelope, DigitalWorker, WorkRequest

from .project_runtime import run_with_evidence

def demo():
    os = AgenticEnterpriseOS()
    os.register(DigitalWorker('agent-recon', 'agent', {'reconciliation'}, AutonomyLevel.A3, AuthorityEnvelope({'recon.update'}, 'operational_reversible', 10, {'ET'})))
    req = WorkRequest('case-101', 'reconciliation', 'ET', 'recon.update', 'operational_reversible', 2)
    return os.run_cycle(worker_id='agent-recon', work=req, sense=lambda x: x.task_id, understand=lambda x: {'case': x}, decide=lambda x: 'update-case', act=lambda x: 'ok', verify=lambda x: x == 'ok')

def main() -> None:
    import json
    payload = run_with_evidence('bari-agentic-os', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
