from pathlib import Path
import json, sys
root=Path(__file__).resolve().parents[1]
required=["README.md","pyproject.toml","Makefile","Dockerfile","project.yaml","configs/default.json","data/sample.json","docs/ARCHITECTURE.md","docs/EVALUATION.md","docs/THREAT_MODEL.md","docs/RUNBOOK.md","src/ai_native_portfolio/cli.py","tests/test_project_contract.py"]
missing=[x for x in required if not (root/x).exists()]
if missing:
    print({"status":"failed","missing":missing}); raise SystemExit(1)
json.loads((root/"configs/default.json").read_text())
json.loads((root/"data/sample.json").read_text())
print({"status":"passed","required_files":len(required)})
