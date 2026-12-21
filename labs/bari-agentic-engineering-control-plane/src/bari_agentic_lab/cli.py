from __future__ import annotations

import argparse
import json
from pathlib import Path

from .runtime import AgentControlPlane
from .workflows.workflow_catalog import list_workflows


def main() -> None:
    parser = argparse.ArgumentParser(description="BARI governed agent engineering lab")
    parser.add_argument("--workspace", default=".bari-agent-workspace")
    parser.add_argument("--objective", default="Prepare a repository improvement proposal")
    parser.add_argument("--approve", default=None, help="Explicit approval reference (minimum 8 characters)")
    parser.add_argument("--list-workflows", action="store_true", help="List the deterministic workflow catalogue and exit")
    parser.add_argument("--workflow-domain", default=None, help="Filter the workflow catalogue by domain and exit")
    args = parser.parse_args()

    if args.list_workflows or args.workflow_domain is not None:
        definitions = list_workflows(args.workflow_domain)
        print(json.dumps([
            {
                "workflow_id": item.workflow_id,
                "name": item.name,
                "domain": item.domain,
                "module": item.module,
                "purpose": item.purpose,
                "execution_boundary": item.execution_boundary,
            }
            for item in definitions
        ], indent=2))
        return

    runtime = AgentControlPlane(
        Path(args.workspace),
        approval_callback=lambda _proposal: args.approve,
    )
    state = runtime.run(args.objective)
    print(json.dumps({
        "run": json.loads(runtime.to_json(state)),
        "integrity_boundary": "local fixture only; no LLM, shell, GitHub or production access",
    }, indent=2))
